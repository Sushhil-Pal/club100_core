"""Consolidated MP-2H9B regression; mock writes unless explicit local expiry apply."""
from unittest.mock import Mock, patch
import frappe
from frappe.utils import add_days, getdate, nowdate, now_datetime, add_to_date
from club100_core.api import membership_lifecycle as lifecycle, commerce_checkout as checkout
from club100_core.society import enrollment as society


def _regression():
    today = getdate(nowdate())
    yesterday = add_days(today, -1)
    tomorrow = add_days(today, 1)
    checks = []
    def check(condition, label):
        if not condition:
            raise AssertionError(label)
        checks.append(label)
    def row(**kwargs):
        base = dict(name="TEST", member="TEST-MEMBER", status="Active", payment_status="Paid",
                    end_date=yesterday, is_trial=0, trial_status=None, converted_enrollment=None,
                    pricing_model="Society Batch", creation=now_datetime())
        base.update(kwargs)
        return frappe._dict(base)
    check(lifecycle.expiry_fields(row(), today) == {"status":"Completed"}, "expired paid membership")
    check(lifecycle.expiry_fields(row(end_date=today), today) == {}, "inclusive end date")
    check(lifecycle.expiry_fields(row(end_date=tomorrow), today) == {}, "future expiry")
    check(lifecycle.expiry_fields(row(end_date=None), today) == {}, "missing validity untouched")
    check(lifecycle.expiry_fields(row(status="Scheduled"), today) == {}, "scheduled untouched")
    check(lifecycle.expiry_fields(row(status="On Hold"), today) == {}, "hold policy unchanged")
    check(lifecycle.expiry_fields(row(status="Cancelled"), today) == {}, "cancelled untouched")
    check(lifecycle.expiry_fields(row(status="Completed"), today) == {}, "already completed untouched")
    check(lifecycle.expiry_fields(row(payment_status="Refunded"), today) == {}, "refunded untouched")
    check(lifecycle.expiry_fields(row(is_trial=1,payment_status="Not Required",trial_status="Active"),today)
          == {"status":"Completed","trial_status":"Expired"}, "unconverted trial expiry")
    check(lifecycle.expiry_fields(row(is_trial=1,payment_status="Not Required",trial_status="Converted",
          converted_enrollment="PAID"),today) == {"status":"Completed"}, "converted trial preserved")
    with patch.object(frappe,"get_all",return_value=[row()]), \
         patch.object(frappe.db,"sql",side_effect=[[('TEST-MEMBER',)],[row()]]), \
         patch.object(frappe.db,"set_value") as write:
        result = lifecycle.expire_due_memberships()
        check(result["completed"] == 1, "locked expiry processed")
        write.assert_called_once_with("Club100 Enrollment","TEST",{"status":"Completed"})
        checks.append("expiry writes only lifecycle metadata")
    with patch.object(frappe,"get_all",return_value=[row()]), \
         patch.object(frappe.db,"sql",side_effect=[[('TEST-MEMBER',)],[row(status="Completed")]]), \
         patch.object(frappe.db,"set_value") as write:
        check(lifecycle.expire_due_memberships()["completed"] == 0 and not write.called,
              "locked recheck prevents repeat writes")
    # Both invitation and Enrollment controller share this function.
    seats = [row(name="expired"), row(name="today",end_date=today),
             row(name="future",end_date=tomorrow), row(name="unknown",end_date=None),
             row(name="hold",status="On Hold"), row(name="scheduled",status="Scheduled"),
             row(name="pending",status="Registered",payment_status="Pending"),
             row(name="stale",status="Registered",payment_status="Pending",creation=add_to_date(now_datetime(),minutes=-31)),
             row(name="paid",status="Registered",payment_status="Paid")]
    with patch.object(frappe,"get_all",return_value=seats):
        check(society.count_occupied_society_seats("TEST") == 7, "date-aware Society occupancy")
        check(society.count_occupied_society_seats("TEST",exclude_enrollment="today") == 6,
              "exclude current Enrollment")
    # Drive the actual scheduled activation routine with a simulated date,
    # mocked database, and mock save. Never change the machine/site clock.
    def activation(as_of, onboarding="Completed", session=True, plan="Group", source="PWA Commerce"):
        doc = row(name="DUE",status="Scheduled",start_date=tomorrow,end_date=add_days(tomorrow,30),
                  plan=plan,program="Sports Fitness",website_source=source,
                  pricing_model="Online Plan",training_onboarding_status=onboarding,cohort="TEST-COHORT",
                  commercial_snapshot_json="{}",sales_invoice="TEST-INVOICE",save=Mock())
        def lookup(dt,key,field,**kwargs):
            if dt == "Club100 Enrollment": return doc.member
            if dt == "Club100 Plan": return "self" if plan == "Self" else "group"
            if dt == "Club100 Membership Accounting": return frappe._dict(status="Posted",sales_invoice="TEST-INVOICE")
            if dt == "Sales Invoice": return 1 if field == "docstatus" else 0
            raise AssertionError(dt)
        with patch.object(checkout,"nowdate",return_value=str(as_of)), \
             patch.object(frappe,"get_all",side_effect=lambda *a,**k: [] if k.get("filters",{}).get("status")=="Active" else [doc.name]), \
             patch.object(frappe.db,"get_value",side_effect=lookup), patch.object(frappe.db,"sql"), \
             patch.object(frappe.db,"exists",return_value=session), patch.object(frappe,"get_doc",return_value=doc):
            result = checkout.activate_due_memberships()
        return result,doc
    result,doc = activation(today)
    check(result["processed"] == 0 and doc.status == "Scheduled" and not doc.save.called,"no premature activation")
    result,doc = activation(tomorrow,onboarding="Pending")
    check(result["processed"] == 0 and not doc.save.called,"pending onboarding blocks activation")
    result,doc = activation(tomorrow,session=False)
    check(result["processed"] == 0 and not doc.save.called,"missing session blocks activation")
    result,doc = activation(tomorrow)
    check(result["processed"] == 1 and doc.status == "Active" and doc.save.call_count == 1,"trainer term activates on due date")
    check(doc.start_date == tomorrow and doc.end_date == add_days(tomorrow,30),"validity preserved")
    result,doc = activation(tomorrow,source="Website")
    check(result["processed"] == 1 and doc.status == "Active","verified Website trainer activation")
    result,doc = activation(tomorrow,plan="Self")
    check(result["processed"] == 1 and doc.status == "Active","due Self renewal activates")
    return checks


def run(apply=False, confirm_site=None):
    checks = _regression()
    result = {"status":"PASS","mocked_checks":len(checks),"checks":checks,"database_writes":0}
    if not apply:
        return result
    if apply is not True or frappe.local.site != "club100.local" or confirm_site != "club100.local" or frappe.session.user != "Administrator":
        raise ValueError("Explicit Administrator confirmation of club100.local required")
    today = getdate(nowdate())
    filters = {"status":"Active","payment_status":["in",["Paid","Not Required"]],"end_date":["<",today]}
    protected = ["member","program","plan","cohort","payment_status","start_date","end_date",
                 "amount_payable","wallet_applied_amount","gateway_due_amount","sales_invoice","commercial_snapshot_json",
                 "is_trial","converted_enrollment","training_onboarding_status"]
    before = frappe.get_all("Club100 Enrollment",filters=filters,fields=["name","trial_status"]+protected)
    cohort = "Viva Morning Test"
    capacity = frappe.db.get_value("Club100 Cohort",cohort,["capacity","pricing_member_count","pricing_tier","monthly_price_per_member"],as_dict=True)
    occupied_before = society.count_occupied_society_seats(cohort) if capacity else None
    try:
        applied = lifecycle.expire_due_memberships()
        assert set(applied["completed_ids"]) == {r.name for r in before}, "Expiry candidate changed or requires manual review; rolling back"
        for old in before:
            new = frappe.db.get_value("Club100 Enrollment",old.name,["status","trial_status"]+protected,as_dict=True)
            assert new.status == "Completed", old.name
            assert all(new[k] == old[k] for k in protected), "Protected fields changed: " + old.name
            expected = "Expired" if old.is_trial and old.trial_status != "Converted" and not old.converted_enrollment else old.trial_status
            assert new.trial_status == expected, "Trial status mismatch: " + old.name
        repeated = lifecycle.expire_due_memberships()
        assert repeated["completed"] == 0 and repeated["checked"] == 0, "Expiry not idempotent"
        assert frappe.db.count("Club100 Enrollment",filters) == 0, "Eligible expired Active memberships remain"
        occupied_after = society.count_occupied_society_seats(cohort) if capacity else None
        if capacity:
            assert occupied_before == occupied_after, "Date-aware seat count changed after status correction"
            assert frappe.db.get_value("Club100 Cohort",cohort,list(capacity.keys()),as_dict=True) == capacity, "Cohort pricing changed"
        # Confirm real future-paid UAT remains untouched, if present.
        future = frappe.db.get_value("Club100 Enrollment","C100-ENR-00289",["status","payment_status","start_date","end_date"],as_dict=True)
        if future and future.start_date and getdate(future.start_date)>today:
            assert future.status == "Scheduled" and future.payment_status == "Paid", "Future UAT not Scheduled/Paid"
        frappe.db.commit()
    except Exception:
        frappe.db.rollback()
        raise
    result.update(database_writes=applied["completed"],expiry=applied,repeat_completed=repeated["completed"],
                  society_occupied=occupied_after,society_available=(min(capacity.capacity,capacity.pricing_member_count)-occupied_after if capacity else None),
                  future_uat=future,protected_fields_unchanged=True)
    return result
