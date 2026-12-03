# Payments and accounting operations

Version 0.1 • 3 December 2026 • Administrator working guide

Razorpay remains Test mode by explicit decision, 3 Dec 2026. Do not switch mode or install Live credentials as part of documentation work. Production appointment runtime requires Live mode plus access/recovery/checkout flags; service previews work while booking is disabled. Membership availability is separate; do not treat website visibility as payment readiness.

1. Finance verifies Company, sales Items, Debtors, sales income, gateway clearing (Razorpay Clearing - C100), wallet liabilities, unallocated receipt liability and approved tax templates. Existing default policy 5% inclusive GST, configurable, invoice-time snapshot; actual tax treatment and jurisdiction split require CA confirmation. No hardcoded local account names.
2. At commercial launch, backup site configuration securely, confirm no unresolved test payments, verify deployed gateway client and exact webhook handler/events, obtain activated merchant Live credentials and matching signing secret, validate capture settings and connectivity, switch mode under approved launch control. Never expose credentials or commit them. Verify membership and appointment flows independently.
3. For each controlled real transaction inspect actual Enrollment or Appointment, gateway capture, submitted Sales Invoice and Payment Entry (or wallet Journal Entry), GL, outstanding zero, snapshot, membership validity or confirmed slot. Split payment must sum to total with backed wallet balance. Reconcile capture/recovery and retries; avoid duplicate payment attempts when evidence uncertain.
4. Appointment refund posting is a separate approval gate; `club100_appointment_refund_posting_approved` unset. Use supported Desk preview/simulation/resolve after verified external refund, credit note and payment/wallet reversal. Verify no residual liability or outstanding. Do not use test evidence to approve live refunds. Email notifications disabled pending delivery readiness; push/session reminders need operational verification.
5. Preserve financial snapshots and audit trails; never use direct database updates for paid/refunded flags. See deployment/PRODUCTION_CONFIGURATION.md and PRODUCTION_VERIFICATION.md for environment-specific flags and technical steps. Production live payment, webhook, refund sign-off and accounting UAT outstanding.

## Production baseline — 3 December 2026

Source: production Administrator console accounting inspection supplied on 3 December. This is configuration evidence, not transaction UAT. Company Club100, abbreviation C100, country India, currency INR. Sales Invoice, Payment Entry, Journal Entry and GL Entry counts are all zero. Preserve the clean financial baseline; no dummy posting in production.

### ERP Desk setup sequence

1. Search **Company** and open Club100. Verify currency, fiscal year, default receivable, income, bank and cost centre settings with Finance. Do not create a second Company merely to configure Club100.
2. Search **Chart of Accounts**. Verify each named account below belongs to Club100, is enabled, is a posting leaf, has INR currency and appropriate accounting classification. Create missing accounts only under the Finance-approved parent. Verify the actual bank account used for corporate receipts and gateway settlements separately.

| Site configuration key | Production value | Intended role |
|---|---|---|
| `club100_accounting_company` | Club100 | Company |
| `club100_accounting_corporate_liability_account` | Corporate Wallet Liability - C100 | Employer-funded liability |
| `club100_accounting_promotion_liability_account` | Promotion Wallet Liability - C100 | Promotion liability |
| `club100_accounting_referral_liability_account` | Referral Wallet Liability - C100 | Referral credit liability |
| `club100_accounting_referral_expense_account` | Referral Reward Expense - C100 | Referral expense |
| `club100_accounting_razorpay_clearing_account` | Razorpay Clearing - C100 | Gateway clearing |
| `club100_accounting_expected_gst_percent` | 5 | Configured inclusive tax rate; CA approval pending |
| `club100_accounting_inclusive_tax_template` | Club100 GST 5 Percent Intra State - C100 | Selected tax template |
| `club100_accounting_self_item` | CLUB100-SELF-MEM | Existing Self configuration; not a universal fallback |
| `club100_referral_hold_days` | 30 | Reward maturity |
| `club100_appointment_refund_liability_account` | Unallocated Gateway Receipts - C100 | Previously inspected appointment refund configuration |

3. Search **Item Group** and confirm Services exists. Search **Item** and create/review the following records, using Services, approved default UOM (verify Nos), Maintain Stock off, Is Sales Item on, Disabled off, and no variants. Verify item income account defaults with Finance. The inspection confirms the item group, enabled and stock/sales flags, not UOM or account defaults.

| Item code | Offering |
|---|---|
| CLUB100-SELF-MEM | Self membership |
| CLUB100-GROUP-MEM | Group membership |
| CLUB100-GROUP-PLUS-MEM | Group Plus membership |
| CLUB100-FOCUS-MEM | Focus membership |
| CLUB100-COACH-MEM | Coach membership |
| CLUB100-DIET-CONSULT | Dietician Consultation |
| CLUB100-FITNESS-CONSULT | Personal Fitness Coaching |
| CLUB100-YOGA-PERSONAL | Personal Yoga Session |
| CLUB100-FACE-YOGA-PERSONAL | Personal Face Yoga Session |

4. Open **Club100 Plan** and verify Membership Item (`membership_item`) for each plan. Open each **Club100 Expert Service** and verify Billing Item (`billing_item`). The reviewed settlement source resolves membership items from the plan and rejects missing, disabled, stock, non-sales or variant-template items. Do not substitute the Self item. Verify specialised offering-to-plan mappings, especially Face Yoga membership versus standalone appointment. Prices originate from the commercial offering/service, not the Item master alone.
5. Search **Sales Taxes and Charges Template**. Current intra-state template is enabled, Company Club100, two On Net Total rows: Output CGST - C100 at 2.5% and Output SGST - C100 at 2.5%, both Included in Print Rate. Inter-state template is disabled, one On Net Total row Output IGST - C100 at 5%, included in print rate. Do not enable or change jurisdiction rules until CA approval. The reviewed settlement source validates company, enabled status, positive rates and inclusive tax rows. Technical configuration does not establish legal applicability.
6. Have the deployment administrator verify site configuration against the approved accounts and templates using the deployment runbook. No secrets in Git or inspection output. Do not change Razorpay mode during documentation.

### Settlement checks by payment method

| Tender | Expected verification |
|---|---|
| Gateway only | Verified capture, submitted invoice, submitted Payment Entry, zero outstanding, clearing account posting |
| Wallet only | Submitted invoice, authorized grant consumption, linked wallet Journal Entry, zero outstanding, correct source-liability reduction |
| Split | Both gateway and wallet evidence, invoice tender sum equals gross, correct GL and ledger, zero outstanding |
| Corporate funding | Actual submitted receipt, verified funding pool, funding accounting, allocation grants; see 08_CORPORATE_WELLNESS.md |
| Referral | Verified eligible basis and maturity before credit; see 09_REFERRAL_AND_AMBASSADOR.md for unresolved launch gates |

Illustrative inclusive tax: INR 499 gross at 5% = 475.24 net + 23.76 total tax (11.88 each CGST/SGST). Actual invoice rounding and the frozen commercial/tax snapshot must reconcile. Wallet is tender, not a discount on the invoice. Do not adjust captured amounts to force reconciliation.

### Transaction review procedure

- Open the actual Enrollment or Appointment in Desk. Check the payment status, frozen quote, payment reference and linked vouchers. A paid trainer-led enrollment can remain Scheduled/Pending onboarding; do not force Active to reconcile accounting.
- Open linked Sales Invoice; check submitted status, correct customer, item, company, currency, tax, gross and outstanding. Check submitted Payment Entry and/or Journal Entry as applicable. Compare General Ledger for each voucher, debit/credit balance, receivable settlement and source liabilities. Compare wallet grant and ledger movements, including outstanding reservations.
- If capture was reported but settlement failed, do not ask customer to pay again. Preserve external payment identity and use supported reconciliation/recovery with Finance. Reviewed normal accounting code persists a no-retry review state after rolling back failed local posting; confirm deployed revision before operating any recovery command.
- Reconcile gateway clearing against provider settlements and actual bank receipts, including fees and differences; finance must approve fee/tax accounting. Do not assume gross payment equals net bank settlement.
- Refunds: separate approval and verified provider evidence from accounting posting. Appointment refund approval is currently unset. Use supported cancellation/refund review operations, not manual status edits. Verify credit note, gateway refund entry and wallet restoration as applicable, and no duplicate vouchers. Wallet expiry is not automatic authorization to release a GL liability.

### Final launch checks

- [ ] Confirm account existence, company, leaf/disabled status, currency and accounting classifications.
- [ ] Confirm plan item mappings, service item mappings, income/receivable defaults and actual corporate receipt accounts.
- [ ] CA approves GST rate, jurisdiction, invoice treatment and refund posting policy.
- [ ] Verify deployed gateway handlers and scheduler; confirm no unresolved Test-mode payment before Live cutover.
- [ ] When explicitly authorized, complete Live credentials/webhook configuration and controlled actual membership and appointment UAT, including split/ wallet-only paths as applicable.
- [ ] Verify recovery, gateway settlement, corporate funding, referral accounting and refund workflows independently before enabling affected offerings.

Source review: earlier `club100-mp7d5a2-erp-source.zip`, `club100_core/accounting/settlement.py` and `normal_accounting.py`. Some older hybrid pilot modules retain local-only restrictions; do not infer current production readiness from pilot code or healthcheck labels. The deployed call paths and live transactions remain to be verified. This document is an operational guide, not finance sign-off.
