# Production deployment
## Environment
- ERP: `/opt/Club100/backend`, site `club100`, https://erp.club100.fit; compose file `club100_core/deploy/club100-compose-prod.yml`, `.env` in backend directory.
- PWA: `/opt/Club100/frontend/club100_app`, https://app.club100.fit, branch `main`.
- WordPress: `/home/club100/htdocs/club100.karpinfotech.com`, theme `wp-content/themes/club100`, Linux user `club100`, public https://club100.fit; currently branch `feature/homepage-hero`.
- Local ERP: `/Users/sushilpal/Workspace/Club100/erp/frappe_docker/development/frappe-bench/apps/club100_core`; container `devcontainer-frappe-1`, site `club100.local`. PWA `/Users/sushilpal/Workspace/Club100/club100_app`; WP `/Users/sushilpal/Workspace/Club100/Website/club100-wordpress/wordpress/wp-content/themes/club100`.

## Release preparation
Review local UAT, git status/diff, migration and master-data requirements. Record old and target commits. Verify off-host backups and restore procedure before any migration. Never copy local site database or test transactions to production. Coordinate downtime and pause payment acceptance if migration requires it. Keep production secrets outside Git.

## ERP
Run on server:
```bash
cd /opt/Club100/backend
dc() { docker compose --env-file .env -f club100_core/deploy/club100-compose-prod.yml "$@"; }
dc ps
dc exec backend bench --site club100 backup --with-files
dc config --services
```
Confirm backup completed and copy backup securely off-host. Inspect repository status and pull approved main commit in `club100_core`. **Build/recreate procedure must be confirmed against current compose/deploy files** (not included in inspected source archive); do not assume a restart updates an image. Once backend and workers run the intended code, run the release's migration in the approved maintenance window:
```bash
dc exec backend bench --site club100 migrate
dc restart backend queue-short queue-long scheduler
dc ps
dc logs --tail=100 backend queue-short queue-long scheduler
```
Apply required data setup in [Configuration](PRODUCTION_CONFIGURATION.md). Verify runtime and schema. Console:
```bash
dc exec backend bench --site club100 console
```

## React PWA
On Mac, audit and build/test; commit reviewed lockfile changes. Never use forced dependency downgrade without regression testing. On server:
```bash
cd /opt/Club100/frontend/club100_app
git status --short
git pull --ff-only origin main
npm ci
npm audit --omit=dev
npm run build
git log -1 --oneline
```
Stop on failures; verify serving directory and service worker update in browser. Existing direct build into dist worked in prelaunch; for commercial operation establish atomic release/staged build and maintenance procedure first. No routine Nginx restart required for static assets.

## WordPress
On Mac push approved branch. On server:
```bash
set -e
WP_PATH=/home/club100/htdocs/club100.karpinfotech.com
THEME="$WP_PATH/wp-content/themes/club100"
BACKUP_DIR="/root/club100-wp-backup-$(date +%Y%m%d-%H%M%S)"
mkdir -m 700 "$BACKUP_DIR"
sudo -u club100 wp --path="$WP_PATH" db export - > "$BACKUP_DIR/database.sql"
test -s "$BACKUP_DIR/database.sql"
tar -czf "$BACKUP_DIR/theme.tar.gz" -C "$WP_PATH/wp-content/themes" club100
cd "$THEME"
sudo -u club100 git status --short
sudo -u club100 git pull --ff-only origin feature/homepage-hero
sudo -u club100 git log -1 --oneline
sudo -u club100 wp --path="$WP_PATH" cache flush
```
Review status before pull; stop if tracked changes. Use repository owner, not root Git or global safe.directory bypass. Purge active page/CDN caches if applicable. Preserve database, plugins, Fluent Forms, existing page records and conditional free-trial overlay. New pages/templates may require explicit page setup. Do not import local WP database wholesale. Verify public site and registration links.

## Face Yoga release sequence
Deploy ERP catalogue/enrollment code using the verified compose image build/recreate process; confirm runtime source before activation. Deploy WordPress theme and page mapping with DB/theme backup. No PWA rebuild for this release. Apply Face Yoga commercial configuration only after verifying runtime and operational readiness. No schema change identified in the two ERP files. Keep live payment launch gate separate.
