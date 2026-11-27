import hashlib
import json
import frappe
from frappe.model.document import Document
from club100_core.club100_core.doctype.club100_plan_pricing.club100_plan_pricing import validate_prices

class Club100ProgramOffering(Document):
    def before_validate(self):
        self.offering_key = hashlib.sha256(json.dumps([self.program, self.plan], ensure_ascii=False).encode()).hexdigest()

    def validate(self):
        old = self.get_doc_before_save()
        if old and (old.program != self.program or old.plan != self.plan):
            frappe.throw("Program and Plan cannot change after creation.")
        if self.pricing_method == "Custom Pricing":
            validate_prices(self.duration_prices)
        elif self.pricing_method == "Default Plan Pricing":
            if self.duration_prices:
                frappe.throw("Clear custom prices when inheriting default pricing.")
            if not frappe.db.exists("Club100 Plan Pricing", {"plan": self.plan}):
                frappe.throw("Configure default Plan Pricing first.")
        else:
            frappe.throw("Invalid pricing method.")
        if self.billing_item:
            from club100_core.accounting.settlement import validate_membership_item
            validate_membership_item(self.billing_item)
