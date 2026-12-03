# Fitness assessment configuration

Version 0.2 — 3 December 2026 — production metadata reviewed; scoring-rule and live workflow verification pending.

## 1. Production baseline

28 Assessment Inputs, 17 Fitness Metrics, 2 active Assessment Templates, 16 Metric Scoring Config records and 8 Assessment transactions. Counts do not prove scoring coverage or correctness. No member results were inspected.

## 2. Setup in ERP Desk (dependency order)

1. Search for **Club100 Assessment Input**, open New, enter unique name/code, category, result type, unit, options where applicable, instructions and equipment. Mark active and appropriate online/offline eligibility. Save. Use approved safe testing protocols; never invent clinical thresholds.
2. Open **Club100 Fitness Metric**, create unique metric name/code, category, type, calculation method, result type, unit and direction. In Inputs add linked input records in sequence and mark required-for-calculation as appropriate. Save. Derived/composite methods must match the implemented calculation engine; adding arbitrary codes does not add new algorithms.
3. Open **Club100 Metric Scoring Config**, link metric, set version, effective dates and active status. Populate Rules with approved age/gender applicability, component, method, thresholds and sequence. Linear-Higher requires excellent > risk > poor; Linear-Lower requires excellent < risk < poor. Range requires lower < upper; Category requires lower <= upper and a score. Review overlapping rules and applicability in local UAT. Do not run seed utilities blindly on production.
4. Open **Club100 Assessment Template**, set name, code, version, delivery mode, assessment mode, purpose, active/default. Add Metrics with sequence, category, required, include-in-score and weight. Add Category Weights. Save. Earlier ERP source `assessment/service.py:start_assessment` explicitly selects active STANDARD regardless of assessment mode, ignoring legacy template_code. SELF remains an existing template, not proof of current routing. Verify deployed implementation and equipment eligibility before changing templates. Avoid multiple active records with the same selection code.
5. Configure assessment and reassessment requirements on the relevant programme. Current fitness policy is three-month reassessment; Face Yoga does not require fitness assessment. Verify actual programme flags before publishing.
6. Test a local member baseline through PWA, including safety acknowledgement, resume and complete. Test trainer-led baseline through authorized trainer workflow. Verify completed assessment, linked enrollment, score/category results and progress. Repeat for reassessment. Check optional/missing inputs, equipment-dependent tests, age/gender rules and boundary values. Do not manually edit scores or create artificial production assessments.

## 3. Actual production templates

### Club100 Self Assessment

Code `SELF`; version 1; mode Self Assessment; delivery Online; purpose Both; active 1; default 0.

| Sequence | Metric | Category | Required | Weight | Scored |
|---:|---|---|---|---:|---|
| 1 | BMI | Body Composition | Yes | 0.25 | Yes |
| 2 | Waist | Body Composition | Yes | 0.4 | Yes |
| 3 | Resting Heart Rate | Cardiovascular Health | No | 0.25 | Yes |
| 4 | Blood Pressure | Cardiovascular Health | No | 0.3 | Yes |
| 5 | Chair Stand | Strength & Endurance | Yes | 0.25 | Yes |
| 6 | Wall Sit | Strength & Endurance | Yes | 0.25 | Yes |
| 7 | Pushups | Strength & Endurance | No | 0.25 | Yes |
| 8 | Plank Hold | Strength & Endurance | Yes | 0.25 | Yes |
| 9 | Sit & Reach | Mobility & Balance | Yes | 0.25 | Yes |
| 10 | Shoulder Flexibility | Mobility & Balance | Yes | 0.25 | Yes |
| 11 | Deep Squat | Mobility & Balance | Yes | 0.25 | Yes |
| 12 | Single Leg Balance | Mobility & Balance | Yes | 0.25 | Yes |
| 13 | Self-Assessment | Well-being & Readiness | Yes | 1.0 | Yes |

### Club100 Standard Assessment

Code `STANDARD`; version 1; mode Trainer Led; delivery Offline; purpose Both; active 1; default 1.

| Sequence | Metric | Category | Required | Weight | Scored |
|---:|---|---|---|---:|---|
| 1 | BMI | Body Composition | Yes | 0.25 | Yes |
| 2 | Waist | Body Composition | Yes | 0.4 | Yes |
| 3 | FAT Ratio | Body Composition | No | 0.25 | Yes |
| 4 | Visceral Fat | Body Composition | No | 0.1 | Yes |
| 5 | Resting Heart Rate | Cardiovascular Health | No | 0.25 | Yes |
| 6 | Recovery Heart Rate | Cardiovascular Health | No | 0.2 | Yes |
| 7 | Heart Rate Recovery | Cardiovascular Health | No | 0.25 | Yes |
| 8 | Blood Pressure | Cardiovascular Health | No | 0.3 | Yes |
| 9 | Chair Stand | Strength & Endurance | Yes | 0.25 | Yes |
| 10 | Wall Sit | Strength & Endurance | Yes | 0.25 | Yes |
| 11 | Pushups | Strength & Endurance | No | 0.25 | Yes |
| 12 | Plank Hold | Strength & Endurance | Yes | 0.25 | Yes |
| 13 | Sit & Reach | Mobility & Balance | Yes | 0.25 | Yes |
| 14 | Shoulder Flexibility | Mobility & Balance | Yes | 0.25 | Yes |
| 15 | Deep Squat | Mobility & Balance | Yes | 0.25 | Yes |
| 16 | Single Leg Balance | Mobility & Balance | Yes | 0.25 | Yes |
| 17 | Self-Assessment | Well-being & Readiness | Yes | 1.0 | Yes |

## 4. Category weights (identical in both templates)

| Category | Weight |
|---|---:|
| Body Composition | 20% |
| Cardiovascular Health | 20% |
| Strength & Endurance | 25% |
| Mobility & Balance | 20% |
| Well-being & Readiness | 15% |

The reviewed controller calculates each category as the weighted average of available included scores with positive metric weights, rounded to one decimal. Overall Fitness Score is the weighted average of available category scores with positive category weights, rounded to zero decimals. Missing scores are excluded, not zero; a genuine zero score is included. Metric weights need not sum to one in a category because the denominator is the sum of available weights. Missing categories likewise renormalize the overall denominator. The overall score is a fitness guidance indicator, not a diagnosis. Compare assessments with attention to missing metrics and changes in methodology.

## 5. Production metric catalogue

| Metric | Code | Method | Unit | Online | Offline | Active |
|---|---|---|---|---|---|---|
| BMI | `BMI` | BMI | kg/m² | 1 | 1 | 1 |
| Blood Pressure | `BLOOD_PRESSURE` | BLOOD_PRESSURE | mmHg | 1 | 1 | 1 |
| Chair Stand | `CHAIR_STAND` | DIRECT | reps | 1 | 1 | 1 |
| Deep Squat | `DEEP_SQUAT` | DIRECT | 0-5 | 1 | 1 | 1 |
| FAT Ratio | `FAT_RATIO` | DIRECT | % | 0 | 1 | 1 |
| Heart Rate Recovery | `HEART_RATE_RECOVERY` | HEART_RATE_RECOVERY | bpm | 1 | 1 | 1 |
| Plank Hold | `PLANK_HOLD` | DIRECT | seconds | 1 | 1 | 1 |
| Pushups | `PUSHUPS` | PUSHUP_EFFECTIVE_REPS | effective reps | 1 | 1 | 1 |
| Recovery Heart Rate | `RECOVERY_HR` | DIRECT | bpm | 1 | 1 | 1 |
| Resting Heart Rate | `RESTING_HR` | DIRECT | bpm | 1 | 1 | 1 |
| Self-Assessment | `SELF_ASSESSMENT` | SELF_ASSESSMENT | score | 1 | 1 | 1 |
| Shoulder Flexibility | `SHOULDER_FLEX` | BILATERAL_70_30 | cm | 1 | 1 | 1 |
| Single Leg Balance | `SINGLE_LEG_BALANCE` | BILATERAL_70_30 | seconds | 1 | 1 | 1 |
| Sit & Reach | `SIT_REACH` | DIRECT | cm | 1 | 1 | 1 |
| Visceral Fat | `VISCERAL_FAT` | DIRECT | Index | 0 | 1 | 1 |
| Waist | `WAIST` | DIRECT | cm | 1 | 1 | 1 |
| Wall Sit | `WALL_SIT` | DIRECT | seconds | 1 | 1 | 1 |

## 6. Change control and outstanding verification

- Preserve existing assessment results. Record approved changes and version/effective dates; verify whether historical recalculation reads current master data before editing an existing template or scoring config. The reviewed controller reads category weights from the linked template, so version field alone is not an immutable snapshot.
- Inspect all input masters, metric input mappings and scoring rule rows in production; 16 configs versus 17 metrics alone does not identify a missing config or prove one is necessary. Check actual scoring engine special cases.
- Verify current deployed template selection, online eligibility handling, free baseline and reassessment behavior; Standard template includes offline-only FAT Ratio and Visceral Fat (both optional).
- Validate scoring with approved reference cases and actual local PWA workflow. Do not treat the existence of eight historical assessments as UAT proof.
- Sources: production inspection 3 Dec 2026 (parent metadata, template child rows, metric headers); earlier ERP source archive club100-mp7d5a2-erp-source.zip (assessment/service.py, assessment controller, scoring config controller). Child schema references below derive from prior source; current live child metadata and scoring rules not yet inspected.

## Field reference — Club100 Assessment Input

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Input Name (`input_name`) | Data | Yes |
| Input Code (`input_code`) | Data | Yes |
| Category (`category`) | Select — Body Composition, Cardiovascular Health, Strength & Endurance, Mobility & Balance, Well-being & Readiness | — |
| Result Type (`result_type`) | Select — Number, Count, Duration, Select, Rating, Yes/No, Text | Yes |
| Unit (`unit`) | Data | — |
| Options (`options`) | Small Text | — |
| Description (`description`) | Small Text | — |
| Instructions (`instructions`) | Text | — |
| Equipment Required (`equipment_required`) | Small Text | — |
| Online Eligible (`online_eligible`) | Check | — |
| Offline Eligible (`offline_eligible`) | Check | — |
| Active (`active`) | Check | — |

## Field reference — Club100 Fitness Metric

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Metric Name (`metric_name`) | Data | Yes |
| Metric Code (`metric_code`) | Data | Yes |
| Category (`category`) | Select — Body Composition, Cardiovascular Health, Strength & Endurance, Mobility & Balance, Well-being & Readiness | Yes |
| Result Type (`result_type`) | Select — Number, Duration, Count, Yes/No, Rating, Text | Yes |
| Unit (`unit`) | Data | — |
| Direction (`direction`) | Select — Higher is Better, Lower is Better, Range Based, Not Scored | Yes |
| Description (`description`) | Small Text | — |
| Instructions (`instructions`) | Text | — |
| Equipment Required (`equipment_required`) | Small Text | — |
| Online Eligible (`online_eligible`) | Check | — |
| Offline Eligible (`offline_eligible`) | Check | — |
| Active (`active`) | Check | — |
| Inputs (`inputs`) | Table — Club100 Fitness Metric Input | — |
| Metric Type (`metric_type`) | Select — Direct, Derived, Composite | — |
| Calculation Method (`calculation_method`) | Select — DIRECT, BMI, HEART_RATE_RECOVERY, BILATERAL_70_30, BLOOD_PRESSURE, SELF_ASSESSMENT, PUSHUP_EFFECTIVE_REPS | — |

## Field reference — Club100 Fitness Metric Input

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Input (`input`) | Link — Club100 Assessment Input | — |
| Sequence (`sequence`) | Int | — |
| Required for Calculation (`required_for_calculation`) | Check | — |

## Field reference — Club100 Metric Scoring Config

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Config Name (`config_name`) | Data | Yes |
| Metric (`metric`) | Link — Club100 Fitness Metric | — |
| Version (`version`) | Int | — |
| Effective From (`effective_from`) | Date | — |
| Effective To (`effective_to`) | Date | — |
| Active (`active`) | Check | — |
| Rules (`rules`) | Table — Club100 Metric Scoring Rule | — |
| Notes (`notes`) | Small Text | — |

## Field reference — Club100 Metric Scoring Rule

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Gender (`gender`) | Select — Male, Female, Other, Both | — |
| Age From (`age_from`) | Int | — |
| Age To (`age_to`) | Int | — |
| Score (`score`) | Float | — |
| Sequence (`sequence`) | Int | — |
| Component (`component`) | Data | — |
| Method (`method`) | Select — Linear-Higher, Linear-Lower, Range, Category, Direct | — |
| Excellent Value (`excellent_value`) | Float | — |
| Risk Value (`risk_value`) | Float | — |
| Poor Value (`poor_value`) | Float | — |
| Lower Limit (`lower_limit`) | Float | — |
| Upper Limit (`upper_limit`) | Float | — |
| Factor 1 (`factor_1`) | Float | — |
| Factor 2 (`factor_2`) | Float | — |

## Field reference — Club100 Assessment Template

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Template Name (`template_name`) | Data | Yes |
| Template Code (`template_code`) | Data | Yes |
| Version (`version`) | Int | — |
| Delivery Mode (`delivery_mode`) | Select — Offline, Online, Hybrid | — |
| Assessment Mode (`assessment_mode`) | Select — Trainer Led, Self Assessment | Yes |
| Purpose (`purpose`) | Select — Baseline, Reassessment, Both | — |
| Is Default (`is_default`) | Check | — |
| Active (`active`) | Check | — |
| Metrics (`metrics`) | Table — Club100 Assessment Template Item | — |
| Description (`description`) | Small Text | — |
| Category Weights (`category_weights`) | Table — Club100 Assessment Category Weight | — |

## Field reference — Club100 Assessment Template Item

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Metric (`metric`) | Link — Club100 Fitness Metric | — |
| Category (`category`) | Data (read-only) | — |
| Sequence (`sequence`) | Int | — |
| Required (`required`) | Check | — |
| Include in Score (`include_in_score`) | Check | — |
| Weight (`weight`) | Float | — |
| Instructions Override (`instructions_override`) | Small Text | — |

## Field reference — Club100 Assessment Category Weight

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Category (`category`) | Select — Body Composition, Cardiovascular Health, Strength & Endurance, Mobility & Balance, Well-being & Readiness | — |
| Weight (`weight`) | Float | — |
