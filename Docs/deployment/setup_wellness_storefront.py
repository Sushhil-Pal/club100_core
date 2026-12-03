"""Stage approved wellness content without enabling sales or publication."""
def setup_wellness_storefront(asset_dir, commit=False):
    import frappe
    import json
    import hashlib
    from pathlib import Path
    from frappe.utils.file_manager import save_file

    if frappe.local.site not in ("club100", "club100.local") or frappe.session.user != "Administrator":
        raise RuntimeError("Club100 site and Administrator required")
    frappe.db.rollback()
    root = Path(asset_dir)
    manifest = json.loads((root / "programme_content.json").read_text(encoding="utf-8"))
    expected = {"Face Yoga & Natural Rejuvenation": "FACE-YOGA", "Personalized Diet & Nutrition": "DIET-NUTRITION"}
    rows = manifest["programmes"]
    if manifest["version"] != 1 or len(rows) != 2 or {r["name"]: r["program_code"] for r in rows} != expected:
        raise ValueError("Unexpected wellness manifest")
    fields = ("program_name", "program_code", "program_delivery_model", "audience", "delivery_mode", "description", "duration_weeks", "default_cohort_capacity", "sessions_per_week", "session_duration_minutes", "assessment_included", "reassessment_included", "reassessment_interval_months", "personalized_guidance_enabled", "payment_required", "standard_price", "status", "publish_to_app", "storefront_category", "storefront_display_order", "storefront_summary", "storefront_about", "storefront_audience", "storefront_benefits")
    def verify_image(url, digest):
        if not url.startswith("/files/") or Path(url).name != url[len("/files/"):]:
            raise ValueError("Invalid public image URL: " + url)
        path = Path(frappe.get_site_path("public", "files", Path(url).name))
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Image mismatch: " + url)
    prepared = []
    try:
        for row in rows:
            name = row["name"]
            if row["program_name"] != name or row["status"] != "Draft" or row["publish_to_app"] != 0:
                raise ValueError("Manifest must stage unpublished drafts")
            filename = row["image_filename"]
            if Path(filename).name != filename or not filename.endswith(".webp"):
                raise ValueError("Invalid image filename")
            content = (root / "images" / filename).read_bytes()
            if hashlib.sha256(content).hexdigest() != row["image_sha256"]:
                raise ValueError("Manifest image mismatch: " + filename)
            by_code = frappe.db.get_value("Club100 Program", {"program_code": row["program_code"]}, "name")
            exists = frappe.db.exists("Club100 Program", name)
            if (by_code and by_code != name) or (exists and by_code != name):
                raise ValueError("Program identity conflict: " + name)
            if exists:
                doc = frappe.get_doc("Club100 Program", name)
                for field in fields:
                    actual, desired = doc.get(field), row[field]
                    if actual != desired and not (actual in (None, "") and desired in (None, "")):
                        raise ValueError("Existing programme differs; no overwrite: " + name + "." + field)
                verify_image(doc.storefront_image or "", row["image_sha256"])
                print("VALIDATED existing:", name)
            else:
                doc = frappe.get_doc({"doctype": "Club100 Program", **{f: row[f] for f in fields}})
                doc.run_method("validate")
                print("VALIDATED new draft:", name)
            prepared.append((row, doc, content, exists))
        if not commit:
            frappe.db.rollback()
            print("PASS: preflight only; no file uploads or document saves")
            return
        for row, doc, content, exists in prepared:
            if exists:
                print("UNCHANGED:", doc.name)
                continue
            doc.insert()
            attachment = save_file(row["image_filename"], content, doc.doctype, doc.name, is_private=0)
            verify_image(attachment.file_url, row["image_sha256"])
            doc.storefront_image = attachment.file_url
            doc.save()
            print("CREATED DRAFT:", doc.name, doc.storefront_image)
        frappe.db.commit()
        print("PASS: two unpublished wellness programmes committed")
    except Exception:
        frappe.db.rollback()
        # Physical files may survive rollback; inspect rather than delete shared assets.
        raise
