# NxZenAI module and integration contracts

Each product is an independently deployable FastAPI service with its own SQLite database, users, hashed sessions, audit records and retained evidence. No product reads another product’s database. Current cross-product calls are authenticated HTTP only.

| Product | Port | Current verified contract | Intended future adapter (not implemented) |
|---|---:|---|---|
| DocFlow | 8101 | Procurement documents, evidence, reviews and approved receipt source API | ERP/AP event adapter |
| Industrial Copilot | 8102 | Production source records, reports, actions and source API | MES/SCADA ingestion adapter |
| InventoryIQ | 8103 | Explicit receipt/consumption imports, ledger and reconciliation inbox | ERP purchasing/warehouse adapter |
| QualityVision | 8104 | Images, deterministic comparison evidence, human decisions and CSV | Signed QMS/MES quality-event API |
| Knowledge Assistant | 8105 | Protected documents, chunks, lexical queries and cited passages | Approved document-registry event API |
| Predictive Maintenance | 8106 | Equipment, sensor observations, statistical alerts, work orders and CSV | CMMS/MES condition-event adapter |
| Energy Intelligence | 8107 | Meters, energy intervals, demand, estimates, actions and CSV | Meter/EMS ingestion adapter |
| Industrial Training Hub | 8108 | Local assignment, submission, assessment and competency | Future Studio SSO/progress API |

## Implemented integration contracts

### DocFlow → InventoryIQ receipt

InventoryIQ retrieves an approved GRN from the configured DocFlow URL using the shared local integration key. It validates source status, supplier/document data, source fingerprint and known SKU mapping. The authorized import records source system/type/ID, target key, request, fingerprint, idempotency key, correlation ID, response/error and actor. Receipt movements and committed inbox state share a controlled transaction. Identical committed retries return prior movement IDs; altered requests conflict.

### Industrial Copilot → InventoryIQ consumption

InventoryIQ retrieves a specific source production record, validates its fingerprint and calculates consumption from actual output × the explicit units-per-finished factor. Stock sufficiency, movement and committed inbox state are transactional. Identical retries return the prior movement; failed insufficient-stock attempts remain visible without changing stock.

## Shared security conventions

- scrypt password hashes with per-user salt; raw passwords are never stored in databases;
- hashed, expiring, HTTP-only, strict-same-site local session cookies;
- origin validation for state-changing requests;
- explicit server-side roles; maker-checker where an independent decision is required;
- bounded uploads, type/signature/content validation and normalized business identifiers;
- audit events for critical actions; source SHA-256 evidence and protected originals where applicable;
- independent cookie/database namespaces and localhost binding in supplied launchers.

These controls are local-pilot controls, not centralized SSO, MFA or tenant isolation.

## Intended interfaces for the five expansion modules

No live integration is claimed. A future adapter must use a versioned authenticated HTTP/event contract, stable source identifier and fingerprint, correlation and idempotency keys, durable retry/dead-letter behavior, explicit schema/version ownership and audit reconciliation. Direct SQLite access is prohibited.

- QualityVision may publish a human-authoritative inspection decision to QMS/MES.
- Knowledge Assistant may consume approved document lifecycle events from a controlled registry.
- Predictive Maintenance may exchange alerts/work orders with CMMS and context with MES.
- Energy Intelligence may consume signed meter intervals and optional production context from EMS/MES.
- Training Hub may launch Studio through SSO and synchronize progress only after a real authenticated contract exists.

## Analytics boundaries

QualityVision is a color-statistic reference heuristic. Knowledge is lexical/extractive. Maintenance uses rolling robust statistics. Energy values distinguish kWh and kW and calculate estimates from explicit tariffs. Training completion is local. None of these boundaries may be relabeled as a validated model or external synchronization without new evidence.
