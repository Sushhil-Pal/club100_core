import frappe
from frappe.model.document import Document

class Club100Appointment(Document):
    def validate(self):
        if not getattr(frappe.flags, 'club100_appointment_hold_write', False):
            frappe.throw('Appointments must be changed through the appointment workflow.', frappe.PermissionError)
        if self.status not in ('Held', 'Released'):
            frappe.throw('Financial appointment state can only be changed by the payment workflow.', frappe.PermissionError)
        if not self.is_new():
            old = self.get_doc_before_save()
            if not old or old.status != 'Held' or self.status != 'Released':
                frappe.throw('Only release of an existing hold is supported.')
            for key in ('member','expert_service','trainer','appointment_date','start_time','end_time','duration_minutes','amount_payable','currency','billing_item','service_modified','hold_expires_at'):
                if str(self.get(key)) != str(old.get(key)):
                    frappe.throw('Appointment quote is immutable.')
    def on_trash(self):
        frappe.throw('Appointment holds are retained for audit.')
