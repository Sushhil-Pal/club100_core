# Club100 business configuration and operations

Version 0.2 • 3 December 2026 • Administrator working guide

Use these guides in ERP Desk (https://erp.club100.fit/app). Search for the exact DocType name in the search bar, open its list, choose Add/New, complete fields, Save; Submit only where explicitly specified. Use authorized administrator or finance accounts. Technical deployment remains in ../deployment/README.md. Do not copy UAT members, trainers, orders, credentials or payment evidence into production.

## Guide index and order

| Guide | Purpose |
|---|---|
| [01_PLATFORM_FOUNDATION.md](01_PLATFORM_FOUNDATION.md) | Company, trainers and shared dependencies |
| [02_FITNESS_PROGRAMS.md](02_FITNESS_PROGRAMS.md) | Programs, plans, offerings and curriculum |
| [03_SELF_MEMBERSHIP.md](03_SELF_MEMBERSHIP.md) | Recorded training and trials |
| [04_TRAINER_LED_MEMBERSHIPS.md](04_TRAINER_LED_MEMBERSHIPS.md) | Group, Group Plus, Focus and Coach |
| [05_SPECIALISED_PROGRAMS.md](05_SPECIALISED_PROGRAMS.md) | Face Yoga and unpublished future offerings |
| [06_EXPERT_APPOINTMENTS.md](06_EXPERT_APPOINTMENTS.md) | One-to-one service setup and delivery |
| [07_SOCIETY_PROGRAMS.md](07_SOCIETY_PROGRAMS.md) | Onsite programme setup |
| [08_CORPORATE_WELLNESS.md](08_CORPORATE_WELLNESS.md) | Employer funding and employee wallet |
| [09_REFERRAL_AND_AMBASSADOR.md](09_REFERRAL_AND_AMBASSADOR.md) | Referral policies and settlement |
| [10_ASSESSMENTS.md](10_ASSESSMENTS.md) | Inputs, metrics, templates and scoring |
| [11_PAYMENTS_AND_ACCOUNTING.md](11_PAYMENTS_AND_ACCOUNTING.md) | Payment and financial controls |
| [12_PRODUCTION_READINESS.md](12_PRODUCTION_READINESS.md) | Offering-specific launch gates |
| [13_OUTSTANDING_REQUIREMENTS.md](13_OUTSTANDING_REQUIREMENTS.md) | Consolidated open tasks and deferred requirements |

## Evidence and scope
Based on supplied ERP source archives, local UAT and December 2–3 production inspections. The offering guides were incrementally updated against production metadata; some controller source predates the deployed image. Verify current source for untested behaviour. Metadata review is not end-to-end workflow certification. No production data or configuration was modified by this documentation exercise. Actual assessment rules, video playback, financial transactions, operational delivery and several launch gates remain unverified; see guides 12 and 13. Razorpay remains Test and Diet & Nutrition membership remains deferred.

For fresh setup, begin with guide 01 and use guide 11 for finance prerequisites; configure assessment masters (10) before assessment-dependent fitness offerings (02–04). Then configure relevant specialised programmes, experts, societies, corporate or referral workflows (05–09). Complete delivery resources before channel publication; use guides 12 and 13 before commercial release. Verify in local UAT before applying actual records to production. Capture record IDs, approvals, dates and verification results in the deployment release history. Never store passwords, keys or member health information in Git.
