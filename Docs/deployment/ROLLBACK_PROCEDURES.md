# Rollback and recovery
Record previous commits and backup locations before release. Confirm backup restore process and maintenance window. If verification fails, stop further rollout; preserve logs and payment evidence. Do not delete or restore financial records casually.

## ERP
Code rollback alone may not reverse schema/data migrations. Inspect release compatibility and deployed image IDs; use approved previous image/commit only if compatible. For destructive migration recovery use tested backups and authorized maintenance procedure. Database restore can erase new payments, wallet events and enrollments; reconcile external gateway events before resuming. Do not blindly restore a pre-release DB after live activity. Exact image rollback/restore commands pending verification against production compose and backup topology.

## PWA
Rebuild known-good commit using its lockfile in a separate release directory; switch served release only after verification. Coordinate API compatibility and service worker cache/update. Do not force-reset a dirty Git tree. Current previous commit 7175442 has known dependency findings, so prefer forward security fix if possible.

## WordPress
Use previous compatible theme commit or reviewed revert, preserving DB and plugins. Flush caches and recheck registration links. Previous commit c110e89 predates dynamic catalogue and uses hardcoded pricing; reverting it can introduce pricing mismatch. Prefer correcting catalogue configuration. DB restore only if required and approved; preserve newer submissions.

## Catalogue and configuration
Simulation rolls back uncommitted inserts. Committed business data should be corrected through validated documents, not blind deletes. Before changing publication/purchase flags or prices, verify existing enrollment references and frozen checkout contracts. No retroactive price changes. Preserve prior values and notification cutover. Gateway changes require coordinated credential/webhook and pending-payment reconciliation; never simply change live/test mode alone.

## Fitness storefront configuration
Before import take a database/files backup and record prior storefront fields and reassessment intervals. If committed content needs reversal, restore approved previous field values through normal validation; do not restore interval zero on a programme with reassessment enabled without resolving validation. Do not delete shared File records or physical images. Failed imports roll back DB changes but may leave physical files; inspect and reconcile orphan files manually.

## Self grace and wellness drafts
Self prior values: production 10080, local 70 minutes; restore only if explicitly approved through normal plan save and commit. Wellness setup creates unpublished drafts only; on failure DB rollback may leave physical files. Reconcile orphan assets manually. For committed drafts keep unpublished and correct through validated records; do not delete referenced programmes or shared files.

## Face Yoga launch rollback
For a commercial issue, disable new purchases on the Face Yoga Group offering and website/app publication as appropriate; preserve paid enrollments and renewal policy. Do not delete invoices, payments, programme or existing cohorts. Before any purchases, initial activation may be reversed to Draft/unpublished after removing or disabling the new offering; once paid memberships exist retain Active programme and operational access. Restore WordPress mapping metadata from its prechange values if required, and revert theme/backend commits using normal approved rollback procedure. Never restore entire database over later transactions merely to reverse publication.

## Expert storefront rollback
Restore prior WordPress theme commit first to hide new booking CTA. Revert public catalogue code through normal incremental image deployment if needed. Do not delete services, billing items or appointments with transaction history; unpublish service records to stop discovery after operational review. Preserve existing payment recovery and refund access. Review any physical orphan image files manually.
