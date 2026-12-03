# Corporate wellness and employee wallets

Version 0.2 • 3 December 2026 • Production metadata reviewed; first employer walkthrough pending

## Scope and prerequisites

ERP Desk is the corporate administration interface; HR portal and personal top-ups are deferred. One member wallet can contain separate Corporate, Referral and Promotion grants. Corporate funding is not a membership purchase. Require Administrator or System Manager for funding and allocations, an existing Club100 company, INR, approved bank and receivable accounts, configured corporate wallet liability account and Finance approval of actual receipt. See 01_PLATFORM_FOUNDATION.md and 11_PAYMENTS_AND_ACCOUNTING.md. Do not create synthetic production receipts. Razorpay Test mode remains in place; corporate bank funding is separate from gateway checkout, and no live payment UAT is claimed.

## 1. Register employer and employees

1. In ERP Desk search Customer → New. Create the employer using approved legal name, billing details and finance-approved customer settings. Save; use the resulting Customer ID consistently.
2. Register each employee through normal Club100 registration; obtain their Club100 Member ID. Do not create duplicate member accounts or require a paid fitness membership merely to allocate credits.
3. Search Club100 Corporate Employee → New. Set Corporate Customer, Club100 Member, Status = Active; optional Internal Notes. Save. Unique Company–Member Key is system-generated. Repeat for each eligible employee. Existing identity cannot be edited; only status/notes can change. Deactivate rather than delete.

## 2. Record actual funding

1. Finance confirms actual bank receipt and agrees funding amount, reference and validity terms with employer. Use a unique reference of at least six characters, exactly matching the Payment Entry reference. Do not use a fabricated reference.
2. Search Club100 Corporate Credit Pool → New. Set Corporate Customer, Verified Payment / Invoice Reference, Confirmed Funded Amount (positive INR); save as Awaiting Funding. Currency, verification flag, status and key are controlled by system. Saved pools are immutable, including pending pools; resolve mistakes through Finance, never edit database values or delete. New funding needs a new tranche/reference.
3. Finance creates/submits a genuine ERPNext Payment Entry: Receive, Party Type Customer, Party employer, Company Club100, paid from approved Receivable account and paid to real Bank account (not Razorpay Clearing). Match reference_no and amount; INR, no exchange difference; retain sufficient unallocated receipt for funding. A submitted receipt alone does not establish bank settlement. Finance must verify bank evidence independently. Do not post the same receipt twice.
4. Open saved pool → Funding → Confirm Funding. Select matching submitted Payment Entry. Click Validate and Confirm. Review preview; only proceed when it passes and the amount is approved. Confirm the posting prompt. Record returned Journal Entry ID and reload.
5. Verify pool Funded, Funding Verified, Verified By/At; Journal Entry submitted and corresponding Club100 Wallet Accounting Event posted. Funding reclassifies employer receivable credit to corporate wallet liability (debit receivable, credit liability); confirm actual GL with Finance. No second receipt or employee grant is created by this action. Reconcile Legacy Funding is for approved historical funded pools only, not normal new funding. Do not bypass errors or reissue receipts if confirmation is uncertain.

## 3. Allocate credits

1. From verified Funded pool click Allocate Credits (or create Club100 Corporate Allocation Batch and select pool).
2. Set Default Valid From, Default Credit Validity = Lifetime or Expires On. For Expires On enter inclusive expiry date no earlier than valid-from. Lifetime has no expiry. Corporate Customer and Allocation Total derive automatically.
3. In Employee Allocations add Member and Credits (positive INR). Optional Valid From, Validity and Expiry Date override defaults; optional Notes. For a Lifetime override leave row expiry blank. One member per batch; 1–200 rows; employees must have active eligibility for selected employer. Use actual Member IDs, not names or mobile numbers.
4. For bulk entry click Paste CSV / TSV. Paste columns Member, Amount, Valid From, Validity, Expiry Date, Notes; header optional. Dates YYYY-MM-DD. Example only (replace placeholder IDs before use):

       Member,Amount,Valid From,Validity,Expiry Date,Notes
       MEMBER-ID-1,1000,2027-01-01,Expires On,2027-12-31,Annual wellness
       MEMBER-ID-2,1500,2027-01-01,Lifetime,,Approved lifetime credit

5. Click Add Rows, review every row and total; Save draft. No wallet credits issued until Submit. Review total against original pool amount less ALL corporate grants already issued against it, not remaining wallet balance. Spending or expiry does not automatically free allocation capacity. Submit once approved; server locks pool, checks capacity, and creates grants in one transaction. Reload and verify submitted docstatus and Wallet Grant links in every row. Do not manually add ledger rows or resubmit using a duplicate batch after an ambiguous response; inspect original batch first.

Example: ₹100,000 verified pool; 100 employees × ₹1,000 = ₹100,000 issued; ₹0 unallocated. This is illustrative, not a production record. Later funding requires a new pool.

## 4. Verify employee wallet and spending

Open Club100 Wallet by member. Refresh Balance; View → Credit Grants and View → Transactions. Verify Active wallet, Corporate source, original grant amount, validity, pool link, and matching Credit ledger event. Wallet is system-created; ledger is read-only. The summary distinguishes available, reserved, future-dated and expired unspent balances, and source-wise available funds. A future-dated grant is not immediately spendable. Expiry is inclusive; earliest-expiring usable grants are consumed before lifetime credits. Check PWA wallet balance against Desk. No manual balance adjustments.

For a controlled local checkout, choose an eligible membership or expert appointment, apply wallet amount; verify wallet-only or split gateway quote as permitted. A ₹1,000 valid grant with ₹499 eligible purchase and no other reservations leaves ₹501 after settlement. Confirm Sales Invoice, wallet settlement Journal Entry, gateway Payment Entry when applicable, source ledger spend, zero invoice outstanding and matching liability debit. Appointment production checkout is currently disabled by Test mode even for wallet-only. Do not bypass runtime flags. Promotion grants are not assumed financially backed. See finance guide for reconciliation.

## 5. Maintain and correct

Deactivate departed employees after reviewing employer agreement and existing grants. Deactivating a mapping prevents new eligible allocations but is not proof of revocation of existing credits. Corporate and Referral grants cannot be edited or directly revoked by the ordinary grant form; one-way direct revocation applies to Promotion grants only with authorized reason. Submitted batches cannot be cancelled/deleted. Use an approved audited finance reversal/refund workflow; if no supported workflow fits, escalate rather than alter ledger/GL. Do not assume expired credits are automatically refunded to employer. Confirm employer terms, actual ledger and liability disposition with Finance. Frozen wallet and reserved balances require authorized investigation. Check original event references before retrying any posting.

## 6. Troubleshooting and acceptance checklist

| Symptom | Check |
|---|---|
| Funding confirmation missing | Saved pool, System Manager role, correct status |
| Receipt rejected | Actual submitted Receive PE, employer/company/reference, real Bank and Receivable GL, INR, unallocated capacity |
| Allocate Credits missing | Funded and Funding Verified |
| Batch rejected | Active employee link, duplicate member, positive amount, valid dates, max 200, pool capacity |
| Wallet balance lower than grant | Reservations, spend, future validity, expiry, frozen status; reconcile ledger |
| Payment unavailable | Offering and gateway runtime readiness; do not override safeguards |

- [ ] Employer identity and actual bank receipt verified by Finance.
- [ ] Pool confirmation and posted accounting event/JE inspected.
- [ ] Allocation batch approved and submitted; every grant linked.
- [ ] Desk and PWA balances agree, including validity/reservations.
- [ ] Local wallet-only and split checkout, refund and reconciliation verified for applicable offering.
- [ ] Employer reporting and departure/expiry policy agreed.
- [ ] Production commercial readiness approved separately.

## Production baseline (3 December 2026)

All seven inspected DocTypes exist: Corporate Employee, Corporate Credit Pool, Corporate Allocation Batch, Corporate Allocation Line, Wallet, Wallet Grant, Wallet Ledger; each has zero records. No actual employer funding or allocation has been performed. This guide uses the supplied production metadata and earlier ERP source archive club100-mp7d5a2-erp-source.zip (corporate controllers, funding workflow, wallet Desk JS and batch validation); actual current production Desk walkthrough, permissions and accounting posting remain unverified. Some historical source comments describe local-only funding, but the inspected funding posting gate returns True subject to privileged checks. Confirm deployed behavior before first real receipt. No application changes included.

## Field reference — Club100 Corporate Employee

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Unique Company–Member Key (`employee_key`) | Data (read-only) | — |
| Corporate Customer (`corporate_customer`) | Link — Customer | Yes |
| Club100 Member (`member`) | Link — Club100 Member | Yes |
| Status (`status`) | Select — Active, Inactive | Yes |
| Internal Notes (`notes`) | Small Text | — |

## Field reference — Club100 Corporate Credit Pool

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Unique Funding Reference (`funding_event_key`) | Data (read-only) | — |
| Corporate Customer (`corporate_customer`) | Link — Customer | Yes |
| Verified Payment / Invoice Reference (`funding_reference`) | Data | Yes |
| Confirmed Funded Amount (INR) (`amount`) | Currency | Yes |
| Currency (`currency`) | Link — Currency (read-only) | Yes |
| Funding Verified by Finance (`funding_verified`) | Check (read-only) | Yes |
| Verified By (`verified_by`) | Link — User (read-only) | — |
| Verified At (`verified_at`) | Datetime (read-only) | — |
| Status (`status`) | Select — Awaiting Funding, Funded (read-only) | Yes |
| Internal Notes (`notes`) | Small Text | — |

## Field reference — Club100 Corporate Allocation Batch

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Corporate Credit Pool (`corporate_pool`) | Link — Club100 Corporate Credit Pool | Yes |
| Corporate Customer (`corporate_customer`) | Link — Customer (read-only) | — |
| Default Valid From (`valid_from`) | Date | Yes |
| Default Credit Validity (`validity_type`) | Select — Lifetime, Expires On | Yes |
| Default Expiry Date (Inclusive) (`expires_on`) | Date | — |
| Employee Allocations (`allocations`) | Table — Club100 Corporate Allocation Line | Yes |
| Total Credits To Allocate (INR) (`allocation_total`) | Currency (read-only) | — |
| Internal Notes (`notes`) | Small Text | — |

## Field reference — Club100 Corporate Allocation Line

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Club100 Member (`member`) | Link — Club100 Member | Yes |
| Credits (INR) (`amount`) | Currency | Yes |
| Valid From (Override) (`valid_from`) | Date | — |
| Validity (Override) (`validity_type`) | Select — Lifetime, Expires On | — |
| Expiry Date (Override) (`expires_on`) | Date | — |
| Issued Wallet Grant (`wallet_grant`) | Link — Club100 Wallet Grant (read-only) | — |
| Allocation Notes (`notes`) | Small Text | — |

## Field reference — Club100 Wallet Grant

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Unique Allocation Reference (`source_event_key`) | Data (read-only) | — |
| Member (`member`) | Link — Club100 Member | Yes |
| Wallet (`wallet`) | Link — Club100 Wallet (read-only) | — |
| Funding Source (`source_type`) | Select — Corporate, Referral, Promotion | Yes |
| Corporate Credit Pool (`corporate_pool`) | Link — Club100 Corporate Credit Pool | — |
| Corporate Customer (`corporate_customer`) | Link — Customer (read-only) | — |
| Funding / Approval Reference (`funding_reference`) | Data (read-only) | — |
| Corporate Funding Verified by Admin (`funding_verified`) | Check (read-only) | — |
| Referral Reward (`referral_reward`) | Link — Club100 Referral Reward | — |
| Credit Amount (INR) (`amount`) | Currency | Yes |
| Currency (`currency`) | Link — Currency (read-only) | Yes |
| Valid From (`valid_from`) | Date | Yes |
| Credit Validity (`validity_type`) | Select — Expires On, Lifetime | Yes |
| Expiry Date (Inclusive) (`expires_on`) | Date | — |
| Status (`status`) | Select — Active, Revoked | Yes |
| Internal Notes (`notes`) | Small Text | — |
| Revocation Reason (`revocation_reason`) | Small Text | — |
| Revoked By (`revoked_by`) | Link — User (read-only) | — |
| Revoked On (`revoked_on`) | Datetime (read-only) | — |

## Field reference — Club100 Wallet

| Field | Type / options | Required |
|---|---|---|
| Member (`member`) | Link — Club100 Member (read-only) | Yes |
| Currency (`currency`) | Link — Currency (read-only) | Yes |
| Status (`status`) | Select — Active, Frozen (read-only) | Yes |

## Field reference — Club100 Wallet Ledger

| Field | Type / options | Required |
|---|---|---|
| Unique Ledger Event (`event_key`) | Data (read-only) | Yes |
| Wallet (`wallet`) | Link — Club100 Wallet (read-only) | Yes |
| Member (`member`) | Link — Club100 Member (read-only) | Yes |
| Credit Grant (`grant`) | Link — Club100 Wallet Grant (read-only) | Yes |
| Transaction Type (`entry_type`) | Select — Credit, Spend, Refund, Reversal, Expiry (read-only) | Yes |
| Signed Amount (INR) (`amount`) | Currency (read-only) | Yes |
| Currency (`currency`) | Link — Currency (read-only) | Yes |
| Business Reference (`reference`) | Data (read-only) | — |
| Notes (`notes`) | Small Text (read-only) | — |
