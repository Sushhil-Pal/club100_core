"""Confidential, enrollment-scoped expert guidance. No public File URLs."""
import base64
import frappe
from frappe.utils import getdate, nowdate, now_datetime, cint
from club100_core.api.member import _get_current_member
from club100_core.api.trainer import _require_trainer

DT = "Club100 Member Guidance"
ATTACHMENT = "Club100 Guidance Attachment"
TYPES = ("Nutrition Plan", "Exercise Guidance", "Lifestyle Guidance", "Other")
VISIBLE = ("Published", "Superseded", "Archived")
FIELDS = ["name", "enrollment", "program", "expert", "title", "guidance_type", "instructions",
          "effective_from", "review_date", "status", "published_on", "supersedes", "superseded_by"]


def _no_store():
    headers = getattr(frappe.local, "response_headers", None)
    if headers is not None:
        headers["Cache-Control"] = "private, no-store"


def deny():
    frappe.throw("Guidance access denied.", frappe.PermissionError)


def _enrollment(enrollment_id, lock=False):
    row = frappe.db.get_value("Club100 Enrollment", enrollment_id,
        ["name", "member", "program", "plan", "cohort", "status", "payment_status", "is_trial", "start_date", "end_date", "training_onboarding_status"], as_dict=True, for_update=lock)
    if not row or row.payment_status != "Paid" or cint(row.is_trial):
        deny()
    return row


def _active(row):
    return (row.status == "Active" and row.training_onboarding_status == "Completed"
            and row.start_date and row.end_date and getdate(row.start_date) <= getdate(nowdate()) <= getdate(row.end_date))


def _enabled(program):
    return bool(cint(frappe.db.get_value("Club100 Program", program, "personalized_guidance_enabled")))


def _trainer_enrollment(enrollment_id, lock=False):
    trainer = _require_trainer()
    row = _enrollment(enrollment_id, lock)
    if not _active(row) or not _enabled(row.program) or not row.cohort:
        deny()
    cohort = frappe.db.get_value("Club100 Cohort", row.cohort,
        ["program", "plan", "primary_trainer", "status"], as_dict=True, for_update=lock)
    if not cohort or cohort.primary_trainer != trainer.name or cohort.program != row.program or cohort.plan != row.plan or cohort.status not in ("Open", "Active"):
        deny()
    return trainer, row


def _member_enrollment(enrollment_id):
    member = _get_current_member()
    row = _enrollment(enrollment_id)
    if row.member != member.name:
        deny()
    return row


def _files(guidance_id):
    rows = frappe.get_all(ATTACHMENT, filters={"guidance": guidance_id},
                          fields=["name", "file_name"], order_by="creation asc", limit_page_length=0)
    return [dict(id=f.name, name=f.file_name) for f in rows]


def _serialize(row):
    result = dict(row)
    result["expert_name"] = frappe.db.get_value("Club100 Trainer", row.expert, "trainer_name") or "Club100 expert"
    result["attachments"] = _files(row.name)
    return result


def _list(filters):
    return frappe.get_all(DT, filters=filters, fields=FIELDS, order_by="published_on desc, creation desc", limit_page_length=0)


@frappe.whitelist(methods=["GET"])
def member_guidance(enrollment_id):
    _no_store()
    member = _get_current_member()
    ref = frappe.db.get_value("Club100 Enrollment", enrollment_id, ["member", "payment_status", "is_trial"], as_dict=True)
    if not ref or ref.member != member.name:
        deny()
    if ref.payment_status != "Paid" or cint(ref.is_trial):
        return {"enabled": False, "guidance": []}
    enrollment = _member_enrollment(enrollment_id)
    # Keep published history accessible across paid renewals of the same program.
    paid_terms = frappe.get_all("Club100 Enrollment", filters={"member": enrollment.member, "program": enrollment.program,
        "payment_status": "Paid", "is_trial": 0}, pluck="name", limit_page_length=0)
    rows = _list({"member": enrollment.member, "program": enrollment.program, "enrollment": ["in", paid_terms], "status": ["in", VISIBLE]}) if paid_terms else []
    return {"enabled": _enabled(enrollment.program), "guidance": [_serialize(r) for r in rows]}


@frappe.whitelist(methods=["GET"])
def trainer_assignments(member_id=None):
    _no_store()
    trainer = _require_trainer()
    cohorts = frappe.get_all("Club100 Cohort", filters={"primary_trainer": trainer.name, "status": ["in", ["Open", "Active"]]}, fields=["name", "program", "plan"], limit_page_length=0)
    by_id = {c.name: c for c in cohorts if _enabled(c.program)}
    if not by_id:
        return []
    filters = {"cohort": ["in", list(by_id)], "status": "Active", "payment_status": "Paid", "is_trial": 0,
               "training_onboarding_status": "Completed", "start_date": ["<=", nowdate()], "end_date": [">=", nowdate()]}
    if member_id:
        filters["member"] = member_id
    rows = frappe.get_all("Club100 Enrollment", filters=filters, fields=["name", "member", "program", "plan", "cohort"], limit_page_length=0)
    return [dict(enrollment=r.name, member=r.member, program=r.program, plan=r.plan,
                 member_name=frappe.db.get_value("Club100 Member", r.member, "full_name") or r.member)
            for r in rows if by_id[r.cohort].program == r.program and by_id[r.cohort].plan == r.plan]


@frappe.whitelist(methods=["GET"])
def trainer_guidance(enrollment_id):
    _no_store()
    trainer, enrollment = _trainer_enrollment(enrollment_id)
    rows = _list({"enrollment": enrollment.name, "member": enrollment.member, "program": enrollment.program})
    return {"guidance": [_serialize(r) for r in rows if r.status in VISIBLE or (r.status == "Draft" and r.expert == trainer.name)]}


def _draft(guidance_id, trainer, enrollment):
    doc = frappe.get_doc(DT, guidance_id, for_update=True)
    if doc.enrollment != enrollment.name or doc.member != enrollment.member or doc.program != enrollment.program or doc.expert != trainer.name or doc.status != "Draft":
        deny()
    return doc


@frappe.whitelist(methods=["POST"])
def save_draft(enrollment_id, title, guidance_type, effective_from, instructions=None, review_date=None, guidance_id=None):
    trainer, enrollment = _trainer_enrollment(enrollment_id, lock=True)
    title = str(title or "").strip()
    instructions = str(instructions or "").strip()
    if not title or len(title) > 140 or guidance_type not in TYPES or len(instructions) > 30000 or not effective_from:
        frappe.throw("Enter a title, guidance type and valid effective date (instructions max 30,000 characters).")
    effective = getdate(effective_from)
    review = getdate(review_date) if review_date else None
    if effective < getdate(enrollment.start_date) or effective > getdate(enrollment.end_date) or (review and review < effective):
        frappe.throw("Effective date must be within this membership; review date cannot precede it.")
    doc = _draft(guidance_id, trainer, enrollment) if guidance_id else frappe.get_doc(dict(doctype=DT,
        member=enrollment.member, enrollment=enrollment.name, program=enrollment.program, expert=trainer.name, status="Draft"))
    doc.update(dict(title=title, guidance_type=guidance_type, instructions=instructions, effective_from=effective, review_date=review))
    doc.save(ignore_permissions=True)
    return {"id": doc.name}


def _upload_type(content):
    if content.startswith(b"%PDF-"):
        return ".pdf"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if content.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    frappe.throw("Only PDF, PNG and JPEG files are supported.")


@frappe.whitelist(methods=["POST"])
def upload_attachment(enrollment_id, guidance_id):
    trainer, enrollment = _trainer_enrollment(enrollment_id, lock=True)
    doc = _draft(guidance_id, trainer, enrollment)
    if len(frappe.db.sql("SELECT name FROM `tabClub100 Guidance Attachment` WHERE guidance=%s FOR UPDATE", (doc.name,))) >= 3:
        frappe.throw("A guidance version can contain at most three attachments.")
    file = frappe.request.files.get("file")
    if not file:
        frappe.throw("Choose a file.")
    content = file.read(5 * 1024 * 1024 + 1)
    if not content or len(content) > 5 * 1024 * 1024:
        frappe.throw("Choose a nonempty file no larger than 5 MB.")
    suffix = _upload_type(content)
    # Store small confidential documents in a restricted DocType, not the
    # generic File store (which also has raw URL and ownership access paths).
    file_doc = frappe.get_doc(dict(doctype=ATTACHMENT, guidance=doc.name,
        file_name="guidance"+suffix, content_base64=base64.b64encode(content).decode("ascii")))
    file_doc.insert(ignore_permissions=True)
    return {"id": file_doc.name}


@frappe.whitelist(methods=["POST"])
def publish(enrollment_id, guidance_id):
    trainer, enrollment = _trainer_enrollment(enrollment_id, lock=True)
    doc = _draft(guidance_id, trainer, enrollment)
    if not (doc.instructions or "").strip() and not frappe.db.sql("SELECT name FROM `tabClub100 Guidance Attachment` WHERE guidance=%s FOR UPDATE", (doc.name,)):
        frappe.throw("Add instructions or an attachment before publishing.")
    if getdate(doc.effective_from) < getdate(enrollment.start_date) or getdate(doc.effective_from) > getdate(enrollment.end_date):
        frappe.throw("Effective date is outside this membership.")
    if getdate(doc.effective_from) > getdate(nowdate()):
        frappe.throw("Future-dated guidance can remain in draft until its effective date.")
    # One current version per guidance type within a term. Serialize via enrollment row lock.
    old = [r[0] for r in frappe.db.sql("SELECT name FROM `tabClub100 Member Guidance` WHERE enrollment=%s AND guidance_type=%s AND status='Published' FOR UPDATE", (enrollment.name, doc.guidance_type))]
    if len(old) > 1:
        frappe.throw("Multiple current versions require administrator review.")
    doc.status = "Published"
    doc.published_on = now_datetime()
    doc.supersedes = old[0] if old else None
    doc.save(ignore_permissions=True)
    if old:
        previous = frappe.get_doc(DT, old[0], for_update=True)
        previous.status = "Superseded"
        previous.superseded_by = doc.name
        previous.save(ignore_permissions=True)
    return {"id": doc.name}


@frappe.whitelist(methods=["POST"])
def archive(enrollment_id, guidance_id):
    _, enrollment = _trainer_enrollment(enrollment_id, lock=True)
    doc = frappe.get_doc(DT, guidance_id, for_update=True)
    if doc.enrollment != enrollment.name or doc.member != enrollment.member or doc.program != enrollment.program or doc.status != "Published":
        deny()
    doc.status = "Archived"
    doc.save(ignore_permissions=True)
    return {"id": doc.name}


@frappe.whitelist(methods=["GET"])
def download_attachment(guidance_id, file_id, audience="member"):
    doc = frappe.get_doc(DT, guidance_id)
    if audience == "member":
        enrollment = _member_enrollment(doc.enrollment)
        if doc.status not in VISIBLE or enrollment.member != doc.member or enrollment.program != doc.program:
            deny()
    elif audience == "trainer":
        trainer, enrollment = _trainer_enrollment(doc.enrollment)
        if enrollment.member != doc.member or enrollment.program != doc.program or not (doc.status in VISIBLE or (doc.status == "Draft" and doc.expert == trainer.name)):
            deny()
    else:
        deny()
    file_doc = frappe.get_doc(ATTACHMENT, file_id)
    if file_doc.guidance != doc.name or file_doc.file_name not in ("guidance.pdf", "guidance.png", "guidance.jpg"):
        deny()
    content = base64.b64decode(file_doc.content_base64, validate=True)
    headers = getattr(frappe.local, "response_headers", None)
    if headers is not None:
        headers["Cache-Control"] = "private, no-store"
        headers["X-Content-Type-Options"] = "nosniff"
    frappe.local.response.update(dict(type="download", filename=file_doc.file_name,
        filecontent=content, content_type="application/octet-stream", display_content_as="attachment"))
