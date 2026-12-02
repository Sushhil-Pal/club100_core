"""Local Test Mode administrator cancellation; no refund or accounting writes."""
from datetime import datetime, time, timedelta
import frappe
from frappe.utils import getdate, now_datetime
from club100_core.api import appointment_payments as pay


def _authorize():
    pay.runtime.require_finance()
    pay._config()


def _preflight(doc):
    if doc.status != 'Confirmed':
        raise ValueError('Confirmed appointment required')
    start = datetime.combine(getdate(doc.appointment_date), time()) + timedelta(seconds=pay.seconds(doc.start_time))
    if now_datetime() >= start:
        raise ValueError('Appointment has already started')
    delivery = frappe.db.sql("SELECT outcome FROM `tabClub100 Appointment Delivery` WHERE appointment=%s FOR UPDATE", (doc.name,), as_dict=True)
    if len(delivery)>1 or (delivery and delivery[0].outcome != 'Scheduled'):
        raise ValueError('Appointment delivery outcome is not Scheduled')
    if any(doc.get(k) for k in ('refund_id','refund_journal','refund_capture_journal','refund_resolved_at','cancellation_at','cancellation_by','cancellation_reason')):
        raise ValueError('Existing cancellation or refund evidence requires review')
    s = pay._read_snapshot(doc)
    q = s['quote']
    gateway, wallet = pay.rupees(q['gatewayDue']), pay.rupees(q['walletApplied'])
    if gateway != pay.rupees(doc.gateway_due_amount) or wallet != pay.rupees(doc.wallet_applied_amount):
        raise ValueError('Tender differs from frozen quote')
    if not doc.sales_invoice or not doc.payment_id or not doc.payment_date:
        raise ValueError('Missing original settlement evidence')
    # Lock invoice before checking submitted status, outstanding and existing returns.
    frappe.db.sql('SELECT name FROM `tabSales Invoice` WHERE name=%s FOR UPDATE', (doc.sales_invoice,))
    inv = frappe.get_doc('Sales Invoice',doc.sales_invoice)
    pay._check_invoice(inv,s)
    if inv.docstatus != 1 or pay.rupees(inv.outstanding_amount)!=0 or inv.is_return:
        raise ValueError('Original invoice is not fully settled')
    if frappe.db.sql("SELECT name FROM `tabSales Invoice` WHERE return_against=%s AND is_return=1 AND docstatus!=2 FOR UPDATE",(inv.name,)):
        raise ValueError('Existing credit note requires reconciliation')
    if bool(doc.gateway_payment_entry)!=bool(gateway) or bool(doc.wallet_journal_entry)!=bool(wallet):
        raise ValueError('Original tender accounting references differ')
    cfg = dict(s['accounts'],company=s['company'])
    allocations = pay._allocation_rows(doc,s,('Captured',))
    financial = pay.breakdown(q['amountPayable'],q['walletApplied'],q['gatewayDue'],allocations)
    pe = frappe.get_doc('Payment Entry',doc.gateway_payment_entry) if gateway else None
    je = frappe.get_doc('Journal Entry',doc.wallet_journal_entry) if wallet else None
    pay._check_posted_gl(inv,pe,je,cfg,financial,s)
    if gateway:
        if not doc.gateway_capture_verified:
            raise ValueError('Gateway capture not verified')
        order_id = pay.provider_id(doc.payment_order_id,'order_')
        payment_id = pay.provider_id(doc.payment_id,'pay_')
        provider_cfg = pay._config()
        payload = pay.order_payload(doc.name,doc.payment_snapshot_json)
        pay.check_order(pay._http('GET','orders/'+order_id,provider_cfg),payload,order_id,paid=True)
        pay.check_payment(pay._http('GET','payments/'+payment_id,provider_cfg),order_id,payment_id,int(gateway*100))
        refunds = pay._http('GET','payments/'+payment_id+'/refunds',provider_cfg)
        if refunds.get('count') != 0 or refunds.get('items') != []:
            raise ValueError('Existing or ambiguous refund evidence requires reconciliation')
    elif doc.payment_id != 'WALLET:APPT:'+doc.name or doc.payment_order_id or doc.gateway_capture_verified:
        raise ValueError('Unexpected wallet-only gateway evidence')
    # Provider reads may have taken time; recheck before approving.
    if now_datetime() >= start:
        raise ValueError('Appointment has already started')
    return dict(appointment=doc.name,status=doc.status,invoice=inv.name,gateway=str(gateway),wallet=str(wallet))


def approve(appointment_id, reason):
    """Trusted bench console only. Commit only the cancellation audit/state."""
    _authorize()
    reason = str(reason or '').strip()
    if not reason or len(reason)>400:
        raise ValueError('Cancellation reason must contain 1–400 characters')
    try:
        doc,_ = pay._locked(appointment_id)
        if doc.status == 'Refund Pending':
            if not doc.cancellation_at or not doc.cancellation_by or doc.cancellation_reason!=reason:
                raise ValueError('Existing cancellation differs; inspect audit')
            result=dict(appointment=doc.name,status=doc.status,idempotent=True)
        else:
            result=_preflight(doc)
            pay._update(doc,dict(status='Refund Pending',cancellation_reason=reason,cancellation_by=frappe.session.user,cancellation_at=now_datetime()))
            result.update(status=doc.status,idempotent=False)
        frappe.db.commit()
        return result
    except Exception:
        frappe.db.rollback()
        raise
