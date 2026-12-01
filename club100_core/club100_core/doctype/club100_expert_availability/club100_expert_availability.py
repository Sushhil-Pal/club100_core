import frappe
from frappe.model.document import Document
from club100_core.api.expert_slots import validate_window

class Club100ExpertAvailability(Document):
    def validate(self):
        try:
            validate_window(self.as_dict())
        except ValueError as exc:
            frappe.throw(str(exc))
