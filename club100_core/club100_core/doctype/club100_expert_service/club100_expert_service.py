import frappe
from frappe.model.document import Document
from club100_core.api.expert_slots import valid_duration, valid_price
from club100_core.accounting.settlement import validate_membership_item

class Club100ExpertService(Document):
    def validate(self):
        try:
            valid_duration(self.duration_minutes)
            valid_price(self.price)
            validate_membership_item(self.billing_item)
        except ValueError as exc:
            frappe.throw(str(exc))
        if self.delivery_mode != 'Online':
            frappe.throw('Only online expert services are supported.')
