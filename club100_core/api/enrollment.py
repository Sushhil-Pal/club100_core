import hashlib
import hmac
import json
import re
from decimal import Decimal, ROUND_HALF_UP

import frappe
import requests
from frappe.utils import add_days, add_months, add_to_date, cint, getdate, now_datetime, nowdate


PROGRAMS = {
    "general-fitness": "Everyday Fitness",
    "weight-management": "Weight Management",
    "active-50": "Active 50+",
    "sports-fitness": "Sports Fitness",
    "performance-training": "Performance Training",
}


PLANS = {
    "self": {
        "name": "Self",
        "delivery_type": "Recorded",
        "max_session_capacity": 0,
        "coach_led": 0,
        "enhanced_progress_review": 0,
        "assessment_mode": "Self Assessment",
        "short_description": (
            "Scheduled guided Club100 workouts for members who prefer "
            "to train independently."
        ),
        "workout_access_after_minutes": 60,
        "display_order": 10,
    },
    "group": {
        "name": "Group",
        "delivery_type": "Live Online",
        "max_session_capacity": 25,
        "coach_led": 1,
        "enhanced_progress_review": 0,
        "assessment_mode": "Trainer Led",
        "short_description": (
            "Live coached sessions with a maximum of 25 members."
        ),
        "display_order": 20,
    },
    "group-plus": {
        "name": "Group Plus",
        "delivery_type": "Live Online",
        "max_session_capacity": 15,
        "coach_led": 1,
        "enhanced_progress_review": 0,
        "assessment_mode": "Trainer Led",
        "short_description": (
            "Live coached sessions with a maximum of 15 members "
            "for more coach interaction."
        ),
        "display_order": 30,
    },
    "focus": {
        "name": "Focus",
        "delivery_type": "Live Online",
        "max_session_capacity": 10,
        "coach_led": 1,
        "enhanced_progress_review": 0,
        "assessment_mode": "Trainer Led",
        "short_description": (
            "Live coached sessions with a maximum of 10 members "
            "for higher individual attention and feedback."
        ),
        "display_order": 40,
    },
    "coach": {
        "name": "Coach",
        "delivery_type": "Live Online",
        "max_session_capacity": 5,
        "coach_led": 1,
        "enhanced_progress_review": 1,
        "assessment_mode": "Trainer Led",
        "short_description": (
            "Live coached sessions with a maximum of 5 members, "
            "plus closer progress monitoring and coach feedback."
        ),
        "display_order": 50,
    },
}


# Final Club100 online plan pricing.
#
# Values are the effective monthly rate for each membership duration.
# The payable amount is calculated server-side as:
# monthly rate x membership duration.
#
# ERP remains the authoritative source of pricing.
PRICING = {
    "self": {
        1: 799,
        3: 699,
        6: 599,
        12: 499,
    },
    "group": {
        1: 1299,
        3: 1099,
        6: 999,
        12: 899,
    },
    "group-plus": {
        1: 1799,
        3: 1599,
        6: 1399,
        12: 1199,
    },
    "focus": {
        1: 2499,
        3: 2299,
        6: 2099,
        12: 1899,
    },
    "coach": {
        1: 3499,
        3: 3299,
        6: 3099,
        12: 2899,
    },
}


RAZORPAY_API_BASE = "https://api.razorpay.com/v1"


def seed_website_programs():
    """
    Create/update the five website program masters.

    Safe to run multiple times.
    """

    results = []

    for program_code, program_name in PROGRAMS.items():
        existing = frappe.db.get_value(
            "Club100 Program",
            {"program_code": program_code},
            "name",
        )

        if existing:
            doc = frappe.get_doc(
                "Club100 Program",
                existing,
            )
            action = "updated"
        else:
            doc = frappe.new_doc(
                "Club100 Program"
            )
            action = "created"

        doc.program_name = program_name
        doc.program_code = program_code

        doc.delivery_mode = "Online"
        doc.audience = "Individual"

        # Club100's current weekly training structure.
        doc.sessions_per_week = 4
        doc.session_duration_minutes = 60
        doc.default_cohort_capacity = 25

        doc.assessment_included = 1
        doc.reassessment_included = 1
        doc.reassessment_interval_months = 3
        doc.payment_required = 1

        doc.publish_to_app = 1
        doc.status = "Active"

        doc.save(
            ignore_permissions=True
        )

        results.append({
            "program_code": program_code,
            "program": doc.name,
            "action": action,
        })

    frappe.db.commit()

    return results



def seed_website_plans():
    """
    Create/update the five Club100 online Plan masters.

    Safe to run multiple times.

    This creates the product/operational definitions only.
    Pricing remains controlled separately by PRICING.
    """

    results = []

    for plan_code, config in PLANS.items():
        existing = frappe.db.get_value(
            "Club100 Plan",
            {
                "plan_code": plan_code,
            },
            "name",
        )

        if existing:
            doc = frappe.get_doc(
                "Club100 Plan",
                existing,
            )
            action = "updated"
        else:
            doc = frappe.new_doc(
                "Club100 Plan"
            )
            action = "created"

        doc.plan_name = config["name"]
        doc.plan_code = plan_code
        doc.delivery_type = (
            config["delivery_type"]
        )
        doc.max_session_capacity = (
            config["max_session_capacity"]
        )
        doc.coach_led = (
            config["coach_led"]
        )
        doc.enhanced_progress_review = (
            config["enhanced_progress_review"]
        )
        doc.assessment_mode = (
            config["assessment_mode"]
        )
        doc.workout_access_after_minutes = (
            config.get(
                "workout_access_after_minutes",
                0,
            )
        )
        doc.short_description = (
            config["short_description"]
        )
        doc.display_order = (
            config["display_order"]
        )
        doc.publish_to_website = 1
        doc.status = "Active"

        doc.save(
            ignore_permissions=True
        )

        results.append({
            "plan_code": plan_code,
            "plan": doc.name,
            "action": action,
            "max_session_capacity":
                doc.max_session_capacity,
            "assessment_mode":
                doc.assessment_mode,
            "workout_access_after_minutes":
                doc.workout_access_after_minutes,
        })

    frappe.db.commit()

    return results


def _get_plan(plan_code):
    plan_code = str(
        plan_code or ""
    ).strip().lower()

    if plan_code not in PLANS:
        frappe.throw(
            "Invalid Club100 plan."
        )

    plan = frappe.db.get_value(
        "Club100 Plan",
        {
            "plan_code": plan_code,
            "status": "Active",
        },
        [
            "name",
            "plan_name",
            "plan_code",
            "delivery_type",
            "max_session_capacity",
            "coach_led",
            "enhanced_progress_review",
        ],
        as_dict=True,
    )

    if not plan:
        frappe.throw(
            "The selected Club100 plan is not currently available."
        )

    return plan


def _clean_mobile(value):
    value = str(value or "").strip()

    normalized = re.sub(
        r"\D",
        "",
        value,
    )

    if (
        len(normalized) < 7
        or len(normalized) > 15
    ):
        frappe.throw(
            "Please enter a valid mobile number."
        )

    return normalized


def _clean_email(value):
    value = str(value or "").strip().lower()

    if not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        value,
    ):
        frappe.throw(
            "Please enter a valid email address."
        )

    return value


def _get_program(program_code):
    program_code = str(program_code or "").strip()

    if not program_code:
        frappe.throw(
            "Invalid Club100 program."
        )

    program = frappe.db.get_value(
        "Club100 Program",
        {
            "program_code": program_code,
            "status": "Active",
        },
        [
            "name",
            "program_name",
        ],
        as_dict=True,
    )

    if not program:
        frappe.throw(
            "The selected Club100 program is not currently available."
        )

    return program


def _get_price(plan_key, duration_months):
    plan_key = str(
        plan_key or ""
    ).strip().lower()

    if plan_key not in PLANS:
        frappe.throw(
            "Invalid Club100 plan."
        )

    if plan_key not in PRICING:
        frappe.throw(
            "Pricing for the selected Club100 plan is not yet available."
        )

    duration_months = cint(
        duration_months
    )

    if duration_months not in (
        1,
        3,
        6,
        12,
    ):
        frappe.throw(
            "Invalid membership duration."
        )

    monthly_equivalent = (
        PRICING[plan_key][
            duration_months
        ]
    )

    amount_payable = (
        monthly_equivalent
        * duration_months
    )

    return {
        "plan_code": plan_key,
        "duration_months": duration_months,
        "monthly_equivalent": monthly_equivalent,
        "amount_payable": amount_payable,
    }


def _get_razorpay_config():
    key_id = str(
        frappe.conf.get("razorpay_key_id") or ""
    ).strip()

    key_secret = str(
        frappe.conf.get("razorpay_key_secret") or ""
    ).strip()

    mode = str(
        frappe.conf.get("razorpay_mode") or "test"
    ).strip().lower()

    if not key_id or not key_secret:
        frappe.throw(
            "Razorpay API credentials are not configured."
        )

    if mode not in ("test", "live"):
        frappe.throw(
            "Invalid Razorpay mode configuration."
        )

    expected_prefix = (
        "rzp_test_"
        if mode == "test"
        else "rzp_live_"
    )

    if not key_id.startswith(expected_prefix):
        frappe.throw(
            f"Razorpay Key ID does not match configured {mode} mode."
        )

    return {
        "key_id": key_id,
        "key_secret": key_secret,
        "mode": mode,
    }


def _get_razorpay_webhook_secret():
    secret = str(
        frappe.conf.get(
            "razorpay_webhook_secret"
        )
        or ""
    ).strip()

    if not secret:
        frappe.throw(
            "Razorpay webhook secret is not configured."
        )

    return secret


def _rupees_to_paise(amount):
    value = Decimal(
        str(amount or 0)
    )

    if value <= 0:
        frappe.throw(
            "Enrollment amount must be greater than zero."
        )

    paise = (
        value * Decimal("100")
    ).quantize(
        Decimal("1"),
        rounding=ROUND_HALF_UP,
    )

    return int(paise)


def _razorpay_error_message(response):
    try:
        payload = response.json()
    except ValueError:
        return (
            "Razorpay returned an invalid response."
        )

    error = payload.get("error") or {}

    return (
        error.get("description")
        or error.get("reason")
        or error.get("code")
        or "Unable to create Razorpay order."
    )


def _split_member_name(full_name):
    full_name = str(
        full_name or ""
    ).strip()

    if not full_name:
        return "Member", ""

    parts = full_name.split(
        None,
        1,
    )

    first_name = parts[0]

    last_name = (
        parts[1]
        if len(parts) > 1
        else ""
    )

    return first_name, last_name


def _ensure_member_for_paid_enrollment(
    enrollment,
):
    """
    Create or reuse the Club100 Member that represents a paid enrollment.

    No Frappe User is created here. The existing Club100 app account flow
    remains responsible for User creation/linking.
    """

    mobile = _clean_mobile(
        enrollment.mobile
    )

    email = _clean_email(
        enrollment.email
    )

    member_name = frappe.db.get_value(
        "Club100 Member",
        {
            "mobile": mobile,
        },
        "name",
    )

    first_name, last_name = (
        _split_member_name(
            enrollment.full_name
        )
    )

    is_society = (
        getattr(
            enrollment,
            "pricing_model",
            "",
        )
        == "Society Batch"
    )

    desired_member_type = (
        "Society"
        if (
            is_society
            and enrollment.organization
        )
        else "Individual"
    )

    if member_name:
        member = frappe.get_doc(
            "Club100 Member",
            member_name,
        )

        if member.status == "Suspended":
            frappe.throw(
                "This Club100 member is suspended. "
                "Please contact Club100 support."
            )

        member.status = "Active"

        if not member.user:
            member.app_access_status = (
                "First Time"
            )

        if not member.onboarding_status:
            member.onboarding_status = (
                "Not Started"
            )

        if not member.first_name:
            member.first_name = first_name

        if (
            not member.last_name
            and last_name
        ):
            member.last_name = last_name

        if not member.email:
            member.email = email

        if (
            is_society
            and enrollment.organization
        ):
            member.member_type = "Society"
            member.organization = (
                enrollment.organization
            )
        elif not member.member_type:
            member.member_type = (
                desired_member_type
            )

        if not member.current_fitness_level:
            member.current_fitness_level = (
                "Beginner"
            )

        if not member.joining_date:
            member.joining_date = (
                nowdate()
            )

        member.save(
            ignore_permissions=True
        )

        return member

    member_values = {
        "doctype": "Club100 Member",

        "first_name": first_name,
        "last_name": last_name,

        "mobile": mobile,
        "email": email,

        "member_type":
            desired_member_type,

        "current_fitness_level":
            "Beginner",

        "joining_date":
            nowdate(),

        "status":
            "Active",

        "app_access_status":
            "First Time",

        "onboarding_status":
            "Not Started",
    }

    if (
        is_society
        and enrollment.organization
    ):
        member_values["organization"] = (
            enrollment.organization
        )

    member = frappe.get_doc(
        member_values
    )

    member.insert(
        ignore_permissions=True
    )

    return member


def _link_converted_self_trial(enrollment):
    """Record successful Self trial conversion without ending trial access."""
    trial_name = getattr(enrollment, "origin_trial_enrollment", None)
    if not trial_name or enrollment.website_source != "PWA Commerce":
        return

    if enrollment.payment_status != "Paid":
        frappe.throw("Trial conversion requires verified payment.")

    # Serialize conversion bookkeeping for the same trial.
    frappe.db.sql(
        "SELECT name FROM `tabClub100 Enrollment` WHERE name=%s FOR UPDATE",
        trial_name,
    )

    trial = frappe.db.get_value(
        "Club100 Enrollment",
        trial_name,
        [
            "name", "member", "program", "plan", "is_trial",
            "end_date", "converted_enrollment",
        ],
        as_dict=True,
    )

    if not trial or not trial.is_trial:
        frappe.throw("Original Self trial was not found.")

    if (
        trial.member != enrollment.member
        or trial.program != enrollment.program
        or trial.plan != enrollment.plan
    ):
        frappe.throw("Paid enrollment does not match the original Self trial.")

    if not trial.end_date or not enrollment.start_date:
        frappe.throw("Trial conversion requires membership dates.")

    if getdate(enrollment.start_date) <= getdate(trial.end_date):
        frappe.throw("Paid membership must not overlap the Self trial.")

    if (
        trial.converted_enrollment
        and trial.converted_enrollment != enrollment.name
    ):
        frappe.throw("This Self trial is linked to another paid enrollment.")

    frappe.db.set_value(
        "Club100 Enrollment",
        trial_name,
        {
            "trial_status": "Converted",
            "converted_enrollment": enrollment.name,
        },
        update_modified=False,
    )


def _finalize_paid_enrollment_doc(
    enrollment,
    issue_registration_token=False,
    website_verified=False,
):
    """
    Finalize membership after verified payment.

    Safe to call repeatedly.
    """

    if enrollment.payment_status != "Paid":
        frappe.throw(
            "Only paid enrollments can be activated."
        )

    from club100_core.wallet.checkout import require_settled_before_finalization
    require_settled_before_finalization(enrollment)

    duration_months = cint(
        enrollment.membership_duration_months
    )

    if duration_months not in (
        1,
        3,
        6,
        12,
    ):
        frappe.throw(
            "Invalid membership duration."
        )

    # Website replays must not change historical validity or create accounting.
    if (enrollment.website_source == 'Website' and enrollment.pricing_model == 'Online Plan'
            and not cint(enrollment.is_trial) and not website_verified):
        return _website_paid_replay(enrollment, issue_registration_token)

    # PWA orders already belong to an authenticated Member. Never infer a
    # different member from contact details during their payment finalization.
    if enrollment.website_source == "PWA Commerce":
        if not enrollment.member:
            frappe.throw("Authenticated commerce order has no member.")
        member = frappe.get_doc("Club100 Member", enrollment.member)
        if member.status != "Active":
            frappe.throw("The member account is not active.")
    else:
        member = _ensure_member_for_paid_enrollment(enrollment)

    if enrollment.member:
        if enrollment.member != member.name:
            frappe.throw(
                "Enrollment is already linked to a different member."
            )
    else:
        enrollment.member = member.name


    #
    # For v1 the paid membership starts on the payment date.
    # This keeps the purchased duration deterministic for Self, Group
    # and Coach. Cohort/session scheduling remains independent.
    #
    if enrollment.start_date:
        start_date = getdate(
            enrollment.start_date
        )
    elif enrollment.payment_date:
        start_date = getdate(
            enrollment.payment_date
        )
    else:
        start_date = getdate(
            nowdate()
        )

    end_date = add_days(
        add_months(
            start_date,
            duration_months,
        ),
        -1,
    )

    enrollment.start_date = start_date
    enrollment.end_date = end_date
    # Paid trainer-led purchases are financially settled immediately, but training
    # validity starts only after manual cohort/session onboarding. Keep dates unset
    # until the first actual scheduled session is confirmed by an administrator.
    plan_code = (frappe.db.get_value('Club100 Plan', enrollment.plan, 'plan_code')
                 if enrollment.plan else None)
    trainer_led = (enrollment.website_source in ('PWA Commerce', 'Website')
                   and enrollment.pricing_model == 'Online Plan'
                   and not cint(enrollment.is_trial)
                   and plan_code in ('group', 'group-plus', 'focus', 'coach'))
    if trainer_led:
        enrollment.start_date = None
        enrollment.end_date = None
        enrollment.status = 'Scheduled'
        enrollment.training_onboarding_status = 'Pending'
    else:
        enrollment.status = (
            'Scheduled' if enrollment.website_source == 'PWA Commerce'
            and getdate(start_date) > getdate(nowdate()) else 'Active'
        )

    enrollment.save(
        ignore_permissions=True
    )

    # Every verified nontrial PWA online purchase requires settled accounting.
    # The accounting engine independently validates plan and server pricing.
    if (enrollment.website_source in ('PWA Commerce', 'Website')
            and enrollment.pricing_model == 'Online Plan'
            and not cint(enrollment.is_trial)):
        from club100_core.accounting.normal_accounting import post_verified
        accounting_result = (post_verified(enrollment.name, website_verified=True)
                             if website_verified else post_verified(enrollment.name))
        # Stage 5E reloads the enrollment as a separate Frappe document and
        # saves sales_invoice there. Keep this original in-memory document in
        # sync so the callback/recovery finalizer does not mistake a correctly
        # posted invoice for a failed settlement and roll everything back.
        posted_invoice = (accounting_result.get('invoice')
                          if isinstance(accounting_result, dict) else None)
        if (not posted_invoice
                or frappe.db.get_value('Club100 Enrollment', enrollment.name,
                                       'sales_invoice') != posted_invoice
                or frappe.db.get_value('Sales Invoice', posted_invoice,
                                       'docstatus') != 1):
            raise ValueError('Verified membership accounting invoice not reconciled')
        enrollment.sales_invoice = posted_invoice
        if website_verified:
            # Customer provisioning updates the Member row directly. Reload before
            # account-token issuance saves the Member so stale fields cannot erase
            # the Customer/Contact links.
            member = frappe.get_doc('Club100 Member', member.name)

    # Payment succeeded: link the original Self trial to this paid order.
    _link_converted_self_trial(enrollment)

    # Both browser verification and signed Razorpay webhook call this same
    # idempotent finalizer. The referral bridge never changes membership status
    # and must not block a genuinely captured payment.
    from club100_core.referrals.payment_rewards import safely_record_verified_payment
    safely_record_verified_payment(enrollment)

    if (
        getattr(
            enrollment,
            "pricing_model",
            "",
        )
        == "Society Batch"
    ):
        from club100_core.society.enrollment import (
            finalize_paid_society_enrollment,
        )

        finalize_paid_society_enrollment(
            enrollment,
            member,
        )

    next_action = (
        "sign_in"
        if (
            member.user
            and member.app_access_status
            == "Active"
        )
        else "create_account"
    )

    registration_token = None
    registration_expires_on = None

    if (
        issue_registration_token
        and next_action == "create_account"
    ):
        from club100_core.api.auth import (
            issue_app_registration_token,
        )

        registration = (
            issue_app_registration_token(
                member
            )
        )

        registration_token = (
            registration.get(
                "registration_token"
            )
        )

        registration_expires_on = (
            registration.get(
                "registration_expires_on"
            )
        )

    return {
        "member": member.name,
        "training_onboarding_status": enrollment.get("training_onboarding_status"),
        "member_status": member.status,
        "app_access_status":
            member.app_access_status,
        "onboarding_status":
            member.onboarding_status,
        "start_date":
            str(enrollment.start_date),
        "end_date":
            str(enrollment.end_date),
        "next_action":
            next_action,
        "registration_token":
            registration_token,
        "registration_expires_on":
            registration_expires_on,
    }


def _website_paid_replay(enrollment, issue_registration_token=False):
    """Return paid Website state without rerunning activation or settlement."""
    if not enrollment.member or not enrollment.payment_id:
        frappe.throw('Paid Website enrollment requires reconciliation.')
    member = frappe.get_doc('Club100 Member', enrollment.member)
    next_action = 'sign_in' if member.user and member.app_access_status == 'Active' else 'create_account'
    registration = {}
    if issue_registration_token and next_action == 'create_account':
        from club100_core.api.auth import issue_app_registration_token
        registration = issue_app_registration_token(member)
    return {'member': member.name, 'member_status': member.status,
            'app_access_status': member.app_access_status,
            'onboarding_status': member.onboarding_status,
            'training_onboarding_status': enrollment.get('training_onboarding_status'),
            'start_date': str(enrollment.start_date), 'end_date': str(enrollment.end_date),
            'next_action': next_action, 'registration_token': registration.get('registration_token'),
            'registration_expires_on': registration.get('registration_expires_on'),
            'invoice': enrollment.sales_invoice}


def finalize_paid_enrollment(
    enrollment_id=None,
):
    """
    Admin/internal utility for finalizing an enrollment that is already Paid.

    This is useful for recovery and for paid records created before automatic
    post-payment activation was introduced.
    """

    enrollment_id = str(
        enrollment_id or ""
    ).strip()

    if not enrollment_id:
        frappe.throw(
            "Enrollment ID is required."
        )

    if not frappe.db.exists(
        "Club100 Enrollment",
        enrollment_id,
    ):
        frappe.throw(
            "Club100 Enrollment not found."
        )

    frappe.db.sql(
        """
        SELECT name
        FROM `tabClub100 Enrollment`
        WHERE name = %s
        FOR UPDATE
        """,
        enrollment_id,
    )

    enrollment = frappe.get_doc(
        "Club100 Enrollment",
        enrollment_id,
    )

    result = (
        _finalize_paid_enrollment_doc(
            enrollment
        )
    )

    frappe.db.commit()

    return {
        "success": True,
        "enrollment":
            enrollment.name,
        "payment_status":
            enrollment.payment_status,
        "status":
            enrollment.status,
        **result,
    }


def _website_confirmed_prices(monthly, amount):
    """Validate browser-reviewed amounts without accepting them as pricing."""
    values = []
    for value in (monthly, amount):
        text = str(value if value is not None else "").strip()
        if not re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,2})?", text) or Decimal(text) <= 0:
            frappe.throw("Please review your current membership price before continuing.")
        values.append(Decimal(text))
    return tuple(values)


def _website_price_change(confirmed, monthly, amount, reused=False):
    actual = (Decimal(str(monthly)), Decimal(str(amount)))
    if confirmed == actual:
        return None
    # A review response is not an Enrollment or a payment authorization.
    return {
        "success": True,
        "confirmation_required": True,
        "reused": reused,
        "monthly_equivalent": str(actual[0]),
        "amount_payable": str(actual[1]),
    }


@frappe.whitelist(
    allow_guest=True,
    methods=["POST"],
)
def create_pending_enrollment(
    full_name=None,
    mobile=None,
    email=None,
    program=None,
    plan=None,
    duration_months=None,
    referral_code=None,
    expected_monthly_equivalent=None,
    expected_amount_payable=None,
):
    """
    Create a pending Club100 website enrollment.

    Pricing is always calculated server-side.

    A Club100 Member is deliberately NOT created here.
    Member activation happens only after confirmed payment.
    """

    confirmed = _website_confirmed_prices(expected_monthly_equivalent, expected_amount_payable)

    full_name = str(
        full_name or ""
    ).strip()

    if len(full_name) < 2:
        frappe.throw(
            "Please enter your full name."
        )

    mobile = _clean_mobile(
        mobile
    )

    email = _clean_email(
        email
    )

    program_doc = _get_program(
        program
    )

    plan_doc = _get_plan(
        plan
    )

    # Validate duration without consulting mutable pricing before checking reuse.
    from club100_core.api.program_pricing import _duration, resolve_checkout, require_eligibility
    duration = _duration(duration_months)

    # A recorded capture awaiting reconciliation must not turn into a new order
    # merely because the original 15-minute pending reuse window has expired.
    if frappe.db.exists('Club100 Enrollment', {
        'website_source': 'Website', 'pricing_model': 'Online Plan',
        'mobile': mobile, 'email': email, 'program': program_doc.name,
        'plan': plan_doc.name, 'payment_status': 'Pending',
        'wallet_settlement_status': 'Review',
    }):
        return {'success': True, 'manual_review': True, 'do_not_retry_payment': True}

    # Optional referral code is validated and its rates are reserved BEFORE
    # anonymous checkout. The browser never supplies a financial snapshot.
    from club100_core.referrals.payment_rewards import reserve_website_referral
    requested_referral_code = str(referral_code or "").strip().upper()

    #
    # Protect against accidental double-clicks / retries.
    #
    cutoff = add_to_date(
        now_datetime(),
        minutes=-15,
    )

    existing = frappe.get_all(
        "Club100 Enrollment",
        filters={
            "mobile": mobile,
            "email": email,
            "website_source": "Website",
            "status": "Registered",
            "is_trial": 0,
            "pricing_model": "Online Plan",
            "program": program_doc.name,
            "plan": plan_doc.name,
            "membership_duration_months": duration,
            "payment_status": "Pending",
            "creation": [">=", cutoff],
        },
        fields=["name"],
        order_by="creation desc",
        limit=1,
    )

    if existing:
        enrollment = frappe.get_doc(
            "Club100 Enrollment",
            existing[0].name,
        )
        import json as _json
        current = _json.loads(enrollment.get("referral_snapshot_json") or "{}")
        if requested_referral_code and current.get("code") != requested_referral_code:
            frappe.throw("Referral code cannot change on a pending enrollment. Start a new checkout after the pending window expires.")

        change = _website_price_change(confirmed, enrollment.monthly_equivalent, enrollment.amount_payable, reused=True)
        if change:
            return change

        return {
            "success": True,
            "reused": True,
            "enrollment": enrollment.name,
            "program": program_doc.program_name,
            "program_code": program,
            "plan": plan_doc.plan_name,
            "plan_code": plan_doc.plan_code,
            "duration_months":
                enrollment.membership_duration_months,
            "monthly_equivalent":
                enrollment.monthly_equivalent,
            "amount_payable":
                enrollment.amount_payable,
            "status":
                enrollment.status,
            "payment_status":
                enrollment.payment_status,
        }

    pricing = resolve_checkout(program_doc.name, plan_doc.name, duration)
    require_eligibility(pricing, "website")
    if plan_doc.plan_code == "self" and not frappe.db.exists("Club100 Program Curriculum", {
        "program": program_doc.name, "track": "Standard", "level_code": "L1", "active": 1,
    }):
        frappe.throw("Self checkout is unavailable for this program: configure an active Standard/Core curriculum first.")
    change = _website_price_change(confirmed, pricing["monthly_equivalent"], pricing["amount_payable"])
    if change:
        return change
    reserved_referral = reserve_website_referral(requested_referral_code)

    enrollment = frappe.new_doc("Club100 Enrollment")
    enrollment.update({
        # No member yet.
        "member": None,

        "full_name": full_name,
        "mobile": mobile,
        "email": email,

        "pricing_model":
            "Online Plan",

        "program": program_doc.name,

        "plan": plan_doc.name,

        "membership_duration_months":
            pricing["duration_months"],

        "monthly_equivalent":
            pricing["monthly_equivalent"],

        "amount_payable":
            pricing["amount_payable"],

        "enrollment_type":
            "Individual",

        "enrollment_date":
            nowdate(),

        "status":
            "Registered",

        "payment_status":
            "Pending",

        "website_source":
            "Website",
        "referral_snapshot_json": reserved_referral,
    })

    from club100_core.api.commercial_snapshot import attach_resolved
    attach_resolved(enrollment, pricing)
    enrollment.insert(
        ignore_permissions=True
    )

    frappe.db.commit()

    return {
        "success": True,
        "reused": False,
        "enrollment": enrollment.name,
        "program": program_doc.program_name,
        "program_code": program,
        "plan": plan_doc.plan_name,
        "plan_code": plan_doc.plan_code,
        "duration_months":
            pricing["duration_months"],
        "monthly_equivalent":
            pricing["monthly_equivalent"],
        "amount_payable":
            pricing["amount_payable"],
        "status":
            enrollment.status,
        "payment_status":
            enrollment.payment_status,
    }


@frappe.whitelist(
    allow_guest=True,
    methods=["POST"],
)
def create_payment_order(
    enrollment_id=None,
    mobile=None,
    email=None,
):
    """
    Create or reuse a Razorpay Order for a pending Club100 Enrollment.

    The payable amount is read only from ERP. No amount supplied by
    the browser is accepted or trusted.

    The caller must also provide the enrollment mobile and email so
    sequential enrollment IDs alone cannot be used to start payments.
    """

    enrollment_id = str(
        enrollment_id or ""
    ).strip()

    if not enrollment_id:
        frappe.throw(
            "Enrollment ID is required."
        )

    mobile = _clean_mobile(
        mobile
    )

    email = _clean_email(
        email
    )

    if not frappe.db.exists(
        "Club100 Enrollment",
        enrollment_id,
    ):
        frappe.throw(
            "Club100 Enrollment not found."
        )

    #
    # Lock the enrollment row for this transaction so two simultaneous
    # requests cannot normally create two different Razorpay orders.
    #
    frappe.db.sql(
        """
        SELECT name
        FROM `tabClub100 Enrollment`
        WHERE name = %s
        FOR UPDATE
        """,
        enrollment_id,
    )

    enrollment = frappe.get_doc(
        "Club100 Enrollment",
        enrollment_id,
    )

    if (
        _clean_mobile(enrollment.mobile) != mobile
        or _clean_email(enrollment.email) != email
    ):
        frappe.throw(
            "Enrollment details do not match."
        )

    if (enrollment.wallet_settlement_status == 'Review'
            or (enrollment.payment_id and enrollment.payment_status != 'Paid')
            or (cint(enrollment.razorpay_capture_verified) and enrollment.payment_status != 'Paid')):
        frappe.throw('Captured payment requires financial reconciliation. Do not pay again.')

    if enrollment.payment_status == "Paid":
        frappe.throw(
            "This enrollment has already been paid."
        )

    if enrollment.status in (
        "Cancelled",
        "Completed",
    ):
        frappe.throw(
            "This enrollment is not eligible for payment."
        )

    if enrollment.payment_status not in (
        "Pending",
        None,
        "",
    ):
        frappe.throw(
            f"Payment cannot be started while payment status is "
            f"{enrollment.payment_status}."
        )

    #
    # Society Batch enrollments have a short seat reservation window.
    # Keep this isolated from normal online-plan enrollments.
    #
    if (
        getattr(
            enrollment,
            "pricing_model",
            "",
        )
        == "Society Batch"
    ):
        from club100_core.society.enrollment import (
            validate_society_pending_reservation,
        )

        validate_society_pending_reservation(
            enrollment
        )

    # V1 orders must still agree with their frozen contract before tender.
    # Legacy and Society payment behaviour remains unchanged here.
    from club100_core.api.commercial_snapshot import FIELD
    if enrollment.get(FIELD):
        from club100_core.accounting.settlement import membership_item_for_enrollment
        membership_item_for_enrollment(enrollment)

    from club100_core.wallet.checkout import before_gateway_order
    amount_paise = _rupees_to_paise(before_gateway_order(enrollment))

    config = _get_razorpay_config()

    #
    # Reuse an existing Razorpay order if one was already created.
    # Razorpay orders can be attempted again until payment succeeds.
    #
    if enrollment.payment_order_id:
        return {
            "success": True,
            "reused": True,
            "enrollment": enrollment.name,
            "key_id": config["key_id"],
            "mode": config["mode"],
            "order_id":
                enrollment.payment_order_id,
            "amount": amount_paise,
            "amount_rupees":
                str(amount_paise / 100),
            "currency": "INR",
        }

    payload = {
        "amount": amount_paise,
        "currency": "INR",
        "receipt": enrollment.name,
        "notes": {
            "club100_enrollment":
                enrollment.name,
            "program":
                enrollment.program or "",
            "plan":
                enrollment.plan or "",
            "duration_months":
                str(
                    enrollment.membership_duration_months
                    or ""
                ),
            "pricing_model":
                getattr(
                    enrollment,
                    "pricing_model",
                    "",
                )
                or "",
            "society":
                getattr(
                    enrollment,
                    "society",
                    "",
                )
                or "",
            "cohort":
                enrollment.cohort
                or "",
        },
    }

    try:
        response = requests.post(
            f"{RAZORPAY_API_BASE}/orders",
            json=payload,
            auth=(
                config["key_id"],
                config["key_secret"],
            ),
            timeout=20,
        )
    except requests.RequestException:
        frappe.log_error(
            frappe.get_traceback(),
            "Club100 Razorpay Order Creation",
        )
        frappe.throw(
            "Unable to connect to Razorpay. Please try again."
        )

    if not response.ok:
        message = _razorpay_error_message(
            response
        )

        frappe.log_error(
            message=(
                f"Enrollment: {enrollment.name}\n"
                f"HTTP Status: {response.status_code}\n"
                f"Razorpay Error: {message}"
            ),
            title="Club100 Razorpay Order Creation",
        )

        frappe.throw(
            message
        )

    order = response.json()

    order_id = str(
        order.get("id") or ""
    ).strip()

    if not order_id:
        frappe.throw(
            "Razorpay did not return an Order ID."
        )

    #
    # Validate Razorpay's response before saving it.
    #
    if int(order.get("amount") or 0) != amount_paise:
        frappe.throw(
            "Razorpay order amount does not match the Club100 enrollment."
        )

    if order.get("currency") != "INR":
        frappe.throw(
            "Razorpay order currency does not match the Club100 enrollment."
        )

    enrollment.payment_gateway = "Razorpay"
    enrollment.payment_order_id = order_id

    enrollment.save(
        ignore_permissions=True
    )

    frappe.db.commit()

    return {
        "success": True,
        "reused": False,
        "enrollment": enrollment.name,
        "key_id": config["key_id"],
        "mode": config["mode"],
        "order_id": order_id,
        "amount": amount_paise,
        "amount_rupees":
            str(amount_paise / 100),
        "currency": "INR",
    }


@frappe.whitelist(
    allow_guest=True,
    methods=["POST"],
)
def verify_payment(
    enrollment_id=None,
    razorpay_payment_id=None,
    razorpay_order_id=None,
    razorpay_signature=None,
):
    """
    Verify Razorpay Checkout success server-side.

    Verification steps:
    1. Load the trusted Razorpay order ID from the Enrollment.
    2. Verify Razorpay's HMAC SHA256 signature.
    3. Fetch the payment directly from Razorpay.
    4. Confirm order, amount, currency and captured status.
    5. Mark the Club100 Enrollment as Paid.

    Member creation / activation is intentionally handled in the next
    enrollment-finalization step.
    """

    enrollment_id = str(
        enrollment_id or ""
    ).strip()

    payment_id = str(
        razorpay_payment_id or ""
    ).strip()

    checkout_order_id = str(
        razorpay_order_id or ""
    ).strip()

    signature = str(
        razorpay_signature or ""
    ).strip()

    if (
        not enrollment_id
        or not payment_id
        or not checkout_order_id
        or not signature
    ):
        frappe.throw(
            "Incomplete Razorpay payment response."
        )

    if not frappe.db.exists(
        "Club100 Enrollment",
        enrollment_id,
    ):
        frappe.throw(
            "Club100 Enrollment not found."
        )

    # Stage D2C2C2: route only hybrid enrollments to the evidence-only pilot.
    # Must precede legacy locks and the Paid => finalize shortcut.
    from club100_core.accounting.hybrid_callback_bridge import maybe_browser
    hybrid_pending = maybe_browser(enrollment_id, payment_id, checkout_order_id, signature)
    if hybrid_pending is not None:
        return hybrid_pending

    from club100_core.wallet.checkout import member_wallet_lock_before_enrollment
    member_wallet_lock_before_enrollment(enrollment_id)
    frappe.db.sql(
        """
        SELECT name
        FROM `tabClub100 Enrollment`
        WHERE name = %s
        FOR UPDATE
        """,
        enrollment_id,
    )

    enrollment = frappe.get_doc(
        "Club100 Enrollment",
        enrollment_id,
    )

    if enrollment.wallet_settlement_status == 'Review':
        frappe.throw('Payment is under reconciliation. Do not attempt a second payment.')

    stored_order_id = str(
        enrollment.payment_order_id or ""
    ).strip()

    if not stored_order_id:
        frappe.throw(
            "No Razorpay order is linked to this enrollment."
        )

    #
    # Never use only the order ID supplied by the browser as the trusted
    # order ID. The stored ERP order ID is the source of truth.
    #
    if checkout_order_id != stored_order_id:
        frappe.throw(
            "Razorpay Order ID does not match the enrollment."
        )

    # A late callback must never resurrect an already-refunded membership.
    if enrollment.payment_status == "Refunded":
        frappe.throw("Enrollment has been refunded and cannot be reactivated.")

    if (
        enrollment.payment_status == "Paid"
        and enrollment.payment_id == payment_id
    ):
        if enrollment.website_source == 'Website' and enrollment.pricing_model == 'Online Plan':
            config = _get_razorpay_config()
            expected_signature = hmac.new(config['key_secret'].encode('utf-8'),
                f'{stored_order_id}|{payment_id}'.encode('utf-8'), hashlib.sha256).hexdigest()
            if not hmac.compare_digest(expected_signature, signature):
                frappe.throw('Razorpay payment signature verification failed.')
        activation = (
            _finalize_paid_enrollment_doc(
                enrollment,
                issue_registration_token=True,
            )
        )

        frappe.db.commit()

        return {
            "success": True,
            "reused": True,
            "enrollment": enrollment.name,
            "payment_id": enrollment.payment_id,
            "payment_status": enrollment.payment_status,
            "status": enrollment.status,
            **activation,
        }

    if enrollment.payment_status == "Paid":
        frappe.throw(
            "This enrollment has already been paid with a different payment."
        )

    config = _get_razorpay_config()

    expected_signature = hmac.new(
        config["key_secret"].encode("utf-8"),
        f"{stored_order_id}|{payment_id}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(
        expected_signature,
        signature,
    ):
        frappe.throw(
            "Razorpay payment signature verification failed."
        )

    #
    # Fetch the payment directly from Razorpay. Signature authenticity
    # alone does not tell us whether the payment is captured.
    #
    try:
        response = requests.get(
            f"{RAZORPAY_API_BASE}/payments/{payment_id}",
            auth=(
                config["key_id"],
                config["key_secret"],
            ),
            timeout=20,
        )
    except requests.RequestException:
        frappe.log_error(
            frappe.get_traceback(),
            "Club100 Razorpay Payment Verification",
        )
        frappe.throw(
            "Unable to verify payment with Razorpay. Please try again."
        )

    if not response.ok:
        message = _razorpay_error_message(
            response
        )

        frappe.log_error(
            message=(
                f"Enrollment: {enrollment.name}\n"
                f"Payment: {payment_id}\n"
                f"HTTP Status: {response.status_code}\n"
                f"Razorpay Error: {message}"
            ),
            title="Club100 Razorpay Payment Verification",
        )

        frappe.throw(
            "Unable to verify Razorpay payment."
        )

    payment = response.json()

    from club100_core.wallet.checkout import expected_gateway_due
    amount_paise = _rupees_to_paise(expected_gateway_due(enrollment))

    if str(
        payment.get("order_id") or ""
    ) != stored_order_id:
        frappe.throw(
            "Razorpay payment is linked to a different order."
        )

    if int(
        payment.get("amount") or 0
    ) != amount_paise:
        frappe.throw(
            "Razorpay payment amount does not match the enrollment."
        )

    if payment.get("currency") != "INR":
        frappe.throw(
            "Razorpay payment currency does not match the enrollment."
        )

    payment_status = str(
        payment.get("status") or ""
    ).lower()

    #
    # Normally Auto Capture should be enabled in Razorpay.
    # If a valid payment is only authorised, capture it explicitly so
    # Club100 never activates a membership on an uncaptured payment.
    #
    if payment_status == "authorized":
        try:
            capture_response = requests.post(
                f"{RAZORPAY_API_BASE}/payments/{payment_id}/capture",
                json={
                    "amount": amount_paise,
                    "currency": "INR",
                },
                auth=(
                    config["key_id"],
                    config["key_secret"],
                ),
                timeout=20,
            )
        except requests.RequestException:
            frappe.log_error(
                frappe.get_traceback(),
                "Club100 Razorpay Payment Capture",
            )
            frappe.throw(
                "Payment was authorised but could not be captured."
            )

        if not capture_response.ok:
            message = _razorpay_error_message(
                capture_response
            )

            frappe.log_error(
                message=(
                    f"Enrollment: {enrollment.name}\n"
                    f"Payment: {payment_id}\n"
                    f"Razorpay Error: {message}"
                ),
                title="Club100 Razorpay Payment Capture",
            )

            frappe.throw(
                "Payment was authorised but could not be captured."
            )

        payment = capture_response.json()

        payment_status = str(
            payment.get("status") or ""
        ).lower()

    if payment_status != "captured":
        frappe.throw(
            "Razorpay payment has not been captured yet."
        )

    if (enrollment.pricing_model == 'Online Plan' and not cint(enrollment.is_trial)
            and (enrollment.website_source == 'Website'
                 or (enrollment.website_source == 'PWA Commerce'
                     and frappe.db.get_value('Club100 Plan', enrollment.plan, 'plan_code') == 'self'))):
        from club100_core.accounting.normal_accounting import finalize_verified_gateway
        return finalize_verified_gateway(enrollment, payment_id, register=True)

    from club100_core.wallet.checkout import settle_verified_gateway_or_review, review_response
    if not settle_verified_gateway_or_review(enrollment, payment_id):
        return review_response(enrollment)

    enrollment.payment_gateway = "Razorpay"
    enrollment.payment_id = payment_id
    enrollment.payment_date = now_datetime()
    enrollment.payment_status = "Paid"
    enrollment.razorpay_capture_verified = 1

    #
    # Payment and membership activation are committed together.
    #
    activation = (
        _finalize_paid_enrollment_doc(
            enrollment,
            issue_registration_token=True,
        )
    )

    frappe.db.commit()

    return {
        "success": True,
        "reused": False,
        "enrollment": enrollment.name,
        "payment_id": enrollment.payment_id,
        "payment_status": enrollment.payment_status,
        "status": enrollment.status,
        "amount_paid": enrollment.amount_payable,
        "currency": "INR",
        **activation,
    }


@frappe.whitelist(
    allow_guest=True,
    methods=["POST"],
)
def razorpay_webhook(**kwargs):
    """
    Razorpay server-to-server webhook endpoint.

    Subscribe only to:
        payment.captured

    Security:
    - verifies X-Razorpay-Signature against the exact raw request body
    - uses a separate razorpay_webhook_secret
    - trusts ERP for the expected order and amount
    - is idempotent for webhook retries / duplicate deliveries

    Browser verify_payment() remains in place for the immediate customer
    experience. This webhook is the recovery / automation path when the
    browser closes, loses connectivity or does not complete verification.
    """

    raw_body = frappe.request.get_data(
        cache=True,
        as_text=False,
    )

    if not raw_body:
        frappe.throw(
            "Empty Razorpay webhook payload."
        )

    signature = str(
        frappe.request.headers.get(
            "X-Razorpay-Signature"
        )
        or ""
    ).strip()

    if not signature:
        frappe.throw(
            "Missing Razorpay webhook signature.",
            frappe.AuthenticationError,
        )

    webhook_secret = (
        _get_razorpay_webhook_secret()
    )

    expected_signature = hmac.new(
        webhook_secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(
        expected_signature,
        signature,
    ):
        frappe.throw(
            "Invalid Razorpay webhook signature.",
            frappe.AuthenticationError,
        )

    try:
        event_payload = json.loads(
            raw_body.decode("utf-8")
        )
    except (
        UnicodeDecodeError,
        json.JSONDecodeError,
    ):
        frappe.throw(
            "Invalid Razorpay webhook payload."
        )

    event_name = str(
        event_payload.get("event") or ""
    ).strip()

    event_id = str(
        frappe.request.headers.get(
            "X-Razorpay-Event-Id"
        )
        or ""
    ).strip()

    #
    # Club100 deliberately subscribes only to payment.captured.
    # Returning 2xx for unrelated valid Razorpay events prevents
    # needless retries if another event is accidentally enabled.
    #
    if event_name != "payment.captured":
        return {
            "success": True,
            "ignored": True,
            "event": event_name,
            "event_id": event_id or None,
            "reason": "unsupported_event",
        }

    payment = (
        event_payload
        .get("payload", {})
        .get("payment", {})
        .get("entity", {})
    )

    payment_id = str(
        payment.get("id") or ""
    ).strip()

    order_id = str(
        payment.get("order_id") or ""
    ).strip()

    payment_status = str(
        payment.get("status") or ""
    ).strip().lower()

    currency = str(
        payment.get("currency") or ""
    ).strip().upper()

    try:
        amount_paise = int(
            payment.get("amount") or 0
        )
    except (
        TypeError,
        ValueError,
    ):
        amount_paise = 0

    if (
        not payment_id
        or not order_id
    ):
        frappe.throw(
            "Razorpay captured-payment payload is incomplete."
        )

    if payment_status != "captured":
        frappe.throw(
            "Razorpay webhook payment is not captured."
        )

    if currency != "INR":
        frappe.throw(
            "Razorpay webhook currency is not INR."
        )

    enrollment_name = frappe.db.get_value(
        "Club100 Enrollment",
        {
            "payment_order_id": order_id,
        },
        "name",
    )

    if not enrollment_name:
        #
        # This is a genuine signed Razorpay event but it does not belong
        # to an order known to Club100. Log it, acknowledge it and do not
        # retry forever.
        #
        frappe.log_error(
            message=(
                f"Event: {event_name}\n"
                f"Event ID: {event_id}\n"
                f"Order: {order_id}\n"
                f"Payment: {payment_id}"
            ),
            title="Club100 Razorpay Webhook - Unknown Order",
        )

        return {
            "success": True,
            "ignored": True,
            "event": event_name,
            "event_id": event_id or None,
            "order_id": order_id,
            "reason": "unknown_order",
        }

    # Stage D2C2C2: signed webhook for a hybrid enrollment is evidence-only.
    # Do not enter the legacy wallet settlement or enrollment activation path.
    from club100_core.accounting.hybrid_callback_bridge import maybe_webhook
    hybrid_pending = maybe_webhook(enrollment_name, raw_body, signature)
    if hybrid_pending is not None:
        return {**hybrid_pending, "event_id": event_id or None}

    from club100_core.wallet.checkout import member_wallet_lock_before_enrollment
    member_wallet_lock_before_enrollment(enrollment_name)
    frappe.db.sql(
        """
        SELECT name
        FROM `tabClub100 Enrollment`
        WHERE name = %s
        FOR UPDATE
        """,
        enrollment_name,
    )

    enrollment = frappe.get_doc(
        "Club100 Enrollment",
        enrollment_name,
    )

    stored_order_id = str(
        enrollment.payment_order_id or ""
    ).strip()

    if stored_order_id != order_id:
        frappe.throw(
            "Razorpay webhook order does not match the enrollment."
        )

    from club100_core.wallet.checkout import expected_gateway_due
    expected_amount = _rupees_to_paise(expected_gateway_due(enrollment))

    if amount_paise != expected_amount:
        frappe.throw(
            "Razorpay webhook amount does not match the enrollment."
        )

    if enrollment.wallet_settlement_status == 'Review':
        return {'success': True, 'manual_review': True, 'enrollment': enrollment.name,
                'event_id': event_id or None, 'do_not_retry_payment': True,
                'message': 'Captured payment awaiting accounting reconciliation'}

    #
    # After a full refund, acknowledge late payment.captured deliveries without
    # changing membership or wallet financial state.
    if enrollment.payment_status == "Refunded":
        return {
            "success": True, "ignored": True, "source": "webhook",
            "event": event_name, "event_id": event_id or None,
            "enrollment": enrollment.name, "reason": "already_refunded",
        }

    # Duplicate deliveries are normal. Also, the browser verification
    # can reach ERP before the webhook. In both cases simply ensure the
    # membership is finalized and return 2xx.
    #
    if enrollment.payment_status == "Paid":
        if (
            enrollment.payment_id
            and enrollment.payment_id
            != payment_id
        ):
            frappe.log_error(
                message=(
                    f"Enrollment: {enrollment.name}\n"
                    f"Stored Payment: {enrollment.payment_id}\n"
                    f"Webhook Payment: {payment_id}\n"
                    f"Order: {order_id}\n"
                    f"Event ID: {event_id}"
                ),
                title=(
                    "Club100 Razorpay Webhook - "
                    "Different Payment on Paid Enrollment"
                ),
            )

            return {
                "success": True,
                "ignored": True,
                "event": event_name,
                "event_id": event_id or None,
                "enrollment": enrollment.name,
                "reason":
                    "already_paid_with_different_payment",
            }

        activation = (
            _finalize_paid_enrollment_doc(
                enrollment
            )
        )

        frappe.db.commit()

        return {
            "success": True,
            "reused": True,
            "source": "webhook",
            "event": event_name,
            "event_id": event_id or None,
            "enrollment": enrollment.name,
            "payment_id":
                enrollment.payment_id
                or payment_id,
            "payment_status":
                enrollment.payment_status,
            "status":
                enrollment.status,
            **activation,
        }

    if enrollment.payment_status not in (
        "Pending",
        None,
        "",
    ):
        frappe.throw(
            f"Enrollment payment status is "
            f"{enrollment.payment_status}; expected Pending."
        )

    if (enrollment.pricing_model == 'Online Plan' and not cint(enrollment.is_trial)
            and (enrollment.website_source == 'Website'
                 or (enrollment.website_source == 'PWA Commerce'
                     and frappe.db.get_value('Club100 Plan', enrollment.plan, 'plan_code') == 'self'))):
        from club100_core.accounting.normal_accounting import finalize_verified_gateway
        return {**finalize_verified_gateway(enrollment, payment_id, register=False),
                'source':'webhook', 'event_id':event_id or None}

    from club100_core.wallet.checkout import settle_verified_gateway_or_review, review_response
    if not settle_verified_gateway_or_review(enrollment, payment_id):
        return {**review_response(enrollment), "source": "webhook", "event_id": event_id or None}

    enrollment.payment_gateway = "Razorpay"
    enrollment.payment_id = payment_id
    enrollment.payment_date = (
        now_datetime()
    )
    enrollment.payment_status = "Paid"
    enrollment.razorpay_capture_verified = 1

    activation = (
        _finalize_paid_enrollment_doc(
            enrollment
        )
    )

    frappe.db.commit()

    return {
        "success": True,
        "reused": False,
        "source": "webhook",
        "event": event_name,
        "event_id": event_id or None,
        "enrollment": enrollment.name,
        "payment_id": enrollment.payment_id,
        "payment_status":
            enrollment.payment_status,
        "status": enrollment.status,
        "amount_paid":
            enrollment.amount_payable,
        "currency": "INR",
        **activation,
    }

