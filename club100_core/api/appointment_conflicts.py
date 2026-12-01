"""Current locking reads: all normal session saves and hold creation lock Trainer first."""
import frappe
from frappe.utils import now_datetime
from club100_core.api.expert_slots import interval, seconds

APPOINTMENT = 'Club100 Appointment'

def lock_trainer(trainer):
    rows = frappe.db.sql('SELECT name, status, can_deliver_online FROM `tabClub100 Trainer` WHERE name=%s FOR UPDATE', (trainer,), as_dict=True)
    if not rows:
        frappe.throw('Expert not found.')
    return rows[0]

def busy_appointments(trainer, day, now=None, locking=False):
    now = now or now_datetime()
    return frappe.db.sql("""SELECT start_time,end_time FROM `tabClub100 Appointment`
        WHERE trainer=%s AND appointment_date=%s AND
        (status='Confirmed' OR (status IN ('Held','Ordering','Payment Pending','Review') AND hold_expires_at>%s))""" + (' FOR UPDATE' if locking else ''), (trainer, day, now), as_dict=True)

def overlap(a,b,c,d):
    return a < d and b > c

def guard_session(doc):
    if doc.status == 'Cancelled' or doc.docstatus == 2 or not doc.trainer or not doc.session_date or not doc.start_time or not doc.end_time:
        return
    lock_trainer(doc.trainer)
    a,b = interval({'start_time':doc.start_time,'end_time':doc.end_time})
    for row in busy_appointments(doc.trainer, doc.session_date, locking=True):
        c,d = interval(row)
        if overlap(a,b,c,d):
            frappe.throw('Session overlaps a held or confirmed expert appointment.')
