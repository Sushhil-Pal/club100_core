"""Internal read-only pricing resolver for online checkout.
Canonical Program and Plan document names are required. Availability is returned,
not enforced by the resolver itself. Use require_eligibility to authorize checkout.
"""
from decimal import Decimal, InvalidOperation
import frappe
from club100_core.accounting.settlement import (
    membership_item_for_plan, validate_membership_item,
)
from club100_core.club100_core.doctype.club100_plan_pricing.club100_plan_pricing import validate_prices


def _duration(value):
    try:
        months = Decimal(str(value))
        if months not in (1, 3, 6, 12):
            raise ValueError()
    except (InvalidOperation, ValueError, TypeError):
        frappe.throw("Invalid membership duration.")
    return int(months)


def _unique(doctype, filters):
    names = frappe.get_all(doctype, filters=filters, pluck="name", limit_page_length=2)
    if len(names) != 1:
        frappe.throw(f"Expected exactly one {doctype} for {filters}.")
    return frappe.get_doc(doctype, names[0])


def _select_rate(rows, months):
    validate_prices(rows)
    for row in rows:
        if Decimal(str(row.duration_months)) == months and int(row.enabled or 0) == 1:
            return Decimal(str(row.monthly_rate)).quantize(Decimal("0.01"))
    frappe.throw("Pricing is not enabled for the selected duration.")


def _price_source(offering):
    if offering.pricing_method == "Custom Pricing":
        return offering
    if offering.pricing_method != "Default Plan Pricing":
        frappe.throw("Invalid pricing method.")
    default = _unique("Club100 Plan Pricing", {"plan": offering.plan})
    if int(default.enabled or 0) != 1:
        frappe.throw("Default plan pricing is disabled.")
    return default


def resolve(program, plan, duration_months):
    """Return an internal quote candidate, without writing or authorizing sales.

    Monetary values are decimal strings (INR, two places). Integration callers
    must explicitly adapt types and freeze the validated contract at checkout.
    """
    months = _duration(duration_months)
    if not isinstance(program, str) or not program.strip() or not isinstance(plan, str) or not plan.strip():
        frappe.throw("Program and Plan document names are required.")
    program_doc = frappe.get_doc("Club100 Program", program)
    plan_doc = frappe.get_doc("Club100 Plan", plan)
    if program_doc.status != "Active" or plan_doc.status != "Active":
        frappe.throw("Program and Plan must be active.")
    from club100_core.api.program_delivery import require_structured
    if plan_doc.delivery_type != "Live Online":
        require_structured(program_doc.name)
    offering = _unique("Club100 Program Offering", {"program": program_doc.name, "plan": plan_doc.name})
    source = _price_source(offering)
    rate = _select_rate(source.duration_prices, months)
    item = (validate_membership_item(offering.billing_item) if offering.billing_item
            else membership_item_for_plan(plan_doc.name))
    return {
        "program": program_doc.name, "program_code": program_doc.program_code,
        "plan": plan_doc.name, "plan_code": plan_doc.plan_code,
        "duration_months": months, "currency": "INR",
        "monthly_equivalent": format(rate, ".2f"),
        "amount_payable": format(rate * months, ".2f"),
        "billing_item": item, "offering": offering.name,
        "pricing_method": offering.pricing_method,
        "price_source": source.name, "price_source_doctype": source.doctype,
        "offering_modified": str(offering.modified), "price_source_modified": str(source.modified),
        "publish_to_website": bool(offering.publish_to_website and plan_doc.publish_to_website),
        "publish_to_app": bool(offering.publish_to_app and program_doc.publish_to_app),
        "accept_new_purchases": bool(offering.accept_new_purchases),
        "accept_renewals": bool(offering.accept_renewals),
    }


def resolve_checkout(program, plan, duration_months):
    """Internal quote adapter: preserve existing numeric API amounts and exact frozen contract.

    Call require_eligibility for new transactions. Do not expose the
    contract as client input. One resolution is reused when attaching the snapshot.
    """
    contract = resolve(program, plan, duration_months)
    return {
        "plan_code": contract["plan_code"],
        "duration_months": contract["duration_months"],
        "monthly_equivalent": float(contract["monthly_equivalent"]),
        "amount_payable": float(contract["amount_payable"]),
        "commercial_contract": contract,
    }



def require_eligibility(price, channel, renewal=False):
    """Authorize new transactions only; never call for accepted order fulfilment."""
    if channel not in ("website", "app"):
        frappe.throw("Unsupported purchase channel.")
    contract = price["commercial_contract"]
    if renewal:
        if channel != "app" or contract.get("accept_renewals") is not True:
            frappe.throw("Renewals are currently unavailable for this offering.")
        return
    flag = "publish_to_website" if channel == "website" else "publish_to_app"
    if contract.get(flag) is not True or contract.get("accept_new_purchases") is not True:
        frappe.throw("New purchases are currently unavailable for this offering.")


def has_paid_membership(member, program, plan):
    """Returning customer must have a paid online non-trial term for this exact offering."""
    return bool(frappe.db.exists("Club100 Enrollment", {
        "member": member, "program": program, "plan": plan,
        "pricing_model": "Online Plan", "is_trial": 0, "payment_status": "Paid",
        "status": ["in", ["Active", "Completed"]],
    }))
