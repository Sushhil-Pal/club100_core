"""Administrator-only local full refund of cancelled, accounted appointments.
GET-only provider evidence. Rollback simulation by default. Owns transaction.
"""
from decimal import Decimal
from types import SimpleNamespace
import frappe
from frappe.utils import nowdate, now_datetime
from club100_core.api import appointment_payments as pay
from club100_core.accounting import accounted_refunds as ar
from club100_core.accounting.refund_reconciliation import verify_full_refund
from club100_core.accounting.refund_posting_rules import refundable_grant
from club100_core.wallet.recovery_rules import check_refund
from club100_core.wallet.spending import refund_full


def _authorize():
    pay.runtime.require_finance()
    pay._config()


def _provider(doc, amount, refund_id):
    if not amount:
        if refund_id or doc.payment_id != 'WALLET:APPT:'+doc.name or doc.payment_order_id or doc.gateway_capture_verified:
            raise ValueError('Unexpected gateway evidence for wallet-only appointment')
        return 'not_applicable'
    if not doc.gateway_capture_verified:
        raise ValueError('Original capture not verified')
    order=pay.provider_id(doc.payment_order_id,'order_'); pid=pay.provider_id(doc.payment_id,'pay_')
    cfg=pay._config(); paise=int(amount*100)
    pay.check_order(pay._http('GET','orders/'+order,cfg),pay.order_payload(doc.name,doc.payment_snapshot_json),order,paid=True)
    p=pay._http('GET','payments/'+pid,cfg)
    if (p.get('id')!=pid or p.get('order_id')!=order or p.get('currency')!='INR' or type(p.get('amount')) is not int or p['amount']!=paise or p.get('captured') is not True or p.get('status') not in ('captured','refunded')):
        raise ValueError('Original payment identity differs')
    c=pay._http('GET','orders/'+order+'/payments',cfg); rows=c.get('items')
    if not isinstance(rows,list) or c.get('count')!=len(rows) or len(rows)>=10 or sum(r.get('id')==pid for r in rows)!=1 or any(r.get('order_id')!=order or (r.get('id')!=pid and (r.get('status')!='failed' or r.get('captured') is True)) for r in rows):
        raise ValueError('Ambiguous order payment collection')
    c=pay._http('GET','payments/'+pid+'/refunds',cfg); rows=c.get('items')
    if not isinstance(rows,list) or c.get('count')!=len(rows) or len(rows)>=10:
        raise ValueError('Ambiguous refund collection')
    if not refund_id and not rows and p.get('amount_refunded')==0:
        pay.check_payment(p,order,pid,paise)
        return 'not_refunded'
    pay.provider_id(refund_id,'rfnd_')
    if len(rows)!=1 or rows[0].get('id')!=refund_id:
        raise ValueError('Exactly one matching full refund required')
    if check_refund(pay._http('GET','refunds/'+refund_id,cfg),pid,paise,refund_id)!='processed' or check_refund(rows[0],pid,paise,refund_id)!='processed' or type(p.get('amount_refunded')) is not int or p['amount_refunded']!=paise:
        raise ValueError('Full processed refund not verified; do not retry externally')
    return 'processed'


def _baseline(doc, replay=False):
    if doc.status!=('Refunded' if replay else 'Refund Pending') or not all(doc.get(k) for k in ('cancellation_at','cancellation_by','cancellation_reason','payment_id','payment_date','sales_invoice')):
        raise ValueError('Approved, accounted cancellation required')
    s=pay._read_snapshot(doc); q=s['quote']; cfg=dict(s['accounts'],company=s['company'])
    if frappe.db.get_value('Company',cfg['company'],'default_currency')!='INR':
        raise ValueError('INR company required')
    # Lock original invoice and wallet in the same order as cancellation.
    frappe.db.sql('SELECT name FROM `tabSales Invoice` WHERE name=%s FOR UPDATE',(doc.sales_invoice,))
    inv=frappe.get_doc('Sales Invoice',doc.sales_invoice); pay._check_invoice(inv,s)
    if inv.docstatus!=1 or inv.is_return or pay.rupees(inv.outstanding_amount)!=0:
        raise ValueError('Original invoice not settled')
    alloc=pay._allocation_rows(doc,s,('Refunded',) if replay else ('Captured',))
    plan=pay.breakdown(q['amountPayable'],q['walletApplied'],q['gatewayDue'],alloc)
    if plan['gateway']!=pay.rupees(doc.gateway_due_amount) or plan['wallet']!=pay.rupees(doc.wallet_applied_amount):
        raise ValueError('Original tender amounts differ')
    if bool(doc.gateway_payment_entry)!=bool(plan['gateway']) or bool(doc.wallet_journal_entry)!=bool(plan['wallet']):
        raise ValueError('Original tender references differ')
    rec=SimpleNamespace(sales_invoice=inv.name,customer=inv.customer,enrollment=doc.name,gateway_payment_entry=doc.gateway_payment_entry,wallet_journal_entry=doc.wallet_journal_entry)
    pe=frappe.get_doc('Payment Entry',rec.gateway_payment_entry) if plan['gateway'] else None
    je=frappe.get_doc('Journal Entry',rec.wallet_journal_entry) if plan['wallet'] else None
    pay._check_posted_gl(inv,pe,je,cfg,plan,s)
    for account in sorted({inv.debit_to,cfg['razorpay_clearing'],*(cfg[k] for k in plan['sources'])}):
        pay._inr_account(account,cfg['company'])
        frappe.db.sql('SELECT name FROM `tabAccount` WHERE name=%s FOR UPDATE',(account,))
    if len({inv.debit_to,cfg['razorpay_clearing'],*(cfg[k] for k in plan['sources'])})!=2+len(plan['sources']):
        raise ValueError('Tender account overlap')
    for row in alloc:
        g=frappe.db.get_value('Club100 Wallet Grant',row['grant'],['status','validity_type','expires_on'],as_dict=True)
        if not replay:
            if not g or g.status!='Active': raise ValueError('Inactive grant requires Finance review')
            refundable_grant(g.validity_type,g.expires_on,nowdate())
    notes=frappe.db.sql("SELECT name FROM `tabSales Invoice` WHERE return_against=%s AND is_return=1 AND docstatus!=2 FOR UPDATE",(inv.name,),as_dict=True)
    if [r.name for r in notes] != ([doc.refund_credit_note] if replay else []):
        raise ValueError('Existing or unexpected credit note')
    if not replay and any(doc.get(k) for k in ('refund_credit_note','refund_gateway_entry','refund_wallet_entry','refund_id','refund_resolved_at','refund_capture_journal','refund_journal')):
        raise ValueError('Existing refund audit requires Finance review')
    return rec,cfg,plan,inv,alloc


def _audit(doc,rec,cfg,plan,inv,alloc,note,gateway,wallet):
    if note.docstatus!=1 or not note.is_return or note.return_against!=inv.name or note.customer!=inv.customer or note.company!=inv.company or note.currency!='INR' or note.debit_to!=inv.debit_to:
        raise ValueError('Credit note identity differs')
    for key in ('grand_total','net_total','total_taxes_and_charges'):
        if Decimal(str(note.get(key)))!=-Decimal(str(inv.get(key))): raise ValueError('Credit note amount differs: '+key)
    # Net GL by account accommodates ERPNext negative debit/credit conventions.
    def net(v):
        rows=frappe.db.sql('SELECT account,debit,credit FROM `tabGL Entry` WHERE voucher_type=%s AND voucher_no=%s AND company=%s AND is_cancelled=0 FOR UPDATE',('Sales Invoice',v,cfg['company']),as_dict=True)
        out={}
        for r in rows: out[r.account]=out.get(r.account,Decimal(0))+Decimal(str(r.debit))-Decimal(str(r.credit))
        return {a:n for a,n in out.items() if n}
    if net(note.name)!={a:-v for a,v in net(inv.name).items()}:
        raise ValueError('Credit note GL is not exact reversal')
    if Decimal(str(frappe.db.get_value('Sales Invoice',inv.name,'outstanding_amount')))!=0:
        raise ValueError('Original invoice outstanding changed')
    return verify_full_refund(doc,rec,cfg,plan,inv,note,gateway,wallet,alloc)


def preview(appointment_id,refund_id=None):
    _authorize()
    try:
        doc,_=pay._locked(appointment_id)
        rec,cfg,plan,inv,alloc=_baseline(doc)
        state=_provider(doc,plan['gateway'],refund_id)
        return dict(appointment=doc.name,status=doc.status,invoice=inv.name,gross=str(plan['gross']),gateway=str(plan['gateway']),wallet=str(plan['wallet']),sources={k:str(v) for k,v in plan['sources'].items()},provider_state=state,ready_to_resolve=state in ('processed','not_applicable'),read_only=True)
    finally:
        frappe.db.rollback()


def resolve(appointment_id,refund_id=None,*,commit=False):
    _authorize()
    try:
        doc,_=pay._locked(appointment_id); replay=doc.status=='Refunded'
        rec,cfg,plan,inv,alloc=_baseline(doc,replay)
        if replay:
            if (doc.refund_id or None)!=(refund_id or None): raise ValueError('Resolved refund identity differs')
            note=frappe.get_doc('Sales Invoice',doc.refund_credit_note)
            gateway=frappe.get_doc('Payment Entry',doc.refund_gateway_entry) if doc.refund_gateway_entry else None
            wallet=frappe.get_doc('Journal Entry',doc.refund_wallet_entry) if doc.refund_wallet_entry else None
            if gateway and gateway.reference_no!=refund_id: raise ValueError('Refund voucher identity differs')
        else:
            state=_provider(doc,plan['gateway'],refund_id)
            if state not in ('processed','not_applicable'): raise ValueError('Processed external refund required')
            if refund_id and (frappe.db.exists(pay.APPOINTMENT,{'refund_id':refund_id}) or frappe.db.exists('Payment Entry',{'reference_no':refund_id,'docstatus':['!=',2]}) or frappe.db.exists('Club100 Wallet Refund Case',{'gateway_refund_id':refund_id})):
                raise ValueError('Refund identity already used')
            note=ar._make_credit_note(rec,plan)
            gateway=ar._refund_gateway_entry(rec,cfg,note,plan['gateway'],refund_id)
            wallet=ar._restore_wallet_liability(rec,cfg,note,plan['sources'],plan['wallet'])
            if plan['wallet'] and refund_full(doc.wallet_reservation_key)['status']!='Refunded':
                raise ValueError('Wallet restoration failed')
        audit=_audit(doc,rec,cfg,plan,inv,alloc,note,gateway,wallet)
        result=dict(appointment=doc.name,status='Refunded',credit_note=note.name,gateway_refund_entry=gateway.name if gateway else None,wallet_refund_entry=wallet.name if wallet else None,refund_id=refund_id,idempotent=replay,audit=audit)
        if not replay:
            pay._update(doc,dict(status='Refunded',refund_id=refund_id or None,refund_credit_note=note.name,refund_gateway_entry=result['gateway_refund_entry'],refund_wallet_entry=result['wallet_refund_entry'],refund_resolved_at=now_datetime(),refund_resolved_by=frappe.session.user))
        if commit and not replay:
            frappe.db.commit()
        else:
            frappe.db.rollback()
            if not replay: result.update(status='Simulation Passed',rolled_back=True)
        return result
    except Exception:
        frappe.db.rollback()
        raise
