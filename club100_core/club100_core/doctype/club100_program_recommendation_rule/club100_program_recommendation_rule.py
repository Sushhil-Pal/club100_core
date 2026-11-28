import frappe
from frappe.model.document import Document
from club100_core.api.recommendation_rules import validate_rule


class Club100ProgramRecommendationRule(Document):
    def validate(self):
        try:
            validate_rule(self.as_dict())
        except ValueError as exc:
            frappe.throw(str(exc))
