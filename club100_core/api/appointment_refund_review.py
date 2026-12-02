"""Read-only local finance preflight for unposted gateway-only late captures.
No outbound refund, accounting posting, state transition, or scheduler hook.
"""
import frappe
from frappe.utils import cint, get_datetime, now_datetime
from club100_core.api import appointment_payments as pay
from club100_core.accounting.settlement import _admin
from club100_core.wallet.recovery_rules import check_refund


def preview(appointment_id, refund_id=None):
    pay.runtime.require_finance()
    doc = frappe.get_doc(pay.APPOINTMENT, appointment_id)
    if doc.status != 'Review' or not cint(doc.gateway_capture_verified):
        raise ValueError('Verified captured Finance Review appointment required')
    if doc.review_reason != 'Captured payment for expired appointment; finance review required.':
        raise ValueError('Other review reasons require separate reconciliation')
    if not doc.payment_date or get_datetime(doc.payment_date) < get_datetime(doc.hold_expires_at) or get_datetime(doc.hold_expires_at) > now_datetime():
        raise ValueError('Late-capture timing not established')
    if any(doc.get(k) for k in ('sales_invoice','gateway_payment_entry','wallet_journal_entry','wallet_reservation_key')):
        raise ValueError('Linked accounting or wallet evidence requires separate review')
    if pay.rupees(doc.wallet_applied_amount or 0):
        raise ValueError('Wallet-funded cases not supported by this preflight')
    if frappe.db.exists('Club100 Wallet Ledger', {'reference':doc.name}) or frappe.db.exists('Club100 Wallet Reservation', {'reservation_key':'APPT:'+doc.name}):
        raise ValueError('Wallet activity requires separate review')
    snapshot = pay._read_snapshot(doc)
    payload = pay.order_payload(doc.name, doc.payment_snapshot_json)
    amount = payload['amount']
    if amount != int(pay.rupees(doc.gateway_due_amount)*100) or amount != int(pay.rupees(doc.amount_payable)*100):
        raise ValueError('Gateway amount does not match full appointment price')
    order_id = pay.provider_id(doc.payment_order_id,'order_')
    payment_id = pay.provider_id(doc.payment_id,'pay_')
    for dt in ('Club100 Appointment','Club100 Enrollment'):
        for field,value in (('payment_order_id',order_id),('payment_id',payment_id)):
            filters={field:value}
            if dt == 'Club100 Appointment': filters['name']=['!=',doc.name]
            if frappe.db.exists(dt,filters):
                raise ValueError('Gateway identity reused in another transaction')
    if frappe.db.exists('Payment Entry',{'reference_no':payment_id,'docstatus':['!=',2]}):
        raise ValueError('Existing payment voucher requires separate reconciliation')
    cfg=pay._config()
    order=pay._http('GET','orders/'+order_id,cfg)
    pay.check_order(order,payload,order_id,paid=True)
    payment=pay._http('GET','payments/'+payment_id,cfg)
    if (payment.get('id')!=payment_id or payment.get('order_id')!=order_id or payment.get('currency')!='INR' or type(payment.get('amount')) is not int or payment['amount']!=amount or payment.get('captured') is not True or payment.get('status') not in ('captured','refunded')):
        raise ValueError('Gateway payment identity or capture evidence differs')
    collection=pay._http('GET','orders/'+order_id+'/payments',cfg)
    items=collection.get('items')
    if not isinstance(items,list) or collection.get('count')!=len(items) or len(items)>=10:
        raise ValueError('Incomplete or ambiguous order payment collection')
    matching=[p for p in items if p.get('id')==payment_id]
    if len(matching)!=1 or any(p.get('order_id')!=order_id or (p.get('id')!=payment_id and (p.get('status')!='failed' or p.get('captured') is True)) for p in items):
        raise ValueError('Other payment evidence requires manual review')
    refunded=payment.get('amount_refunded')
    if type(refunded) is not int or not 0<=refunded<=amount:
        raise ValueError('Invalid refunded amount')
    refunds=pay._http('GET','payments/'+payment_id+'/refunds',cfg)
    rows=refunds.get('items')
    if not isinstance(rows,list) or refunds.get('count')!=len(rows) or len(rows)>=10:
        raise ValueError('Incomplete or ambiguous refund collection')
    result='Review required'
    if not rows and refunded==0 and payment.get('status')=='captured':
        pay.check_payment(payment,order_id,payment_id,amount)
        result='No existing refund observed'
    elif refund_id:
        pay.provider_id(refund_id,'rfnd_')
        if len(rows)!=1 or rows[0].get('id')!=refund_id:
            raise ValueError('Expected exactly one matching refund')
        evidence=pay._http('GET','refunds/'+refund_id,cfg)
        state=check_refund(evidence,payment_id,amount,refund_id)
        if state=='processed' and refunded==amount:
            result='Full processed refund verified; accounting review still required'
        else:
            result='Refund '+state+'; do not retry or resolve'
    return dict(appointment=doc.name,member=doc.member,customer=snapshot['customer'],status=doc.status,order_id=order_id,payment_id=payment_id,amount_paise=amount,amount_refunded_paise=refunded,refunds=[dict(id=r.get('id'),status=r.get('status'),amount=r.get('amount')) for r in rows],result=result,read_only=True,ready_to_resolve=False)


def _accounts(doc, liability):
    from club100_core.accounting import settlement
    snapshot=pay._read_snapshot(doc)
    cfg=settlement._config()
    company=cfg['company']; clearing=cfg['razorpay_clearing']
    if company!=snapshot['company'] or clearing!=snapshot['accounts']['razorpay_clearing'] or clearing==liability:
        raise ValueError('Frozen company/clearing mapping differs')
    if frappe.db.get_value('Company',company,'default_currency')!='INR':
        raise ValueError('INR company required')
    for account,root in ((clearing,'Asset'),(liability,'Liability')):
        pay._inr_account(account,company)
        row=frappe.db.get_value('Account',account,['root_type','account_type'],as_dict=True)
        if row.root_type!=root or row.account_type in ('Receivable','Payable'):
            raise ValueError('Invalid clearing or unallocated receipt account')
    return cfg,clearing


def _journal(cfg, debit, credit, amount, remark):
    from club100_core.accounting.funding import _post_journal
    if frappe.db.exists('Journal Entry',{'user_remark':remark,'docstatus':['!=',2]}):
        raise ValueError('Existing journal requires manual reconciliation')
    rows=[dict(account=debit,debit_in_account_currency=float(amount),credit_in_account_currency=0),
          dict(account=credit,debit_in_account_currency=0,credit_in_account_currency=float(amount))]
    journal=_post_journal(cfg,rows,remark)
    pay._assert_gl('Journal Entry',journal.name,cfg['company'],{debit:amount},{credit:amount})
    return journal.name


def resolve(appointment_id, refund_id, liability_account):
    """Privileged local CLI only. Verify already processed external refund; never POST to gateway.

    Current-date capture/refund recognition for local UAT. Caller must reconcile
    external settlement and approve accounting period treatment before production.
    Owns transaction; use a clean console transaction.
    """
    pay.runtime.require_finance(); pay.provider_id(refund_id,'rfnd_')
    if liability_account != pay.runtime.liability_account():
        raise ValueError('Configured refund liability account required')
    try:
        doc,_=pay._locked(appointment_id)
        cfg,clearing=_accounts(doc,liability_account)
        amount=pay.rupees(doc.gateway_due_amount)
        if doc.status=='Refunded':
            if doc.refund_id!=refund_id or doc.refund_liability_account!=liability_account:
                raise ValueError('Resolved refund identity differs')
            for name,debit,credit in ((doc.refund_capture_journal,clearing,liability_account),(doc.refund_journal,liability_account,clearing)):
                if not name or frappe.db.get_value('Journal Entry',name,'docstatus')!=1:
                    raise ValueError('Resolved journal missing or cancelled')
                pay._assert_gl('Journal Entry',name,cfg['company'],{debit:amount},{credit:amount})
            result=dict(appointment=doc.name,status='Refunded',refund_id=refund_id,capture_journal=doc.refund_capture_journal,refund_journal=doc.refund_journal,idempotent=True)
            frappe.db.rollback()
            return result
        if doc.status!='Review' or any(doc.get(k) for k in ('refund_id','refund_capture_journal','refund_journal')):
            raise ValueError('Unresolved Finance Review required')
        evidence=preview(appointment_id,refund_id)
        if (evidence['result']!='Full processed refund verified; accounting review still required' or evidence['amount_refunded_paise']!=int(amount*100) or evidence['payment_id']!=doc.payment_id or evidence['order_id']!=doc.payment_order_id):
            raise ValueError('Full processed refund not verified')
        if frappe.db.exists(pay.APPOINTMENT,{'refund_id':refund_id}):
            raise ValueError('Refund already recorded')
        prefix='CLUB100 APPT REVIEW '+doc.name+' '+doc.payment_id+' '+refund_id
        capture=_journal(cfg,clearing,liability_account,amount,prefix+' CAPTURE')
        refund=_journal(cfg,liability_account,clearing,amount,prefix+' REFUND')
        pay._update(doc,dict(status='Refunded',refund_id=refund_id,refund_capture_journal=capture,refund_journal=refund,refund_liability_account=liability_account,refund_resolved_by=frappe.session.user,refund_resolved_at=now_datetime()))
        frappe.db.commit()
        return dict(appointment=doc.name,status='Refunded',refund_id=refund_id,capture_journal=capture,refund_journal=refund,idempotent=False)
    except Exception:
        frappe.db.rollback()
        raise
