"""Local UAT slot hold and release. Financial states are managed separately."""
from contextlib import contextmanager
from datetime import date as Date, timedelta, datetime, time
import frappe
from frappe.utils import now_datetime, get_datetime, cint
from club100_core.api import appointment_runtime as runtime
from club100_core.api.member import _get_current_member
from club100_core.api.expert_slots import slots, interval, seconds, clock, valid_duration, valid_price
from club100_core.api.appointment_conflicts import lock_trainer, busy_appointments, APPOINTMENT
from club100_core.accounting.settlement import validate_membership_item


def _enabled():
    if not runtime.access_enabled():
        frappe.throw('Appointment hold UAT is disabled.', frappe.PermissionError)

@contextmanager
def _write():
    previous = getattr(frappe.flags,'club100_appointment_hold_write',False)
    frappe.flags.club100_appointment_hold_write=True
    try: yield
    finally: frappe.flags.club100_appointment_hold_write=previous

def _result(doc):
    from club100_core.api.appointment_payments import enabled
    status=doc.status
    if status=='Held' and get_datetime(doc.hold_expires_at)<=now_datetime(): status='Expired'
    return dict(id=doc.name,service=doc.expert_service,expertId=doc.trainer,date=str(doc.appointment_date),startTime=str(doc.start_time),endTime=str(doc.end_time),amountPayable=str(valid_price(doc.amount_payable)),currency='INR',status=status,expiresAt=str(doc.hold_expires_at),paymentEnabled=enabled() and status=='Held')

@frappe.whitelist(methods=['POST'])
def reserve_slot(service, trainer, date, start_time, expected_price):
    runtime.require_checkout()
    profile=_get_current_member()
    if profile.status!='Active' or profile.onboarding_status!='Completed':
        frappe.throw('Complete your member profile first.')
    member=profile.name
    try:
        day=Date.fromisoformat(str(date)); start=seconds(start_time); expected=valid_price(expected_price)
    except (ValueError,TypeError): frappe.throw('Invalid slot or quoted price.')
    # Current reads under consistent lock order. Same trainer serializes overlapping starts.
    frappe.db.sql('SELECT name FROM `tabClub100 Member` WHERE name=%s FOR UPDATE',(member,))
    expert=lock_trainer(trainer)
    now=now_datetime()
    if day<now.date() or day>now.date()+timedelta(days=30): frappe.throw('Choose a date within the next 30 days.')
    if expert.status!='Active' or not cint(expert.can_deliver_online): frappe.throw('Expert unavailable.')
    service_rows=frappe.db.sql('SELECT * FROM `tabClub100 Expert Service` WHERE name=%s FOR UPDATE',(service,),as_dict=True)
    if not service_rows: frappe.throw('Service unavailable.')
    s=service_rows[0]
    if s.status!='Active' or not cint(s.publish_to_app) or s.delivery_mode!='Online': frappe.throw('Service unavailable.')
    price=valid_price(s.price); duration=valid_duration(s.duration_minutes)
    if price!=expected: frappe.throw('Price changed. Refresh the service and confirm again.')
    validate_membership_item(s.billing_item)
    if not frappe.db.sql('SELECT name FROM `tabClub100 Expert Service Assignment` WHERE expert_service=%s AND trainer=%s AND enabled=1 FOR UPDATE',(service,trainer)):
        frappe.throw('Expert is not assigned to this service.')
    if frappe.db.sql("SELECT name FROM `tabClub100 Appointment` WHERE member=%s AND status IN ('Ordering','Payment Pending','Review') FOR UPDATE",(member,)):
        frappe.throw('An existing appointment payment requires verification or reconciliation. Do not pay again.')
    active=frappe.db.sql("""SELECT * FROM `tabClub100 Appointment` WHERE member=%s AND status='Held' AND hold_expires_at>%s FOR UPDATE""",(member,now),as_dict=True)
    if active:
        r=active[0]
        if r.expert_service==service and r.trainer==trainer and str(r.appointment_date)==str(day) and seconds(r.start_time)==start and valid_price(r.amount_payable)==price and int(r.duration_minutes)==duration and r.billing_item==s.billing_item:
            return _result(r)
        frappe.throw('Release your existing hold before selecting another slot.')
    windows=frappe.db.sql('SELECT availability_type,weekday,exception_date,all_day,start_time,end_time,enabled FROM `tabClub100 Expert Availability` WHERE trainer=%s AND enabled=1 FOR UPDATE',(trainer,),as_dict=True)
    sessions=frappe.db.sql("""SELECT start_time,end_time FROM `tabClub100 Session` WHERE trainer=%s AND session_date=%s AND docstatus!=2 AND status!='Cancelled' FOR UPDATE""",(trainer,day),as_dict=True)
    busy=sessions+busy_appointments(trainer,day,now,locking=True)
    earliest=now.hour*3600+now.minute*60+now.second+1 if day==now.date() else 0
    end=start+duration*60
    try: available=slots(day,duration,windows,[interval(r) for r in busy],earliest)
    except ValueError: available=[]
    if (start,end) not in available: frappe.throw('Selected appointment slot is no longer available.')
    with _write():
        doc=frappe.get_doc(dict(doctype=APPOINTMENT,member=member,expert_service=service,trainer=trainer,appointment_date=day,start_time=clock(start),end_time=clock(end),duration_minutes=duration,amount_payable=price,currency='INR',billing_item=s.billing_item,service_modified=s.modified,status='Held',hold_expires_at=min(now+timedelta(minutes=15), datetime.combine(day,time())+timedelta(seconds=start)))).insert(ignore_permissions=True)
    return _result(doc)

@frappe.whitelist(methods=['POST'])
def release_slot(appointment_id):
    _enabled()
    member=_get_current_member().name
    frappe.db.sql('SELECT name FROM `tabClub100 Member` WHERE name=%s FOR UPDATE',(member,))
    rows=frappe.db.sql('SELECT trainer FROM `tabClub100 Appointment` WHERE name=%s AND member=%s',(appointment_id,member),as_dict=True)
    if not rows: frappe.throw('Appointment not available.',frappe.PermissionError)
    lock_trainer(rows[0].trainer)
    rows=frappe.db.sql('SELECT status FROM `tabClub100 Appointment` WHERE name=%s AND member=%s FOR UPDATE',(appointment_id,member),as_dict=True)
    if not rows or rows[0].status not in ('Held','Released'): frappe.throw('Appointment cannot be released.',frappe.PermissionError)
    # Current row lock protects update; no money has been collected in this phase.
    if rows[0].status=='Held':
        frappe.db.set_value(APPOINTMENT,appointment_id,'status','Released')
    return {'id':appointment_id,'status':'Released','paymentEnabled':False}


@frappe.whitelist(methods=['GET'])
def member_appointment(appointment_id=None):
    """Read only: retrieve own appointment or current unresolved checkout.

    No reservation, payment, hold extension or reconciliation is performed.
    """
    _enabled()
    member=_get_current_member().name
    if appointment_id:
        rows=frappe.db.sql('SELECT * FROM `tabClub100 Appointment` WHERE name=%s AND member=%s', (appointment_id,member), as_dict=True)
        if not rows:
            frappe.throw('Appointment not available.', frappe.PermissionError)
    else:
        rows=frappe.db.sql("""SELECT * FROM `tabClub100 Appointment` WHERE member=%s AND
            (status IN ('Ordering','Payment Pending','Review') OR (status='Held' AND hold_expires_at>%s))
            ORDER BY CASE WHEN status='Held' THEN 1 ELSE 0 END, creation DESC LIMIT 1""", (member,now_datetime()), as_dict=True)
        if not rows:
            return None
    return _member_state(rows[0])


def _member_state(doc):
    from club100_core.api.appointment_payments import _result as payment_result
    state=payment_result(doc)
    remaining=max(0,int((get_datetime(doc.hold_expires_at)-now_datetime()).total_seconds())) if not state['holdExpired'] else 0
    outcome = (frappe.db.get_value('Club100 Appointment Delivery', {'appointment':doc.name}, 'outcome') or 'Scheduled') if state['status']=='Confirmed' else None
    return dict(**state, deliveryOutcome=outcome, service=doc.expert_service,
        serviceName=frappe.db.get_value('Club100 Expert Service',doc.expert_service,'service_name') or doc.expert_service,
        expertId=doc.trainer, expertName=frappe.db.get_value('Club100 Trainer',doc.trainer,'trainer_name') or doc.trainer,
        date=str(doc.appointment_date),startTime=clock(seconds(doc.start_time)),endTime=clock(seconds(doc.end_time)),
        durationMinutes=int(doc.duration_minutes),amountPayable=str(valid_price(doc.amount_payable)),currency=doc.currency,
        timezone=frappe.utils.get_system_timezone(),remainingSeconds=remaining)


@frappe.whitelist(methods=['GET'])
def member_appointments(period='upcoming', offset=0):
    """Read-only own appointment history, bounded pages; no booking or payment writes."""
    member = _get_current_member().name
    # Keep discovery harmless on sites where appointment UAT is disabled.
    if not runtime.access_enabled():
        return dict(version=1, appointments=[], nextOffset=None)
    if period not in ('upcoming', 'past', 'pending'):
        frappe.throw('Invalid appointment period.')
    try:
        offset = int(offset)
        if offset < 0 or offset > 100000: raise ValueError()
    except (ValueError, TypeError):
        frappe.throw('Invalid appointment offset.')
    now = now_datetime()
    day, current_time = now.date(), now.strftime('%H:%M:%S')
    future = '(appointment_date>%s OR (appointment_date=%s AND end_time>%s))'
    if period == 'upcoming':
        condition = "status='Confirmed' AND " + future
        params = (day, day, current_time)
        order = 'appointment_date ASC, start_time ASC, name ASC'
    elif period == 'past':
        condition = "(status IN ('Released','Expired','Refunded') OR (status='Held' AND hold_expires_at<=%s) OR (status='Confirmed' AND NOT " + future + '))'
        params = (now, day, day, current_time)
        order = 'appointment_date DESC, start_time DESC, name DESC'
    else:
        condition = "(status IN ('Ordering','Payment Pending','Review','Refund Pending') OR (status='Held' AND hold_expires_at>%s))"
        params = (now,)
        order = 'creation DESC, name DESC'
    rows = frappe.db.sql('SELECT * FROM `tabClub100 Appointment` WHERE member=%s AND ('+condition+') ORDER BY '+order+' LIMIT 51 OFFSET %s', (member,)+params+(offset,), as_dict=True)
    result = []
    for row in rows[:50]:
        state = _member_state(row)
        if state['status'] == 'Held' and state['holdExpired']:
            state['status'] = 'Expired'
        result.append(state)
    return dict(version=1, appointments=result, nextOffset=offset+50 if len(rows)>50 else None)
