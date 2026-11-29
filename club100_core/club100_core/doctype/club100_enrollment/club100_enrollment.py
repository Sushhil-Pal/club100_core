import frappe
from frappe.model.document import Document
from frappe.utils import cint, getdate


SEAT_OCCUPYING_STATUSES = (
    "Registered",
    "Scheduled",
    "Active",
    "On Hold",
)


class Club100Enrollment(Document):
    def after_insert(self):
        self._ensure_active_self_journey()

    def on_update(self):
        self._ensure_active_self_journey()

    def _ensure_active_self_journey(self):
        """Initialize once on activation. A renewed enrollment never resets the journey."""
        if (self.status != "Active" or self.pricing_model != "Online Plan"
                or not self.member or not self.program or not self.plan):
            return
        if frappe.db.get_value("Club100 Plan", self.plan, "plan_code") != "self":
            return
        from club100_core.curriculum.journey import _initialize
        _initialize(self.member, self)

    def validate(self):
        self.set_defaults_from_member()
        self.set_defaults_from_cohort()
        self.validate_pricing_model()
        self.validate_self_workout_slots()
        self.protect_active_self_workout_slots()
        self.validate_dates()
        self.validate_sponsorship()
        self.validate_cohort_compatibility()
        self.validate_cohort_capacity()
        self.validate_duplicate_active_enrollment()
        self.protect_wallet_checkout_tender()
        from club100_core.api.commercial_snapshot import protect
        protect(self)
        self.validate_training_onboarding()

    def validate_training_onboarding(self):
        """Never grant trainer-led PWA access before manually completed onboarding."""
        if (self.pricing_model != 'Online Plan' or self.website_source not in ('PWA Commerce', 'Website')
                or not self.plan or cint(self.is_trial)):
            return
        # Do not retroactively impose new validity rules on historical Website purchases.
        if self.website_source == 'Website' and not self.get('commercial_snapshot_json'):
            return
        code = frappe.db.get_value('Club100 Plan', self.plan, 'plan_code')
        if code not in ('group', 'group-plus', 'focus', 'coach'):
            return
        state = self.get('training_onboarding_status') or 'Pending'
        if state != 'Completed' and self.status in ('Active', 'Completed'):
            frappe.throw('Trainer-led membership cannot be Active before onboarding is completed.')
        if state == 'Completed' and (not self.cohort or not self.start_date or not self.end_date):
            frappe.throw('Completed training onboarding requires a cohort and validity dates.')
        if state == 'Completed' and not getattr(frappe.flags, 'club100_training_onboarding_write', False):
            before = self.get_doc_before_save() if not self.is_new() else None
            if not before or before.get('training_onboarding_status') != 'Completed':
                frappe.throw('Complete onboarding using the verified Club100 action.')
            for field in ('start_date', 'end_date', 'cohort', 'training_onboarding_completed_on'):
                if str(before.get(field) or '') != str(self.get(field) or ''):
                    frappe.throw('Completed onboarding details are immutable: ' + field)
        if (self.payment_status == 'Paid' and state in ('Pending','In Progress')
                and (self.start_date or self.end_date)):
            frappe.throw('Training validity cannot start before onboarding is complete.')

    def protect_wallet_checkout_tender(self):
        """Forbid editing gross and tender snapshot of a funded enrollment."""
        if self.is_new():
            return
        original = self.get_doc_before_save()
        if not original or not original.get('wallet_reservation_key'):
            return
        from club100_core.wallet.logic import money
        for field in ('wallet_reservation_key', 'amount_payable',
                      'wallet_applied_amount', 'gateway_due_amount', 'member',
                      'origin_trial_enrollment'):
            left, right = original.get(field), self.get(field)
            if field in ('amount_payable','wallet_applied_amount','gateway_due_amount'):
                same = money(left) == money(right)
            else:
                same = str(left or '') == str(right or '')
            if not same:
                frappe.throw('Wallet checkout financial field cannot be changed: ' + field)


    def set_defaults_from_member(self):
        if not self.member:
            return

        member = frappe.db.get_value(
            "Club100 Member",
            self.member,
            [
                "organization",
                "current_fitness_level",
            ],
            as_dict=True,
        )

        if not member:
            return

        if (
            not self.organization
            and member.organization
        ):
            self.organization = member.organization

        from club100_core.api.program_delivery import is_guided
        if is_guided(self.program):
            self.starting_fitness_level = None
            self.current_fitness_level = None
            return

        if (
            not self.starting_fitness_level
            and member.current_fitness_level
        ):
            self.starting_fitness_level = (
                member.current_fitness_level
            )

        if (
            not self.current_fitness_level
            and self.starting_fitness_level
        ):
            self.current_fitness_level = (
                self.starting_fitness_level
            )

    def set_defaults_from_cohort(self):
        cohort = self._get_cohort()

        if not cohort:
            return

        if (
            cohort.society
            and not self.society
        ):
            self.society = cohort.society

        if (
            cohort.society
            and not self.pricing_model
        ):
            self.pricing_model = "Society Batch"

        if (
            self.society
            and not self.organization
        ):
            organization = frappe.db.get_value(
                "Club100 Society",
                self.society,
                "organization",
            )

            if organization:
                self.organization = organization

    def validate_pricing_model(self):
        if not self.pricing_model:
            self.pricing_model = (
                "Society Batch"
                if self.society
                else "Online Plan"
            )

        from club100_core.api.program_delivery import is_guided
        if is_guided(self.program):
            if (self.pricing_model != "Online Plan" or not self.plan or
                    frappe.db.get_value("Club100 Plan", self.plan, "delivery_type") != "Live Online"):
                frappe.throw("Guided Programs require a live online membership plan.")
        if self.pricing_model == "Online Plan":
            if not self.plan:
                frappe.throw(
                    "Plan is required for Online Plan enrollments."
                )

            return

        if self.pricing_model != "Society Batch":
            frappe.throw(
                "Invalid Enrollment Pricing Model."
            )

        if not self.society:
            frappe.throw(
                "Society is required for Society Batch enrollments."
            )

        if not self.cohort:
            frappe.throw(
                "Cohort is required for Society Batch enrollments."
            )

        if self.plan:
            frappe.throw(
                "Online Plan must be blank for Society Batch enrollments."
            )

        if cint(
            self.membership_duration_months
        ) != 1:
            frappe.throw(
                "Society Batch enrollment currently supports "
                "a 1-month membership."
            )

        cohort = self._get_cohort()

        if cohort.society != self.society:
            frappe.throw(
                "Enrollment Society must match the Cohort Society."
            )

        if not cint(
            cohort.society_pricing_enabled
        ):
            frappe.throw(
                "Society Pricing is not enabled for this Cohort."
            )

        if self.society_interest:
            interest_society = frappe.db.get_value(
                "Club100 Society Interest",
                self.society_interest,
                "society",
            )

            if (
                interest_society
                and interest_society
                != self.society
            ):
                frappe.throw(
                    "Society Interest must belong to the same Society "
                    "as the Enrollment."
                )

    def validate_self_workout_slots(self):
        rows = list(self.get("self_workout_slots") or [])
        if not rows:
            # Keep existing enrollments valid while members are onboarded.
            return

        if self.pricing_model != "Online Plan" or not self.plan:
            frappe.throw("Self workout slots require an Online Plan.")

        plan = frappe.db.get_value(
            "Club100 Plan", self.plan,
            ["plan_code", "self_workouts_per_week"],
            as_dict=True,
        )
        if not plan or plan.plan_code != "self":
            frappe.throw("Workout slots are available only for the Self plan.")

        expected = cint(plan.self_workouts_per_week)
        if expected < 1 or expected > 7:
            frappe.throw("Configure Self Workouts Per Week on the Plan (1–7).")
        if len(rows) != expected:
            frappe.throw(f"Select exactly {expected} different workout days.")
        from club100_core.api.self_workouts import _require_standard_curriculum
        _require_standard_curriculum(self.program)

        seen = set()
        for row in rows:
            if row.weekday in seen:
                frappe.throw(f"Workout day {row.weekday} can only be selected once.")
            seen.add(row.weekday)
            if row.weekday not in (
                "Monday", "Tuesday", "Wednesday", "Thursday",
                "Friday", "Saturday", "Sunday",
            ):
                frappe.throw("Select a valid weekday for each Self workout slot.")
            # midnight (00:00:00) is valid; don't use truthiness.
            if row.start_time is None or str(row.start_time).strip() == "":
                frappe.throw(f"Set a start time for {row.weekday}.")

    def protect_active_self_workout_slots(self):
        """Require revision API for edits to an established active Self schedule."""
        if self.is_new() or self.status != "Active" or not self.plan:
            return
        if frappe.db.get_value("Club100 Plan", self.plan, "plan_code") != "self":
            return
        previous = self.get_doc_before_save()
        if not previous or not previous.get("self_workout_slots"):
            return  # Initial setup remains possible.
        def fingerprint(doc):
            return sorted((str(r.weekday), str(r.start_time)) for r in doc.get("self_workout_slots") or [])
        if fingerprint(previous) != fingerprint(self):
            frappe.throw("Active Self workout schedules must be changed through schedule revisions.")

    def validate_dates(self):
        if self.start_date and self.end_date:
            if getdate(self.end_date) < getdate(self.start_date):
                frappe.throw(
                    "End Date cannot be before Start Date."
                )

    def validate_sponsorship(self):
        """Admin-controlled corporate membership; do not impersonate a paid order.

        The existing Individual / Online Plan Razorpay and trial flows are
        unchanged. Society Batch membership remains handled by its own
        pricing/cohort checks.
        """
        if self.enrollment_type != "Sponsored":
            if self.sponsored_by:
                frappe.throw(
                    "Individual enrollment cannot have a sponsoring organization. "
                    "Select Sponsored enrollment type or clear Sponsored By."
                )
            return

        if not self.sponsored_by:
            frappe.throw("Sponsored By is required for sponsored enrollments.")

        # Preserve existing Society sponsorship use-cases; Corporate v1
        # adds safeguards only for sponsored Online Plan enrollments.
        if self.pricing_model != "Online Plan":
            return

        if self.plan not in ("Self", "Group", "Group Plus"):
            frappe.throw("Corporate memberships support Self, Group or Group Plus.")

        if self.payment_status != "Not Required":
            frappe.throw("Corporate sponsorship requires Payment Status: Not Required.")

        if self.website_source == "PWA Commerce":
            frappe.throw("Corporate sponsorship cannot originate from member checkout.")

        if self.status not in ("Scheduled", "Active"):
            # An admin may create a draft Registered enrollment first.
            return

        if not self.member or not self.start_date or not self.end_date:
            frappe.throw("Corporate activation requires Member, Start Date and End Date.")

        if frappe.session.user != "Administrator" and "System Manager" not in frappe.get_roles():
            frappe.throw("Only ERP System Managers can activate sponsored memberships.", frappe.PermissionError)

        if self.status == "Active" and getdate(self.start_date) > getdate():
            frappe.throw("Future corporate memberships must be Scheduled until their start date.")

    def _get_cohort(self):
        if not self.cohort:
            return None

        cohort = frappe.db.get_value(
            "Club100 Cohort",
            self.cohort,
            [
                "name",
                "program",
                "plan",
                "capacity",
                "status",
                "delivery_mode",
                "society",
                "society_pricing_enabled",
                "pricing_member_count",
                "pricing_tier",
                "monthly_price_per_member",
            ],
            as_dict=True,
        )

        if not cohort:
            frappe.throw(
                "Selected Club100 Cohort was not found."
            )

        return cohort

    def validate_cohort_compatibility(self):
        cohort = self._get_cohort()

        if not cohort:
            return

        if cohort.status in ("Completed", "Cancelled"):
            frappe.throw(
                "Enrollments cannot be assigned to a completed "
                "or cancelled cohort."
            )

        if (
            self.program
            and cohort.program
            and self.program != cohort.program
        ):
            frappe.throw(
                "Enrollment Program must match the Cohort Program."
            )

        # Plan-based online cohorts must contain only members who
        # purchased the same Plan.
        if cohort.plan:
            if not self.plan:
                frappe.throw(
                    "Enrollment Plan is required for this Cohort."
                )

            if self.plan != cohort.plan:
                frappe.throw(
                    f"This enrollment uses the {self.plan} plan, "
                    f"but the selected cohort uses the "
                    f"{cohort.plan} plan."
                )

        # A plan-less cohort is intentionally allowed. This is
        # required for the future onsite Society model, where the
        # commercial pricing tier is not an online membership Plan.

    def validate_cohort_capacity(self):
        cohort = self._get_cohort()

        if not cohort:
            return

        if self.status not in SEAT_OCCUPYING_STATUSES:
            return

        capacity = cint(cohort.capacity)

        if capacity <= 0:
            frappe.throw(
                "Selected Cohort does not have a valid capacity."
            )

        seat_limit = capacity

        if (
            self.pricing_model == "Society Batch"
            or cint(
                cohort.society_pricing_enabled
            )
        ):
            pricing_member_count = cint(
                cohort.pricing_member_count
            )

            if pricing_member_count <= 0:
                frappe.throw(
                    "Selected Society Cohort does not have a valid "
                    "Pricing Member Count."
                )

            seat_limit = min(
                capacity,
                pricing_member_count,
            )

        # Serialize seat-allocation checks on this Cohort so two
        # simultaneous assignments cannot both take the last seat.
        frappe.db.sql(
            """
            SELECT name
            FROM `tabClub100 Cohort`
            WHERE name = %s
            FOR UPDATE
            """,
            self.cohort,
        )

        if self.pricing_model == "Society Batch" or cint(cohort.society_pricing_enabled):
            # Use the same date-aware rule as the public invitation/payment flow.
            from club100_core.society.enrollment import count_occupied_society_seats
            occupied = count_occupied_society_seats(self.cohort, exclude_enrollment=self.name)
        else:
            occupied = frappe.db.count(
                "Club100 Enrollment",
                {"cohort": self.cohort,
                 "status": ["in", list(SEAT_OCCUPYING_STATUSES)],
                 "name": ["!=", self.name]},
            )

        if occupied >= seat_limit:
            frappe.throw(
                f"The selected Cohort is full "
                f"({seat_limit} members maximum for the current "
                f"pricing round)."
            )

    def validate_duplicate_active_enrollment(self):
        if not self.member or not self.program:
            return

        rows = frappe.get_all(
            "Club100 Enrollment",
            filters={
                "member": self.member,
                "program": self.program,
                "status": ["in", list(SEAT_OCCUPYING_STATUSES)],
                "name": ["!=", self.name],
            },
            fields=["name", "pricing_model", "plan", "start_date", "end_date"],
        )
        # Different modalities may coexist (e.g. Society + Self trial).
        # The same modality and program cannot have overlapping validity.
        for row in rows:
            same_modality = row.pricing_model == self.pricing_model
            if same_modality and self.pricing_model == "Online Plan":
                same_modality = row.plan == self.plan
            if not same_modality:
                continue
            if (self.start_date and row.end_date and
                    getdate(self.start_date) > getdate(row.end_date)):
                continue
            if (row.start_date and self.end_date and
                    getdate(row.start_date) > getdate(self.end_date)):
                continue
            frappe.throw(
                "This member already has an overlapping enrollment "
                "for the same program and training plan."
            )
