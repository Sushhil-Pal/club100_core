"""Authenticated Explore read model. Existing catalogue and checkout own eligibility."""
from pathlib import PurePosixPath
from frappe.utils import cint
from urllib.parse import unquote, urlsplit
import frappe
from club100_core.api.program_catalogue import member_catalogue

CATEGORIES = ("Fitness", "Wellness", "Women Care", "Other")


def _public_image(value):
    if not isinstance(value, str) or not value.startswith("/files/"):
        return None
    try:
        parsed = urlsplit(value)
        path = unquote(parsed.path)
    except ValueError:
        return None
    if (parsed.scheme or parsed.netloc or parsed.query or parsed.fragment
            or not path.startswith("/files/") or "\\" in path or "%" in path
            or any(ord(c) < 32 or ord(c) == 127 for c in path)
            or any(part in (".", "..") for part in path.split("/"))
            or PurePosixPath(path).suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif")):
        return None
    return value if frappe.db.exists("File", {"file_url": value, "is_private": 0}) else None


def _build(catalogue):
    programs = {}
    plans = {}
    for offering in catalogue["offerings"]:
        # Unpublished renewal-only offerings remain in the existing renewal flow,
        # but their marketing content must not be exposed in discovery.
        if not offering["published"]:
            continue
        identity = offering["program"]
        key = identity["id"]
        if key not in programs:
            doc = frappe.get_doc("Club100 Program", key)
            category = doc.get("storefront_category")
            programs[key] = {
                **identity,
                "category": category if category in CATEGORIES else "Other",
                "summary": str(doc.get("storefront_summary") or "").strip(),
                "imageUrl": _public_image(doc.get("storefront_image")),
                "benefits": [line.strip() for line in str(doc.get("storefront_benefits") or "").splitlines() if line.strip()],
                "about": str(doc.get("storefront_about") or "").strip(),
                "audience": str(doc.get("storefront_audience") or "").strip(),
                "displayOrder": cint(doc.get("storefront_display_order")),
                "offerings": [],
            }
        plan_id = offering["plan"]["id"]
        if plan_id not in plans:
            plan = frappe.get_doc("Club100 Plan", plan_id)
            benefits = []
            if plan.get("delivery_type") == "Recorded":
                benefits.append("Guided recorded workouts")
                if cint(plan.get("self_workouts_per_week")) > 0:
                    benefits.append(f"{cint(plan.get('self_workouts_per_week'))} workouts per week")
            elif plan.get("delivery_type") == "Live Online":
                benefits.append("Live online training")
                if cint(plan.get("max_session_capacity")) > 0:
                    benefits.append(f"Up to {cint(plan.get('max_session_capacity'))} members per session")
            if cint(plan.get("enhanced_progress_review")):
                benefits.append("Enhanced progress review")
            plans[plan_id] = {"planDescription": str(plan.get("short_description") or "").strip(), "planBenefits": benefits}
        programs[key]["offerings"].append({**offering, **plans[plan_id]})
    return {"version": 1, "currency": "INR", "programs": sorted(programs.values(), key=lambda p: (p["displayOrder"] if p["displayOrder"] > 0 else 1000000, p["name"].casefold(), p["id"]))}


@frappe.whitelist(methods=["GET"])
def member_storefront():
    # This endpoint has no member argument and uses the existing authenticated catalogue.
    return _build(member_catalogue())
