"""Read-only contract tests using an in-memory document."""
import frappe
from club100_core.api import commercial_snapshot as s
from club100_core.api.program_pricing import resolve

class Fake(dict):
    def __init__(self, **values):
        super().__init__(values); self.flags = {}; self.previous = None
    def is_new(self): return self.previous is None
    def set(self, k, v): self[k] = v
    def get_doc_before_save(self): return self.previous


def run():
    price = resolve("Everyday Fitness", "Self", 1)
    d = Fake(program=price["program"], plan=price["plan"], pricing_model="Online Plan",
             membership_duration_months=1, monthly_equivalent=price["monthly_equivalent"],
             amount_payable=price["amount_payable"])
    s.protect(d)
    s.attach(d, price); s.protect(d)
    raw=d[s.FIELD]; d.previous=dict(d); s.protect(d)
    count=3
    for key,value in [(s.FIELD,""),(s.FIELD,raw+" "),("program","Other"),
                      ("plan","Other"),("membership_duration_months",3),
                      ("monthly_equivalent",1),("amount_payable",1),("is_trial",1),
                      ("pricing_model","Society Batch")]:
        prior=d.get(key); d[key]=value
        try: s.protect(d)
        except frappe.ValidationError: count+=1
        else: raise AssertionError("Accepted mutation: "+key)
        finally: d[key]=prior
    d.previous={};
    try: s.protect(d)
    except frappe.ValidationError: count+=1
    else: raise AssertionError("Accepted legacy retrofit")
    d.previous=None;d.flags.clear()
    try: s.protect(d)
    except frappe.ValidationError: count+=1
    else: raise AssertionError("Accepted direct insertion")
    fresh = Fake(program=price["program"], plan=price["plan"], pricing_model="Online Plan",
                 membership_duration_months=1, monthly_equivalent=price["monthly_equivalent"],
                 amount_payable=price["amount_payable"])
    s.attach_legacy_priced(fresh); s.protect(fresh)
    assert fresh.get("pricing_snapshot_on") and fresh.get(s.FIELD)
    count += 1
    wrong = Fake(program=price["program"], plan=price["plan"], pricing_model="Online Plan",
                 membership_duration_months=1, monthly_equivalent=1, amount_payable=1)
    try: s.attach_legacy_priced(wrong)
    except frappe.ValidationError: count += 1
    else: raise AssertionError("Accepted divergent legacy price")
    assert not wrong.get(s.FIELD)
    # Exercise the actual Frappe document lifecycle, without calling insert/save.
    actual = frappe.new_doc("Club100 Enrollment")
    actual.update(dict(program=price["program"], plan=price["plan"],
                       pricing_model="Online Plan", is_trial=0,
                       membership_duration_months=1,
                       monthly_equivalent=price["monthly_equivalent"],
                       amount_payable=price["amount_payable"]))
    assert actual.is_new(), "Frappe new_doc must be local before insertion"
    s.attach_legacy_priced(actual); s.protect(actual)
    assert actual.get(s.FIELD) and actual.get("pricing_snapshot_on")
    count += 1
    untrusted = frappe.new_doc("Club100 Enrollment")
    untrusted.update(dict(program=price["program"], plan=price["plan"],
                          pricing_model="Online Plan", is_trial=0,
                          membership_duration_months=1,
                          monthly_equivalent=price["monthly_equivalent"],
                          amount_payable=price["amount_payable"]))
    untrusted.set(s.FIELD, actual.get(s.FIELD))
    try: s.protect(untrusted)
    except frappe.ValidationError: count += 1
    else: raise AssertionError("Accepted direct snapshot insertion on real document")
    existing = frappe.get_all("Club100 Enrollment", fields=["name"], limit_page_length=1)
    assert existing, "Existing Enrollment required for lifecycle regression"
    persisted = frappe.get_doc("Club100 Enrollment", existing[0].name)
    assert not persisted.is_new()
    try: s.attach(persisted, price)
    except frappe.ValidationError: count += 1
    else: raise AssertionError("Accepted snapshot attachment on existing document")
    return {"status":"PASS","checks":count,"database_writes":0}
