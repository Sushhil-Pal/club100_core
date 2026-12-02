"""Read-only assigned expert consultations; no payment or delivery mutations."""
import frappe
from club100_core.api import appointment_runtime as runtime
from frappe.utils import cint, now_datetime, get_system_timezone
from club100_core.api.auth import _get_trainer_for_user
from club100_core.api.expert_slots import clock, seconds


def _trainer():
    trainer = _get_trainer_for_user(frappe.session.user)
    if not trainer:
        frappe.throw('Active trainer required.', frappe.PermissionError)
    return trainer.name


def _enabled():
    return runtime.access_enabled()


def _serialize(row):
    return dict(id=row.name, serviceName=row.service_name or row.expert_service,
        memberName=row.full_name or row.member, date=str(row.appointment_date),
        startTime=clock(seconds(row.start_time)), endTime=clock(seconds(row.end_time)),
        durationMinutes=int(row.duration_minutes), status=row.status, deliveryOutcome=row.delivery_outcome or "Scheduled",
        timezone=get_system_timezone())


_SELECT = """SELECT a.name, a.expert_service, a.member, a.appointment_date,
    a.start_time, a.end_time, a.duration_minutes, a.status,
    s.service_name, m.full_name, d.outcome AS delivery_outcome FROM `tabClub100 Appointment` a
    LEFT JOIN `tabClub100 Expert Service` s ON s.name=a.expert_service
    LEFT JOIN `tabClub100 Member` m ON m.name=a.member
    LEFT JOIN `tabClub100 Appointment Delivery` d ON d.appointment=a.name
    WHERE a.trainer=%s AND a.status='Confirmed'"""


@frappe.whitelist(methods=['GET'])
def appointments(period='upcoming', offset=0):
    trainer = _trainer()
    if period not in ('upcoming', 'past'):
        frappe.throw('Invalid appointment period.')
    try:
        offset = int(offset)
        if not 0 <= offset <= 100000: raise ValueError()
    except (TypeError, ValueError):
        frappe.throw('Invalid appointment offset.')
    now = now_datetime()
    response = dict(date=str(now.date()), time=now.strftime('%H:%M:%S'), appointments=[], nextOffset=None)
    if not _enabled(): return response
    future = '(a.appointment_date>%s OR (a.appointment_date=%s AND a.end_time>%s))'
    direction = 'ASC' if period == 'upcoming' else 'DESC'
    condition = future if period == 'upcoming' else 'NOT '+future
    rows = frappe.db.sql(_SELECT+' AND '+condition+' ORDER BY a.appointment_date '+direction+
        ', a.start_time '+direction+', a.name '+direction+' LIMIT 51 OFFSET %s',
        (trainer, now.date(), now.date(), now.strftime('%H:%M:%S'), offset), as_dict=True)
    response.update(appointments=[_serialize(row) for row in rows[:50]], nextOffset=offset+50 if len(rows)>50 else None)
    return response


@frappe.whitelist(methods=['GET'])
def appointment(appointment_id):
    trainer = _trainer()
    if not _enabled(): frappe.throw('Appointment unavailable.', frappe.PermissionError)
    rows = frappe.db.sql(_SELECT+' AND a.name=%s', (trainer, appointment_id), as_dict=True)
    if not rows: frappe.throw('Appointment unavailable.', frappe.PermissionError)
    return _serialize(rows[0])
