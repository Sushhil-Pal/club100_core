"""Local test-mode appointment recovery; no new orders, captures or refunds.

Expired orders remain observable indefinitely: a read-only unpaid observation
is not cancellation at Razorpay. Late capture goes to finance Review.
"""
import frappe
from frappe.utils import now_datetime
from club100_core.api import appointment_payments as pay
from club100_core.api.appointment_recovery_rules import classify
from club100_core.wallet import spending


def _expire(doc):
    if any(doc.get(k) for k in ('payment_id','gateway_capture_verified','sales_invoice',
                               'gateway_payment_entry','wallet_journal_entry')):
        raise ValueError('Financial evidence prevents unpaid expiry')
    key = doc.get('wallet_reservation_key')
    if key:
        if key != 'APPT:'+doc.name:
            raise ValueError('Unexpected wallet reservation key')
        r = spending._locked_reservation(key)
        if (r.member != doc.member or r.reference != doc.name or r.currency != 'INR'
                or pay.rupees(r.total_amount) != pay.rupees(doc.wallet_applied_amount)):
            raise ValueError('Wallet reservation identity mismatch')
        spending.release(key)
    elif pay.rupees(doc.get('wallet_applied_amount') or 0):
        raise ValueError('Missing wallet reservation')
    pay._update(doc, {'status':'Expired'})
    return 'expired'


def _recover_locked(doc, expert):
    if doc.status == 'Held':
        if pay._active(doc):
            return 'active_hold'
        if doc.get('payment_order_id') or doc.get('payment_snapshot_json'):
            raise ValueError('Held appointment has financial intent')
        return _expire(doc)
    if doc.status not in ('Ordering','Payment Pending','Expired','Review'):
        return 'skipped'
    # Do not automatically revisit an already verified finance exception.
    if doc.get('gateway_capture_verified') or doc.get('payment_id'):
        return 'finance_review'
    order_id = doc.get('payment_order_id')
    if not order_id:
        if doc.status == 'Expired':
            return 'already_expired'
        # Ordering can represent an in-flight or lost external POST. Never
        # infer absence of an external order from a missing local identifier.
        if not pay._active(doc) and doc.status != 'Review':
            pay._review(doc, 'Expired checkout with unknown gateway order; finance reconciliation required.')
            return 'finance_review'
        return 'unknown_order'
    pay.provider_id(order_id,'order_')
    pay._read_snapshot(doc)
    payload = pay.order_payload(doc.name, doc.payment_snapshot_json)
    cfg = pay._config()
    order = pay._http('GET','orders/'+order_id,cfg)
    payments = pay._http('GET','orders/'+order_id+'/payments',cfg)
    state, payment_id = classify(order,payments,payload,order_id)
    if state == 'captured':
        result = pay._verify_and_settle(doc,expert,order_id,payment_id,admin=True)
        return 'confirmed' if result.get('success') else 'finance_review'
    if state == 'unpaid' and not pay._active(doc) and doc.status == 'Payment Pending':
        return _expire(doc)
    # Existing Review is not automatically cleared; it may encode an unrelated
    # financial exception. Expired orders continue to be checked for captures.
    return state


def recover_appointment(appointment_id):
    """Server-only targeted execution; caller must use trusted bench/scheduler."""
    pay.runtime.require_recovery()
    doc, expert = pay._locked(appointment_id)
    result = _recover_locked(doc,expert)
    frappe.db.set_value(pay.APPOINTMENT,appointment_id,'recovery_checked_at',now_datetime(),update_modified=False)
    frappe.db.commit()
    return {'appointment':appointment_id,'result':result}


def scheduled_recover_appointments():
    if not pay.runtime.recovery_enabled():
        return {'enabled':False,'results':[]}
    # Separate budgets ensure old expired orders cannot starve live checkout.
    live = frappe.db.sql("""SELECT name FROM `tabClub100 Appointment`
        WHERE (status='Held' AND hold_expires_at<=%s)
           OR (status IN ('Ordering','Payment Pending','Review')
               AND COALESCE(gateway_capture_verified,0)=0 AND COALESCE(payment_id,'')='')
        ORDER BY COALESCE(recovery_checked_at,creation), name LIMIT 10""", (now_datetime(),), as_dict=True)
    expired = frappe.db.sql("""SELECT name FROM `tabClub100 Appointment`
        WHERE status='Expired' AND COALESCE(payment_order_id,'')!=''
          AND COALESCE(gateway_capture_verified,0)=0 AND COALESCE(payment_id,'')=''
        ORDER BY COALESCE(recovery_checked_at,creation), name LIMIT 5""", as_dict=True)
    frappe.db.rollback()  # candidate scan is not the locking transaction
    results=[]
    for row in live+expired:
        try:
            results.append(recover_appointment(row.name))
        except Exception:
            frappe.db.rollback()
            frappe.log_error(frappe.get_traceback(),'Club100 Appointment Recovery')
            # Rotate failed candidates as well, without touching financial state.
            frappe.db.set_value(pay.APPOINTMENT,row.name,'recovery_checked_at',now_datetime(),update_modified=False)
            frappe.db.commit()
            results.append({'appointment':row.name,'result':'error_check_logs'})
    return {'enabled':True,'results':results}
