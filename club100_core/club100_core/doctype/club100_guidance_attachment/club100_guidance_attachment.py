import frappe
from frappe.model.document import Document

class Club100GuidanceAttachment(Document):
    def validate(self):
        if not self.is_new():
            frappe.throw("Guidance attachments are immutable.")
        if frappe.db.get_value("Club100 Member Guidance", self.guidance, "status") != "Draft":
            frappe.throw("Attachments can only be added to drafts.")

    def on_trash(self):
        if frappe.db.get_value("Club100 Member Guidance", self.guidance, "status") != "Draft":
            frappe.throw("Published guidance attachments cannot be deleted.")
