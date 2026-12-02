"""Local appointment checkout: frozen financial intent, verified capture, atomic posting.

No membership Enrollment finalization. No payment on GET. All member mutations
lock Member -> Trainer -> Appointment, then wallet and liability accounts.
Gateway intent is durable before creating an external order. An uncertain order
or captured payment requiring review never creates another order automatically.
"""
import json
from datetime import datetime, time, timedelta
from decimal import Decimal
from math import ceil
import frappe
from frappe.utils import cint, get_datetime, getdate, now_datetime
from club100_core.api import appointment_runtime as runtime
from club100_core.api.member import _get_current_member
from club100_core.api.appointment_holds import _enabled
from club100_core.api.appointment_conflicts import APPOINTMENT, lock_trainer
from club100_core.api.expert_slots import seconds, slots, interval
from club100_core.api.appointment_checkout import _appointment_tax
from club100_core.api.appointment_quote_rules import tender_quote
from club100_core.api.appointment_payment_rules import (canonical, check_split, order_payload,
    check_order, check_payment, provider_id)
from club100_core.accounting import settlement
from club100_core.accounting.billing_customer import ensure_customer_for_member, require_existing_for_member
from club100_core.accounting.normal_accounting import _trusted_post, _accounting_system_user
from club100_core.accounting.promotion_rules import rupees
from club100_core.accounting.rules import breakdown, invoice_integrity
from club100_core.accounting.wallet_quote import verified_wallet_quote
from club100_core.accounting.hybrid_gateway_auth import browser_signature_matches, parse_signed_webhook
from club100_core.wallet.core import wallet_balance
from club100_core.wallet import spending


def enabled():
    return runtime.checkout_enabled()


def _require_enabled():
    runtime.require_checkout()


def _config():
    from club100_core.api.enrollment import _get_razorpay_config
    cfg = _get_razorpay_config()
    expected = 'test' if runtime.local() else 'live'
    if not runtime.mode_ok() or cfg['mode'] != expected or not cfg['key_id'].startswith('rzp_'+expected+'_'):
        frappe.throw('Appointment gateway mode does not match site policy.')
    return cfg


def _http(method, path, cfg, payload=None):
    import requests
    r = requests.request(method, 'https://api.razorpay.com/v1/' + path,
                         auth=(cfg['key_id'], cfg['key_secret']), json=payload,
                         timeout=15)
    r.raise_for_status()
    data = r.json()
    if not isinstance(data, dict):
        raise ValueError('Invalid Razorpay response')
    return data


def _locked(appointment_id, member=None):
    # Initial identity read only; all mutable decisions use current locking reads.
    owner = frappe.db.get_value(APPOINTMENT, appointment_id, ['member','trainer'], as_dict=True)
    if not owner or (member is not None and owner.member != member):
        frappe.throw('Appointment not available.', frappe.PermissionError)
    frappe.db.sql('SELECT name FROM `tabClub100 Member` WHERE name=%s FOR UPDATE', (owner.member,))
    expert = lock_trainer(owner.trainer)
    rows = frappe.db.sql('SELECT * FROM `tabClub100 Appointment` WHERE name=%s FOR UPDATE', (appointment_id,), as_dict=True)
    if not rows or rows[0].member != owner.member or rows[0].trainer != owner.trainer:
        frappe.throw('Appointment identity changed.', frappe.PermissionError)
    return rows[0], expert


def _active(doc):
    now = now_datetime()
    starts = datetime.combine(getdate(doc.appointment_date), time()) + timedelta(seconds=seconds(doc.start_time))
    return get_datetime(doc.hold_expires_at) > now and starts > now


def _slot_still_valid(doc, expert):
    if not _active(doc):
        raise ValueError('Appointment hold is no longer active.')
    if expert.status != 'Active' or not cint(expert.can_deliver_online):
        raise ValueError('Expert is no longer available.')
    day = getdate(doc.appointment_date)
    windows = frappe.db.sql('SELECT availability_type,weekday,exception_date,all_day,start_time,end_time,enabled FROM `tabClub100 Expert Availability` WHERE trainer=%s AND enabled=1 FOR UPDATE', (doc.trainer,), as_dict=True)
    sessions = frappe.db.sql("SELECT start_time,end_time FROM `tabClub100 Session` WHERE trainer=%s AND session_date=%s AND docstatus!=2 AND status!='Cancelled' FOR UPDATE", (doc.trainer,day), as_dict=True)
    busy = frappe.db.sql("""SELECT start_time,end_time FROM `tabClub100 Appointment`
        WHERE trainer=%s AND appointment_date=%s AND name!=%s AND
        (status='Confirmed' OR (status IN ('Held','Ordering','Payment Pending','Review') AND hold_expires_at>%s)) FOR UPDATE""", (doc.trainer,day,doc.name,now_datetime()), as_dict=True)
    if (seconds(doc.start_time),seconds(doc.end_time)) not in slots(day,doc.duration_minutes,windows,[interval(r) for r in sessions+busy]):
        raise ValueError('Appointment is no longer available.')


def _identity(doc):
    return dict(appointment=doc.name,member=doc.member,trainer=doc.trainer,service=doc.expert_service,
                date=str(doc.appointment_date),start=seconds(doc.start_time),end=seconds(doc.end_time),
                duration=int(doc.duration_minutes),billing_item=doc.billing_item,currency=doc.currency,
                amount=str(rupees(doc.amount_payable)), service_modified=str(doc.service_modified))


def _tax_config(company):
    rate = _appointment_tax(company)
    name = str(frappe.conf.get('club100_appointment_tax_template') or '').strip()
    template = frappe.get_doc('Sales Taxes and Charges Template', name)
    taxes = [dict(charge_type='On Net Total', account_head=r.account_head, description=r.description,
                  rate=str(r.rate), included_in_print_rate=1) for r in template.taxes]
    return str(rate),name,taxes


def _snapshot(doc, wallet):
    if doc.currency != 'INR':
        raise ValueError('Invalid appointment currency')
    cfg = settlement._config()
    settlement._company_check('Company',cfg['company'],cfg['company'])
    if frappe.db.get_value('Company',cfg['company'],'default_currency')!='INR':
        raise ValueError('Appointment accounting requires an INR company')
    settlement.validate_membership_item(doc.billing_item)
    rate,template,taxes = _tax_config(cfg['company'])
    # Same financial preflight as the existing appointment quote; real reservation
    # and backing are independently validated under locks below.
    backed = verified_wallet_quote(wallet_balance(doc.member))
    quote = tender_quote(doc.amount_payable,backed['total'],wallet,rate)
    if rupees(quote['gatewayDue']):
        settlement._company_check('Account',cfg['razorpay_clearing'],cfg['company'])
    # Provision before any external order; privilege scoped to trusted voucher/link validation.
    with _trusted_post(), _accounting_system_user():
        customer = ensure_customer_for_member(doc.member,cfg['company'])
    return {**_identity(doc),'version':1,'quote':quote,'company':cfg['company'],'customer':customer,
            'tax_template':template,'taxes':taxes,'accounts':{k:cfg[k] for k in ('Corporate','Referral','razorpay_clearing')}}


def _read_snapshot(doc):
    s = json.loads(doc.payment_snapshot_json or '{}')
    if s.get('version') != 1 or any(s.get(k)!=v for k,v in _identity(doc).items()):
        raise ValueError('Appointment payment snapshot identity mismatch')
    check_split(s)
    if rupees(s['quote']['amountPayable']) != rupees(doc.amount_payable):
        raise ValueError('Frozen price differs from appointment')
    return s


def _accounting_config(doc,s):
    cfg = settlement._config()
    if frappe.db.get_value('Company',cfg['company'],'default_currency')!='INR':
        raise ValueError('Appointment accounting requires an INR company')
    if cfg['company']!=s['company'] or any(cfg[k]!=v for k,v in s['accounts'].items()):
        raise ValueError('Accounting account mapping changed after checkout')
    if require_existing_for_member(doc.member,cfg['company']) != s['customer']:
        raise ValueError('Member billing identity changed after checkout')
    rate,template,taxes = _tax_config(cfg['company'])
    if Decimal(rate)!=Decimal(s['quote']['gstPercent']) or template!=s['tax_template'] or taxes!=s['taxes']:
        raise ValueError('Appointment tax configuration changed after checkout')
    settlement.validate_membership_item(s['billing_item'])
    cfg.update(customer=s['customer'],item=s['billing_item'],tax_template=template)
    if rupees(s['quote']['gatewayDue']):
        _inr_account(cfg['razorpay_clearing'],cfg['company'])
    return cfg


def _inr_account(account,company):
    settlement._company_check('Account',account,company)
    currency=frappe.db.get_value('Account',account,'account_currency')
    if currency and currency!='INR':
        raise ValueError('Appointment accounting requires INR accounts')


def _allocation_rows(doc, s, allowed_status):
    wallet = rupees(s['quote']['walletApplied'])
    if not wallet:
        if doc.wallet_reservation_key:
            raise ValueError('Unexpected wallet reservation')
        return []
    # The trusted wallet engine obtains the same Member/Wallet lock before capture.
    r = spending._locked_reservation(doc.wallet_reservation_key)
    if (r.member != doc.member or r.reference != doc.name or rupees(r.total_amount)!=wallet
            or r.status not in allowed_status or r.currency!='INR'):
        raise ValueError('Appointment wallet reservation mismatch')
    if r.status=='Reserved' and get_datetime(r.expires_at)<=now_datetime():
        raise ValueError('Wallet reservation expired')
    rows = []
    for item in r.items:
        grant = frappe.db.get_value('Club100 Wallet Grant',item.grant,['member','wallet','source_type'],as_dict=True)
        if (not grant or grant.member!=doc.member or grant.wallet!=r.wallet
                or grant.source_type!=item.source_type or item.source_type not in ('Corporate','Referral')):
            raise ValueError('Wallet allocation identity mismatch')
        if r.status=='Captured':
            ledger = frappe.db.get_value('Club100 Wallet Ledger',{'event_key':'WALLET:SPEND:'+r.name+':'+item.grant},['member','grant','entry_type','amount','reference'],as_dict=True)
            if (not ledger or ledger.member!=doc.member or ledger.grant!=item.grant or ledger.entry_type!='Spend'
                    or Decimal(str(ledger.amount))!=-rupees(item.amount) or ledger.reference!=doc.name):
                raise ValueError('Captured wallet ledger mismatch')
        rows.append(dict(grant=item.grant,source=item.source_type,amount=str(rupees(item.amount))))
    return rows


def _backing(cfg,financial,allocations):
    for account in sorted({cfg[source] for source in financial['sources']}):
        _inr_account(account,cfg['company'])
        frappe.db.sql('SELECT name FROM `tabAccount` WHERE name=%s FOR UPDATE',(account,))
    settlement._require_wallet_liability_backing(cfg,financial['sources'],allocations)
    # Recheck aggregate GL using current reads under the shared Account locks,
    # rather than a possibly older consistent-read snapshot.
    for source,amount in financial['sources'].items():
        rows=frappe.db.sql('SELECT debit,credit FROM `tabGL Entry` WHERE company=%s AND account=%s AND is_cancelled=0 FOR UPDATE',(cfg['company'],cfg[source]),as_dict=True)
        balance=sum((Decimal(str(r.credit))-Decimal(str(r.debit)) for r in rows),Decimal(0))
        if balance<amount:
            raise ValueError('Insufficient current wallet liability GL backing')


def _invoice_spec(doc,s):
    q=s['quote']; paid=get_datetime(doc.payment_date or now_datetime())
    return dict(doctype='Sales Invoice',company=s['company'],customer=s['customer'],currency='INR',update_stock=0,
                set_posting_time=1,posting_date=getdate(paid),due_date=getdate(paid),posting_time=paid.strftime('%H:%M:%S'),
                ignore_pricing_rule=1,disable_rounded_total=1,discount_amount=0,apply_discount_on='Grand Total',
                taxes_and_charges=s['tax_template'],taxes=[{**row,'rate':float(row['rate'])} for row in s['taxes']],
                remarks='Club100 expert appointment '+doc.name,
                items=[dict(item_code=s['billing_item'],qty=1,rate=float(rupees(q['amountPayable'])),
                            description='Club100 expert consultation | '+doc.expert_service+' | '+str(doc.appointment_date)+' | '+str(doc.start_time))])


def _check_invoice(invoice,s):
    q=s['quote']
    invoice_integrity(q['amountPayable'],invoice.net_total,invoice.total_taxes_and_charges,invoice.grand_total)
    if (rupees(invoice.net_total)!=rupees(q['netAmount']) or rupees(invoice.total_taxes_and_charges)!=rupees(q['taxAmount'])
        or invoice.company!=s['company'] or invoice.customer!=s['customer'] or invoice.currency!='INR'
        or len(invoice.items)!=1 or invoice.items[0].item_code!=s['billing_item']
        or Decimal(str(invoice.items[0].qty))!=1
        or rupees(invoice.items[0].rate)!=rupees(q['amountPayable'])
        or rupees(invoice.items[0].net_amount)!=rupees(q['netAmount'])
        or rupees(invoice.discount_amount or 0)!=0 or (invoice.rounded_total and rupees(invoice.rounded_total)!=rupees(q['amountPayable']))):
        raise ValueError('ERPNext invoice differs from frozen appointment quote')
    actual=[(r.charge_type,r.account_head,cint(r.included_in_print_rate),Decimal(str(r.rate))) for r in invoice.taxes]
    expected=[(r['charge_type'],r['account_head'],1,Decimal(r['rate'])) for r in s['taxes']]
    if actual!=expected:
        raise ValueError('ERPNext invoice tax rows differ from frozen tax configuration')


def _voucher_gl(voucher_type,name,company):
    rows=frappe.db.sql("""SELECT account,debit,credit FROM `tabGL Entry`
        WHERE voucher_type=%s AND voucher_no=%s AND company=%s AND is_cancelled=0 FOR UPDATE""",
        (voucher_type,name,company),as_dict=True)
    if not rows:
        raise ValueError('Submitted appointment voucher has no GL entries')
    totals={}
    for row in rows:
        d,c=totals.get(row.account,(Decimal(0),Decimal(0)))
        totals[row.account]=(d+rupees(row.debit),c+rupees(row.credit))
    return totals


def _assert_gl(voucher_type,name,company,debits,credits):
    actual=_voucher_gl(voucher_type,name,company)
    expected={a:(debits.get(a,Decimal(0)),credits.get(a,Decimal(0))) for a in set(debits)|set(credits)}
    actual={a:v for a,v in actual.items() if v!=(Decimal(0),Decimal(0))}
    if actual!=expected:
        raise ValueError('Posted appointment '+voucher_type+' GL entries differ from frozen tender')


def _check_posted_gl(inv,pe,je,cfg,financial,s):
    gross=financial['gross']; gateway=financial['gateway']; wallet=financial['wallet']
    actual=_voucher_gl('Sales Invoice',inv.name,cfg['company'])
    if (actual.get(inv.debit_to)!=(gross,Decimal(0)) or
        sum((v[0] for v in actual.values()),Decimal(0))!=gross or
        sum((v[1] for v in actual.values()),Decimal(0))!=gross):
        raise ValueError('Appointment invoice receivable GL does not reconcile')
    tax_accounts={r['account_head'] for r in s['taxes']}
    tax=sum((actual.get(a,(Decimal(0),Decimal(0)))[1] for a in tax_accounts),Decimal(0))
    if tax!=rupees(s['quote']['taxAmount']):
        raise ValueError('Appointment tax GL does not reconcile')
    if gateway:
        if not pe or pe.docstatus!=1:
            raise ValueError('Gateway Payment Entry missing')
        _assert_gl('Payment Entry',pe.name,cfg['company'],{cfg['razorpay_clearing']:gateway},{inv.debit_to:gateway})
    if wallet:
        if not je or je.docstatus!=1:
            raise ValueError('Wallet Journal Entry missing')
        debits={}
        for source,amount in financial['sources'].items():
            a=cfg[source]; debits[a]=debits.get(a,Decimal(0))+amount
        _assert_gl('Journal Entry',je.name,cfg['company'],debits,{inv.debit_to:wallet})


def _update(doc, values):
    # Only this internal workflow writes financial state. Desk controller denies
    # arbitrary edits; do not use the normal Enrollment finalizer.
    frappe.db.set_value(APPOINTMENT,doc.name,values)
    doc.update(values)


def _result(doc):
    return dict(appointmentId=doc.name,status=doc.status,holdExpired=not _active(doc),invoice=doc.get('sales_invoice') or None,
                paymentEntry=doc.get('gateway_payment_entry') or None,walletJournalEntry=doc.get('wallet_journal_entry') or None,
                walletApplied=str(rupees(doc.get('wallet_applied_amount') or 0)),gatewayDue=str(rupees(doc.get('gateway_due_amount') or 0)),
                paymentId=doc.get('payment_id') or None,expiresAt=str(doc.hold_expires_at),
                success=doc.status=='Confirmed',manualReview=doc.status=='Review',
                doNotRetryPayment=doc.status in ('Ordering','Review','Payment Pending','Confirmed','Expired','Released','Refunded','Refund Pending'),paymentEnabled=enabled())


def _order_result(doc,cfg):
    return {**_result(doc),'doNotRetryPayment':False,'orderId':doc.payment_order_id,'keyId':cfg['key_id'],
            'amountPaise':int(rupees(doc.gateway_due_amount)*100),'currency':'INR','checkoutReady':True}


def _review(doc, reason, payment_id=None):
    vals=dict(status='Review',review_reason=str(reason)[:400])
    if doc.status in ('Confirmed','Refunded','Refund Pending'):
        raise ValueError('Cannot replace a terminal appointment with Review')
    if payment_id:
        vals.update(payment_id=payment_id,payment_date=doc.get('payment_date') or now_datetime(),gateway_capture_verified=1)
    _update(doc,vals)
    frappe.db.commit()
    return {**_result(doc),'message':'Payment requires reconciliation. Do not pay again.'}


def _settle(doc, expert, payment_id=None):
    if doc.status in ('Refund Pending','Refunded'):
        raise ValueError('Cancelled appointment cannot be settled')
    s=_read_snapshot(doc); q=s['quote']
    if doc.status=='Confirmed':
        if payment_id and doc.payment_id!=payment_id:
            raise ValueError('Appointment already settled with another payment')
        return {**_result(doc),'idempotent':True}
    if doc.sales_invoice or doc.gateway_payment_entry or doc.wallet_journal_entry:
        raise ValueError('Appointment has partial accounting references; review required')
    if rupees(q['gatewayDue'])>0 and not payment_id:
        raise ValueError('Captured payment required for gateway settlement')
    if not rupees(q['gatewayDue']) and payment_id:
        raise ValueError('Wallet-only appointment cannot accept gateway capture')
    _slot_still_valid(doc,expert)
    cfg=_accounting_config(doc,s)
    alloc=_allocation_rows(doc,s,('Reserved',))
    financial=breakdown(q['amountPayable'],q['walletApplied'],q['gatewayDue'],alloc)
    _backing(cfg,financial,alloc)
    if financial['wallet']:
        spending.capture(doc.wallet_reservation_key,doc.name)
        if _allocation_rows(doc,s,('Captured',))!=alloc:
            raise ValueError('Wallet allocations changed during capture')
    doc.payment_id=payment_id or 'WALLET:APPT:'+doc.name
    doc.payment_date=doc.get('payment_date') or now_datetime()
    with _trusted_post(), _accounting_system_user():
        inv=frappe.get_doc(_invoice_spec(doc,s)); inv.insert(ignore_permissions=True)
        _check_invoice(inv,s); inv.submit(); _check_invoice(inv,s)
        if inv.docstatus!=1:
            raise ValueError('Appointment invoice not submitted')
        # These existing helpers only consume payment_id/date/name and invoice;
        # they do not resolve an Enrollment or create membership entitlement.
        pe=settlement._receive_razorpay(doc,inv,cfg,financial['gateway'])
        je=settlement._redeem_wallet(doc,inv,cfg,financial['sources'],financial['wallet'])
        _check_posted_gl(inv,pe,je,cfg,financial,s)
        # Explicit current read avoids relying on stale invoice state.
        outstanding=frappe.db.sql('SELECT outstanding_amount FROM `tabSales Invoice` WHERE name=%s FOR UPDATE',(inv.name,))[0][0]
        if rupees(outstanding)!=0:
            raise ValueError('Appointment invoice not fully settled')
    _update(doc,dict(status='Confirmed',sales_invoice=inv.name,gateway_payment_entry=pe.name if pe else None,
                     wallet_journal_entry=je.name if je else None,payment_id=doc.payment_id,payment_date=doc.payment_date,
                     gateway_capture_verified=int(bool(payment_id)),review_reason=None))
    return _result(doc)


@frappe.whitelist(methods=['POST'])
def create_checkout(appointment_id,wallet_requested='0.00'):
    _require_enabled(); member=_get_current_member(); doc,expert=_locked(appointment_id,member.name)
    if doc.status=='Confirmed':
        return {**_result(doc),'idempotent':True}
    if doc.status=='Payment Pending' and doc.payment_order_id and _active(doc):
        s=_read_snapshot(doc)
        if rupees(wallet_requested)!=rupees(s['quote']['walletApplied']):
            frappe.throw('Payment tender is frozen. Do not start a new payment.')
        cfg=_config()
        # Only complete, independently verified unpaid evidence permits resumption.
        try:
            from club100_core.api.appointment_recovery_rules import classify
            payload=order_payload(doc.name,doc.payment_snapshot_json)
            order=_http('GET','orders/'+provider_id(doc.payment_order_id,'order_'),cfg)
            payments=_http('GET','orders/'+doc.payment_order_id+'/payments',cfg)
            evidence, captured_id=classify(order,payments,payload,doc.payment_order_id)
        except Exception:
            return {**_result(doc),'message':'Existing order requires verification. Do not pay again.'}
        if doc.get('payment_id') or doc.get('gateway_capture_verified'):
            return {**_result(doc),'message':'Existing payment requires reconciliation. Do not pay again.'}
        if evidence=='captured':
            return _verify_and_settle(doc,expert,doc.payment_order_id,captured_id,admin=True)
        if evidence!='unpaid':
            return {**_result(doc),'message':'Existing payment requires verification. Do not pay again.'}
        try:
            check_order(order,payload,doc.payment_order_id)
            if member.status!='Active' or member.onboarding_status!='Completed':
                raise ValueError('Complete your member profile first.')
            _slot_still_valid(doc,expert)
            acfg=_accounting_config(doc,s)
            allocations=_allocation_rows(doc,s,('Reserved',))
            _backing(acfg,breakdown(s['quote']['amountPayable'],s['quote']['walletApplied'],s['quote']['gatewayDue'],allocations),allocations)
        except Exception:
            return {**_result(doc),'message':'Existing order requires verification. Do not pay again.'}
        return _order_result(doc,cfg)
    if doc.status!='Held':
        return {**_result(doc),'message':'Existing appointment is no longer available for a new payment.'}
    try:
        if member.status!='Active' or member.onboarding_status!='Completed':
            raise ValueError('Complete your member profile first.')
        _slot_still_valid(doc,expert)
        if not frappe.db.sql('SELECT name FROM `tabClub100 Expert Service Assignment` WHERE expert_service=%s AND trainer=%s AND enabled=1 FOR UPDATE',(doc.expert_service,doc.trainer)):
            raise ValueError('Expert assignment is no longer available')
        # Existing hold freezes price but an unpublished/disabled service cannot initiate new payment.
        service=frappe.db.sql('SELECT status,publish_to_app,delivery_mode FROM `tabClub100 Expert Service` WHERE name=%s FOR UPDATE',(doc.expert_service,),as_dict=True)
        if not service or service[0].status!='Active' or not service[0].publish_to_app or service[0].delivery_mode!='Online':
            raise ValueError('Expert service is no longer available')
        s=_snapshot(doc,wallet_requested); q=s['quote']; raw=canonical(s)
        cfg=_accounting_config(doc,s)
        # Exercise actual ERPNext tax calculation before funds or external order.
        with _trusted_post(), _accounting_system_user():
            preview=frappe.get_doc(_invoice_spec(doc,s)); preview.calculate_taxes_and_totals(); _check_invoice(preview,s)
        wallet=rupees(q['walletApplied']); gateway=rupees(q['gatewayDue'])
        provider_cfg=_config() if gateway else None
        key='APPT:'+doc.name if wallet else None
        if wallet:
            remaining=(get_datetime(doc.hold_expires_at)-now_datetime()).total_seconds()
            if remaining<=0:
                raise ValueError('Appointment hold expired; select a new slot')
            # Wallet TTL is whole minutes; it covers the slot hold and may outlast
            # it by less than one minute. Settlement still checks the slot expiry.
            result=spending.reserve(doc.member,key,doc.name,wallet,ttl_minutes=max(1,min(15,ceil(remaining/60))),allowed_sources=('Corporate','Referral'))
            if result['status']!='Reserved':
                raise ValueError('Wallet reservation unavailable')
            allocations=result['allocations']; _backing(cfg,breakdown(q['amountPayable'],wallet,gateway,allocations),allocations)
        _update(doc,dict(payment_snapshot_json=raw,wallet_reservation_key=key,wallet_applied_amount=wallet,gateway_due_amount=gateway,
                         status='Ordering' if gateway else 'Payment Pending'))
        if not gateway:
            # No external capture exists: errors roll back the entire request,
            # including newly reserved/captured wallet funds and any invoices.
            result=_settle(doc,expert)
            frappe.db.commit()
            return result
        _slot_still_valid(doc,expert)
        payload=order_payload(doc.name,raw)
    except (ValueError,RuntimeError) as exc:
        frappe.throw(str(exc))
    # Persist intent before network side effect; never repeat an uncertain POST.
    frappe.db.commit()
    try:
        order=_http('POST','orders',provider_cfg,payload)
        identifier=check_order(order,payload)
    except Exception as exc:
        doc,_=_locked(appointment_id,member.name)
        if doc.status!='Ordering' or doc.payment_snapshot_json!=raw:
            return _result(doc)  # signed webhook/recovery may have settled it
        return _review(doc,'Order creation uncertain: '+str(exc))
    doc,expert=_locked(appointment_id,member.name)
    if doc.status!='Ordering' or doc.payment_snapshot_json!=raw:
        # Concurrent recovery must not overwrite durable order identity.
        return _result(doc)
    _update(doc,dict(payment_order_id=identifier,status='Payment Pending'))
    try:
        _slot_still_valid(doc,expert)
        acfg=_accounting_config(doc,s)
        allocations=_allocation_rows(doc,s,('Reserved',))
        _backing(acfg,breakdown(q['amountPayable'],q['walletApplied'],q['gatewayDue'],allocations),allocations)
    except Exception as exc:
        return _review(doc,'Checkout changed while creating gateway order: '+str(exc))
    frappe.db.commit()
    return _order_result(doc,provider_cfg)


def _verify_and_settle(doc,expert,order_id,payment_id,signature=None,admin=False):
    if doc.status in ('Refunded','Refund Pending'):
        if doc.payment_order_id!=order_id or doc.payment_id!=payment_id:
            frappe.throw('Payment identity differs from cancelled or refunded appointment.')
        if not admin:
            browser_signature_matches(order_id,payment_id,signature,_config()['key_secret'])
        return {**_result(doc),'idempotent':True}
    if doc.status not in ('Ordering','Payment Pending','Review','Confirmed','Expired'):
        frappe.throw('Appointment has no pending payment.')
    if doc.status=='Confirmed':
        if doc.payment_order_id!=order_id or doc.payment_id!=payment_id:
            frappe.throw('Payment identity differs from settled appointment.')
        return {**_result(doc),'idempotent':True}
    provider_id(order_id,'order_'); provider_id(payment_id,'pay_')
    if doc.payment_order_id and doc.payment_order_id!=order_id:
        frappe.throw('Payment order differs from stored order.')
    if not doc.payment_order_id and not admin:
        frappe.throw('Order requires finance reconciliation.')
    if doc.payment_id and doc.payment_id!=payment_id:
        frappe.throw('Another captured payment is already recorded.')
    s=_read_snapshot(doc); cfg=_config(); payload=order_payload(doc.name,doc.payment_snapshot_json)
    if not admin:
        browser_signature_matches(doc.payment_order_id,payment_id,signature,cfg['key_secret'])
    payment=_http('GET','payments/'+payment_id,cfg)
    check_payment(payment,order_id,payment_id,payload['amount'])
    order=_http('GET','orders/'+order_id,cfg)
    check_order(order,payload,order_id,paid=True)
    # Current reads ensure verified external identifiers are not reused in any
    # appointment or membership. Provider order receipt binds the transaction.
    for table in ('tabClub100 Appointment','tabClub100 Enrollment'):
        extra=' AND name!=%s' if table=='tabClub100 Appointment' else ''
        args=(order_id,payment_id,doc.name) if extra else (order_id,payment_id)
        if frappe.db.sql('SELECT name FROM `'+table+'` WHERE (payment_order_id=%s OR payment_id=%s)'+extra+' FOR UPDATE',args):
            frappe.throw('Gateway payment already belongs to another transaction.')
    # Record verified external evidence separately from the rollback scope. All
    # local wallet/invoice mutations and confirmation happen in one savepoint.
    _update(doc,dict(payment_order_id=order_id,payment_id=payment_id,gateway_capture_verified=1,payment_date=doc.get('payment_date') or now_datetime()))
    point='appointment_settlement'
    frappe.db.savepoint(point)
    try:
        if doc.status=='Expired':
            raise ValueError('Captured payment for expired appointment; finance review required.')
        result=_settle(doc,expert,payment_id)
        frappe.db.commit()
        return result
    except Exception as exc:
        frappe.db.rollback(save_point=point)
        # Re-read the durable pre-savepoint evidence, not mutated in-memory fields.
        doc,_=_locked(doc.name,doc.member)
        return _review(doc,str(exc),payment_id)


@frappe.whitelist(methods=['POST'])
def verify_checkout(appointment_id,razorpay_order_id,razorpay_payment_id,razorpay_signature):
    runtime.require_recovery(); member=_get_current_member(); doc,expert=_locked(appointment_id,member.name)
    try:
        return _verify_and_settle(doc,expert,razorpay_order_id,razorpay_payment_id,razorpay_signature)
    except (ValueError,RuntimeError) as exc:
        frappe.throw(str(exc))


@frappe.whitelist(methods=['GET'])
def checkout_state(appointment_id):
    _enabled(); member=_get_current_member()
    rows=frappe.db.sql('SELECT * FROM `tabClub100 Appointment` WHERE name=%s AND member=%s',(appointment_id,member.name),as_dict=True)
    if not rows:
        frappe.throw('Appointment not available.',frappe.PermissionError)
    return _result(rows[0])


def reconcile_capture(appointment_id,order_id,payment_id):
    """Finance-only local CLI recovery. Fetches actual provider evidence; no new charge.

    Expired slots or failed posting remain Review. No automatic refund or slot
    resurrection. This is not a public webhook or a browser endpoint.
    """
    runtime.require_recovery(); settlement._admin(); doc,expert=_locked(appointment_id)
    return _verify_and_settle(doc,expert,order_id,payment_id,admin=True)


@frappe.whitelist(allow_guest=True,methods=['POST'])
def razorpay_webhook(**kwargs):
    """Optional separate, local Test Mode appointment webhook. Signed raw body only.

    Configure a distinct endpoint/secret; the existing membership webhook is
    unchanged. Recover an order even if the POST response was lost, by checking
    the actual Razorpay receipt and snapshot notes against the frozen intent.
    """
    runtime.require_recovery()
    secret=str(frappe.conf.get('club100_appointment_webhook_secret') or '').strip()
    if not secret:
        frappe.throw('Appointment webhook is not configured.',frappe.PermissionError)
    try:
        signed=parse_signed_webhook(frappe.request.get_data(cache=True,as_text=False),
            str(frappe.request.headers.get('X-Razorpay-Signature') or '').strip(),secret)
    except ValueError:
        frappe.throw('Invalid appointment webhook.',frappe.AuthenticationError)
    order_id=provider_id(signed['order_id'],'order_')
    payment_id=provider_id(signed['payment_id'],'pay_')
    appointment=frappe.db.get_value(APPOINTMENT,{'payment_order_id':order_id},'name')
    if not appointment:
        order=_http('GET','orders/'+order_id,_config())
        receipt=order.get('receipt') or ''
        if not isinstance(receipt,str) or not receipt.startswith('APPT-'):
            return {'success':True,'ignored':True}
        appointment=receipt[5:]
        if not frappe.db.exists(APPOINTMENT,appointment):
            return {'success':True,'ignored':True}
    doc,expert=_locked(appointment)
    result=_verify_and_settle(doc,expert,order_id,payment_id,admin=True)
    return {'success':bool(result.get('success')),'manualReview':bool(result.get('manualReview')),
            'acknowledged':True}
