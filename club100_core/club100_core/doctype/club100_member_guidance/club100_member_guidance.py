import frappe
from frappe.model.document import Document
from frappe.utils import getdate

class Club100MemberGuidance(Document):
    def validate(self):
        enrollment = frappe.db.get_value("Club100 Enrollment", self.enrollment,
            ["member", "program"], as_dict=True)
        if not enrollment or enrollment.member != self.member or enrollment.program != self.program:
            frappe.throw("Guidance must match its enrollment.")
        if self.review_date and getdate(self.review_date) < getdate(self.effective_from):
            frappe.throw("Review date cannot precede effective date.")
        if self.status not in ("Draft", "Published", "Superseded", "Archived"):
            frappe.throw("Invalid guidance status.")
        old = self.get_doc_before_save()
        if old:
            for field in ("member", "enrollment", "program", "expert"):
                if self.get(field) != old.get(field):
                    frappe.throw("Guidance identity cannot be changed.")
            if old.status != "Draft":
                for field in ("title", "guidance_type", "instructions", "effective_from", "review_date", "published_on", "supersedes"):
                    if self.get(field) != old.get(field):
                        frappe.throw("Published guidance is immutable. Create a new version.")
            if self.status not in {"Draft": ("Draft", "Published"), "Published": ("Published", "Superseded", "Archived"), "Superseded": ("Superseded",), "Archived": ("Archived",)}[old.status]:
                frappe.throw("Invalid guidance status transition.")
        elif self.status != "Draft":
            frappe.throw("New guidance must begin as Draft.")

    def on_trash(self):
        if self.status != "Draft":
            frappe.throw("Published guidance history cannot be deleted.")
