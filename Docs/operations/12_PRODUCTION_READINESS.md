# Production readiness and release gates

Version 0.2 • 3 December 2026 • Administrator working guide

This is an offering-specific release checklist, not a declaration of commercial launch. Record owner, date, evidence and explicit sign-off against each applicable gate. Keep outstanding tasks in [13_OUTSTANDING_REQUIREMENTS.md](13_OUTSTANDING_REQUIREMENTS.md).

## Production evidence baseline

| Area | Evidence on 3 December 2026 |
|---|---|
| ERP | Host commit fd563cb; image sha256:8c959b53ae8fbf45377f3cd860f092ace82b26733ca82070c7ff7d406067334e; public expert catalogue verified. |
| PWA | Target aa2ef62; service/calendar preview observed; exact deployed build not confirmed. |
| WordPress | Target 02878bd; updated expert storefront observed; exact host commit not confirmed. |
| Shared masters | Company, INR, Services, Nos, six configured accounts and five Plan billing item links verified; scheduler enabled. |
| Fitness | 7 total programs, 5 plans, 5 pricing records, 26 offerings, 4 workout formats. 9 Standard curricula and 1 Society curriculum; each has 48 unique positions. Only 2 of 432 Standard positions have video URLs. |
| Face Yoga | Storefront published; no online cohort found. |
| Expert | Four active published services, one enabled Dietician assignment, Monday 09:00–18:00 weekly availability; zero appointments/delivery records. Production checkout disabled by Test mode. |
| Society | Two societies, two Planned onsite cohorts, zero interests, four weekly slots for KRC Viva Mon–Thu 18:30, 60 min; pricing counts 4 (below minimum); historical sessions need review. |
| Corporate | All seven inspected wallet/corporate DocTypes exist, zero records. |
| Referral | Two disabled policies, two partners, zero campaigns/attributions/rewards; hold days 30. |
| Assessment | 28 inputs, 17 metrics, 2 active templates, 16 scoring configurations, 8 assessments. Rule rows and input mappings unverified. |
| Finance | 9 enabled service items, 6 validated accounts; 5% inclusive intra-state template enabled, interstate disabled; zero SI/PE/JE/GL records. |
| Deployment evidence | Expert release backup prefix/rollback tag and PWA/WP commit verification outstanding. |
| Diet & Nutrition | Full membership deferred; keep unpublished. |

## Shared release gates

- [ ] Verify deployed commits/builds, backup and rollback reference; record in deployment release history.
- [ ] Review actual ERP permissions and trainer/member access; test with named least-privilege accounts.
- [ ] Verify workers and scheduler job execution; notification delivery and failure recovery.
- [ ] Validate member registration, mobile/desktop storefront, support process, privacy and cancellation policy.
- [ ] Confirm finance-approved pricing/tax jurisdiction, billing mappings, refund policy and accounting controls before relevant paid launch.
- [ ] When authorized, install matching Razorpay Live credentials and signed webhook configuration; verify capture/recovery and reconcile controlled legitimate live transactions. Keep Test mode until authorization. Never bypass production mode gates.
- [ ] Publish or enable purchases only for offerings with delivery readiness and financial clearance. Review any existing published-but-not-ready listings and communicate availability accurately.

## Offering-specific gates

| Offering | Required evidence before launch |
|---|---|
| Free assessment | Input mappings, effective scoring rules, template selection, missing/zero input behaviour, safety acknowledgement, report and access isolation. |
| Self / trial | Approved playable video coverage for offered programme/levels; actual schedule and access-window boundaries; trial/paid conversion and renewal continuity. |
| Group / Group Plus / Focus / Coach | Qualified trainer, appropriate cohort or individual delivery setup, capacity and actual schedule; manual onboarding and validity from actual start; trainer/member access and attendance. |
| Face Yoga | Guided cohort with qualified trainer and agreed three weekly 30-minute sessions; no mandatory fitness assessment or workout format; verify actual enrolment and delivery. |
| Expert appointments | Each service has qualified enabled assignment, available slots, valid item, publication and live payment gate; verify reserve/pay/confirm/meeting/outcome/refund recovery. |
| Society | Real society, viable committed participant count, pricing/seat validation, invitation lifecycle, mixed curriculum and recurring schedule generation; confirm late-join behaviour. |
| Corporate | Real employer/member association, verified funding, approved grant allocation and reconciliation; local UAT of funding and spend before real allocation. |
| Member referral | Enabled policy only after deployed maturity verification supports Live mode; verify attribution, net eligible basis, expiry and reward settlement. |
| Ambassador | Approved agreement, partner and policy; approved manual payout and supported settlement/audit workflow; keep disabled until resolved. |
| Diet & Nutrition membership | Deferred; no commercial publication until separate implementation and UAT. |

## Evidence convention

Metadata verified = records/fields inspected. Local UAT = a tested workflow in non-production. Production verified = actual production observation, not necessarily financial/delivery end-to-end. Sign-off = responsible owner approves the relevant gate. Do not create dummy production financial transactions or manually alter payment, wallet, referral or accounting states to simulate success.
