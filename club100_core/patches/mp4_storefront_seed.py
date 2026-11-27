"""Explicit administrator-only initial marketing content. Never changes pricing/publication."""
import frappe

DEFAULTS = {
    "Everyday Fitness": "Build strength, flexibility and everyday fitness.",
    "Weight Management": "Improve fitness and support sustainable weight management.",
    "Active 50+": "Stay strong, mobile and independent.",
    "Sports Fitness": "Build endurance, agility and athletic ability.",
    "Performance Training": "Take your strength and conditioning to the next level.",
}


def run(confirm_site=None, apply=False):
    if frappe.session.user != "Administrator":
        frappe.throw("Administrator required.", frappe.PermissionError)
    if type(apply) is not bool:
        frappe.throw("apply must be a boolean.")
    if apply and confirm_site != frappe.local.site:
        frappe.throw("Explicit site confirmation required.")
    changes = []
    missing = []
    for name, summary in sorted(DEFAULTS.items()):
        rows = frappe.db.sql("""SELECT storefront_category, storefront_summary
            FROM `tabClub100 Program` WHERE name=%s""" + (" FOR UPDATE" if apply else ""), (name,), as_dict=True)
        if not rows:
            missing.append(name)
            continue
        row = rows[0]
        fields = {}
        if not row.storefront_category:
            fields["storefront_category"] = "Fitness"
        if not row.storefront_summary:
            fields["storefront_summary"] = summary
        if fields:
            changes.append({"program": name, "fields": fields})
            if apply:
                frappe.db.set_value("Club100 Program", name, fields)
    if apply:
        frappe.db.commit()
    return {"site": frappe.local.site, "mode": "apply" if apply else "dry-run",
            "changed": len(changes) if apply else 0, "changes": changes, "missing": missing}
