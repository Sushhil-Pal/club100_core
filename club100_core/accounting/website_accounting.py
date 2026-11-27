"""Website accounting preconditions. Internal only; no RPC or scheduler hook.

This stage does not enable posting or historical recovery. The next stage must
call these functions inside the existing member/enrollment lock transaction.
"""
import frappe
from frappe.utils import cint
from club100_core.accounting import settlement


def validate_candidate(doc):
    if (doc.website_source != 'Website' or doc.pricing_model != 'Online Plan'
            or cint(doc.is_trial) or doc.payment_status != 'Paid'
            or not doc.member or doc.status not in ('Scheduled', 'Active', 'Completed')):
        raise ValueError('Expected paid nontrial Website online membership')
    if (doc.payment_gateway != 'Razorpay'
            or not str(doc.payment_order_id or '').startswith('order_')
            or not str(doc.payment_id or '').startswith('pay_')
            or not doc.payment_date or not cint(doc.razorpay_capture_verified)):
        raise ValueError('Verified Website Razorpay capture evidence required')
    if settlement.money(doc.wallet_applied_amount or 0) != 0 or doc.get('wallet_reservation_key'):
        raise ValueError('Website wallet settlement is not supported')
    contract = settlement.commercial_contract_for_enrollment(doc)
    if contract is None:
        raise ValueError('Website historical transaction requires separate reconciliation')
    return contract


def validate_unposted(doc):
    contract = validate_candidate(doc)
    for field in ('payment_id', 'payment_order_id'):
        if frappe.db.exists('Club100 Enrollment', {field: doc.get(field), 'name': ['!=', doc.name]}):
            raise ValueError('Duplicate Website payment identity: ' + field)
    if (doc.sales_invoice or frappe.db.exists('Club100 Membership Accounting', {'enrollment': doc.name})
            or frappe.db.exists('Payment Entry', {'reference_no': doc.payment_id, 'docstatus': ['<', 2]})):
        raise ValueError('Existing financial references require reconciliation before posting')
    return contract


def prepare_customer(doc):
    """Internal write helper. Caller must hold member/enrollment locks and own rollback.

    No commit, invoice, membership change or payment operation here.
    """
    validate_unposted(doc)
    from club100_core.accounting.billing_customer import ensure_customer_for_member, require_existing_for_member
    company = settlement._config()['company']
    if not company or not frappe.db.exists('Company', company):
        raise ValueError('Accounting company is not configured')
    ensure_customer_for_member(doc.member, company)
    return require_existing_for_member(doc.member, company)


def inspect_candidate(enrollment_id):
    """Read-only finance preflight; not whitelisted."""
    settlement._admin()
    doc = frappe.get_doc('Club100 Enrollment', enrollment_id)
    contract = validate_unposted(doc)
    item = settlement.membership_item_for_enrollment(doc)
    fin, allocations = settlement._financial_plan(doc)
    cfg = settlement._config()
    cfg['item'] = item
    customer = None
    issues = []
    from club100_core.accounting.billing_customer import require_existing_for_member
    try:
        customer = require_existing_for_member(doc.member, cfg['company'])
        cfg['customer'] = customer
        settlement._ready(cfg, fin['sources'], fin['gateway'])
        settlement._require_wallet_liability_backing(cfg, fin['sources'], allocations)
    except Exception as exc:
        issues.append(str(exc))
    return {'enrollment': doc.name, 'member': doc.member, 'gross': str(fin['gross']),
            'gateway': str(fin['gateway']), 'wallet': str(fin['wallet']), 'billing_item': item,
            'snapshot_amount': contract['amount_payable'], 'customer': customer,
            'issues': issues, 'status': 'Ready for next stage' if not issues else 'Review required',
            'database_writes': 0}
