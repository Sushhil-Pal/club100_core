# Society onsite programmes

Version 0.2 | 3 December 2026 | Administrator guide; production metadata and archived controller source reviewed

## 1. Prerequisites and setup order

Use ERP Desk for routine setup; search by exact DocType name. Complete platform foundation and trainer setup first. The Society offering is Everyday Fitness (`general-fitness`), onsite, with a shared mixed-level curriculum. It is not an online membership plan. Use a qualified onsite trainer and agreed venue, timings and resident participation. See `04_TRAINER_LED_MEMBERSHIPS.md` for trainer fields.

## 2. Society and resident interest

1. Open Club100 Society > New. Enter Society Name, City / Area, optional Organization (Customer), and Status (Interest Gathering initially, then Planning/Active when appropriate). Save. Check for an existing matching society before creating another. Society key and interest counters are system managed.
2. Open Club100 Society Interest. Capture residents through the supported registration workflow or authorized Desk entry. Provide Full Name, valid Indian 10-digit Mobile, optional Email, Society link, Society Name, City / Area, Preferred Timing (Morning/Evening/Either), Registered On and Status. Record block/tower and flat only as needed. The controller validates contact fields and normalizes registration identity.
3. Follow up: Interested → Contacted → Confirmed. Use Not Interested for closed leads. Confirmed interest is not a paid enrollment. Do not manually enter invitation tokens, registration keys or converted enrollment links.

## 3. Curriculum and cohort

Verify exactly one active Club100 Program Curriculum for Everyday Fitness, Track Society, Level Code MIXED, 12 weeks, 4 sessions per week, Repeat Cycle enabled. Existing record: SOC-EVERYDAY-MIXED. Each week must contain Power, Flow, Pulse, Play in that order; each row needs Core, Strong and Performance variations. Review trainer cues and safety. The curriculum controller checks all 48 unique positions and variations. See `02_FITNESS_PROGRAMS.md` for row fields. New residents join the cohort's current position; do not reset the cohort or automatically promote individual fitness levels.

Open Club100 Cohort > New. Configure:

| Field | Value / instruction |
|---|---|
| Cohort Name | Distinct society/batch name |
| Program | Everyday Fitness |
| Plan | Blank (online plans are rejected) |
| Society | Link the existing Society |
| Organization | Optional; may default from Society |
| Cohort Type | Public or Private as appropriate |
| Delivery Mode | Onsite |
| Fitness Level | Mixed for the intended mixed-level offering; review legacy values before editing |
| Capacity | Positive operational capacity |
| Primary Trainer | Qualified active onsite trainer |
| Start Date / End Date | Agreed dates; end not before start |
| Time Zone | Asia/Kolkata for India |
| Status | Planned until enrollment readiness |
| Society Pricing | Enabled; defaults from linked Society |
| Pricing Member Count | Actual agreed batch size for the enrollment round; reconcile to commitments and paid participation |
| Society Curriculum Start Date | Actual planned curriculum commencement |
| Automatic Society Weekly Schedule | Enable only when scheduling is approved |

## 4. Pricing and enrollment round

| Batch pricing member count | Monthly price per resident (INR) |
|---|---:|
| 0 | Not Yet Set |
| 1–4 | Below Minimum; no eligible price |
| 5–9 | 2,499 |
| 10–14 | 1,999 |
| 15–24 | 1,499 |
| 25+ | 1,199 |

The current controller calculates tier and monthly price from the entered Pricing Member Count, not a live count of paid residents. The business policy is pricing based on participating paid residents; for the initial enrollment round the implementation uses committed batch size. Reconcile these before opening and on subsequent pricing reviews. Do not inflate the count or silently change existing paid terms. Count cannot exceed capacity. Open/Active requires at least five pricing members. The enrollment round seat limit is min(capacity, pricing member count); eligible pending enrollments reserve seats for 30 minutes. The current Society enrollment duration is one month. Price/tier/member count snapshots should be preserved on enrollment; do not rewrite invoices when the count changes.

## 5. Weekly schedule and generation

In the cohort, enter exactly four distinct weekdays in Society Weekly Schedule (child DocType Club100 Society Weekly Slot), each with Start Time and Duration (15–180 minutes). No session should end at or after midnight. Save. Automatic scheduling supports Planned, Open and Active onsite Society cohorts. It does not require a separate member/trainer PWA scheduling setup.

Production example (observed 3 Dec 2026): KRC Viva - Pirangut Pune, Planned, curriculum start 26 Oct 2026, Monday–Thursday 18:30, 60 minutes each. This is existing data, not a template for every society. Existing sessions/overrides are preserved when weekly settings change; new settings apply only to uncreated dates. Formats follow curriculum position rather than being stored on weekday rows.

Authorized administrator can preview the rolling schedule in an isolated Frappe console:

```python
from club100_core.curriculum.society_weekly_schedule import generate_for_cohort
print(generate_for_cohort("KRC Viva - Pirangut Pune", dry_run=True, days=28))
```

Review dates, candidate times, skips, trainer and existing sessions before any write. Approved manual generation uses `dry_run=False` with the same cohort and days; this function owns its transaction and commits on success, so do not call with unrelated pending changes. Normal daily generation uses `club100_core.curriculum.society_weekly_schedule.daily_generate`; verify the Scheduled Job Type and scheduler activity before relying on it. The generator skips occupied/reserved dates and dates before the last assigned curriculum session; it never deletes or reschedules records. Do not regenerate historical gaps blindly. Use supported session edit/override workflows with reasons; review the resulting curriculum position and original slot fields. Do not edit internal positions to force a sequence.

## 6. Invite and convert a resident

After checking commercial and delivery readiness, set cohort Open. Open saved Club100 Society Interest linked to the same Society. Select Society Enrollment > Invite Resident. Choose Society Batch (the dialog filters Open, Onsite, society pricing enabled and matching society); set Invite Validity (Days), default 30; Create Invite. Copy the generated enrollment link and privately send it to the intended resident. The production URL is `/society-join/?token=...` on club100.fit. Verify that page still works after website navigation changes. Copy Enrollment Link is available for active invitations; Reissue Invite invalidates the old link. Do not share real tokens in logs or documentation.

Resident follows the link, reviews batch and price and completes the supported enrollment/payment flow. Pending enrollment must not be manually marked Paid. After verified payment, confirm Society Interest Converted, linked Member and Enrollment, correct Society/cohort, Society Batch pricing model, price snapshot, payment and accounting references. Verify member schedule and trainer access. An Active cohort is not accepted by the current invitation enrollment validator (requires Open); review the supported process before accepting new residents into a running cohort. Do not change a running cohort status merely to bypass a control without operational approval.

## 7. Production baseline and launch checklist

As of 3 Dec 2026: two Society records (K Raheja Viva and Test Society), zero Society Interest rows across all six statuses, two Planned onsite cohorts, each pricing count 4 / Below Minimum, one automated weekly schedule with four rows. Historical sample sessions still Scheduled; future generation, scheduler job, invitation page, actual payment and attendance are not verified. Review test records and linked transactions before deactivating; do not delete history. Razorpay remains Test mode by decision.

- [ ] Confirm actual society, qualified trainer, venue and consented resident interest.
- [ ] Verify curriculum variations, active uniqueness and trainer prescription.
- [ ] Confirm valid pricing count, cohort capacity and approved commercial terms.
- [ ] Preview schedule and verify future generated sessions; inspect scheduler job.
- [ ] Verify invitation link, expiry, seat limit, registration and payment flow locally.
- [ ] Verify member/trainer PWA schedule, attendance and new member curriculum position.
- [ ] Review stale historical Scheduled sessions and test data with operations.
- [ ] Complete live payment and accounting readiness before public commercial launch.

Source: production metadata and audit outputs dated 3 Dec 2026; archived ERP source `club100_core/society/enrollment.py`, `society/pricing.py`, `curriculum/society.py`, `curriculum/society_weekly_schedule.py`, cohort controller and Society Interest Desk script. Archived implementation reviewed; production runtime walkthrough remains pending.

## Field reference — Club100 Society

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Society Name (`society_name`) | Data | Yes |
| City / Area (`city_area`) | Data | Yes |
| Organization (`organization`) | Link — Customer | — |
| Status (`status`) | Select — Interest Gathering, Planning, Active, Inactive | Yes |
| Open Interest (`open_interest_count`) | Int (read-only) | — |
| Confirmed Interest (`confirmed_interest_count`) | Int (read-only) | — |
| Society Key (`society_key`) | Data (read-only) | — |
| Notes (`notes`) | Small Text | — |

## Field reference — Club100 Society Interest

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Full Name (`full_name`) | Data | Yes |
| Mobile (`mobile`) | Data | Yes |
| Email (`email`) | Data | — |
| Society (`society`) | Link — Club100 Society | — |
| Society Name (`society_name`) | Data | Yes |
| Organization (`organization`) | Link — Customer | — |
| City / Area (`city_area`) | Data | Yes |
| Block / Tower (`block_tower`) | Data | — |
| Flat Number (`flat_number`) | Data | — |
| Preferred Timing (`preferred_timing`) | Select — Morning, Evening, Either | Yes |
| Status (`status`) | Select — Interested, Contacted, Confirmed, Invited, Converted, Not Interested | Yes |
| Registered On (`registered_on`) | Datetime | Yes |
| Source (`source`) | Data | — |
| Page URL (`page_url`) | Data | — |
| Member (`member`) | Link — Club100 Member (read-only) | — |
| Enrollment (`enrollment`) | Link — Club100 Enrollment (read-only) | — |
| Converted On (`converted_on`) | Datetime (read-only) | — |
| Registration Key (`registration_key`) | Data (read-only) | — |
| Society Key (`society_key`) | Data (read-only) | — |
| Notes (`notes`) | Small Text | — |
| Invited Cohort (`invited_cohort`) | Link — Club100 Cohort | — |
| Invite Created On (`invite_created_on`) | Datetime (read-only) | — |
| Invite Expires On (`invite_expires_on`) | Datetime (read-only) | — |
| Invite Token (`invite_token`) | Data (read-only) | — |

## Field reference — Club100 Society Weekly Slot

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Weekday (`weekday`) | Select — Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday | Yes |
| Start Time (`start_time`) | Time | Yes |
| Duration (minutes) (`duration_minutes`) | Int | Yes |
