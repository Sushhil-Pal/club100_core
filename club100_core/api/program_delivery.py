"""Operational program classification, independent of storefront category."""
import frappe

STRUCTURED = "Structured Training"
GUIDED = "Guided Program"

def delivery_model(program):
    if not program:
        return STRUCTURED
    return frappe.db.get_value("Club100 Program", program, "program_delivery_model") or STRUCTURED

def is_guided(program):
    return delivery_model(program) == GUIDED

def require_structured(program):
    if is_guided(program):
        frappe.throw("Guided Programs are available through live trainer-led plans only.", frappe.ValidationError)
