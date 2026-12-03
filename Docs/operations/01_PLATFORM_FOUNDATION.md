# Platform foundation and trainers

Version 0.2 • 3 December 2026 • Administrator working guide

1. Verify Company Club100, INR currency, site timezone, chart of accounts and required sales items with Finance. Use production account names ending C100 where applicable, not local Club accounts. See [production configuration](../deployment/PRODUCTION_CONFIGURATION.md).
2. Ensure Services Item Group and Nos UOM exist. Create enabled non-stock sales Items for service billing; use service/plan pricing rather than Item standard rate. Confirm tax configuration separately.
3. Create a real trainer in Club100 Trainer with name, mobile, email, type, status and approved certifications. Link the actual User account with the appropriate trainer permissions; do not give trainers administrator access. Verify trainer login in PWA. Upload a consented profile photo, bio and online/offline eligibility. Set capacity based on actual delivery ability.
4. Create/review Club100 Workout Format records Power, Flow, Pulse and Play; enter preparation guidance and default equipment. These are shared by sessions and structured curricula.
5. Confirm public image files are available and correct, and WordPress/PWA point to the intended ERP environment. No credentials in public metadata.

Production snapshot: three trainer records, two Active and one Inactive as of Dec 3 inspection; online eligibility alone is not evidence of professional qualification. Assign only appropriately qualified personnel. Deactivate unavailable trainers after reviewing future bookings and sessions, rather than deleting referenced records.

## Fresh installation: ordered setup and acceptance

Use ERP Desk as an authorized administrator. Complete technical deployment first; see [deployment runbook](../deployment/README.md). For an existing production site, inspect existing records rather than recreating them. Test changes locally first.

| Order | Record / setting | Action and acceptance |
|---|---|---|
| 1 | System Settings | Set Indian timezone, date and time format; verify currency precision with Finance. |
| 2 | Company, Currency | Create or verify Club100 (C100), India, INR; finance confirms fiscal year, chart and company defaults. |
| 3 | Account | Create/verify the six leaf accounts below under appropriate account groups. Confirm tax and income/receivable/bank defaults with Finance. |
| 4 | Item Group, UOM, Item | Verify Services and Nos; create nine enabled non-stock sales items as listed in [accounting](11_PAYMENTS_AND_ACCOUNTING.md). |
| 5 | Sales Taxes and Charges Template | Configure only finance-approved tax treatment; existing 5% is provisional. Set matching site configuration through the deployment runbook. |
| 6 | User and Trainer | Establish named accounts and minimum necessary permissions; create qualified trainer profiles using fields below. Verify separate member/trainer access. |
| 7 | Workout Format | Create Power, Flow, Pulse, Play. Set equipment and instructions. |
| 8 | Assessment masters | Configure inputs, metrics, scoring and templates using [assessment guide](10_ASSESSMENTS.md). |
| 9 | Program, Plan, Plan Pricing, Program Offering | Follow [fitness setup](02_FITNESS_PROGRAMS.md); verify billing item and duration-specific prices. |
| 10 | Delivery resources | Configure curricula/videos, cohorts/sessions, expert assignments/availability or Society schedule as applicable. |
| 11 | Publication | Verify ERP catalogue, website and app for each offering; do not open paid checkout before payment/finance approval. |
| 12 | Scheduler and release | Verify scheduler and workers, test actual scheduled jobs in local UAT; follow [readiness checklist](12_PRODUCTION_READINESS.md). |

## Production baseline — 3 December 2026

System timezone Asia/Calcutta (equivalent to Asia/Kolkata), date format `dd-mm-yyyy`, time format `HH:mm:ss`; currency precision blank (effective default not verified). Company Club100, Currency INR, Item Group Services and UOM Nos exist. Scheduler inactive=False (individual jobs not proven by this check).

| Site configuration key | Account | Root / account type |
|---|---|---|
| `club100_accounting_corporate_liability_account` | Corporate Wallet Liability - C100 | Liability / blank |
| `club100_accounting_promotion_liability_account` | Promotion Wallet Liability - C100 | Liability / blank |
| `club100_accounting_referral_liability_account` | Referral Wallet Liability - C100 | Liability / blank |
| `club100_accounting_referral_expense_account` | Referral Reward Expense - C100 | Expense / blank |
| `club100_accounting_razorpay_clearing_account` | Razorpay Clearing - C100 | Asset / Bank |
| `club100_appointment_refund_liability_account` | Unallocated Gateway Receipts - C100 | Liability / Liability |

All six are enabled INR leaf accounts for Club100. This validates existence/classification, not financial posting or tax compliance. All five Plan membership_item links point to the matching CLUB100-SELF-MEM, CLUB100-GROUP-MEM, CLUB100-GROUP-PLUS-MEM, CLUB100-FOCUS-MEM and CLUB100-COACH-MEM items respectively. No Role name matching `%Club100%` was found. Do not infer missing functionality; inspect actual DocType permissions, API authorization and named user roles before delegation. Never grant unrestricted administrator access as a workaround.

## Field reference — Club100 Trainer

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Trainer Name (`trainer_name`) | Data | Yes |
| Mobile (`mobile`) | Data | Yes |
| Email (`email`) | Data | Yes |
| User (`user`) | Link — User | — |
| Employee (`employee`) | Link — Employee | — |
| Trainer Type (`trainer_type`) | Select — Employee, Consultant, Contract, External | Yes |
| Status (`status`) | Select — Active, Inactive | Yes |
| Bio (`bio`) | Text Editor | — |
| Certifications (`certifications`) | Small Text | — |
| Can Deliver Online (`can_deliver_online`) | Check | — |
| Can Deliver Offline (`can_deliver_offline`) | Check | — |
| Max Online Cohort Size (`max_online_cohort_size`) | Int | — |
| Notes (`notes`) | Small Text | — |
| Profile Photo (`profile_photo`) | Attach Image | — |
| Primary Location (`primary_location`) | Data | — |
| PWA Installed (`pwa_installed`) | Check (read-only) | — |
| PWA Installed On (`pwa_installed_on`) | Datetime (read-only) | — |

## Field reference — Club100 Workout Format

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Format Name (`format_name`) | Select — Power, Flow, Pulse, Play | Yes |
| Description (`description`) | Small Text | — |
| Default Items to Bring (`default_items_to_bring`) | Small Text | — |
| Preparation Instructions (`preparation_instructions`) | Small Text | — |
