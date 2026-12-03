# Referral and Ambassador — operations guide

Version 0.2 • Production metadata reviewed 3 December 2026

## Scope and production baseline

Direct member referrals earn wallet credit; approved ambassadors earn cash commissions under separate policies. This guide covers setup, attribution, payment evidence, approval and maturity. Production metadata and earlier ERP source archive `club100-mp7d5a2-erp-source.zip` were reviewed. The archive predates the deployed image: recheck deployed controllers before activation. Razorpay remains in Test mode by decision.

| Production DocType | Count | Action |
|---|---:|---|
| Club100 Referral Policy | 2 | Both disabled; retain until launch checks pass |
| Club100 Referral Partner | 2 | Review status, type and agreement |
| Club100 Referral Campaign | 0 | Optional |
| Club100 Referral Attribution | 0 | Trusted customer flow |
| Club100 Referral Reward | 0 | Verified membership payment |

## 1. Prerequisites

Active member accounts, eligible paid membership offerings, billing and invoice settlement, unified wallet, referral expense/liability accounts, scheduler and gateway verification. Finance approves rates, eligible evidence, liability posting and payout/reversal policy. See launch blockers below. No synthetic production rewards.

## 2. Configure policies in ERP Desk

Search **Club100 Referral Policy**. Open existing records; do not create duplicate enabled policies. Current production values:

| Field | Member Credit | Ambassador Cash |
|---|---|---|
| Policy Code | MEMBER-CREDIT-V1 | AMBASSADOR-CASH-V1 |
| Reward Track | Member Credit | Ambassador Cash |
| First Purchase (%) | 10 | 15 |
| Renewal (%) | 2 | 5 |
| Currency | INR | INR |
| Minimum Purchase Duration (Months) | 1 | 1 |
| Enabled | No | No |

Keep disabled pending approval and validation. Policy notes state direct referrals only and 30-day hold configured separately. Reviewed source uses `club100_referral_hold_days` (default 30, range 14–180 whole days); effective production value needs confirmation. Maturity = later of payment and start date plus hold days; code uses enrollment date/creation fallback when start is absent. Check trainer-led pending-start cases; do not assume subsequent onboarding recalculates maturity.

## 3. Configure partners

Search **Club100 Referral Partner**. Authenticated member referral feature creates an Active Member Advocate linked to the member or returns the existing active code (`ensure_my_referral_code`). One partner per member. Do not duplicate or rotate existing codes.

For an external ambassador, create a partner: unique Referral Code (6–20 uppercase letters/digits), Partner Type Ambassador, Display Name, Status Pending, category, contact email and optional linked member. Record actual agreement acceptance before activation. Reviewed controller requires agreement date and records approval user/date when activated. Suspend or close per agreement, reviewing outstanding obligations separately. No automatic cash disbursement.

## 4. Optional campaign

Search **Club100 Referral Campaign**, create unique code, title, type, optional partner, channel and dates, save Draft, then activate after approval. Reviewed capture code checks Active status and matching partner if supplied; do not assume start/end dates alone enforce eligibility. Verify campaign capture in the actual link flow before advertising tracking.

## 5. Attribution walkthrough

Use the actual PWA shareable link or approved ambassador link. Test in a fresh browser session with a new member before checkout. Check code survives registration and a single Captured attribution links member, partner, policy, captured rates, currency and duration. Reviewed service rejects self-referral, inactive partners, disabled policies, overwriting existing attribution, claims after a paid enrollment or after a pending gateway order starts. Public validation returns validity rather than earnings or identities. Do not overwrite captured terms. Free trials are not qualifying payments.

## 6. Verify and settle rewards

Verified Razorpay membership capture creates an idempotent reward (`RPAY:<payment_id>`). Prior Paid enrollments determine first purchase versus renewal. Standalone appointments and wallet-only purchases are not supported reward triggers in reviewed code. Initial gross estimate is On Hold/Unverified, not payable.

For submitted invoice evidence, net eligible gateway share = invoice net total × gateway tender / invoice gross total. Wallet tender excluded; reconcile hybrid discounts. Illustrative INR 10,000 eligible net basis gives member first/renewal INR 1,000/200 and ambassador INR 1,500/500.

Automatic Member Credit approval is enabled by default in reviewed code, requires actual submitted INR invoice, qualifying single line, positive tax breakdown and zero outstanding. Unsupported or missing invoice evidence goes to review. The reviewed `verified_basis_evidence` no longer accepts a local tax-snapshot fallback. Automatic approval uses Lifetime validity. Never edit calculated values, references, snapshots or verification flags to force approval.

Finance verification is bench-only for Administrator/System Manager in reviewed source: `club100_core.referrals.settlement.finance_verify_reward(reward_name, verified_net_basis, finance_proof_reference, validity_type='Lifetime', expires_on=None, commit=True)`. Independently establish net-of-tax eligible externally paid amount (positive, no more than verified gateway tender), real proof reference and refund status. Only execute for actual approved evidence; use dedicated transaction, explicit rollback after any commit=False simulation. Lifetime has no expiry; explicit expiry cannot precede maturity. Approval is not settlement.

Member credit maturity requires Approved/Verified, maturity reached, active member advocate, matching attribution/payment, no refund case, independent captured/non-refunded gateway evidence and financial backing. Trusted settlement creates linked Referral Wallet Grant, ledger and accounting records, then marks reward Available. Verify unique grant and balanced posting; no duplicate manual credits. Scheduler processes eligible member rewards; investigate failures rather than forcing state.

Ambassador: finance approval can record verified commission, but earlier code returns `deferred_no_cash_transfer` and has no supported Approved-to-Paid transition. Manual cash payout is a business intention, not a completed ERP settlement workflow. Establish approved payable/payout and reconciliation workflow before activating track; do not mark Paid using unsupported edits.

## 7. Refunds and maintenance

Use trusted refund preflight/reversal and reconciliation. Reviewed reversal blocks automatic recovery when referral credits are spent or reserved; escalate finance review. Never delete reward or directly adjust ledger. Disabling policy blocks new attribution but may not stop processing already captured rewards. Review existing obligations before changing policies. Keep snapshots and historical evidence.

## 8. Launch blockers and verification

Earlier `settlement.py` function `_gateway_is_captured_without_refund` explicitly requires `rzp_test_` credentials. If deployed code still contains this restriction, member rewards cannot mature using Live credentials. Verify deployed code; do not remove blindly or switch mode to bypass. Plan a focused live-compatible verification change and UAT if confirmed. Ambassador cash payout is separately incomplete in reviewed source. Keep both policies disabled pending applicable checks.

Read-only production host inspection:

    cd /opt/Club100/backend/club100_core
    git grep -n -E 'requires Razorpay TEST credentials|deferred_no_cash_transfer|def _gateway_is_captured_without_refund|club100_referral_hold_days' -- club100_core/referrals/

In production Frappe console review `club100_core.referrals.settlement.healthcheck()` and partner type/status counts without contact details or secrets. Healthcheck does not establish Live compatibility. Verify scheduler approval/maturity/reconciliation, actual shareable links, registration capture, policy snapshots, eligible test purchase, net basis, duplicate prevention, maturity/start dates, wallet/GL backing, refunds and cash payout controls. Actual production attribution and reward settlement remain unverified. Use local tests or expressly authorized controlled production tests only.

## 9. Field reference

Production schema from 3 December 2026. Required/read-only flags are schema flags; conditional controller rules also apply. Editable fields may still be protected by trusted service logic.

## Field reference — Club100 Referral Policy

| Field (internal key) | Type / options | Required | Read only |
|---|---|---|---|
| Policy Code (`policy_code`) | Data | Yes | No |
| Reward Track (`reward_track`) | Select — Member Credit, Ambassador Cash | Yes | No |
| Enabled (`enabled`) | Check | No | No |
| First Purchase (%) (`first_purchase_rate`) | Percent | Yes | No |
| Renewal (%) (`renewal_rate`) | Percent | Yes | No |
| Currency (`currency`) | Link — Currency | Yes | No |
| Minimum Purchase Duration (Months) (`minimum_duration_months`) | Int | Yes | No |
| Terms / Operational Notes (`notes`) | Small Text | No | No |

## Field reference — Club100 Referral Partner

| Field (internal key) | Type / options | Required | Read only |
|---|---|---|---|
| Referral Code (`partner_code`) | Data | Yes | No |
| Partner Type (`partner_type`) | Select — Member Advocate, Ambassador | Yes | No |
| Member (Optional for External Influencers) (`member`) | Link — Club100 Member | No | No |
| Display Name (`display_name`) | Data | Yes | No |
| Status (`status`) | Select — Pending, Active, Suspended, Closed | Yes | No |
| Ambassador Category (`partner_category`) | Select — Individual, Influencer, Community / Society, Other | No | No |
| Contact Email (`contact_email`) | Data — Email | No | No |
| Approved By (`approved_by`) | Link — User | No | Yes |
| Approved On (`approved_on`) | Datetime | No | Yes |
| Agreement Accepted On (`agreement_accepted_on`) | Datetime | No | No |
| Internal Notes (`notes`) | Small Text | No | No |

## Field reference — Club100 Referral Campaign

| Field (internal key) | Type / options | Required | Read only |
|---|---|---|---|
| Campaign Code (`campaign_code`) | Data | Yes | No |
| Campaign Title (`title`) | Data | Yes | No |
| Partner (Optional) (`partner`) | Link — Club100 Referral Partner | No | No |
| Campaign Type (`campaign_type`) | Select — Member Referral, Influencer, Community / Society, Other | Yes | No |
| Primary Channel (`channel`) | Select — WhatsApp, Instagram, YouTube, LinkedIn, Offline / Event, Other | No | No |
| Status (`status`) | Select — Draft, Active, Paused, Closed | Yes | No |
| Starts On (`starts_on`) | Date | No | No |
| Ends On (`ends_on`) | Date | No | No |
| Brief / Deliverables / Internal Notes (`notes`) | Small Text | No | No |

## Field reference — Club100 Referral Attribution

| Field (internal key) | Type / options | Required | Read only |
|---|---|---|---|
| Referred Member (`referred_member`) | Link — Club100 Member | Yes | No |
| Referral Partner (`partner`) | Link — Club100 Referral Partner | Yes | No |
| Referral Code at Capture (`referral_code`) | Data | Yes | Yes |
| Reward Track at Capture (`reward_track`) | Select — Member Credit, Ambassador Cash | Yes | Yes |
| Policy at Capture (`policy`) | Link — Club100 Referral Policy | Yes | Yes |
| First Purchase Rate Snapshot (`first_rate`) | Percent | No | Yes |
| Renewal Rate Snapshot (`renewal_rate`) | Percent | No | Yes |
| Currency Snapshot (`currency`) | Link — Currency | No | Yes |
| Minimum Duration Snapshot (`minimum_duration_months`) | Int | No | Yes |
| Campaign (Optional) (`campaign`) | Link — Club100 Referral Campaign | No | No |
| Source (`source`) | Select — Member PWA, Website, Ambassador Link, Admin | No | No |
| Status (`status`) | Select — Captured, Invalidated | Yes | No |
| Captured On (`captured_on`) | Datetime | No | Yes |
| Internal Notes (`notes`) | Small Text | No | No |

## Field reference — Club100 Referral Reward

| Field (internal key) | Type / options | Required | Read only |
|---|---|---|---|
| Unique Payment Event Key (`event_key`) | Data | Yes | Yes |
| Referral Attribution (`attribution`) | Link — Club100 Referral Attribution | Yes | Yes |
| Referral Partner (`partner`) | Link — Club100 Referral Partner | Yes | Yes |
| Referred Member (`referred_member`) | Link — Club100 Member | Yes | Yes |
| Enrollment (`enrollment`) | Link — Club100 Enrollment | Yes | Yes |
| Payment Reference (`payment_reference`) | Data | Yes | Yes |
| Reward Track (`reward_track`) | Select — Member Credit, Ambassador Cash | No | Yes |
| Reward Event (`reward_event`) | Select — First Purchase, Renewal, Adjustment | No | Yes |
| Provisional Payment Basis (Gross Until Verified) (`basis_amount`) | Currency | No | Yes |
| Reward Rate (`rate`) | Percent | No | Yes |
| Provisional Reward Estimate (`reward_amount`) | Currency | No | Yes |
| Currency (`currency`) | Link — Currency | No | Yes |
| Reward Basis Verification (`basis_verification_status`) | Select — Unverified, Verified | Yes | Yes |
| Status (`status`) | Select — Pending, Approved, Available, On Hold, Redeemed, Paid, Reversed | Yes | No |
| Eligible On (`eligible_on`) | Date | No | No |
| Cash Payout / Membership Credit Reference (`settlement_reference`) | Data | No | No |
| Settled On (`settled_on`) | Datetime | No | No |
| Internal Notes (`notes`) | Small Text | No | No |
| Finance-Verified Eligible Basis (Excl. Tax) (`verified_basis_amount`) | Currency | No | Yes |
| Finance-Verified Reward (`verified_reward_amount`) | Currency | No | Yes |
| Finance / Invoice Verification Reference (`finance_proof_reference`) | Data | No | Yes |
| Verified By (`finance_verified_by`) | Link — User | No | Yes |
| Finance Verified On (`finance_verified_on`) | Datetime | No | Yes |
| Member Credit Validity (`credit_validity_type`) | Select — Lifetime, Expires On | No | Yes |
| Member Credit Expiry (`credit_expires_on`) | Date | No | Yes |
| Captured Checkout GST Rate (Local Pilot) (`auto_tax_rate_percent`) | Percent | No | Yes |
| Basis Evidence Type (`basis_evidence_type`) | Select — Finance, Submitted Invoice, Local Tax Snapshot | No | Yes |

