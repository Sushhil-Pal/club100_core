# Outstanding requirements register

Version 0.2 • 3 December 2026 • Open items, not an approved launch date

All items below are open unless explicitly noted. Owners are proposed functions, not assigned individuals. Update status and evidence when resolved. Payment mode remains Test by decision; no production changes are authorized by this document.

| ID | Area / requirement | Proposed owner | Gate / acceptance |
|---|---|---|---|
| PAY-01 | Razorpay Live keys, webhook, capture and reconciliation | Engineering + Finance | Paid launch; matching credentials, signed webhook, no unresolved test payments, controlled live verification. |
| FIN-01 | Confirm GST rate, jurisdiction and invoice treatment | Finance / CA | Paid launch; written approval, matching quote and tax template. Current flat 5% is provisional. |
| FIN-02 | Appointment refund posting approval | Finance | Before processing refunds; approve posting date/liability treatment and configure authorization. |
| FIN-03 | Gateway, wallet-only and split financial UAT | Finance + Engineering | Applicable paid launch; invoice, payment/JE, GL and outstanding reconciliation; capture and refund recovery. |
| FIT-01 | Recorded workout content | Content | Self launch; 2/432 existing Standard positions have URLs. Verify all launch positions playable, suitable and authorized; reuse only appropriate content. |
| FIT-02 | Sports Fitness and Performance Training curricula | Training | Respective structured programme launch; six missing Standard level curricula, 48 unique positions each if current design retained. |
| FIT-03 | Self access boundaries and renewal | Engineering + QA | Self launch; verify configured 60-minute grace, start/end and trial conversion, no premature access. |
| OPS-01 | Online cohort/trainer/schedule setup | Training | Trainer-led launch; no online cohort observed. Verify manual onboarding, actual commencement, capacity and attendance. |
| OPS-02 | Face Yoga delivery setup | Training | Face Yoga launch; qualified trainer, cohort, guided sessions and member/trainer visibility. |
| EXP-01 | Expert assignment and availability | Operations | Per service; only Dietician currently assigned, verify qualifications, replace setup-only assignment as needed, test calendar exceptions. |
| EXP-02 | Appointment delivery and recovery | Engineering + Operations | Expert launch; actual meeting access, outcomes, notifications and controlled payment verification. Concurrent capture and signed webhook replay not independently tested. |
| SOC-01 | Society invitation into running cohort | Engineering | Late-join use case; earlier source requires Open cohort, verify current code and fix if needed; preserve curriculum position. |
| SOC-02 | Society pricing and scheduling | Operations | Society launch; reconcile manually maintained pricing count with committed/paid participation, verify capacity and recurring generation. |
| SOC-03 | Historical/test records | Operations | Handover; inspect linked records, close or deactivate safely; do not delete blindly. Both existing cohorts Planned, pricing count four. |
| COR-01 | Employer funding and allocation walkthrough | Finance + Operations | Corporate launch; verified real funding, active employee mapping and grant/balance/GL reconciliation; no artificial production grants. |
| REF-01 | Member maturity Live compatibility | Engineering | Referral launch; earlier controller Test credential restriction needs confirmation against deployed source and correction if present. Both policies disabled. |
| REF-02 | Ambassador settlement | Engineering + Finance | Ambassador launch; earlier source lacks complete cash settlement transition; verify and implement approved payout audit and reconciliation. |
| ASM-01 | Assessment scoring rules and metric input mappings | Training + QA | Assessment sign-off; verify effective rules, template selection, boundary/missing values and expected outputs. |
| SEC-01 | ERP Desk roles and access | Engineering + Operations | Handover; no Club100-named roles found, inspect actual permissions and test named users. |
| SEC-02 | Effective currency precision | Finance + Engineering | Finance sign-off; blank system setting, verify currency rounding and invoice totals. |
| REL-01 | Production deployment evidence | Engineering | Release sign-off; exact PWA/WP commits/build and expert release backup/rollback references. |
| REL-02 | Operational walkthrough and mobile verification | Operations + QA | Per offering; validate guides and train staff, record evidence and deviations. |
| NUT-01 | Full Diet & Nutrition programme | Product | Deferred; retain Draft/unpublished. Standalone consultation remains separate. |

## Closure procedure

For each item, record status (Open / In Progress / Verified / Deferred), responsible person, date, source/commit or test record, result and approval. Do not close an item solely because DocTypes exist. Revisit applicable launch gates in [12_PRODUCTION_READINESS.md](12_PRODUCTION_READINESS.md). Keep secrets and member health/payment details out of Git.
