import frappe
from frappe.model.document import Document


class Club100Program(Document):
    def validate(self):
        self.program_delivery_model = self.program_delivery_model or "Structured Training"
        old = self.get_doc_before_save() if not self.is_new() else None
        if old and (old.program_delivery_model or "Structured Training") != self.program_delivery_model:
            if any(frappe.db.exists(dt, {"program": self.name}) for dt in (
                    "Club100 Enrollment", "Club100 Cohort", "Club100 Session", "Club100 Program Curriculum")):
                frappe.throw("Delivery model cannot change after delivery records exist. Create a new program instead.")
        if self.program_delivery_model == "Guided Program" and self.delivery_mode != "Online":
            frappe.throw("Guided Programs currently support Online delivery only.")
        self.validate_numbers()
        self.validate_reassessment_interval()
        self.validate_price()

    def validate_numbers(self):
        if self.duration_weeks and self.duration_weeks <= 0:
            frappe.throw("Duration Weeks must be greater than 0.")

        if (self.sessions_per_week or 0) < 0 or (self.program_delivery_model != "Guided Program" and not self.sessions_per_week):
            frappe.throw("Sessions Per Week must be greater than 0.")

        if self.session_duration_minutes <= 0:
            frappe.throw("Session Duration Minutes must be greater than 0.")

        if self.default_cohort_capacity <= 0:
            frappe.throw("Default Cohort Capacity must be greater than 0.")

    def validate_reassessment_interval(self):
        interval = int(
            self.reassessment_interval_months or 0
        )

        if interval < 0:
            frappe.throw(
                "Reassessment Interval (Months) cannot be negative."
            )

        if self.reassessment_included and interval <= 0:
            frappe.throw(
                "Reassessment Interval (Months) must be greater than 0 "
                "when Reassessment Included is enabled."
            )

    def validate_price(self):
        """
        Program pricing may be determined by Plan + Membership Duration.

        standard_price therefore remains optional. If provided, it must
        still be a valid non-negative amount.
        """
        if self.standard_price is not None and self.standard_price < 0:
            frappe.throw("Standard Price cannot be negative.")
