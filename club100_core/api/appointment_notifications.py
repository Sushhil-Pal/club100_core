"""Scheduler-only appointment notices. Never called inside financial settlement."""
from datetime import timedelta
from hashlib import sha256
from html import escape
from urllib.parse import urlsplit
from email.utils import parseaddr
import frappe
from frappe.utils import cint, get_datetime, now_datetime
from club100_core.api.appointment_delivery import _times
from club100_core.api.push_notifications import send_push_to_member

DT = 'Club100 Appointment Notice'

def _config():
    # Explicit local opt-in; production enablement is a separate release decision.
    if frappe.local.site != 'club100.local':
        if not cint(frappe.conf.get('club100_appointment_notifications_enabled')): return None
        from club100_core.api.trainer_appointments import _enabled
        if not _enabled(): return None
        try:
            cutover = get_datetime(frappe.conf['club100_appointment_notifications_cutover'])
            base = _base_url(frappe.conf.get('club100_app_url'), production=True)
        except (KeyError, TypeError, ValueError): return None
        if not cutover or cutover > now_datetime(): return None
        return dict(production=True, email_enabled=int(cint(frappe.conf.get('club100_appointment_email_enabled')) == 1), cutover=cutover, base_url=base)
    if frappe.local.site != 'club100.local' or not cint(frappe.conf.get('club100_appointment_hold_uat')):
        return None
    c = frappe.conf.get('club100_appointment_notice_uat')
    if not isinstance(c, dict) or not c.get('appointment'):
        return None
    try:
        if not now_datetime() < get_datetime(c['expires_at']): return None
    except (KeyError, ValueError, TypeError): return None
    return c

def _recent(value, now):
    return bool(value and now-timedelta(minutes=15) <= get_datetime(value) <= now)

def events(a, d, now, cutover=None):
    """Pure time selection, with non-overlapping reminder windows."""
    if a.status != 'Confirmed': return []
    start, end = _times(a)
    outcome = d.outcome if d else 'Scheduled'
    recent = lambda value: (_recent(value, now) if cutover is None else bool(value and max(cutover, now-timedelta(hours=24)) <= get_datetime(value) <= now))
    if outcome == 'Completed':
        return ['completed'] if recent(d.outcome_at) else []
    if outcome != 'Scheduled' or now >= start: return []
    result = []
    if recent(a.payment_date): result.append('confirmed')
    if d and d.meeting_url and recent(d.modified): result.append('meeting_ready')
    minutes = (start-now).total_seconds()/60
    if (30 if cutover is not None else 1425) < minutes <= 1440: result.append('24h')
    elif 5 < minutes <= 30: result.append('30m')
    elif 0 < minutes <= 5: result.append('5m')
    if cutover is not None:
        thresholds = {'24h':1440, '30m':30, '5m':5}
        result = [e for e in result if e not in thresholds or start-timedelta(minutes=thresholds[e]) >= cutover]
    return result

def _channels(event):
    result = [('member','push')]
    if event == 'confirmed': result += [('member','email'),('trainer','email')]
    if event in ('30m','5m'): result += [('trainer','email')]
    return result

def _message(a, event):
    titles = {'confirmed':'Appointment confirmed','meeting_ready':'Meeting ready', '24h':'Consultation tomorrow', '30m':'Consultation reminder', '5m':'Consultation starting shortly', 'completed':'Consultation completed', 'email_uat':'Appointment email test'}
    start, _ = _times(a)
    return titles[event], f'{a.expert_service} | {start:%d %b %Y, %I:%M %p} (site time). Open Club100 for details.'

def _base_url(value, production=False):
    value = str(value or '').strip().rstrip('/')
    u = urlsplit(value)
    if u.username or u.password or u.query or u.fragment or u.path or not u.hostname:
        raise ValueError('Invalid application base URL')
    if production and (u.scheme != 'https' or u.hostname in ('localhost','127.0.0.1','::1')):
        raise ValueError('Production application URL must use HTTPS')
    if not production and not (u.scheme == 'http' and u.hostname == 'localhost' and u.port == 5173):
        raise ValueError('Local email test must use localhost:5173')
    return value


def _recipient(a, audience, c):
    if c.get('production'):
        dt, name = ('Club100 Member', a.member) if audience == 'member' else ('Club100 Trainer', a.trainer)
        value = frappe.db.get_value(dt, name, 'email')
    else:
        value = c.get('test_email')
    value = str(value or '').strip()
    if not value or any(x in value for x in (',',';', '\n','\r',' ','<','>')) or parseaddr(value)[1] != value or value.count('@') != 1:
        return None
    local, domain = value.rsplit('@',1)
    if not local or '.' not in domain or not domain.split('.')[-1] or domain.lower().endswith('.club100.fit') and domain.lower() == 'members.club100.fit':
        return None
    return value


def _email_body(a, audience, body, c):
    base = c.get('base_url') if c.get('production') else _base_url('http://localhost:5173')
    route = '/explore/experts/checkout/' if audience == 'member' else '/trainer/appointment/'
    from urllib.parse import quote
    url = base + route + quote(a.name, safe='')
    return '<p>'+escape(body)+'</p><p><a href="'+escape(url, quote=True)+'">View appointment</a></p>'


def _dispatch(a, event, audience, channel, c):
    key = sha256(f'{a.name}|{event}|{audience}|{channel}'.encode()).hexdigest()
    if frappe.db.exists(DT, key): return 'duplicate'
    if channel == 'email' and not cint(c.get('email_enabled')): return 'email_disabled'
    if channel == 'push' and not frappe.db.exists('Club100 Push Subscription', {'member':a.member,'active':1}): return 'no_subscription'
    recipient = _recipient(a, audience, c) if channel == 'email' else None
    if channel == 'email' and not recipient: return 'no_recipient'
    # Claim and commit BEFORE external I/O: do not automatically repeat an ambiguous send.
    try:
        frappe.get_doc(dict(doctype=DT, dispatch_key=key, appointment=a.name, event=event, audience=audience, channel=channel, state='Claimed')).insert(ignore_permissions=True)
        frappe.db.commit()
    except frappe.DuplicateEntryError:
        frappe.db.rollback(); return 'duplicate'
    title, body = _message(a,event)
    state, detail = 'Failed', 'Dispatch failed; inspect logs before manual retry.'
    try:
        if channel == 'push':
            result = send_push_to_member(member=a.member,title=title,body=body,url=f'/explore/experts/checkout/{a.name}')
            state = 'Accepted' if result['sent'] else 'Failed'
            detail = f"Accepted devices: {result['sent']}; failed devices: {result['failed']}"
        else:
            frappe.sendmail(recipients=[recipient], subject=('' if c.get('production') else '[Club100 UAT] ')+title,
                message=_email_body(a,audience,body,c), delayed=True)
            state, detail = 'Accepted', 'Email queued; delivery not yet verified'
    except Exception:
        frappe.db.rollback()
        frappe.log_error(title='Appointment notice dispatch failed', message=frappe.get_traceback())
    frappe.db.set_value(DT,key,{'state':state,'detail':detail})
    frappe.db.commit()
    return state

def _load(name):
    a = frappe.get_doc('Club100 Appointment',name)
    d = frappe.db.get_value('Club100 Appointment Delivery',{'appointment':name},['outcome','outcome_at','meeting_url','modified'],as_dict=True)
    return a,d

def preview(appointment_id, at=None):
    """Administrator console only, read-only; simulated time never sends notices."""
    if frappe.local.site != 'club100.local' or frappe.session.user != 'Administrator': raise frappe.PermissionError
    a,d = _load(appointment_id)
    return [{'event':e,'channels':_channels(e)} for e in events(a,d,get_datetime(at) if at else now_datetime())]

def _process_one(name,c):
    a,d = _load(name)
    result = []
    for event in events(a,d,now_datetime(),c.get('cutover')):
        for audience,channel in _channels(event):
            a,d = _load(name)
            if event not in events(a,d,now_datetime(),c.get('cutover')): continue
            result.append(dict(appointment=name,event=event,audience=audience,channel=channel,result=_dispatch(a,event,audience,channel,c)))
    return result


def process_appointment_notifications():
    c = _config()
    if not c: return {'enabled':False}
    if not c.get('production'):
        if not frappe.db.exists('Club100 Appointment',c['appointment']): return {'enabled':True,'missing':True}
        return {'enabled':True,'results':_process_one(c['appointment'],c)}
    # Keyset pagination over confirmed appointments potentially eligible within 24h.
    # Historical completed appointments are included only when outcome was recently recorded.
    cursor = ''
    counts = {}
    while True:
        now = now_datetime()
        names = frappe.db.sql("""SELECT a.name FROM `tabClub100 Appointment` a
            LEFT JOIN `tabClub100 Appointment Delivery` d ON d.appointment=a.name
            WHERE a.status='Confirmed' AND a.name>%s AND
            (a.appointment_date BETWEEN %s AND %s OR a.payment_date >= %s OR d.modified >= %s)
            ORDER BY a.name LIMIT 100""", (cursor, now.date(), (now+timedelta(days=1)).date(),now-timedelta(hours=24),now-timedelta(hours=24)),as_dict=True)
        if not names: break
        for row in names:
            cursor = row.name
            try:
                for result in _process_one(cursor,c):
                    status=result['result']; counts[status]=counts.get(status,0)+1
            except Exception:
                frappe.db.rollback()
                frappe.log_error(title='Appointment notification processing failed',message=frappe.get_traceback())
                counts['error']=counts.get('error',0)+1
    return {'enabled':True,'counts':counts}


def test_email(appointment_id):
    """Explicit local Administrator console action, no simulated business event or push."""
    if frappe.local.site != 'club100.local' or frappe.session.user != 'Administrator': raise frappe.PermissionError
    c = _config()
    if not c or c.get('appointment') != appointment_id or not cint(c.get('email_enabled')):
        raise ValueError('Enable appointment-specific email UAT first')
    a,d = _load(appointment_id)
    if a.status != 'Confirmed': raise ValueError('Confirmed appointment required')
    if not _recipient(a,'member',c): raise ValueError('Valid controlled test email required')
    return {audience:_dispatch(a,'email_uat',audience,'email',c) for audience in ('member','trainer')}
