"""Daily expiry of date-ended memberships. No payment or entitlement creation."""
import frappe
from frappe.utils import cint, getdate, nowdate


def expiry_fields(row, today):
    """Return only lifecycle fields; preserve converted trials and On Hold policy."""
    if (row.status != "Active" or row.payment_status not in ("Paid", "Not Required")
            or not row.end_date or getdate(row.end_date) >= getdate(today)):
        return {}
    values = {"status": "Completed"}
    if (cint(row.is_trial) and row.trial_status != "Converted"
            and not row.converted_enrollment):
        values["trial_status"] = "Expired"
    return values


def expire_due_memberships():
    """Server-only scheduler job, using actual site date and locked current state.

    Intentionally update only lifecycle metadata: a historical Enrollment may
    no longer satisfy today's cohort/pricing validators. Re-saving it would
    re-run purchase/onboarding hooks and is inappropriate for a closed term.
    The scheduler or calling transaction owns commit/rollback.
    """
    today = getdate(nowdate())
    candidates = frappe.get_all("Club100 Enrollment", filters={
        "status": "Active", "payment_status": ["in", ["Paid", "Not Required"]],
        "end_date": ["<", today],
    }, fields=["name", "member"], order_by="member asc, name asc")
    completed, skipped = [], []
    for candidate in candidates:
        if not candidate.member:
            skipped.append(candidate.name)
            continue
        member = frappe.db.sql("SELECT name FROM `tabClub100 Member` WHERE name=%s FOR UPDATE", (candidate.member,))
        if not member:
            skipped.append(candidate.name)
            continue
        rows = frappe.db.sql("""SELECT name, member, status, payment_status, end_date,
            is_trial, trial_status, converted_enrollment
            FROM `tabClub100 Enrollment` WHERE name=%s FOR UPDATE""",
            (candidate.name,), as_dict=True)
        if not rows or rows[0].member != candidate.member:
            skipped.append(candidate.name)
            continue
        values = expiry_fields(rows[0], today)
        if not values:
            skipped.append(candidate.name)
            continue
        frappe.db.set_value("Club100 Enrollment", candidate.name, values)
        completed.append(candidate.name)
    return {"checked": len(candidates), "completed": len(completed),
            "completed_ids": completed, "skipped_ids": skipped, "as_of": str(today)}
