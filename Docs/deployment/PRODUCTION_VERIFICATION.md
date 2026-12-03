# Production verification
Record date, tester, target commit, actual result and evidence for each release. Do not mark untested items passed.

## ERP and catalogue
Check compose ps, worker/scheduler logs, migration success. Console:
```python
from club100_core.api import appointment_runtime as runtime
print(frappe.as_json(dict(access=runtime.access_enabled(), checkout=runtime.checkout_enabled(), recovery=runtime.recovery_enabled(), gateway_mode_valid=runtime.mode_ok(), liability_account=runtime.liability_account())))
```
Prelaunch expected true/false/false/false and production liability account. Launch expected checkout/recovery and gateway valid true after approved configuration; verify instead of assuming. Verify notification settings, scheduler, no local UAT flags.
```bash
curl -fsS 'https://erp.club100.fit/api/method/club100_core.api.program_catalogue.website_catalogue' | python3 -m json.tool
```
Initial baseline: version 1, website, INR, 25 published offerings, 23 checkoutAvailable, 4 positive duration prices each. Sports/Performance Self unavailable; do not confuse public catalogue with actual gateway availability. Confirm monthly equivalent and totals.

## WordPress
Incognito desktop/mobile: homepage, hero, navigation, Fitness, Wellness, Women Care, specialized programmes, expert storefront, Corporate enquiry form. Check `/ways-to-train/?program=general-fitness`, weight-management and sports-fitness, generic page; selected heading, prices 499/899/1199/1899/2899 annually, buttons and restricted Self. Join page selects programme/plan/duration, totals and production registration links. Free-trial section conditional, not present by default; overlay trigger and returning browser persistence preserved. Confirm no unintended test charges.

## PWA
Login/logout, dashboard, Explore, pricing, free trial, membership selection, schedule, wallet, appointments, trainer views, PWA installation/update and push subscription. Test production payment only with approved live setup. Verify actual enrollment, invoice, Payment Entry/GL, wallet allocation/reservation, idempotent verification, referral reward policy, renewal, trainer-led onboarding, appointment delivery, cancellation/refund and notifications. Verify unauthorized access rejected. For live financial testing use controlled real transactions with approved reversal plan; no local test data migration.

## Release gates
Production catalogue and Everyday Fitness rendering verified 2 Dec. Join page and wider browser flows still pending. npm production audit 0, dev audit 4 moderate, lint 22 warnings/0 errors locally. Dedicated concurrency, signed webhook replay, email/trainer notification work not proven in production. Refund posting approval and live payments pending. Document outcomes before commercial go-live.

## Fitness storefront verification (Explore passed; detail smoke pending)
Confirm five active Fitness programmes ordered 10/20/30/40/50, all with three-month reassessment intervals, approved text and public image URLs. Check each URL returns an image and all five PWA Explore cards/detail pages render correctly. Recheck catalogue pricing and 23 available combinations. Record actual results; successful preflight is not production verification.

## Self and wellness verification
Self plan 4 workouts/week and 60 minutes grace confirmed both sites. Test locked before start, available at start and through prescribed duration plus grace, expired immediately after. Video authorization boundary UAT pending. Wellness staging: verify two Draft records, publish_to_app=0, correct image URLs and checksums, no new offerings or public purchase paths; replay preflight should report existing matching drafts.

## Face Yoga release smoke
Verify running ERP code (not just host Git), public catalogue one FACE-YOGA Group offering with four approved totals 1299/3297/5994/10788; five fitness programmes unchanged, Diet & Nutrition absent. WordPress directory/detail show availability and dynamic pricing, Join Now routes to correct programme/plan, no Self trial. PWA Explore and checkout correct. Final live payment smoke, trainer visibility/join, attendance and capacity enforcement pending; verify onboarding commencement, no curriculum requirement, correct validity and accounting. Verify production trainer/cohort/session setup separately; never copy test cohort.

## Expert storefront release checks (pending)
Guest expert_services.website_catalogue returns version 1, website, INR, approved prices and durations; no trainer IDs, billing items or schedules. Verify unpublished/inactive excluded and runtime disabled/no eligible expert disables booking. Test WordPress cards and detail pages, API failure fallback, direct PWA URL, existing login and fresh registration, appointment-only customer with onboarding Not Started, Dashboard onboarding retained. Verify submitted SI/PE and zero invoice outstanding. Local appointment o5atcsvqde confirmed 3 Dec, member C100-MEM-00308 Active/Not Started, zero enrollments, captured ₹499, SI/PE references 00053; voucher submission not independently verified.
