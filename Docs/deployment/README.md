# Club100 production runbook
Baseline: 2 December 2026. Production is deployed but not commercially launched.

Read in order: [Deployment](PRODUCTION_DEPLOYMENT.md), [Configuration](PRODUCTION_CONFIGURATION.md), [Verification](PRODUCTION_VERIFICATION.md), [Rollback](ROLLBACK_PROCEDURES.md), [Release history](RELEASE_HISTORY.md).

## Maintenance rule
Each feature PR must update the applicable deployment commands, schema and data dependencies, configuration keys/defaults, setup ordering, verification, rollback and deferred work. Keep code and documentation together. Record actual production results and commit IDs after deployment. Never store credentials, customer records or production database dumps in Git. Distinguish deployed, configured, verified and commercially live. New configuration must be repeatable and validated; migration alone does not populate business data.

This initial runbook is reconstructed from the deployment session and available ERP source snapshot. It is not a certified fresh-server installation guide. Verify compose build procedure, backups and actual Nginx document roots before a future release. Do not overwrite existing repository documentation without reviewing it.

## Reusable storefront assets
See [fitness storefront setup](PRODUCTION_CONFIGURATION.md#fitness-storefront-content-and-reassessment-applied-2-dec-2026-explore-verified) for the approved metadata, images and utility.

See the wellness draft setup and Self workout configuration in [Configuration](PRODUCTION_CONFIGURATION.md). Canonical repository directory: `Docs/deployment/` (case-sensitive on Linux).

## Face Yoga release
`setup_face_yoga.py` configures the approved initial Group offering after the dynamic ERP catalogue code is deployed. See configuration, verification and rollback documents. Diet & Nutrition implementation deferred; do not rerun the wellness draft importer after Face Yoga activation.
