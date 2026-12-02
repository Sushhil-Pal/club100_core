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
