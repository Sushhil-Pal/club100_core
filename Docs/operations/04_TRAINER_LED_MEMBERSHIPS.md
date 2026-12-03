# Trainer-led online memberships

Version 0.2 • 3 December 2026 • Administrator working guide

Applies to Group, Group Plus, Focus and Coach. Paid purchase does not auto-assign trainer, cohort or schedule. Validity begins on actual scheduled training commencement, not payment date.

1. Complete guide 02; verify qualified active online trainer and approved capacity.
2. Create Club100 Cohort with matching Program and Plan, Public/Private as appropriate, Online delivery, capacity, primary trainer, timezone, start date, Open/Active status. For guided programme leave fitness level blank when permitted. Do not enable society scheduling for online cohorts. Set meeting provider and matching default URL where used.
3. Create future Club100 Session rows for the cohort/program/trainer with date, start/end time, Online, correct meeting provider and URL, Scheduled. Structured programmes use Workout Format; guided programmes use Guided Session Title. Verify duration and trainer conflicts.
4. After purchase, open Club100 Enrollment. Verify Paid, Scheduled, training onboarding Pending, submitted paid invoice, posted Club100 Membership Accounting mapping. Use Start Training Onboarding then Complete Training Onboarding, select matching eligible cohort. The controller requires a future scheduled/live session with assigned trainer, and validates plan/program/capacity/overlap. Do not directly set dates or Paid status.
5. Confirm start equals first future session date; end = start + term months − one day. Same-day commencement may be Active; future start Scheduled. Original invoice/payment dates remain unchanged. Verify member My Programs and Schedule, trainer schedule, meeting link and attendance. Do not consume validity while pending onboarding.
6. For rescheduling after completed onboarding, use controlled operational review; legacy correction APIs are not routine tools. Do not alter historical paid invoices. Renewal and membership lifecycle jobs handle future activation; verify continuity.

## Administrator walkthrough — online delivery

Production metadata reviewed 3 December 2026. In ERP Desk use the search bar to open each named DocType, then Add New. The example values below are illustrative, not instructions to create dummy production data.

### 1. Trainer master

Open **Club100 Trainer**. Reuse an existing qualified trainer where possible. Enter Trainer Name, Mobile, Email, Trainer Type (Employee, Consultant, Contract or External) and Status = Active. Enable Can Deliver Online. Add profile photo, bio and certifications; verify qualifications and the agreed online capacity. Link the appropriate User account and verify that the trainer can log in to the trainer PWA; Employee link is optional. Do not share an administrator account. PWA Installed and PWA Installed On are tracking fields, not proof of delivery readiness.

### 2. Cohort

Open **Club100 Cohort** and create a distinct cohort for the approved programme and plan. Set Cohort Name (e.g. Everyday Fitness — Group — Morning), Program = Everyday Fitness, Plan = Group, Cohort Type = Public (or Private for restricted delivery), Delivery Mode = Online, Fitness Level = Beginner for Core, Capacity = approved group size, Primary Trainer = qualified active trainer, Start Date = agreed commencement, Time Zone = Asia/Kolkata, Status = Planned while preparing, then Open when ready. Set Meeting Provider and matching Default Meeting URL for live delivery. Leave Society, Society Pricing, Automatic Society Weekly Schedule and society curriculum fields unused for regular online cohorts. Set Organization only for an applicable sponsored arrangement. End Date is optional; do not confuse cohort duration with each member's paid validity.

Internal fitness level mapping: Beginner → Core (L1), Intermediate → Strong (L2), Advanced → Performance (L3). Mixed is a cohort option, not an individual enrollment level. Guided programmes may leave level blank. Do not rename internal values or assume an automatic promotion.

### 3. Sessions

Open **Club100 Session**. Create sessions before completing training onboarding. Set matching Cohort, Program, Trainer, Session Date, Start Time and End Time, Delivery Mode = Online, Meeting Provider and valid Meeting URL, Status = Scheduled. For structured fitness, select Workout Format matching the training content; for guided services use Guided Session Title instead. Example: Power session, 07:00–07:50, on an agreed future date. Use real scheduling and avoid overlaps with appointments or other live classes. Verify meeting access and trainer visibility. Add preparation instructions or items-to-bring overrides if necessary. Do not edit society scheduler tracking fields, reminder flags or attendance flags merely to simulate completion.

### 4. Paid member onboarding and verification

Use the Enrollment actions described above. Confirm member, programme, plan, paid duration and invoice before assigning the cohort. Do not create a duplicate enrollment or manually set payment evidence. Verify that the first scheduled session matches the agreed actual commencement and that calculated dates reflect the paid term. Example: a one-month membership starting 7 December 2026 ends 6 January 2027; payment on an earlier date does not consume training validity. Confirm member and trainer views, attendance and renewal behaviour. Record exceptions and escalate any paid enrollment that cannot be onboarded; never fabricate a session to activate it.

### Production audit — 3 December 2026

Both existing cohorts were onsite Everyday Fitness Society cohorts, capacity 25, Planned, with four pricing members each and Below Minimum tier. One had automatic society scheduling enabled and a curriculum start of 26 October 2026; the other had neither. No online cohorts were present in this audit. Four sampled sessions dated 30 October–5 November remained Scheduled. Review actual attendance, cancellations and scheduling history before any correction; do not delete or bulk-complete historical data. Configure real online cohorts and sessions before accepting trainer-led members. Razorpay remains in Test mode by decision. Local Face Yoga member onboarding passed; production trainer-side delivery, attendance, capacity and online cohort walkthrough remain unverified.

## Field reference — Club100 Cohort

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Cohort Name (`cohort_name`) | Data | Yes |
| Program (`program`) | Link — Club100 Program | Yes |
| Plan (`plan`) | Link — Club100 Plan | — |
| Society (`society`) | Link — Club100 Society | — |
| Organization (`organization`) | Link — Customer | — |
| Cohort Type (`cohort_type`) | Select — Public, Private | Yes |
| Delivery Mode (`delivery_mode`) | Select — Online, Onsite, Hybrid | Yes |
| Fitness Level (`fitness_level`) | Select — Beginner, Intermediate, Advanced, Mixed | — |
| Capacity (`capacity`) | Int | Yes |
| Society Pricing (`society_pricing_enabled`) | Check | — |
| Pricing Member Count (`pricing_member_count`) | Int | — |
| Pricing Tier (`pricing_tier`) | Data (read-only) | — |
| Monthly Price / Member (`monthly_price_per_member`) | Currency (read-only) | — |
| Pricing Last Calculated On (`pricing_last_calculated_on`) | Datetime (read-only) | — |
| Start Date (`start_date`) | Date | Yes |
| End Date (`end_date`) | Date | — |
| Time Zone (`time_zone`) | Data | Yes |
| Status (`status`) | Select — Planned, Open, Active, Completed, Cancelled | Yes |
| Meeting Provider (`meeting_provider`) | Select — Zoom, Teams, Google Meet, Other | — |
| Default Meeting URL (`default_meeting_url`) | Data | — |
| Notes (`notes`) | Small Text | — |
| Primary Trainer (`primary_trainer`) | Link — Club100 Trainer | Yes |
| Society Curriculum Start Date (`society_curriculum_start_date`) | Date | — |
| Automatic Society Weekly Schedule (`society_schedule_enabled`) | Check | — |
| Society Weekly Schedule (`society_weekly_schedule`) | Table — Club100 Society Weekly Slot | — |

## Field reference — Club100 Session

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Cohort (`cohort`) | Link — Club100 Cohort | — |
| Program (`program`) | Link — Club100 Program | Yes |
| Trainer (`trainer`) | Link — Club100 Trainer | — |
| Session Date (`session_date`) | Date | Yes |
| Start Time (`start_time`) | Time | Yes |
| End Time (`end_time`) | Time | Yes |
| Delivery Mode (`delivery_mode`) | Select — Online, Onsite, Hybrid | Yes |
| Meeting Provider (`meeting_provider`) | Select — Zoom, Teams, Google Meet, Other | — |
| Meeting ID (`meeting_id`) | Data | — |
| Meeting URL (`meeting_url`) | Data | — |
| Status (`status`) | Select — Scheduled, Live, Completed, Cancelled | — |
| Attendance Synced (`attendance_synced`) | Check | — |
| Notes (`notes`) | Small Text | — |
| 30 Min Reminder Sent (`30_min_reminder_sent`) | Check | — |
| Workout Format (`workout_format`) | Link — Club100 Workout Format | — |
| Guided Session Title (`guided_session_title`) | Data | — |
| Items to Bring Override (`items_to_bring_override`) | Small Text | — |
| Additional Preparation Instructions (`additional_instructions`) | Small Text | — |
| Society Curriculum (`society_curriculum_code`) | Link — Club100 Program Curriculum (read-only) | — |
| Society Curriculum Position (`society_curriculum_position`) | Int (read-only) | — |
| Society Format Override Reason (`society_override_reason`) | Small Text | — |
| Society Original Slot Date (`society_original_slot_date`) | Date (read-only) | — |
| Society Original Slot Time (`society_original_slot_time`) | Time (read-only) | — |

## Field reference — Club100 Enrollment

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Member (`member`) | Link — Club100 Member | — |
| Program (`program`) | Link — Club100 Program | Yes |
| Organization (`organization`) | Link — Customer | — |
| Enrollment Type (`enrollment_type`) | Select — Individual, Sponsored | Yes |
| Enrollment Date (`enrollment_date`) | Date | Yes |
| Start Date (`start_date`) | Date | — |
| End Date (`end_date`) | Date | — |
| Starting Fitness Level (`starting_fitness_level`) | Select — Beginner, Intermediate, Advanced | — |
| Current Fitness Level (`current_fitness_level`) | Select — Beginner, Intermediate, Advanced | — |
| Status (`status`) | Select — Registered, Scheduled, Active, Completed, Cancelled, On Hold | Yes |
| Payment Status (`payment_status`) | Select — Not Required, Pending, Paid, Partially Paid, Refunded | — |
| Sales Invoice (`sales_invoice`) | Link — Sales Invoice | — |
| Sponsored By (`sponsored_by`) | Link — Customer | — |
| Notes (`notes`) | Small Text | — |
| Cohort (`cohort`) | Link — Club100 Cohort | — |
| Baseline Assessment (`baseline_assessment`) | Link — Club100 Assessment | — |
| Latest Assessment (`latest_assessment`) | Link — Club100 Assessment | — |
| Completion % (`completion_percentage`) | Percent (read-only) | — |
| Plan (`plan`) | Link — Club100 Plan | — |
| Self Workout Schedule (`self_workout_slots`) | Table — Club100 Self Workout Slot | — |
| Membership Duration (Months) (`membership_duration_months`) | Int | Yes |
| Monthly Equivalent (`monthly_equivalent`) | Currency (read-only) | — |
| Amount Payable (`amount_payable`) | Currency (read-only) | — |
| Source (`website_source`) | Data (read-only) | — |
| Payment Gateway (`payment_gateway`) | Data | — |
| Payment Order ID (`payment_order_id`) | Data | — |
| Payment ID (`payment_id`) | Data | — |
| Payment Date (`payment_date`) | Datetime | — |
| Full Name (`full_name`) | Data | — |
| Mobile (`mobile`) | Data | — |
| Email (`email`) | Data | — |
| Pricing Model (`pricing_model`) | Select — Online Plan, Society Batch | Yes |
| Society (`society`) | Link — Club100 Society | — |
| Society Interest (`society_interest`) | Link — Club100 Society Interest (read-only) | — |
| Society Pricing Tier Snapshot (`society_pricing_tier_snapshot`) | Data (read-only) | — |
| Society Pricing Member Count Snapshot (`society_pricing_member_count_snapshot`) | Int (read-only) | — |
| Pricing Snapshot On (`pricing_snapshot_on`) | Datetime (read-only) | — |
| Free Self Trial (`is_trial`) | Check (read-only) | — |
| Trial Status (`trial_status`) | Select — Active, Expired, Converted (read-only) | — |
| Trial Activated On (`trial_activated_on`) | Datetime (read-only) | — |
| Converted To Enrollment (`converted_enrollment`) | Link — Club100 Enrollment (read-only) | — |
| Original Trial Enrollment (`origin_trial_enrollment`) | Link — Club100 Enrollment (read-only) | — |
| Reserved Referral Terms (Internal) (`referral_snapshot_json`) | Long Text (read-only) | — |
| Captured Payment Verified By Razorpay (`razorpay_capture_verified`) | Check (read-only) | — |
| Wallet Reservation Key (`wallet_reservation_key`) | Data (read-only) | — |
| Wallet Amount Applied (`wallet_applied_amount`) | Currency (read-only) | — |
| Razorpay Amount Due (`gateway_due_amount`) | Currency (read-only) | — |
| Wallet Settlement Status (`wallet_settlement_status`) | Select — None, Reserved, Settled, Review, Refunded (read-only) | — |
| Wallet Review Reason (`wallet_review_reason`) | Small Text (read-only) | — |
| Training Onboarding (`training_onboarding_status`) | Select — Pending, In Progress, Completed (read-only) | — |
| Training Onboarding Completed On (`training_onboarding_completed_on`) | Datetime (read-only) | — |
| Commercial Snapshot (Internal) (`commercial_snapshot_json`) | Long Text (read-only) | — |

## Field reference — Club100 Trainer (production metadata)

| Field | Type / options | Required |
|---|---|---|
| Trainer Name (`trainer_name`) | Data | Yes |
| Mobile (`mobile`) | Data | Yes |
| Email (`email`) | Data | Yes |
| User (`user`) | Link — User | — |
| Employee (`employee`) | Link — Employee | — |
| Trainer Type (`trainer_type`) | Select — Employee, Consultant, Contract, External | Yes |
| Status (`status`) | Select — Active, Inactive | Yes |
| Profile Photo (`profile_photo`) | Attach Image | — |
| Bio (`bio`) | Text Editor | — |
| Certifications (`certifications`) | Small Text | — |
| Can Deliver Online (`can_deliver_online`) | Check | — |
| Can Deliver Offline (`can_deliver_offline`) | Check | — |
| Primary Location (`primary_location`) | Data | — |
| Max Online Cohort Size (`max_online_cohort_size`) | Int | — |
| PWA Installed (`pwa_installed`) | Check | — |
| PWA Installed On (`pwa_installed_on`) | Datetime | — |
| Notes (`notes`) | Small Text | — |
