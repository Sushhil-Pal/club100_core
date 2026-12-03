# Book an Expert — one-to-one appointments

Version 0.2 • 3 December 2026 • Production metadata reviewed; live booking not enabled

## 1. Prerequisites

Use ERP Desk as an authorized administrator. Search for each exact DocType below and open its list. Review existing records before selecting New. The offering is a standalone online consultation, not a membership; no fitness onboarding or enrollment is required to book. Dashboard access still requires fitness onboarding. Keep production Razorpay in Test mode until commercial launch is approved.

Verify Company, sales accounts, tax configuration, wallet liabilities and gateway clearing account using [Payments and Accounting](11_PAYMENTS_AND_ACCOUNTING.md). No payment credentials belong in this guide.

## 2. Create billing Items and service masters

In Item, create a unique non-stock sales item in Services with Stock UOM Nos, Maintain Stock off, Is Sales Item on, Disabled off. Use the company's approved accounting defaults; do not copy local warehouse/account references. Service price is controlled by Expert Service, not Item standard rate. Then in Club100 Expert Service select New and configure the following approved catalogue (already created in production):

| Service | Code | Category | Minutes | INR/session | Billing Item | WP slug |
|---|---|---|---:|---:|---|---|
| Dietician Consultation | DIET-CONSULT | Wellness | 30 | 499 | CLUB100-DIET-CONSULT | nutrition |
| Personal Fitness Coaching | FITNESS-CONSULT | Fitness | 30 | 499 | CLUB100-FITNESS-CONSULT | fitness-coach |
| Personal Yoga Session | YOGA-PERSONAL | Wellness | 45 | 699 | CLUB100-YOGA-PERSONAL | yoga |
| Personal Face Yoga Session | FACE-YOGA-PERSONAL | Wellness | 30 | 499 | CLUB100-FACE-YOGA-PERSONAL | face-yoga |

Set Service Name and Service Code (unique), Category, Description, approved public Service Image, Duration Minutes, Price, Billing Item, Delivery Mode=Online, Status=Active. Enable Publish To App and Publish To Website when approved for discovery. Save. Duration must be 15–180 minutes in 15-minute increments; price must be positive, at most INR 10 lakh, with no more than two decimal places. Preserve stable codes and document names; service identity is not freely renameable. For initial bulk setup use `../deployment/setup_expert_catalogue.py` and its image assets with shared namespace, simulation, commit and repeat simulation as described in the deployment runbook. Do not rerun the initial setup to overwrite intentional changes. No new service master is required for adding another expert to an existing service.

## 3. Configure expert profile and assignment

In Club100 Trainer, create or review actual qualified expert: name, mobile, email, trainer type, status Active, Can Deliver Online enabled, appropriate user account, certifications, bio and approved profile photo. Verify the expert can access the trainer PWA. Qualification must be checked independently; an enabled assignment does not establish professional qualification.

In Club100 Expert Service Assignment select New, choose Expert Service and Trainer, check Enabled and save. Assignment Key is calculated by the controller. The pair is immutable after creation; disable old assignment and create a different pair if necessary. One trainer may serve multiple services; one service may have multiple trainers. Do not create duplicate pairs.

## 4. Configure availability

In Club100 Expert Availability select New, choose Trainer and Availability Type; set fields as below, check Enabled and save. Use site-local time (confirm timezone). These windows apply to the trainer across all assigned services.

| Field | Weekly | Date Block | Date Available |
|---|---|---|---|
| Weekday | Required | Blank | Blank |
| Exception Date | Blank | Required | Required |
| All Day | Off | Optional | Off |
| Start/End Time | Required | Required unless all-day | Required |
| Enabled | On | On | On |

Example: Weekly Monday 09:00–18:00; an all-day Date Block on a holiday; Date Available on an extra Saturday 10:00–12:00. These exception examples are illustrative, not instructions to change production. End must follow start; overnight windows are unsupported. Weekly and Date Available windows must align to 15-minute boundaries. Date Block subtracts availability even if an extra window exists. Disabled rows are ignored. Review existing bookings before reducing availability; changing a window is not a cancellation workflow.

The PWA searches dates from today through today + 30 days, excludes elapsed start times, overlapping training sessions and blocking appointments, and generates starts in 15-minute increments where the full service duration fits. A Monday 09:00–18:00 window allows 35 alternative starts for a 30-minute service absent conflicts; it does not allow 35 simultaneous or independent appointments. A 30-minute reservation blocks overlapping starts, not adjacent slots.

## 5. Publish and verify discovery

Existing WordPress pages use the slug mappings above; optional `c100_erp_service_code` post metadata overrides the mapping. ERP public endpoint `/api/method/club100_core.api.expert_services.website_catalogue` provides commercial data and booking path. PWA routes `/explore/experts` and `/explore/experts/<URL-encoded service name>` use the member catalogue. App discovery requires an eligible active online assigned expert. Website can show price without an assignment. Book Now requires runtime checkout and an eligible expert; it does not guarantee a free slot. Verify the displayed name, image, duration and price on both channels.

Read-only production check:

    curl -fsS 'https://erp.club100.fit/api/method/club100_core.api.expert_services.website_catalogue' | python3 -m json.tool

If all services show Booking Currently Unavailable, check publication, active online assignment and runtime flags. Production runtime requires `razorpay_mode=live` and access, recovery and checkout flags enabled. Current mode Test intentionally prevents bookings. Never switch mode alone or bypass runtime checks; complete secure Live setup and launch approval first. If a single service is missing in PWA, check eligible assignments and Item/service validation. If a date has no slots, check weekly windows, exceptions, session conflicts and duration. If Book Now opens login, successful login or fresh registration should return to the service without fitness onboarding.

## 6. Book and settle an appointment

Once launch approved, use PWA as a member: select service, expert, date and start time; Continue to Booking creates a temporary Held appointment. Review quoted amount and available wallet credit; pay by wallet, gateway or split as supported. Confirmed requires verified settlement. Inspect Club100 Appointment in ERP Desk; check member, expert, date, amount, status, wallet/gateway amounts, capture verification where applicable, Sales Invoice and linked Payment Entry/Journal Entry. Open vouchers to verify submission, outstanding zero and balanced accounting. Do not manually create or mark appointments paid, extend holds, edit frozen price snapshots or retry when evidence requires review. Payment Pending/Ordering/Review require supported recovery; expired or released holds are not confirmations. See finance guide for reconciliation.

## 7. Consultation delivery

Assigned trainer opens confirmed appointment in trainer PWA, configures an approved HTTPS meeting link (Google Meet, Teams, Zoom or Jitsi), before session end. Appointment Delivery is maintained through authorized delivery actions, not by manually creating arbitrary records. Member uses My Appointments; link is available only during scheduled start inclusive to end exclusive and while outcome is Scheduled. After end, trainer records Completed or Member No-show once. This outcome is separate from appointment financial status, which remains Confirmed unless changed by authorized cancellation/refund. Do not expose private meeting URLs or assume that no-show triggers refund. Check reminders and trainer/member access; email notifications are currently deferred.

## 8. Cancellation, refund and withdrawing services

In Club100 Appointment Desk, Administrator uses Approve cancellation (reason and confirmation). This does not issue external refunds. Review Refund Pending/Review through Preview / verify refund, verify external gateway refund evidence when required, Simulate accounting where available, then Resolve refund with explicit approval. Wallet-only refunds use supported wallet restoration. Finance posting approval is still pending in production. Never manually mark refunded, delete historic records or repeat an external refund blindly. Inspect credit note, gateway refund Payment Entry, wallet restoration Journal Entry or late capture/refund journals as applicable. Disable assignment or unpublish/deactivate service to stop new bookings; review existing confirmed bookings individually and communicate changes.

## 9. Production baseline and acceptance checklist

Observed 3 December 2026: four active services published to app and website; one enabled Dietician Consultation assignment (Sushil Pal; qualification not verified by this audit), one enabled Weekly Monday 09:00–18:00 window for the same trainer, zero appointments and zero delivery records. Other three services remain unassigned. Production website shows prices; PWA previews Dietician slots; checkout blocked by Test mode. Local appointment-only UAT confirmed INR 499 capture with active member, onboarding Not Started and zero enrollments; fresh registration from website passed. Local wallet, split, cancellation and refunds were previously tested. No real production payment or delivery has been verified.

- [ ] Verify qualified experts, user accounts and profile images for launch services.
- [ ] Confirm weekly windows, exceptions and actual staff availability.
- [x] Verify production service prices and public catalogue.
- [x] Verify local website-to-PWA login and registration redirect.
- [ ] Approve Live gateway, webhook, reconciliation and refund accounting readiness.
- [ ] Verify production booking, payment vouchers and invoice outstanding.
- [ ] Verify production trainer and member join-window, reminders and outcome.
- [ ] Verify cancellation and finance procedures before accepting public bookings.

Sources: production metadata and master-record audit (3 Dec 2026); current catalogue rollout and runtime inspection; supplied ERP source archive (expert_slots, assignment controller, appointment_delivery and appointment Desk actions). The older source archive was used for controller detail; production end-to-end execution remains pending. No configuration changes made by this documentation update.

## Field reference — Club100 Expert Service

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Service Name (`service_name`) | Data | Yes |
| Service Code (`service_code`) | Data | Yes |
| Category (`category`) | Select — Fitness, Wellness, Women Care, Other | Yes |
| Description (`description`) | Small Text | — |
| Service Image (`service_image`) | Attach Image | — |
| Duration Minutes (`duration_minutes`) | Int | Yes |
| Price (`price`) | Currency | Yes |
| Billing Item (`billing_item`) | Link — Item | Yes |
| Delivery Mode (`delivery_mode`) | Select — Online | Yes |
| Publish To App (`publish_to_app`) | Check | — |
| Publish To Website (`publish_to_website`) | Check | — |
| Status (`status`) | Select — Active, Inactive | Yes |

## Field reference — Club100 Expert Service Assignment

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Expert Service (`expert_service`) | Link — Club100 Expert Service | Yes |
| Trainer (`trainer`) | Link — Club100 Trainer | Yes |
| Enabled (`enabled`) | Check | — |
| Assignment Key (`assignment_key`) | Data (read-only) | — |

## Field reference — Club100 Expert Availability

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Trainer (`trainer`) | Link — Club100 Trainer | Yes |
| Availability Type (`availability_type`) | Select — Weekly, Date Block, Date Available | Yes |
| Weekday (`weekday`) | Select — Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday | — |
| Exception Date (`exception_date`) | Date | — |
| All Day (`all_day`) | Check | — |
| Start Time (`start_time`) | Time | — |
| End Time (`end_time`) | Time | — |
| Enabled (`enabled`) | Check | — |

## Field reference — Club100 Appointment Delivery

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Appointment (`appointment`) | Link — Club100 Appointment | Yes |
| Meeting URL (`meeting_url`) | Small Text | — |
| Outcome (`outcome`) | Select — Scheduled, Completed, Member No-show | — |
| Recorded by (`outcome_by`) | Link — User | — |
| Recorded at (`outcome_at`) | Datetime | — |

## Field reference — Club100 Appointment

System-managed transaction record; mandatory fields are populated by booking and settlement workflows, not a manual creation checklist.

| Field | Type / options | Required |
|---|---|---|
| Member (`member`) | Link — Club100 Member | Yes |
| Expert Service (`expert_service`) | Link — Club100 Expert Service | Yes |
| Expert (`trainer`) | Link — Club100 Trainer | Yes |
| Appointment Date (`appointment_date`) | Date | Yes |
| Start Time (`start_time`) | Time | Yes |
| End Time (`end_time`) | Time | Yes |
| Duration Minutes (`duration_minutes`) | Int | Yes |
| Quoted Amount (`amount_payable`) | Currency | Yes |
| Currency (`currency`) | Data | — |
| Billing Item (`billing_item`) | Link — Item | Yes |
| Service Revision (`service_modified`) | Datetime | — |
| Status (`status`) | Select — Held, Released, Ordering, Payment Pending, Review, Confirmed, Expired, Refunded, Refund Pending | — |
| Hold Expires At (`hold_expires_at`) | Datetime | Yes |
| Frozen Payment Snapshot (`payment_snapshot_json`) | Long Text | — |
| Wallet Reservation Key (`wallet_reservation_key`) | Data | — |
| Wallet Applied (`wallet_applied_amount`) | Currency | — |
| Gateway Due (`gateway_due_amount`) | Currency | — |
| Razorpay Order ID (`payment_order_id`) | Data | — |
| Payment Reference (`payment_id`) | Data | — |
| Payment Verified On (`payment_date`) | Datetime | — |
| Gateway Capture Verified (`gateway_capture_verified`) | Check | — |
| Sales Invoice (`sales_invoice`) | Link — Sales Invoice | — |
| Gateway Payment Entry (`gateway_payment_entry`) | Link — Payment Entry | — |
| Wallet Journal Entry (`wallet_journal_entry`) | Link — Journal Entry | — |
| Finance Review Reason (`review_reason`) | Small Text | — |
| Recovery Checked At (`recovery_checked_at`) | Datetime | — |
| Verified Refund ID (`refund_id`) | Data | — |
| Capture Journal (`refund_capture_journal`) | Link — Journal Entry | — |
| Refund Journal (`refund_journal`) | Link — Journal Entry | — |
| Unallocated Gateway Receipts Account (`refund_liability_account`) | Link — Account | — |
| Refund Resolved By (`refund_resolved_by`) | Link — User | — |
| Refund Resolved At (`refund_resolved_at`) | Datetime | — |
| Cancellation Reason (`cancellation_reason`) | Small Text | — |
| Cancellation Approved By (`cancellation_by`) | Link — User | — |
| Cancellation Approved At (`cancellation_at`) | Datetime | — |
| Refund Credit Note (`refund_credit_note`) | Link — Sales Invoice | — |
| Gateway Refund Payment Entry (`refund_gateway_entry`) | Link — Payment Entry | — |
| Wallet Refund Journal Entry (`refund_wallet_entry`) | Link — Journal Entry | — |
