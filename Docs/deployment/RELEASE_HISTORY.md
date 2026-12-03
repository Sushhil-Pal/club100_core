# Release history
## 2026-12-02 — pre-commercial launch
| Component | Branch | Deployed commit |
|---|---|---|
| ERP | main | 27ff347 |
| PWA | main | 6ef9702 |
| WordPress | feature/homepage-hero | 1035619 |

ERP appointment recovery, delivery, cancellation/refund, finance desk, notifications and runtime controls deployed; local UAT covered wallet-only/gateway/split payments and refunds, sequential replay and access controls. Production runtime configuration verified after restart, live gateway not configured. PWA lockfile remediation deployed; production audit zero, four moderate dev findings deferred. WordPress catalogue integration deployed. Empty catalogue diagnosed as missing business data, not connectivity. Rollback simulation and committed initialization successful: five default pricing masters, 20 duration rows, 25 offerings; public API returned 23 available. Everyday Fitness screenshot verified all five annual starting prices and enabled buttons. No code change needed for catalogue fix.

Pending: programme content/images, reassessment and Self access settings, wellness catalogue, expert services/availability, live gateway, refund approval, broader browser and production end-to-end smoke. Dedicated concurrency tests and email/trainer notifications deferred. Actual backup completion not evidenced here. No commercial go-live yet.

## Future entry template
Date / release owner / component commits / previous commits / migration / business data / site config / backup evidence / deployment steps / verification evidence / rollback / known issues and deferred work / commercial status.

## 2026-12-02 — fitness storefront configuration bundle prepared
Five local programme records exported with original WebP files and verified SHA-256 hashes. Added scoped storefront/reassessment utility and deployment instructions. Production import and browser verification pending; record actual commit and results after execution.

## 2026-12-02 — fitness storefront and Self configuration applied
Production Git 13e1238; DB/config/public/private backup completed 22:35 IST, prefix 20261202_223458. Five fitness records committed; Explore screenshot verified all five images, pricing and plan availability. Detail/navigation smoke and direct HTTP checks not evidenced. Three-month reassessment configured. Self grace saved at 60 minutes on both sites, four workouts/week unchanged. Corrected Linux path capitalization. Wellness draft bundle prepared; actual import and commercial approval pending.

## 2026-12-03 — wellness master deployed; Face Yoga local UAT
Production commit d17979c; backup prefix 20261203_083427 (database, config and files). Both wellness drafts created, image URLs recorded, repeat preflight passed. Face Yoga local website enrollment C100-ENR-00304: 12 months, INR 10,788, verified test capture, invoice ACC-SINV-2026-00052 and payment ACC-PAY-2026-00052 submitted, outstanding zero, GST 513.71, balanced GL. Pending onboarding UI verified; public online cohort capacity 10, guided session without workout format, manual onboarding and member session visibility verified. Active/Paid/Completed, validity 2026-12-03 through 2027-12-02, no fitness level. Trainer join/attendance and capacity enforcement not tested. Production Face Yoga activation pending. Full Diet & Nutrition implementation deferred until after production setup; keep Draft/unpublished. Standalone expert consultations remain separate.

## 3 Dec 2026 — Expert storefront (local preparation)
ERP 4c856e4 removes fitness onboarding checks for active appointment members; PWA aa2ef62 preserves expert login destination and allows appointment-only journeys; build passed. Existing member booking UAT passed, Dashboard still triggers onboarding. Fresh registration regression passed subsequently; independent financial voucher inspection outstanding. Public catalogue and WordPress patches prepared, deployment not yet verified.

### 2026-12-03 — Book an Expert storefront local UAT

- ERP appointment-only customer change: 4c856e4.
- PWA authentication and onboarding change: aa2ef62.
- Appointment-only customers can book without fitness
  onboarding or an active fitness membership.
- Dashboard access continues to require fitness onboarding.
- Local appointment o5atcsvqde confirmed with verified
  gateway capture of INR 499.
- Member C100-MEM-00308 remained Active with onboarding
  Not Started and zero enrollments.
- Expert catalogue simulation, commit and repeat simulation passed.
- Public catalogue API and WordPress integration passed.
- Fresh registration from WordPress Book Now passed.
- Expert storefront desktop visual verification passed.
- Production deployment and live payment verification pending.
