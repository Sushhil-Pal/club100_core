"""Local UAT only; delivery never mutates appointment financial records."""
from contextlib import contextmanager
from datetime import datetime, timedelta
from urllib.parse import urlsplit
import frappe
from frappe.utils import getdate, get_datetime, now_datetime
from club100_core.api.trainer_appointments import _enabled, _trainer
from club100_core.api.member import _get_current_member
from club100_core.api.expert_slots import seconds

DT = 'Club100 Appointment Delivery'

def _authorized(appointment_id, trainer=False, lock=False):
    if not _enabled(): frappe.throw('Delivery unavailable.', frappe.PermissionError)
    owner = _trainer() if trainer else _get_current_member().name
    column = 'trainer' if trainer else 'member'
    rows = frappe.db.sql('SELECT name, appointment_date, start_time, end_time FROM `tabClub100 Appointment` WHERE name=%s AND '+column+"=%s AND status='Confirmed'"+(' FOR UPDATE' if lock else ''), (appointment_id, owner), as_dict=True)
    if not rows: frappe.throw('Appointment unavailable.', frappe.PermissionError)
    return rows[0]

def _times(a):
    day = datetime.combine(getdate(a.appointment_date), datetime.min.time())
    return day+timedelta(seconds=seconds(a.start_time)), day+timedelta(seconds=seconds(a.end_time))

def _record(a):
    return frappe.db.get_value(DT, {'appointment':a.name}, ['name','meeting_url','outcome'], as_dict=True)

def _state(a, trainer=False):
    r = _record(a)
    start,end = _times(a)
    now = now_datetime()
    outcome = r.outcome if r else 'Scheduled'
    ready = bool(r and r.meeting_url)
    return dict(outcome=outcome, meetingConfigured=ready, joinUat=False,
        canJoin=ready and outcome=='Scheduled' and start<=now<end,
        canConfigure=trainer and outcome=='Scheduled' and now<end,
        canRecordOutcome=trainer and outcome=='Scheduled' and now>=end)

@contextmanager
def _write():
    old = getattr(frappe.flags,'club100_delivery_write',False)
    frappe.flags.club100_delivery_write=True
    try: yield
    finally: frappe.flags.club100_delivery_write=old

def _save(a, values):
    r = _record(a)
    with _write():
        doc=frappe.get_doc(DT,r.name) if r else frappe.get_doc(dict(doctype=DT,appointment=a.name,outcome='Scheduled'))
        doc.update(values)
        doc.save(ignore_permissions=True)

@frappe.whitelist(methods=['GET'])
def member_state(appointment_id):
    return _state(_authorized(appointment_id))

@frappe.whitelist(methods=['GET'])
def trainer_state(appointment_id):
    return _state(_authorized(appointment_id,trainer=True),True)

def _meeting_url(value):
    value=str(value or '').strip()
    if not value or len(value)>2000 or any(ord(c)<33 or ord(c)==127 for c in value) or '\\' in value:
        frappe.throw('Enter a valid HTTPS meeting link.')
    try:
        u=urlsplit(value); host=u.hostname or ''
        allowed=host in ('meet.google.com','teams.microsoft.com','teams.live.com','zoom.us','meet.jit.si') or host.endswith('.zoom.us')
        if u.scheme!='https' or not allowed or u.username or u.password or u.port not in (None,443) or not u.path or u.path=='/': raise ValueError()
    except ValueError: frappe.throw('Use an approved HTTPS meeting provider link.')
    return value

@frappe.whitelist(methods=['POST'])
def configure(appointment_id, meeting_url):
    a=_authorized(appointment_id,trainer=True,lock=True)
    if not _state(a,True)['canConfigure']: frappe.throw('Meeting configuration is closed.')
    _save(a,dict(meeting_url=_meeting_url(meeting_url)))
    return _state(a,True)

@frappe.whitelist(methods=['POST'])
def record_outcome(appointment_id, outcome):
    a=_authorized(appointment_id,trainer=True,lock=True)
    if outcome not in ('Completed','Member No-show'): frappe.throw('Invalid outcome.')
    state=_state(a,True)
    if state['outcome']==outcome: return state
    if not state['canRecordOutcome']: frappe.throw('Outcome can only be recorded once after the consultation ends.')
    _save(a,dict(outcome=outcome,outcome_by=frappe.session.user,outcome_at=now_datetime()))
    return _state(a,True)

def _join(a):
    if not _state(a)['canJoin']: frappe.throw('Meeting is not available at this time.',frappe.PermissionError)
    return dict(url=_meeting_url(_record(a).meeting_url))

@frappe.whitelist(methods=['POST'])
def member_join(appointment_id):
    return _join(_authorized(appointment_id,lock=True))

@frappe.whitelist(methods=['POST'])
def trainer_join(appointment_id):
    return _join(_authorized(appointment_id,trainer=True,lock=True))
