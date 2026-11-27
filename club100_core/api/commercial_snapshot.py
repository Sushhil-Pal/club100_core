"""Versioned online commercial contract; not yet wired to checkout.
No master-data lookup at validation time. Legacy transactions remain untouched.
"""
import json
from decimal import Decimal, InvalidOperation
import frappe

FIELD = "commercial_snapshot_json"
KEYS = ("program", "program_code", "plan", "plan_code", "duration_months",
        "currency", "monthly_equivalent", "amount_payable", "billing_item",
        "offering", "pricing_method", "price_source", "price_source_doctype",
        "offering_modified", "price_source_modified")


def _fail(message):
    frappe.throw("Commercial snapshot: " + message)


def _decimal(value):
    try:
        result = Decimal(str(value))
        if not result.is_finite() or result <= 0 or result != result.quantize(Decimal("0.01")):
            raise ValueError()
        return result
    except (InvalidOperation, ValueError, TypeError):
        _fail("Invalid positive monetary amount.")


def validate(doc, raw):
    try:
        data = json.loads(raw)
    except (ValueError, TypeError):
        _fail("Invalid JSON.")
    if not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1:
        _fail("Unsupported version.")
    if any(k not in data for k in KEYS):
        _fail("Incomplete contract.")
    if any(not isinstance(data[k], str) or not data[k].strip() for k in KEYS if k != "duration_months"):
        _fail("Invalid contract field.")
    if doc.get("pricing_model") != "Online Plan" or int(doc.get("is_trial") or 0):
        _fail("Only paid online purchase contracts are supported.")
    if data["currency"] != "INR" or data["pricing_method"] not in ("Default Plan Pricing", "Custom Pricing"):
        _fail("Unsupported currency or pricing method.")
    months = data["duration_months"]
    if type(months) is not int or months not in (1, 3, 6, 12):
        _fail("Invalid duration.")
    if (data["program"] != doc.get("program") or data["plan"] != doc.get("plan")
            or Decimal(str(doc.get("membership_duration_months"))) != months):
        _fail("Enrollment identity mismatch.")
    rate, gross = _decimal(data["monthly_equivalent"]), _decimal(data["amount_payable"])
    if rate * months != gross or rate != _decimal(doc.get("monthly_equivalent")) or gross != _decimal(doc.get("amount_payable")):
        _fail("Enrollment price mismatch.")
    return data


def attach(doc, resolved):
    """Internal caller only. Pass an authoritative server-resolved price, not request data."""
    if not doc.is_new() or doc.get(FIELD):
        _fail("Contract may only be attached before initial insert.")
    data = {key: resolved[key] for key in KEYS}
    data["version"] = 1
    raw = json.dumps(data, sort_keys=True, separators=(",", ":"))
    validate(doc, raw)
    doc.set(FIELD, raw)
    doc.flags["club100_commercial_snapshot_attached"] = raw
    return data


def protect(doc):
    raw = doc.get(FIELD) or ""
    if doc.is_new():
        if raw:
            if doc.flags.get("club100_commercial_snapshot_attached") != raw:
                _fail("Use server checkout to attach the contract.")
            validate(doc, raw)
        return
    previous = doc.get_doc_before_save()
    if previous is None:
        previous = frappe.get_doc(doc.doctype, doc.name)
    old = previous.get(FIELD) or ""
    if old != raw:
        _fail("Stored contract cannot be added, removed or changed.")
    if raw:
        validate(doc, raw)


def attach_legacy_priced(doc):
    """Freeze the matching ERP contract while the legacy price remains authoritative.

    Refuse divergent configuration before creating any payment order. Publication
    flags intentionally remain unenforced until the offering eligibility stage.
    """
    from club100_core.api.program_pricing import resolve
    from club100_core.accounting.settlement import membership_item_for_plan
    from frappe.utils import now_datetime
    resolved = resolve(doc.get("program"), doc.get("plan"), doc.get("membership_duration_months"))
    if resolved["billing_item"] != membership_item_for_plan(doc.get("plan")):
        _fail("Billing Item differs from current Plan; defer changes until pricing activation.")
    data = attach(doc, resolved)  # validates exact rate, gross, duration and identity
    doc.set("pricing_snapshot_on", now_datetime())
    return data


def attach_resolved(doc, price):
    """Freeze the exact server quote used to construct this new Enrollment."""
    from frappe.utils import now_datetime
    data = attach(doc, price["commercial_contract"])
    doc.set("pricing_snapshot_on", now_datetime())
    return data
