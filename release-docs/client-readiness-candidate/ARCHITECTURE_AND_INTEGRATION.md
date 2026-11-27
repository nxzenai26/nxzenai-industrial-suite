# Architecture and integration

Each product is an independent FastAPI application with its own SQLite database, static frontend, authentication records and audit history. The launchpad is a separate local process. Data ownership remains product-local.

```text
DocFlow --authenticated v1 receipt contract--> InventoryIQ append-only ledger
Industrial Copilot --authenticated v1 production contract--> InventoryIQ consumption
QualityVision / Knowledge / Maintenance / Energy --documented manual handoffs only
```

Integration requests carry a shared local secret, correlation ID, immutable source fingerprint and destination idempotency key. InventoryIQ commits inbox state and movements in one transaction. A committed retry returns the stored response; a changed source fingerprint or changed parameters conflicts. Direct cross-application SQLite access is not used.

Additive schema changes in this candidate are `predictive-maintenance.sensors.aliases_json`, prior analytical evidence columns in QualityVision, and prior incident columns in Maintenance. Existing rows receive safe defaults; no historical business record is rewritten.
