# Production business configuration
Apply only to site `club100`; do not copy local UAT records or credentials. Use normal Frappe document validation. Keep accounting, payment and operational configuration separate from schema migration.

## Standard fitness catalogue (completed 2 Dec 2026)
Preconditions: five active Program records and five active Plan records, matching codes; valid membership Items. Default price records and offerings were absent after migration. API returned `offerings: []`, so WordPress displayed no programme names or prices.

| Plan | 1 month | 3 months | 6 months | 12 months |
|---|---:|---:|---:|---:|
| Self |799|699|599|499|
| Group |1299|1099|999|899|
| Group Plus |1799|1599|1399|1199|
| Focus |2499|2299|2099|1899|
| Coach |3499|3299|3099|2899|

INR monthly equivalent, total = rate × months. Program names/codes: Everyday Fitness/general-fitness; Weight Management/weight-management; Active 50+/active-50; Sports Fitness/sports-fitness; Performance Training/performance-training. All five plans published to app and website; default pricing; renewal flag enabled; new purchase restricted for Self Sports Fitness and Performance Training. Do not import local custom Self/Group UAT overrides, local legacy drafts or unapproved wellness prices.

Use [setup_fitness_catalogue.py](setup_fitness_catalogue.py) as a console utility. Copy its contents into Administrator production bench console (IPython `%paste` or `%cpaste`); then `setup_fitness_catalogue(commit=False)`. Review output, then `setup_fitness_catalogue(commit=True)` only if correct. Rerun simulation to verify no changes. Expected initial counts: 5 Plan Pricing, 20 Duration Price, 25 Program Offering; 23 available for new purchases. Later custom prices may legitimately differ: script stops rather than overwrites. Source controllers validate durations and compute offering key automatically. Public API verifies Self delivery readiness using active Standard L1 curriculum. No WordPress price hardcoding.

## Appointment configuration (completed)
Company Club100; create leaf INR Liability account `Unallocated Gateway Receipts - C100` under appropriate current liabilities parent; verified company/root/currency/non-group. Gateway clearing `Razorpay Clearing - C100`. Do not copy local `- Club` accounts. In production console use `from frappe.installer import update_site_config` and set individually:

| Key | Baseline value |
|---|---|
| club100_appointment_access_enabled | 1 |
| club100_appointment_checkout_enabled | 1 |
| club100_appointment_recovery_enabled | 1 |
| club100_appointment_finance_enabled | 1 |
| club100_appointment_notifications_enabled | 1 |
| club100_appointment_email_enabled | 0 |
| club100_appointment_refund_liability_account | Unallocated Gateway Receipts - C100 |
| club100_appointment_notifications_cutover | 2026-12-02 21:05:40.759111 |

Cutover timestamp is historical baseline, not a universal default: set intentionally for first activation, preserve on routine deploys. Restart backend, both queues and scheduler after site config changes. App URL https://app.club100.fit. Refund posting approval remains pending; do not set `club100_appointment_refund_posting_approved` without approval. Email disabled pending delivery setup. Trainer notification enhancements deferred.

## Payment/accounting launch gates
Production currently Razorpay test mode. Appointment runtime rejects it: access true, checkout/recovery false, gateway mode invalid. Set approved live mode, matching live keys and webhook secret through secure configuration at launch; verify webhook and actual payment/recovery, no secrets in console output or Git. Website membership catalogue availability does not prove payment readiness. Verify membership gateway separately. GST initial policy 5% configurable and invoice-time snapshot; jurisdiction split and CA confirmation outstanding. Verify actual tax template and account configuration before charging customers. Trainer-led validity starts on actual training commencement after manual onboarding; Self policy unchanged.

## Outstanding business configuration
- Fitness storefront summary/about/audience/benefits/category/order; upload actual images to production and verify URLs, not local `/files/` references. Existing programme codes preserved.
- Review reassessment interval (local 3 months, prod 0). Self workout access: prod 10080 minutes vs local 70; confirm intended scheduled window before changing, do not assume local value is final. Verify curriculum and workout content.
- Specialized wellness programmes, approved pricing, publication and related programme recommendations. Do not import legacy drafts or test prices.
- Expert service catalogue, qualified trainer assignments and availability, actual pricing and meeting workflow. Production initially had zero service/assignment/availability/appointment records.
- Live payment, refund approval, final production customer journey and operational readiness.
