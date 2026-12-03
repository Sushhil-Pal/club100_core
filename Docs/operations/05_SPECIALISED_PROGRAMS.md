# Specialised programmes — guided memberships

Version 0.2 • 3 December 2026 • Administrator working guide

## Face Yoga & Natural Rejuvenation (approved)
Create/verify Club100 Program name Face Yoga & Natural Rejuvenation, code FACE-YOGA, Guided Program, Online, Individual, capacity 10, three sessions/week, 30 minutes, assessment/reassessment off, personalised guidance off, payment required, category Wellness, approved image and content. Active, publish to app when operationally ready. Create Group offering with Default Plan Pricing, website/app publication, new purchases and renewals. Rates ₹1299/1099/999/899 per month for 1/3/6/12 months. No structured fitness curriculum or fitness level required. Follow guide 04 to create cohort, guided session title, trainer and manually onboard paid members. Do not populate workout format merely to satisfy legacy fitness workflow.

WordPress existing page `wellness/face-yoga` maps `c100_erp_program_code` to FACE-YOGA; `c100_program_session_facts` lists actual session frequency, duration and max participants. Use the exact metadata setup command in ../deployment/PRODUCTION_CONFIGURATION.md; resolve page by path, not local ID. Verify Join route and correct term totals. Initial setup_face_yoga.py validates approved commercial configuration and rejects divergence.

## Future programmes
Personalized Diet & Nutrition (DIET-NUTRITION) remains Draft, unpublished, without commercial offering; full continuous diet membership deferred. Do not confuse it with standalone Dietician Consultation. Other specialised pages remain coming soon unless approved delivery and pricing exist. For a new guided offering, define frequency, actual deliverables, capacity, assessment and guidance policy, eligible plan, term pricing, storefront mapping, trainer and session workflow before activation. Do not publish unapproved programme recommendations.

## Face Yoga — operational setup walkthrough

1. Reuse the published FACE-YOGA master and Group offering; verify approved prices and duration. Do not run setup utilities to overwrite later approved commercial changes.
2. In Club100 Trainer, confirm a qualified active online instructor and working trainer login.
3. In Club100 Cohort, set Program = Face Yoga & Natural Rejuvenation, Plan = Group, Public/Online, capacity 10, primary trainer, agreed start date, Asia/Kolkata, and Open when ready. Leave fitness level blank, society pricing and automatic society scheduling disabled. Set matching meeting provider and URL.
4. In Club100 Session, create three future sessions per week, 30 minutes each, with matching programme, cohort, trainer, Online delivery and Scheduled status. Enter Guided Session Title (e.g. Face Yoga — Guided Practice); leave Workout Format and Society Curriculum empty. Verify date, duration and meeting link.
5. Follow guide 04 to complete training onboarding for each paid member. Verify validity from actual commencement, unchanged invoice/payment dates, no structured fitness level, and correct session visibility.
6. Verify the WordPress detail and Join pages and member/trainer PWA delivery. Production cohort audit on 3 December showed no online cohorts yet. Local enrollment and member session visibility passed; production delivery and real payments are not verified. Keep Diet & Nutrition deferred.
