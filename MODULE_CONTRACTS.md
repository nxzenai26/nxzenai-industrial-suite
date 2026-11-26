# NxZenAI module contracts

Each product is an independently deployable FastAPI service with its own SQLite database, login sessions, audit events and retained evidence. No product reads another product's SQLite database.

| Product | Local port | Current contract | Future integration point |
|---|---:|---|---|
| DocFlow | 8101 | Procurement evidence and approved receipt API | ERP/AP event adapter |
| Industrial Copilot | 8102 | Production reports and source-backed records | MES/SCADA ingestion adapter |
| InventoryIQ | 8103 | Explicit receipt/consumption imports with idempotency | ERP purchasing/warehouse adapter |
| QualityVision | 8104 | Authenticated image inspections and human decisions | Signed quality event API for MES/QMS |
| Knowledge Assistant | 8105 | Protected documents, indexed passages and cited answers | Approved document-registry/event API |
| Predictive Maintenance | 8106 | Equipment, time-ordered sensor evidence, alerts and work orders | CMMS/MES event adapter |
| Energy Intelligence | 8107 | Meter intervals, demand, estimated cost and efficiency actions | Utility meter/EMS adapter |
| Industrial Training Hub | 8108 | Local assignments, submissions, assessment and competency | Future Studio SSO/progress API |

Shared conventions are scrypt password hashing, hashed session tokens, strict same-site cookies, origin checks for mutations, server-side RBAC, content security headers, SHA-256 source fingerprints, bounded uploads and append-only audit records.

Future cross-product communication must use authenticated, versioned HTTP contracts with correlation IDs and idempotency keys. Direct database access is prohibited.
