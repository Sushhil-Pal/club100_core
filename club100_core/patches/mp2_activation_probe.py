"""Read-only actual quote and frozen contract regression for MP-2E4."""
from types import SimpleNamespace
from unittest.mock import patch
from decimal import Decimal
import frappe
from club100_core.api import program_pricing as pricing, commerce_checkout as checkout
from club100_core.api import commercial_snapshot as snapshot, enrollment as legacy
from club100_core.accounting import settlement


def run():
    member = SimpleNamespace(name="__MP2E4_READ_ONLY_PROBE__")
    program, plan = "Everyday Fitness", "Self"
    original = pricing.resolve(program, plan, 1)
    count = 0
    # Exercise the actual quote path; no Enrollment is inserted or saved.
    baseline = checkout._quote(member, program, 1)["price"]
    assert Decimal(str(baseline["amount_payable"])) == Decimal(original["amount_payable"])
    assert baseline["commercial_contract"] == original
    count += 2
    changed = dict(original, monthly_equivalent="899.50", amount_payable="899.50")
    with patch.object(pricing, "resolve", return_value=changed) as resolver, \
         patch.object(legacy, "_get_price", side_effect=AssertionError("Legacy pricing must not be used")):
        quoted = checkout._quote(member, program, 1)["price"]
        resolver.assert_called_once_with(program, plan, 1)
        assert quoted["monthly_equivalent"] == 899.50 and quoted["amount_payable"] == 899.50
        assert quoted["commercial_contract"] == changed
        count += 3
    doc = frappe.new_doc("Club100 Enrollment")
    doc.update(dict(program=program, plan=plan, pricing_model="Online Plan", is_trial=0,
                    membership_duration_months=1, monthly_equivalent=quoted["monthly_equivalent"],
                    amount_payable=quoted["amount_payable"]))
    # No second resolver call is allowed when freezing a quoted contract.
    with patch.object(pricing, "resolve", side_effect=AssertionError("Unexpected repricing")), \
         patch.object(legacy, "_get_price", side_effect=AssertionError("Legacy pricing must not be used")):
        snapshot.attach_resolved(doc, quoted)
        snapshot.protect(doc)
        assert doc.get("pricing_snapshot_on")
        assert settlement.validate_membership_price(doc)["amount_payable"] == "899.50"
        assert settlement.membership_item_for_enrollment(doc) == original["billing_item"]
        count += 3
    with patch.object(pricing, "resolve", return_value=dict(changed, monthly_equivalent="999.00", amount_payable="999.00")):
        fresh = checkout._quote(member, program, 1)["price"]
        assert fresh["amount_payable"] == 999.00
        assert settlement.validate_membership_price(doc)["amount_payable"] == "899.50"
        count += 2
    return {"status":"PASS", "checks":count, "database_writes":0,
            "original": original["amount_payable"], "frozen":"899.50", "new_quote":"999.00"}


def confirmation_checks():
    from club100_core.accounting import hybrid_runtime
    from copy import deepcopy
    member = SimpleNamespace(name="__MP2G3B_READ_ONLY_PROBE__")
    data = checkout._quote(member, "Everyday Fitness", 1)
    token = checkout.quotation_confirmation(member, data)
    checkout.require_quotation_confirmation(member, data, token)
    assert len(token) == 64
    changed = deepcopy(data)
    changed["price"]["commercial_contract"].update(monthly_equivalent="899.00", amount_payable="899.00")
    changed["price"].update(monthly_equivalent=899.0, amount_payable=899.0)
    def reject(fn):
        try:
            fn()
        except frappe.ValidationError as exc:
            assert checkout.QUOTE_CHANGED in str(exc)
        else:
            raise AssertionError("Stale quotation accepted")
    reject(lambda: checkout.require_quotation_confirmation(member, changed, token))
    reject(lambda: checkout.require_quotation_confirmation(member, data, None))
    reject(lambda: checkout.require_quotation_confirmation(SimpleNamespace(name="another"), data, token))
    reject(lambda: checkout.require_quotation_confirmation(member, data, "é"))
    new_token = checkout.quotation_confirmation(member, changed)
    checkout.require_quotation_confirmation(member, changed, new_token)
    # Exercise actual creation guards. No billing customer or Enrollment may be created.
    with patch.object(checkout, "_member_locked", return_value=member), \
         patch.object(checkout, "_online_plan", return_value="Self"), \
         patch.object(frappe, "get_all", return_value=[]), \
         patch.object(checkout, "_quote", return_value=changed), \
         patch("club100_core.accounting.billing_customer.ensure_customer_for_member", side_effect=AssertionError("Unexpected customer write")), \
         patch.object(frappe, "new_doc", side_effect=AssertionError("Unexpected Enrollment creation")):
        reject(lambda: checkout.create_member_checkout("Everyday Fitness", 1, quotation_confirmation=token))
    with patch.object(checkout, "_member_locked", return_value=member), \
         patch.object(hybrid_runtime, "require_financial_enabled"), \
         patch.object(hybrid_runtime, "_quote_for_member", return_value=(changed, {})), \
         patch.object(hybrid_runtime, "_new_enrollment", side_effect=AssertionError("Unexpected Enrollment creation")):
        reject(lambda: hybrid_runtime.create("Everyday Fitness", 1, "1", "0", token))
    return {"status":"PASS", "checks":8, "database_writes":0}
