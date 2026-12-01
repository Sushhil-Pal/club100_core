"""Read-only local appointment checkout preflight. No charge, hold extension or writes."""
from datetime import datetime, time, timedelta
from decimal import Decimal
import frappe
from frappe.utils import now_datetime, get_datetime, getdate, cint
from club100_core.api.member import _get_current_member
from club100_core.api.appointment_holds import _enabled
from club100_core.api.expert_slots import seconds, valid_price
from club100_core.api.appointment_quote_rules import tender_quote
from club100_core.accounting import settlement
from club100_core.accounting.hybrid_gst import normalized_rate, verify_tax_rows
from club100_core.accounting.wallet_quote import verified_wallet_quote
from club100_core.wallet.core import wallet_balance


def _appointment_tax(company):
    # Explicit independent configuration. No fallback to membership GST.
    template_name = str(frappe.conf.get('club100_appointment_tax_template') or '').strip()
    raw_rate = frappe.conf.get('club100_appointment_gst_percent')
    if not template_name or raw_rate in (None, ''):
        raise ValueError('Configure appointment tax template and rate before checkout.')
    rate = normalized_rate(str(raw_rate))
    template = frappe.get_doc('Sales Taxes and Charges Template', template_name)
    if template.company != company or cint(template.disabled):
        raise ValueError('Appointment tax template is disabled or belongs to another company.')
    rows = [dict(charge_type=r.charge_type, account_head=r.account_head,
                 included_in_print_rate=cint(r.included_in_print_rate), rate=str(r.rate)) for r in template.taxes]
    verify_tax_rows(rows, rate)
    for row in rows:
        settlement._company_check('Account', row['account_head'], company)
    return rate


@frappe.whitelist(methods=['GET'])
def checkout_quote(appointment_id, wallet_requested='0.00'):
    _enabled()
    member = _get_current_member()
    doc = frappe.db.get_value('Club100 Appointment', {'name': appointment_id, 'member': member.name},
        ['name','expert_service','trainer','appointment_date','start_time','end_time','duration_minutes',
         'amount_payable','currency','billing_item','status','hold_expires_at'], as_dict=True)
    if not doc:
        frappe.throw('Appointment not available.', frappe.PermissionError)
    if member.status != 'Active' or member.onboarding_status != 'Completed':
        frappe.throw('Complete your member profile first.')
    now = now_datetime()
    if doc.status != 'Held' or get_datetime(doc.hold_expires_at) <= now or datetime.combine(getdate(doc.appointment_date), time()) + timedelta(seconds=seconds(doc.start_time)) <= now:
        frappe.throw('Appointment hold is no longer active.')
    try:
        if doc.currency != 'INR':
            raise ValueError('Unsupported appointment currency.')
        settlement.validate_membership_item(doc.billing_item)
        cfg = settlement._config()
        settlement._company_check('Company', cfg['company'], cfg['company'])
        rate = _appointment_tax(cfg['company'])
        backed = verified_wallet_quote(wallet_balance(member.name))
        quote = tender_quote(valid_price(doc.amount_payable), backed['total'], wallet_requested, rate)
        if Decimal(quote['gatewayDue']) > 0:
            settlement._company_check('Account', cfg['razorpay_clearing'], cfg['company'])
    except (ValueError, RuntimeError) as exc:
        frappe.throw(str(exc))
    from club100_core.api.appointment_payments import enabled
    return dict(**quote, appointmentId=doc.name, service=doc.expert_service,
        expertId=doc.trainer, date=str(doc.appointment_date), startTime=str(doc.start_time),
        endTime=str(doc.end_time), expiresAt=str(doc.hold_expires_at),
        paymentEnabled=enabled(), quoteOnly=True)
