"""Additive configuration seed. Never invoked by checkout or migrate."""
import frappe
from club100_core.api.enrollment import PRICING, PROGRAMS
from club100_core.accounting.settlement import membership_item_for_plan

def _masters():
    plans = {}
    for code in PRICING:
        rows = frappe.get_all("Club100 Plan", filters={"plan_code": code, "status": "Active"}, pluck="name")
        if len(rows) != 1:
            frappe.throw("Expected exactly one active plan: " + code)
        membership_item_for_plan(rows[0])
        plans[code] = rows[0]
    programs = []
    for code in PROGRAMS:
        rows = frappe.get_all("Club100 Program", filters={"program_code": code, "status": "Active", "publish_to_app": 1}, pluck="name")
        if len(rows) != 1:
            frappe.throw("Expected exactly one active published program: " + code)
        programs.append(rows[0])
    return plans, programs

def run(apply=False):
    """Default dry run; bench execute with apply=true to insert missing records only."""
    if not frappe.conf.developer_mode and apply:
        frappe.throw("This initial seed is restricted to developer sites.")
    if apply not in (True, False):
        frappe.throw("apply must be a JSON boolean")
    plans, programs = _masters()
    result = {"mode": "apply" if apply else "preview", "plan_create": [], "plan_existing": [], "offering_create": [], "offering_existing": []}
    for code, plan in plans.items():
        exists = frappe.db.exists("Club100 Plan Pricing", {"plan": plan})
        result["plan_existing" if exists else "plan_create"].append(plan)
        if apply and not exists:
            frappe.get_doc({"doctype": "Club100 Plan Pricing", "plan": plan, "enabled": 1,
                "duration_prices": [{"duration_months": m, "monthly_rate": r, "enabled": 1} for m, r in PRICING[code].items()]}).insert(ignore_permissions=True)
    for program in programs:
        for plan in plans.values():
            exists = frappe.db.exists("Club100 Program Offering", {"program": program, "plan": plan})
            result["offering_existing" if exists else "offering_create"].append([program, plan])
            if apply and not exists:
                frappe.get_doc({"doctype": "Club100 Program Offering", "program": program, "plan": plan,
                    "pricing_method": "Default Plan Pricing", "publish_to_website": 0, "publish_to_app": 0,
                    "accept_new_purchases": 0, "accept_renewals": 0}).insert(ignore_permissions=True)
    return result
