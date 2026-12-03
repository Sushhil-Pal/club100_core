# Production business configuration
Apply only to site `club100`; do not copy local UAT records or credentials. Use normal Frappe document validation. Keep accounting, payment and operational configuration separate from schema migration.

## Standard fitness catalogue (completed 2 Dec 2026)
Preconditions: five active Program records and five active Plan records, matching codes; valid membership Items. Default price records and offerings were absent after migration. API returned `offerings: []`, so WordPress displayed no programme names or prices.

| Plan | 1 month | 3 months | 6 months | 12 months |
|---|---:|---:|---:|---:|
| Self |799|699|599|499|
| Group |1299|1099|999|899|
| Group Plus |1799|1599|1399|1199|
| Focus |2499|2299|2099|1899|
| Coach |3499|3299|3099|2899|

INR monthly equivalent, total = rate × months. Program names/codes: Everyday Fitness/general-fitness; Weight Management/weight-management; Active 50+/active-50; Sports Fitness/sports-fitness; Performance Training/performance-training. All five plans published to app and website; default pricing; renewal flag enabled; new purchase restricted for Self Sports Fitness and Performance Training. Do not import local custom Self/Group UAT overrides, local legacy drafts or unapproved wellness prices.

Use [setup_fitness_catalogue.py](setup_fitness_catalogue.py) as a console utility. Copy its contents into Administrator production bench console (IPython `%paste` or `%cpaste`); then `setup_fitness_catalogue(commit=False)`. Review output, then `setup_fitness_catalogue(commit=True)` only if correct. Rerun simulation to verify no changes. Expected initial counts: 5 Plan Pricing, 20 Duration Price, 25 Program Offering; 23 available for new purchases. Later custom prices may legitimately differ: script stops rather than overwrites. Source controllers validate durations and compute offering key automatically. Public API verifies Self delivery readiness using active Standard L1 curriculum. No WordPress price hardcoding.

## Appointment configuration (completed)
Company Club100; create leaf INR Liability account `Unallocated Gateway Receipts - C100` under appropriate current liabilities parent; verified company/root/currency/non-group. Gateway clearing `Razorpay Clearing - C100`. Do not copy local `- Club` accounts. In production console use `from frappe.installer import update_site_config` and set individually:

| Key | Baseline value |
|---|---|
| club100_appointment_access_enabled | 1 |
| club100_appointment_checkout_enabled | 1 |
| club100_appointment_recovery_enabled | 1 |
| club100_appointment_finance_enabled | 1 |
| club100_appointment_notifications_enabled | 1 |
| club100_appointment_email_enabled | 0 |
| club100_appointment_refund_liability_account | Unallocated Gateway Receipts - C100 |
| club100_appointment_notifications_cutover | 2026-12-02 21:05:40.759111 |

Cutover timestamp is historical baseline, not a universal default: set intentionally for first activation, preserve on routine deploys. Restart backend, both queues and scheduler after site config changes. App URL https://app.club100.fit. Refund posting approval remains pending; do not set `club100_appointment_refund_posting_approved` without approval. Email disabled pending delivery setup. Trainer notification enhancements deferred.

## Payment/accounting launch gates
Production currently Razorpay test mode. Appointment runtime rejects it: access true, checkout/recovery false, gateway mode invalid. Set approved live mode, matching live keys and webhook secret through secure configuration at launch; verify webhook and actual payment/recovery, no secrets in console output or Git. Website membership catalogue availability does not prove payment readiness. Verify membership gateway separately. GST initial policy 5% configurable and invoice-time snapshot; jurisdiction split and CA confirmation outstanding. Verify actual tax template and account configuration before charging customers. Trainer-led validity starts on actual training commencement after manual onboarding; Self policy unchanged.

## Outstanding business configuration
- Fitness storefront import committed and Explore visually verified on 2 Dec; individual detail/navigation smoke pending.
- Reassessment interval set to 3 months on five fitness programmes. Self workout grace set to 60 minutes in both environments; verify curriculum and access boundaries.
- Specialized wellness programmes, approved pricing, publication and related programme recommendations. Do not import legacy drafts or test prices.
- Expert service catalogue, qualified trainer assignments and availability, actual pricing and meeting workflow. Production initially had zero service/assignment/availability/appointment records.
- Live payment, refund approval, final production customer journey and operational readiness.

## Fitness storefront content and reassessment (applied 2 Dec 2026; Explore verified)
Requires the five existing active fitness programmes and approved standard catalogue. Use the checked-in `assets/fitness/programme_content.json` and five WebP images; SHA-256 hashes are validated. Only storefront category/order/summary/about/audience/benefits/image and reassessment interval (3 months) are changed. Existing nonblank conflicting values stop the import. Do not change programme codes, pricing, plans, related programmes or delivery settings.

After committing the bundle locally, pull the approved documentation commit on the production host. From `/opt/Club100/backend`:
```bash
cd /opt/Club100/backend
cd club100_core
git pull --ff-only origin main
cd ..
dc() { docker compose --env-file .env -f club100_core/deploy/club100-compose-prod.yml "$@"; }
dc exec backend mkdir -p /tmp/club100-fitness-config
dc cp club100_core/Docs/deployment/setup_fitness_storefront.py backend:/tmp/club100-fitness-config/setup_fitness_storefront.py
dc cp club100_core/Docs/deployment/assets/fitness backend:/tmp/club100-fitness-config/fitness
dc exec backend bench --site club100 console
```
Verify clean Git status and approved target commit before pulling; take verified DB/files backup first. Use a fresh temporary directory if the destination already exists (avoid nested directory copies). No image rebuild or migration is required for this documentation/data-only release.
In Administrator console:
```python
exec(compile(open("/tmp/club100-fitness-config/setup_fitness_storefront.py").read(), "setup_fitness_storefront.py", "exec"))
setup_fitness_storefront("/tmp/club100-fitness-config/fitness", commit=False)
# After reviewing the five validated records:
setup_fitness_storefront("/tmp/club100-fitness-config/fitness", commit=True)
setup_fitness_storefront("/tmp/club100-fitness-config/fitness", commit=False)
```
Preflight does not upload files or save documents; normal Frappe File creation and document validation occur on commit. Database rollback cannot guarantee removal of physical files after upload failure; inspect conflicts and orphan assets rather than deleting shared files. Verify the five actual public URLs and PWA Explore/detail pages. Record results in release history after execution. Preserve site-specific files and credentials outside Git.

## Self workout access configuration
Confirmed 2 Dec 2026: local and production Self plan have four workouts/week and 60 minutes grace (previous values 70 and 10080 respectively). Existing code computes expiry as prescribed duration plus grace; start and expiry timestamps inclusive. For fresh production setup, in Administrator bench console:
```python
plan = frappe.get_doc("Club100 Plan", "Self")
assert plan.plan_code == "self"
assert plan.self_workouts_per_week == 4
plan.workout_access_after_minutes = 60
plan.save()
frappe.db.commit()
```
Do not rerun broad plan initialization just to change grace. Verify access boundaries in final UAT.

## Wellness draft storefront setup
Two approved content exports are staged as Draft, publish_to_app=0, without offerings, pricing, related programme mappings or trainer assignments. Commercial rates and launch approval pending. Use a fresh staging directory and verified DB/files backup. From `/opt/Club100/backend`, with `dc` defined above:
```bash
STAGE="/tmp/club100-wellness-config-$(date +%Y%m%d-%H%M%S)"
dc exec backend mkdir -p "$STAGE"
dc cp club100_core/Docs/deployment/setup_wellness_storefront.py "backend:$STAGE/setup_wellness_storefront.py"
dc cp club100_core/Docs/deployment/assets/wellness "backend:$STAGE/wellness"
dc exec backend ls -R "$STAGE"
echo "$STAGE"
dc exec backend bench --site club100 console
```
In Administrator console use the actual printed stage path as `stage`:
```python
exec(compile(open(stage + "/setup_wellness_storefront.py").read(), "setup_wellness_storefront.py", "exec"))
setup_wellness_storefront(stage + "/wellness", commit=False)
# Review successful preflight before committing:
setup_wellness_storefront(stage + "/wellness", commit=True)
setup_wellness_storefront(stage + "/wellness", commit=False)
```
Existing divergent programme records are rejected, including existing active local programmes; do not run against those to overwrite them. No application rebuild or migration. Verify drafts and public image integrity; no public commercial offering should be visible. Actual Frappe execution pending.

## Face Yoga commercial activation (approved 3 Dec 2026)
After deploying the dynamic ERP catalogue and enrollment code, and the dynamic WordPress wellness storefront, use `Docs/deployment/setup_face_yoga.py` from the production Administrator console. Stage the script via `dc cp` into a fresh container directory. Run `exec(compile(open('/tmp/club100-face-yoga/setup_face_yoga.py').read(), 'setup_face_yoga.py', 'exec'))`, then `setup_face_yoga(commit=False)` and, after reviewing success, `setup_face_yoga(commit=True)`. Use the matching actual staging path. This initial configuration rejects conflicting existing settings; after intentional commercial changes manage pricing in ERP rather than rerunning it. Simulation saves in a DB transaction then rolls back; no gateway calls intended. Group default prices 1299/1099/999/899 per month for 1/3/6/12 months respectively. Both channels enabled, new sales and renewals allowed. Do not change Group rates to adjust Face Yoga alone: use offering Custom Pricing. Set real cohorts manually with capacity 10, three 30-minute sessions/week, matching provider and meeting URL, qualified trainer, actual commencement. No local test data migration. Nutrition remains Draft/unpublished.

WordPress production metadata (after theme deployment): from host shell with `WP_PATH=/home/club100/htdocs/club100.karpinfotech.com`, resolve published child page by path, not local ID:
```bash
sudo -u club100 wp --path="$WP_PATH" eval '$p=get_page_by_path("wellness/face-yoga"); if (!$p || $p->post_status!=="publish") { WP_CLI::error("Face Yoga page missing"); } update_post_meta($p->ID,"c100_erp_program_code","FACE-YOGA"); update_post_meta($p->ID,"c100_program_session_facts",implode("\n",["Live online sessions — from your home","3 sessions per week","30 minutes per session","Maximum 10 participants"])); WP_CLI::success("Face Yoga mapping saved: ".$p->ID);'
```
Only enable sales once operational readiness is confirmed. Production payment mode is still a separate launch gate.

## Expert storefront (prepared 3 Dec 2026; not deployed)
Approved services: Dietician Consultation ₹499/30 min; Personal Fitness Coaching ₹499/30 min; Personal Yoga Session ₹699/45 min; Personal Face Yoga Session ₹499/30 min. Use `setup_expert_catalogue.py` and `assets/experts/images` from the repo. In Administrator console load the script with `exec(open(path).read())` at console top level (not inside a function), then run `setup_expert_catalogue(asset_dir, commit=False)` and after review `commit=True`. Site must be club100.local or club100. Simulation inserts and rolls back master records; no image files written. Do not run with unrelated pending transactions. Existing commercial conflicts stop rather than overwrite. Images verified by SHA-256. A failed commit may leave orphan physical images. No assignments, availability or payment settings copied. Assign actual qualified experts and configure weekly windows/exceptions separately. Website shows price for published active service but only enables booking when runtime and eligible expert permit; actual slot availability remains in PWA. WordPress uses existing four slugs, optional c100_erp_service_code metadata override.

### Expert catalogue configuration — console execution

When loading setup_expert_catalogue.py in the Frappe
IPython console, use an explicit shared namespace.

    ns = {"__name__": "expert_catalogue_setup"}

    exec(
        open(BASE + "/setup_expert_catalogue.py").read(),
        ns,
        ns
    )

    setup_expert_catalogue = ns["setup_expert_catalogue"]

    setup_expert_catalogue(
        BASE + "/assets/experts/images",
        commit=False
    )

After successful simulation, repeat with commit=True,
then repeat with commit=False to verify repeatability.

Do not copy local test expert assignments or availability
records into production.

