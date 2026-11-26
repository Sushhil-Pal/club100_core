"""Preserve existing names; replace member-only uniqueness after model sync."""
import frappe

TABLE = "`tabClub100 Member Training Journey`"
KEY = "mp1_member_program_track"


def preflight():
    invalid = frappe.db.sql(f"""SELECT COUNT(*) FROM {TABLE}
        WHERE COALESCE(member,'')='' OR COALESCE(program,'')='' OR COALESCE(track,'')=''""")[0][0]
    duplicates = frappe.db.sql(f"""SELECT COUNT(*) FROM (SELECT member, program, track FROM {TABLE}
        GROUP BY member, program, track HAVING COUNT(*)>1) d""")[0][0]
    mismatch = frappe.db.sql(f"""SELECT COUNT(*) FROM {TABLE} j
        LEFT JOIN `tabClub100 Program Curriculum` c ON c.name=j.curriculum
        LEFT JOIN `tabClub100 Enrollment` e ON e.name=j.last_enrollment
        WHERE c.name IS NULL OR NOT (c.program <=> j.program AND c.track <=> j.track AND c.level_code <=> j.level_code)
        OR (COALESCE(j.last_enrollment,'')<>'' AND (e.name IS NULL OR NOT (e.program <=> j.program AND e.member <=> j.member)))""")[0][0]
    orphans = frappe.db.sql(f"""SELECT COUNT(*) FROM `tabClub100 Training Level Change` c
        LEFT JOIN {TABLE} j ON j.name=c.journey WHERE j.name IS NULL OR NOT (c.member <=> j.member)""")[0][0]
    if any((invalid, duplicates, mismatch, orphans)):
        frappe.throw(f"MP-1 preflight failed: invalid={invalid}, duplicate={duplicates}, mismatched={mismatch}, history={orphans}")
    return {"invalid": invalid, "duplicates": duplicates, "mismatch": mismatch, "orphans": orphans,
            "journeys": frappe.db.sql(f"SELECT COUNT(*) FROM {TABLE}")[0][0]}


def indexes():
    result = {}
    for row in frappe.db.sql(f"SHOW INDEX FROM {TABLE}", as_dict=True):
        result.setdefault(row.Key_name, []).append((int(row.Seq_in_index), row.Column_name, int(row.Non_unique), row.Sub_part))
    return {k: sorted(v) for k, v in result.items()}


def execute():
    preflight()
    ix = indexes()
    target = [(1, "member", 0, None), (2, "program", 0, None), (3, "track", 0, None)]
    if KEY in ix and ix[KEY] != target:
        frappe.throw("Unexpected MP-1 index definition")
    clauses = []
    if KEY not in ix:
        clauses.append(f"ADD UNIQUE INDEX `{KEY}` (`member`, `program`, `track`)")
    for key, spec in ix.items():
        if spec == [(1, "member", 0, None)]:
            if key != "member":
                frappe.throw("Unexpected unique Member index; inspect before migration")
            clauses.append("DROP INDEX `member`")
    if clauses:
        frappe.db.sql(f"ALTER TABLE {TABLE} " + ", ".join(clauses))
    verify()


def verify():
    result = preflight()
    ix = indexes()
    target = [(1, "member", 0, None), (2, "program", 0, None), (3, "track", 0, None)]
    if ix.get(KEY) != target or any(v == [(1, "member", 0, None)] for v in ix.values()):
        frappe.throw("MP-1 unique index verification failed")
    result["status"] = "PASS"
    return result
