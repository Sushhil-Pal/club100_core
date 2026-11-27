"""Read-only local comparison against the existing online membership matrix."""
from decimal import Decimal
from types import SimpleNamespace as NS
from unittest.mock import patch
import frappe
from club100_core.api import program_pricing as service
from club100_core.api.enrollment import PRICING, PROGRAMS, _get_price
from club100_core.accounting.settlement import membership_item_for_plan


def _check(condition, message):
    if not condition:
        raise AssertionError(message)


def _reject(fn):
    try:
        fn()
    except frappe.ValidationError:
        return
    raise AssertionError("Expected validation failure")


def rules():
    rows = [NS(duration_months=1, monthly_rate="499.50", enabled=1),
            NS(duration_months=3, monthly_rate="399", enabled=0)]
    _check(service._select_rate(rows, 1) == Decimal("499.50"), "Custom rate")
    _reject(lambda: service._select_rate(rows, 3))
    _reject(lambda: service._select_rate(rows, 6))
    _reject(lambda: service._select_rate(rows + rows[:1], 1))
    _reject(lambda: service._duration("1.5"))
    _reject(lambda: service._duration(True))
    _reject(lambda: service._duration(2))
    offering = NS(pricing_method="Custom Pricing", plan="Self", duration_prices=rows)
    with patch.object(service, "_unique", side_effect=AssertionError("Unexpected fallback")):
        _check(service._price_source(offering) is offering, "Custom source")
        _reject(lambda: service._select_rate(service._price_source(offering).duration_prices, 12))
    offering.pricing_method = "Default Plan Pricing"
    default = NS(enabled=0)
    with patch.object(service, "_unique", return_value=default):
        _reject(lambda: service._price_source(offering))
        default.enabled = 1
        _check(service._price_source(offering) is default, "Default source")
    return {"status": "PASS", "checks": 11, "database_writes": 0}


def run():
    mismatches = []
    checked = 0
    for program_code in PROGRAMS:
        program = frappe.db.get_value("Club100 Program", {"program_code": program_code, "status": "Active"}, "name")
        for plan_code, durations in PRICING.items():
            plan = frappe.db.get_value("Club100 Plan", {"plan_code": plan_code, "status": "Active"}, "name")
            for months in durations:
                checked += 1
                try:
                    new = service.resolve(program, plan, months)
                    old = _get_price(plan_code, months)
                    fields = [k for k in ("monthly_equivalent", "amount_payable")
                              if Decimal(str(new[k])) != Decimal(str(old[k]))]
                    if new["billing_item"] != membership_item_for_plan(plan):
                        fields.append("billing_item")
                    if new["pricing_method"] != "Default Plan Pricing":
                        fields.append("pricing_method")
                    if fields:
                        mismatches.append({"program": program, "plan": plan, "months": months, "fields": fields})
                except Exception as exc:
                    mismatches.append({"program": program, "plan": plan, "months": months, "error": str(exc)})
    return {"status": "PASS" if not mismatches else "FAIL", "checked": checked,
            "mismatch_count": len(mismatches), "mismatches": mismatches,
            "rules": rules(), "database_writes": 0}
