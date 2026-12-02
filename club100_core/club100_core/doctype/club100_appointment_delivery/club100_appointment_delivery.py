import frappe
from frappe.model.document import Document

class Club100AppointmentDelivery(Document):
    def validate(self):
        if not getattr(frappe.flags, 'club100_delivery_write', False):
            frappe.throw('Use consultation delivery workflow.', frappe.PermissionError)
    def on_trash(self):
        frappe.throw('Delivery records are retained for audit.')
