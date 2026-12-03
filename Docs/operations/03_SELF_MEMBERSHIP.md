# Self membership and recorded workouts

Version 0.1 • 3 December 2026 • Administrator working guide

1. Complete programme/plan/offering setup in guide 02. Self uses Recorded plan, four workouts/week and 60 minutes access grace (approved production baseline). Verify `self_workouts_per_week` and `workout_access_after_minutes` on Self plan.
2. Provide active Standard curricula and reviewed YouTube video URLs for each required session and level. Verify all links, actual length and training instructions. Self Sports Fitness and Performance Training remain unavailable for new purchases until content ready.
3. Customer registers, completes required profile/fitness onboarding, selects programme and term or eligible 14-day Self trial, completes checkout if paid, then chooses workout schedule in PWA. Do not manually manufacture a paid enrollment.
4. Verify enrollment, training journey, Self Workout Slot schedule and scheduled workout detail; access only from scheduled start through duration plus 60 minutes, inclusive boundary. Video URL must be absent from unauthorized details. Test before/at/after access interval and verify progress/notifications.
5. Trial conversion: existing rule paid term begins day after trial ends; keep trial link and original history. Renewal retains training continuity; future paid enrollment remains Scheduled until effective date. Member chooses level changes, no automatic promotion.
6. For changes, update future schedules using supported PWA controls; do not rewrite past activity, invoices or training journey pointers. Preserve conditional WordPress trial overlay (not always visible). Actual production playback and boundary tests are pending.

## Recorded content maintenance (production inspection, 3 December 2026)

Follow guide 02 to open the existing Standard curriculum and edit its Sessions child table. For each approved recorded workout, set Video Provider to YouTube and enter the approved Video URL. Save without changing week/session positions. Verify the actual video and duration with a local member during the permitted window; do not assume a populated URL means playable content. For Everyday Fitness Core, week 1 sessions 2 and 3 have URLs; sessions 1 and 4 do not. No other Standard curriculum has a populated URL in the audit. Review all eligible starting levels and trial paths before launch, not merely the first week. Do not bulk reimport existing curricula to add videos because that can overwrite session content. Keep unsupported Self purchase and trial entry paths closed until content is ready; do not assume the gateway Test mode prevents wallet-only or trial access. Actual availability controls and playback still need verification.

## Field reference — Club100 Self Workout Slot

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Workout Day (`weekday`) | Select — Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday | Yes |
| Workout Time (`start_time`) | Time | Yes |

## Field reference — Club100 Member Training Journey

Required means the DocType marks the field mandatory; conditional controller checks also apply. Read-only/system fields are identified where applicable.

| Field | Type / options | Required |
|---|---|---|
| Member (`member`) | Link — Club100 Member | Yes |
| Program (`program`) | Link — Club100 Program | Yes |
| Track (`track`) | Select — Standard, Society | Yes |
| Level Code (`level_code`) | Select — L1, L2, L3 | Yes |
| Curriculum (`curriculum`) | Link — Club100 Program Curriculum | Yes |
| Cycle Number (`cycle_number`) | Int | Yes |
| Week Number (`week_number`) | Int | Yes |
| Session Number (`session_number`) | Int | Yes |
| Last Enrollment (`last_enrollment`) | Link — Club100 Enrollment | — |
| Last Changed By (`last_changed_by`) | Data | — |
| Last Level Changed On (`last_level_changed_on`) | Datetime | — |
| Notes (`notes`) | Small Text | — |
