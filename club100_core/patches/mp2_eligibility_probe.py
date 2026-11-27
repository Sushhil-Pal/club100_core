"""Read-only offering eligibility regression, including actual PWA quote path."""
from itertools import product
from types import SimpleNamespace
from unittest.mock import patch
import frappe
from club100_core.api import program_pricing as pricing, commerce_checkout as checkout


def expect(fn, allowed):
    try:
        fn()
    except frappe.ValidationError:
        assert not allowed, "Unexpected rejection"
    else:
        assert allowed, "Unexpected authorization"


def run():
    count = 0
    for web, app, buy, renew in product((False, True), repeat=4):
        candidate = {"commercial_contract": dict(publish_to_website=web,
            publish_to_app=app, accept_new_purchases=buy, accept_renewals=renew)}
        for channel, renewal, allowed in (("website", False, web and buy),
                ("app", False, app and buy), ("app", True, renew), ("website", True, False)):
            expect(lambda: pricing.require_eligibility(candidate, channel, renewal), allowed)
            count += 1
    expect(lambda: pricing.require_eligibility({"commercial_contract": {}}, "app"), False)
    expect(lambda: pricing.require_eligibility({"commercial_contract": {}}, "unknown"), False)
    count += 2
    for exists in (False, True):
        with patch.object(frappe.db, "exists", return_value=exists) as lookup:
            assert pricing.has_paid_membership("member", "program", "plan") is exists
            lookup.assert_called_once_with("Club100 Enrollment", {
                "member": "member", "program": "program", "plan": "plan",
                "pricing_model": "Online Plan", "is_trial": 0, "payment_status": "Paid",
                "status": ["in", ["Active", "Completed"]],
            })
        count += 1
    member = SimpleNamespace(name="__MP2F_READ_ONLY_PROBE__")
    base = pricing.resolve_checkout("Everyday Fitness", "Self", 1)
    for renewal in (False, True):
        for allowed in (False, True):
            contract = dict(base["commercial_contract"], publish_to_app=not renewal,
                accept_new_purchases=allowed if not renewal else False,
                accept_renewals=allowed if renewal else False)
            with patch.object(checkout, "resolve_checkout", return_value=dict(base, commercial_contract=contract)), \
                 patch.object(checkout, "has_paid_membership", return_value=renewal):
                expect(lambda: checkout._quote(member, "Everyday Fitness", 1), allowed)
            count += 1
    return {"status": "PASS", "checks": count, "database_writes": 0}
