# Fitness programmes, plans and commercial offerings

Version 0.1 • 3 December 2026 • Administrator working guide

## Setup order
1. Create or verify Club100 Program: name/code, Structured Training, delivery mode, audience, session frequency/duration, cohort capacity, assessment/reassessment policy, payment required, storefront summary/image/category/order. Keep Draft until ready. Existing programmes: Everyday Fitness/general-fitness, Weight Management/weight-management, Active 50+/active-50, Sports Fitness/sports-fitness, Performance Training/performance-training. Reassessment interval 3 months where enabled.
2. Create or verify Club100 Plan for Self (Recorded), Group, Group Plus, Focus, Coach (Live Online). Set actual delivery features/capacity, assessment mode, linked non-stock membership Item, Active status and website publication. Do not invent capacities or assessment policies; review actual production plan values.
3. In Club100 Plan Pricing, select Plan, enable, add four enabled Duration Prices with duration months and monthly rate:

| Plan | 1 | 3 | 6 | 12 |
|---|---:|---:|---:|---:|
| Self | 799 | 699 | 599 | 499 |
| Group | 1299 | 1099 | 999 | 899 |
| Group Plus | 1799 | 1599 | 1399 | 1199 |
| Focus | 2499 | 2299 | 2099 | 1899 |
| Coach | 3499 | 3299 | 3099 | 2899 |

INR monthly equivalent; term total = monthly rate × duration. Approved initial prices from setup_fitness_catalogue.py. Change individual programme prices via Custom Pricing on its offering, not shared plan rates.
4. Create one Club100 Program Offering per Program × Plan, choose Default Plan Pricing (no custom rows or item override) or Custom Pricing (approved enabled duration rows). Set channel flags and new purchase/renewal flags independently. Initial 25 offerings, with Self Sports Fitness and Performance Training new purchases disabled. Do not enable unsupported delivery.
5. Prepare Standard curricula as described below, then activate programme and publish to app and appropriate website offerings. Verify public catalogue and PWA Explore, detail, quote and checkout. Website programme code mapping must match ERP; see deployment runbook. No price hardcoding.

## Curriculum and recorded content
Create Club100 Program Curriculum for each programme and supported level, track Standard, level L1/Core, L2/Strong, L3/Performance; 12 weeks, four sessions/week, repeat cycle. Add 48 unique week/session rows, actual format, title, training objective, warmup/main blocks/finisher/cooldown, intensity, equipment, duration, safety cues and approved video where needed. Activate only reviewed curricula. Do not auto-promote level. Existing schema includes legacy fitness level labels on member/cohort/enrollment; do not change those options blindly.

Existing importer covers ONLY Everyday Fitness, Weight Management and Active 50+ (9 curricula, 432 rows). In production Administrator console, read-only first:

    from club100_core.curriculum.import_standard import import_standard_curricula, verify_standard_curricula
    print(verify_standard_curricula())
    print(import_standard_curricula(dry_run=True))

Do not run dry_run=False routinely: importer replaces session rows for matching source, potentially overwriting edited video URLs. For missing curricula only, back up and review source/mapping; if existing data differs, reconcile rather than bulk import. The importer requires an explicit dry_run=False to write; use controlled transaction and commit only reviewed changes. Source standard_curricula.json ships with application. Sports/Performance curricula need separately approved content; do not duplicate another programme to satisfy eligibility. Inspect video coverage and actual playback before offering Self. For maintenance, preserve historical training journey and price snapshots. Disable new purchases or publication when withdrawing an offering; review renewal rights separately.

## Administrator procedure — create or maintain a curriculum

Validated against production metadata and sample STD-EVERYDAY-L1 on 3 December 2026. Desk navigation is by global search for the exact DocType name; button placement may vary by Frappe version.

1. Open **Club100 Workout Format** and verify Power (strength), Flow (yoga and mobility), Pulse (music-based cardio), Play (games/challenges). Maintain default items to bring and preparation instructions as appropriate. These masters already exist; do not recreate them.
2. Open **Club100 Program Curriculum**. Search for the intended program, track and level before creating a record. For an existing curriculum, open it rather than create a duplicate. For a new Standard curriculum, use a unique Curriculum Code, select Program and Standard track, set Level Code and matching Level Name, Weeks per Cycle = 12, Sessions per Week = 4, Repeat Cycle = checked. Use the existing naming convention (e.g. STD-EVERYDAY-L1); record the approved source reference. Leave Active unchecked while preparing new content.
3. In the Sessions child table add one row for each week 1–12 and session 1–4. Do not confuse the within-week Session Number with Format Session Number, which identifies the sequence within a format. Assign the workout format and session title; populate the approved exercise content and expected duration. Use the curriculum's approved format sequence, not a universal four-format rule.
4. For Standard curricula, provide content appropriate to the selected level. For Society mixed-level sessions, use Core/Strong/Performance Variation and Trainer Cues for adaptations; refer to guide 07. Society uses Power → Flow → Pulse → Play; Standard may repeat a format.
5. For a recorded session, set Video Provider = YouTube and Video URL to the approved video link. A blank URL is permitted by the DocType but does not constitute Self delivery readiness. Confirm the video corresponds to the workout, is playable by the member, and its actual duration agrees with the scheduled duration. For live-only delivery, a video is optional. Use the approved content rather than placeholder links.
6. Review the complete 48-row cycle: no duplicate or missing week/session positions, appropriate titles, levels, intensity, equipment and safe exercise instructions. Save and activate only after review. For existing active curricula, coordinate edits with operations; do not delete/rebuild rows or change positions without assessing existing journeys and scheduled workouts. Test any change locally first.
7. Verify the relevant offering and member journey in local PWA before authorizing commercial launch. Recorded Self requires playable videos and access-window UAT; trainer-led delivery requires qualified trainers, cohorts/sessions and approved content. Curriculum Active is not itself proof of delivery readiness.

### Verified example — Everyday Fitness, Core

Header: STD-EVERYDAY-L1; Standard; L1/Core; 12 weeks; 4 sessions/week; Repeat Cycle and Active checked; Source Reference: Foundation / Everyday Workout.

| Week | Session | Format | Format session | Title | Video in production |
|---|---:|---|---:|---|---|
| 1 | 1 | Power | 1 | Full-Body Basics | Missing |
| 1 | 2 | Flow | 1 | Whole-Body Mobility | YouTube URL present |
| 1 | 3 | Pulse | 1 | Cardio Foundations | YouTube URL present |
| 1 | 4 | Power | 2 | Lower Body + Core | Missing |

All four sample rows have Training Block = Learn & Adapt, duration = 50–55 min and intensity = RPE 4–5/10. The sample is existing production content, not a new exercise prescription. Duration is a Data field; use a leading numeric minute value consistent with the current scheduling parser (e.g. 50–55 min resolves to 50 minutes). Verify actual scheduled interval and playback separately.

### Production readiness snapshot — 3 December 2026

| Program | Standard curricula | Unique positions | Video URLs present |
|---|---:|---:|---:|
| Everyday Fitness | 3 | 144 | 2 |
| Weight Management | 3 | 144 | 0 |
| Active 50+ | 3 | 144 | 0 |
| Sports Fitness | 0 | 0 | 0 |
| Performance Training | 0 | 0 | 0 |
| Total | 9 | 432 | 2 |

Separate Society Everyday Fitness MIXED curriculum: 48 positions, one video URL. All ten existing curricula are active, repeat-enabled and have 48 unique positions. These counts do not establish content quality, playback or scheduling readiness. Six Standard curricula are missing for full five-programme/three-level coverage. Do not enable Self for unsupported content; review currently published Self offerings and trial eligibility before opening sales. Razorpay stays in Test mode by decision; this is not itself a universal block on all customer journeys (including wallet-only purchases). Keep commercial release controls separate from curriculum activation.

## Field reference — Club100 Program

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Program Name (`program_name`) | Data | Yes |
| Program Code (`program_code`) | Data | Yes |
| Program Delivery Model (`program_delivery_model`) | Select — Structured Training, Guided Program | Yes |
| Personalized Guidance Enabled (`personalized_guidance_enabled`) | Check | — |
| Delivery Mode (`delivery_mode`) | Select — Online, Onsite, Hybrid | Yes |
| Audience (`audience`) | Select — Individual, Corporate, Society, Mixed | Yes |
| Duration Weeks (`duration_weeks`) | Int | — |
| Sessions Per Week (`sessions_per_week`) | Int | — |
| Session Duration Minutes (`session_duration_minutes`) | Int | Yes |
| Default Cohort Capacity (`default_cohort_capacity`) | Int | Yes |
| Assessment Included (`assessment_included`) | Check | — |
| Reassessment Included (`reassessment_included`) | Check | — |
| Reassessment Interval (Months) (`reassessment_interval_months`) | Int | — |
| Payment Required (`payment_required`) | Check | — |
| Selling Item (`selling_item`) | Link — Item | — |
| Standard Price (`standard_price`) | Currency | — |
| Description (`description`) | Text Editor | — |
| Publish to App (`publish_to_app`) | Check | — |
| Status (`status`) | Select — Draft, Active, Inactive | Yes |
| Storefront Category (`storefront_category`) | Select — Fitness, Wellness, Women Care, Other | — |
| Storefront Summary (`storefront_summary`) | Small Text | — |
| Storefront Image (`storefront_image`) | Attach Image | — |
| Storefront Benefits (`storefront_benefits`) | Small Text | — |
| Storefront Display Order (`storefront_display_order`) | Int | — |
| About the Program (`storefront_about`) | Small Text | — |
| Who Is It For? (`storefront_audience`) | Small Text | — |
| Related Programs (`related_programs`) | Table — Club100 Related Program | — |

## Field reference — Club100 Plan

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Plan Name (`plan_name`) | Data | Yes |
| Plan Code (`plan_code`) | Data | Yes |
| Delivery Type (`delivery_type`) | Select — Recorded, Live Online | Yes |
| Max Session Capacity (`max_session_capacity`) | Int | — |
| Coach Led (`coach_led`) | Check | — |
| Enhanced Progress Review (`enhanced_progress_review`) | Check | — |
| Assessment Mode (`assessment_mode`) | Select — Trainer Led, Self Assessment, Both | Yes |
| Workout Access After Session (Minutes) (`workout_access_after_minutes`) | Int | — |
| Self Workouts Per Week (`self_workouts_per_week`) | Int | — |
| Membership Item (`membership_item`) | Link — Item | — |
| Short Description (`short_description`) | Small Text | — |
| Display Order (`display_order`) | Int | — |
| Publish to Website (`publish_to_website`) | Check | — |
| Status (`status`) | Select — Active, Inactive | Yes |

## Field reference — Club100 Plan Pricing

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Plan (`plan`) | Link — Club100 Plan | Yes |
| Enabled (`enabled`) | Check | — |
| Duration Prices (`duration_prices`) | Table — Club100 Duration Price | Yes |

## Field reference — Club100 Duration Price

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Months (`duration_months`) | Int | Yes |
| Monthly Rate (INR) (`monthly_rate`) | Currency | Yes |
| Enabled (`enabled`) | Check | — |

## Field reference — Club100 Program Offering

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Program (`program`) | Link — Club100 Program | Yes |
| Plan (`plan`) | Link — Club100 Plan | Yes |
| Identity Key (`offering_key`) | Data (read-only) | — |
| Pricing Method (`pricing_method`) | Select — Default Plan Pricing, Custom Pricing | Yes |
| Custom Duration Prices (`duration_prices`) | Table — Club100 Duration Price | — |
| Billing Item Override (`billing_item`) | Link — Item | — |
| Publish to Website (`publish_to_website`) | Check | — |
| Publish to PWA (`publish_to_app`) | Check | — |
| Accept New Purchases (`accept_new_purchases`) | Check | — |
| Accept Renewals (`accept_renewals`) | Check | — |

## Field reference — Club100 Program Curriculum

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Curriculum Code (`curriculum_code`) | Data | Yes |
| Program (`program`) | Link — Club100 Program | Yes |
| Track (`track`) | Select — Standard, Society | Yes |
| Level Code (`level_code`) | Select — L1, L2, L3, MIXED | Yes |
| Level Name (`level_name`) | Data | Yes |
| Weeks Per Cycle (`weeks_per_cycle`) | Int | Yes |
| Sessions Per Week (`sessions_per_week`) | Int | Yes |
| Active (`active`) | Check | — |
| Repeat Cycle (`repeat_cycle`) | Check | — |
| Sessions (`sessions`) | Table — Club100 Curriculum Session | — |
| Source Reference (`source_reference`) | Data | — |
| Notes (`notes`) | Small Text | — |

## Field reference — Club100 Curriculum Session

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Week Number (`week_number`) | Int | Yes |
| Session Number (`session_number`) | Int | Yes |
| Training Block (`training_block`) | Data | — |
| Workout Format (`workout_format`) | Select — Power, Flow, Pulse, Play | Yes |
| Format Session Number (`format_session_number`) | Int | — |
| Session Title (`session_title`) | Data | Yes |
| Objective (`objective`) | Small Text | — |
| Warm Up (`warm_up`) | Text | — |
| Main Block A (`main_block_a`) | Text | — |
| Main Block B (`main_block_b`) | Text | — |
| Finisher Skill (`finisher_skill`) | Text | — |
| Cooldown (`cooldown`) | Text | — |
| Intensity (`intensity`) | Data | — |
| Equipment (`equipment`) | Small Text | — |
| Duration (`duration`) | Data | — |
| Core Variation (`core_variation`) | Text | — |
| Strong Variation (`strong_variation`) | Text | — |
| Performance Variation (`performance_variation`) | Text | — |
| Trainer Cues / Mixed-Level Safety (`trainer_cues`) | Text | — |
| Video Provider (`video_provider`) | Select — YouTube | — |
| YouTube Video URL (`video_url`) | Data | — |
