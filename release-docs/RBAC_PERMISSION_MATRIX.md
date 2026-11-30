# Central RBAC permission matrix

Permissions are emitted in short-lived, signed, audience-bound internal assertions. The gateway strips inbound identity headers; each backend verifies signature, issuer, audience, lifetime and configured organization. Existing backend maker-checker checks remain authoritative.

| Role | Read | Create/operate | Review/approve | Platform administration |
|---|---|---|---|---|
| Super Admin | All six products | All permitted actions | Yes, but never self-approval | Platform users, organizations, roles, grants, audit |
| Organization Admin | Granted organization/products | All within dedicated organization deployment | Yes, but never self-approval | Own organization only |
| Manager | Granted product reports | No ordinary record creation | Product review/approval where defined | No |
| Operator | Granted product data | Create/import/manage operational records | No maker approval | No |
| Reviewer | Granted product evidence | No ordinary creation | Review/approve where defined | No |
| Viewer | Granted product data | No | No | No |

Explicit resources include `docflow.documents.*`, `copilot.production.*`, `inventory.stock.*`, `inventory.movements.create`, `inventory.requisitions.approve`, `quality.inspections.*`, `maintenance.readings.create`, `maintenance.workorders.manage`, `energy.readings.create`, and `energy.actions.manage`. Downloads and exports require the corresponding product read grant. The gateway performs product/action enforcement and the backend performs its existing endpoint role and object-state checks.

Limitation: current business schemas are not row-level multi-tenant. `NXZENAI_SERVICE_ORG` binds one service/database set to one organization and rejects other organizations. Customer organizations therefore require dedicated service/database deployments until a separately reviewed schema migration adds organization keys to every business object.
