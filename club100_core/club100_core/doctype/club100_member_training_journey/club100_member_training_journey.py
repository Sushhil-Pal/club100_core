import frappe
from frappe.model.document import Document


class Club100MemberTrainingJourney(Document):
    def validate(self):
        identity = (self.member, self.program, self.track)
        if not all(identity):
            frappe.throw("Member, program and track are required")
        before = self.get_doc_before_save()
        if before and identity != (before.member, before.program, before.track):
            frappe.throw("Training journey identity cannot be changed")
        curriculum = frappe.db.get_value("Club100 Program Curriculum", self.curriculum,
            ["program", "track", "level_code"], as_dict=True)
        if not curriculum or (curriculum.program, curriculum.track, curriculum.level_code) != (self.program, self.track, self.level_code):
            frappe.throw("Training journey and curriculum do not match")
        if self.last_enrollment:
            enrollment = frappe.db.get_value("Club100 Enrollment", self.last_enrollment,
                ["member", "program"], as_dict=True)
            if not enrollment or (enrollment.member, enrollment.program) != (self.member, self.program):
                frappe.throw("Training journey and enrollment do not match")
