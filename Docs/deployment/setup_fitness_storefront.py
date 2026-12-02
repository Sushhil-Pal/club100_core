"""Import approved fitness storefront assets; execute from Administrator bench console.
Dry run validates content and controller without writing files or saving documents.
"""
def setup_fitness_storefront(asset_dir, commit=False):
    import frappe
    import hashlib
    import json
    from pathlib import Path
    from frappe.utils.file_manager import save_file

    if frappe.local.site != "club100" or frappe.session.user != "Administrator":
        raise RuntimeError("Production site club100 and Administrator required")
    frappe.db.rollback()
    root = Path(asset_dir)
    manifest = json.loads((root / "programme_content.json").read_text(encoding="utf-8"))
    expected = {"Everyday Fitness": "general-fitness", "Weight Management": "weight-management",
                "Active 50+": "active-50", "Sports Fitness": "sports-fitness",
                "Performance Training": "performance-training"}
    fields = ("storefront_category", "storefront_display_order", "storefront_summary",
              "storefront_about", "storefront_audience", "storefront_benefits",
              "reassessment_interval_months")
    rows = manifest["programmes"]
    if manifest["version"] != 1 or len(rows) != 5 or {r["name"]: r["program_code"] for r in rows} != expected:
        raise ValueError("Unexpected fitness manifest")

    def digest(data):
        return hashlib.sha256(data).hexdigest()

    def public_path(url):
        if not url.startswith("/files/") or Path(url).name != url[len("/files/"):]:
            raise ValueError("Unexpected public file URL: " + url)
        return Path(frappe.get_site_path("public", "files", Path(url).name))

    def verify_file(url, checksum):
        path = public_path(url)
        if not path.is_file() or digest(path.read_bytes()) != checksum:
            raise ValueError("Missing or different public file: " + url)
        if not frappe.db.exists("File", {"file_url": url, "is_private": 0}):
            raise ValueError("Public File record missing: " + url)

    prepared = []
    try:
        for row in rows:
            name = row["name"]
            filename = row["image_filename"]
            if Path(filename).name != filename or not filename.endswith(".webp"):
                raise ValueError("Invalid image filename")
            content = (root / "images" / filename).read_bytes()
            checksum = row["image_sha256"]
            if digest(content) != checksum:
                raise ValueError("Image checksum mismatch: " + filename)
            doc = frappe.get_doc("Club100 Program", name)
            if doc.program_code != expected[name] or doc.program_name != row["program_name"] or doc.status != "Active" or not doc.reassessment_included:
                raise ValueError("Unexpected programme configuration: " + name)
            if row["storefront_category"] != "Fitness" or row["reassessment_interval_months"] != 3:
                raise ValueError("Unexpected category or interval: " + name)
            for field in fields:
                value = row[field]
                if doc.get(field) not in (None, "", 0, value):
                    raise ValueError(f"Existing value differs: {name} / {field}; review manually")
            url = doc.storefront_image or "/files/" + filename
            if doc.storefront_image:
                verify_file(url, checksum)
                reuse = True
            else:
                path = public_path(url)
                exists = frappe.db.exists("File", {"file_url": url, "is_private": 0})
                if exists or path.exists():
                    verify_file(url, checksum)
                    reuse = True
                else:
                    reuse = False
            before = {f: doc.get(f) for f in (*fields, "storefront_image")}
            for field in fields:
                doc.set(field, row[field])
            doc.storefront_image = url
            doc.run_method("validate")
            prepared.append((doc, row, content, url, reuse, before))
            print("VALIDATED:", name, "reuse image" if reuse else "upload image")
        if not commit:
            frappe.db.rollback()
            print("PASS: preflight only; no file uploads or document saves")
            return
        for doc, row, content, url, reuse, before in prepared:
            if not reuse:
                file_doc = save_file(row["image_filename"], content, doc.doctype, doc.name, is_private=0)
                url = file_doc.file_url
            verify_file(url, row["image_sha256"])
            doc.storefront_image = url
            if any(doc.get(f) != v for f, v in before.items()):
                doc.save()
                print("UPDATED:", doc.name, url)
            else:
                print("UNCHANGED:", doc.name, url)
        frappe.db.commit()
        print("PASS: five fitness storefront programmes committed")
    except Exception:
        frappe.db.rollback()
        # Physical files may survive rollback depending on Frappe version.
        # Never automatically delete shared files; review orphan assets manually.
        raise
