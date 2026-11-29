"""Read-only online offering catalogue. Checkout remains authoritative."""
import frappe
from club100_core.api import program_pricing as pricing
from club100_core.api.commerce_checkout import ONLINE_PLANS, _quote
from club100_core.api.enrollment import PROGRAMS
from club100_core.api.member import _get_current_member


def _attempt(fn):
    # Expected validation failures are represented by availability, not RPC errors.
    before = len(getattr(frappe.local, "message_log", None) or [])
    try:
        return fn()
    except frappe.ValidationError:
        messages = getattr(frappe.local, "message_log", None)
        if messages is not None:
            del messages[before:]
        return None


def _build(channel, member=None):
    results = []
    for offering in frappe.get_all('Club100 Program Offering',
            fields=['program', 'plan'], order_by='program asc, plan asc'):
        program = frappe.get_doc('Club100 Program', offering.program)
        plan = frappe.get_doc('Club100 Plan', offering.plan)
        if program.status != 'Active' or plan.status != 'Active' or plan.plan_code not in ONLINE_PLANS:
            continue
        from club100_core.api.program_delivery import is_guided
        if is_guided(program.name) and plan.delivery_type != "Live Online":
            continue
        if channel == 'website' and program.program_code not in PROGRAMS:
            continue
        master = _attempt(lambda: pricing._unique('Club100 Program Offering',
            {'program': program.name, 'plan': plan.name}))
        if master is None:
            continue
        published = bool(master.publish_to_website and plan.publish_to_website) if channel == 'website' else bool(master.publish_to_app and program.publish_to_app)
        renewal = bool(member and pricing.has_paid_membership(member.name, program.name, plan.name))
        if not published and not (renewal and master.accept_renewals):
            continue
        ready = plan.plan_code != 'self' or bool(frappe.db.exists('Club100 Program Curriculum', {
            'program': program.name, 'track': 'Standard', 'level_code': 'L1', 'active': 1}))
        prices = []
        source = _attempt(lambda: pricing._price_source(master))
        if source:
            for months in (1, 3, 6, 12):
                if not any(str(row.duration_months) == str(months) and int(row.enabled or 0) == 1 for row in source.duration_prices):
                    continue
                contract = _attempt(lambda: pricing.resolve(program.name, plan.name, months))
                if contract:
                    prices.append({'durationMonths': months, 'monthlyEquivalent': float(contract['monthly_equivalent']),
                                   'amountPayable': float(contract['amount_payable'])})
        new_allowed = bool(published and master.accept_new_purchases and ready and prices)
        renewal_allowed = bool(renewal and master.accept_renewals and ready and prices)
        allowed = renewal_allowed if renewal else new_allowed
        if member and allowed:
            allowed = bool(member.status == 'Active' and member.onboarding_status == 'Completed' and
                _attempt(lambda: _quote(member, program.name, prices[0]['durationMonths'], plan.plan_code)))
        results.append({'program': {'id': program.name, 'name': program.program_name, 'code': program.program_code},
            'plan': {'id': plan.name, 'name': plan.plan_name, 'code': plan.plan_code},
            'published': published, 'deliveryReady': ready if plan.plan_code == 'self' else None,
            'newPurchaseAvailable': new_allowed, 'renewalAvailable': renewal_allowed,
            'purchaseType': 'renewal' if renewal else 'new', 'checkoutAvailable': bool(allowed),
            'offers': prices})
    return {'version': 1, 'channel': channel, 'currency': 'INR', 'offerings': results}


@frappe.whitelist(allow_guest=True, methods=['GET'])
def website_catalogue():
    return _build('website')


@frappe.whitelist(methods=['GET'])
def member_catalogue():
    return _build('app', _get_current_member())
