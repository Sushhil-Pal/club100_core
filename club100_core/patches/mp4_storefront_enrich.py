"""Administrator-only, opt-in storefront enrichment. Existing content is preserved."""
from pathlib import Path
import frappe
from frappe.utils.file_manager import save_file

DEFAULTS = {
    "Everyday Fitness": (10, "general-fitness", "Build a consistent routine with strength, mobility and cardiovascular training.", "Adults looking for a balanced, sustainable fitness routine.", "Build everyday strength\nImprove mobility and flexibility\nDevelop a regular exercise habit"),
    "Weight Management": (20, "weight-management", "A structured fitness routine combining movement, conditioning and strength to support weight management goals.", "Adults seeking sustainable weight management through regular activity.", "Support healthy activity habits\nBuild muscular endurance\nImprove cardiovascular fitness"),
    "Active 50+": (30, "active-50", "Training focused on strength, balance and mobility for everyday activities.", "Adults aged 50 and above who want to stay active; adapt exercise to your ability.", "Build functional strength\nPractice balance and coordination\nMaintain mobility"),
    "Sports Fitness": (40, "sports-fitness", "Work on general athletic conditioning through strength, agility and endurance exercises.", "Active adults looking to improve fitness for recreational sports.", "Develop agility\nBuild endurance\nPractice athletic movement"),
    "Performance Training": (50, "performance-training", "Progressive strength and conditioning for members looking for a more challenging training routine.", "Members with an established fitness base seeking advanced conditioning.", "Develop strength\nBuild conditioning\nChallenge movement capacity"),
}


def run(confirm_site=None, apply=False):
    if frappe.session.user != "Administrator":
        frappe.throw("Administrator required.", frappe.PermissionError)
    if type(apply) is not bool or (apply and confirm_site != frappe.local.site):
        frappe.throw("Explicit site confirmation required for apply.")
    changes, missing = [], []
    for name, (order, slug, about, audience, benefits) in DEFAULTS.items():
        rows = frappe.db.sql("""SELECT storefront_display_order, storefront_about, storefront_audience, storefront_benefits, storefront_image FROM `tabClub100 Program` WHERE name=%s""" + (" FOR UPDATE" if apply else ""), (name,), as_dict=True)
        if not rows:
            missing.append(name)
            continue
        row = rows[0]
        fields = {k:v for k,v in {"storefront_display_order":order,"storefront_about":about,"storefront_audience":audience,"storefront_benefits":benefits}.items() if not row.get(k)}
        if not row.get("storefront_image"):
            filename = "club100-storefront-" + slug + ".webp"
            image = Path(__file__).parent / "mp4_storefront_images" / (slug + ".webp")
            if apply:
                doc = save_file(filename, image.read_bytes(), "Club100 Program", name, is_private=0)
                if doc.is_private or not doc.file_url.startswith("/files/"):
                    frappe.throw("Expected a public image attachment.")
                fields["storefront_image"] = doc.file_url
            else:
                fields["storefront_image"] = filename
        if fields:
            changes.append({"program":name,"fields":fields})
            if apply:
                frappe.db.set_value("Club100 Program",name,fields)
    if apply:
        frappe.db.commit()
    return {"site":frappe.local.site,"mode":"apply" if apply else "dry-run","changed":len(changes) if apply else 0,"changes":changes,"missing":missing}
