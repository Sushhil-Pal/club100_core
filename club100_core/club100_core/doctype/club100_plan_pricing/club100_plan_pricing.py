from decimal import Decimal, InvalidOperation
import frappe
from frappe.model.document import Document

def validate_prices(rows):
    seen = set()
    if not rows:
        frappe.throw("At least one duration price is required.")
    for row in rows:
        try:
            months = Decimal(str(row.duration_months))
            rate = Decimal(str(row.monthly_rate))
            valid = (months in (1, 3, 6, 12) and months not in seen
                     and rate.is_finite() and rate > 0
                     and rate == rate.quantize(Decimal("0.01")))
        except (InvalidOperation, ValueError, TypeError):
            valid = False
        if not valid:
            frappe.throw("Use unique durations of 1, 3, 6 or 12 months and positive INR rates with at most two decimals.")
        seen.add(months)

class Club100PlanPricing(Document):
    def validate(self):
        validate_prices(self.duration_prices)
