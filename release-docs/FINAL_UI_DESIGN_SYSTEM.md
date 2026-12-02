# NxZenAI Industrial Suite — final UI design system

## Brand foundation

The authoritative artwork is `brand-asset/nxzenai-logo.webp` (2172 × 724, transparent RGBA PNG payload). It is rendered without redrawing, recoloring or cropping. The application places it on the dark navy brand surface where its white wordmark and blue–magenta mark remain legible.

The visual direction takes its restrained dark-workspace framing and applied-AI positioning from the public NxZenAI website while using the supplied local asset as the definitive logo.

## Tokens

The implementation is centralized in `shared/industrial_ui.css`.

| Purpose | Token/value |
|---|---|
| Primary navigation | `#071426`, `#0b1d35` |
| Brand action | `#3157f6` |
| Brand accents | `#00bfe8`, `#cf24f5` |
| Primary text | `#122038` |
| Secondary text | `#68768e` |
| Workspace surface | `#f5f7fb` |
| Card surface | `#ffffff` |
| Divider | `#dce3ed` |
| Success / warning / danger | `#087a60` / `#986100` / `#a83245` |
| Focus ring | 3 px `#13caef`, 3 px offset |
| Radii | 8 / 12 / 18 px |

Typography uses the installed system UI stack with a 15 px base, at least 13 px for operational labels, responsive 1.8–2.55 rem page headings, compact table typography and tabular numerals for metrics.

## Application shell

Authenticated pages use one gateway-owned shell:

- fixed 72 px header with authoritative logo, current product, user, organization, role and sign-out;
- fixed 244 px dark sidebar with permission-filtered products and Team Access/My Access;
- active-route treatment with cyan edge and readable product abbreviations;
- consistent content width up to 1480 px;
- drawer navigation below 900 px and a compact 64 px mobile header;
- Escape, overlay click and navigation selection close the drawer.

The gateway injects this shell into product HTML. Legacy product headers and sidebars are suppressed only in gateway mode, preventing duplicated navigation without changing standalone product source or workflow behavior.

## Components

- Cards use white surfaces, 1 px borders and restrained shadows.
- Primary buttons use the brand blue; secondary actions use white with a visible border; destructive actions retain red.
- Inputs have a 42 px minimum height, visible labels, hover/focus treatment and inherited product validation.
- Tables use sticky headers and horizontal scrolling inside bounded containers; grid items explicitly allow min-content shrinkage.
- Pills distinguish neutral, success, warning and error states without relying on color alone.
- Alerts provide separate information, success and error surfaces.
- Tabs retain horizontal scrolling and clear selected state.
- Dialogs use a modal backdrop and preserve existing confirmation workflows.
- Reduced-motion preferences disable transitions and animation.

## Product information hierarchy

- **DocFlow:** workflow stages, KPI summary, upload/sample actions, searchable work queue, approval/evidence controls.
- **Industrial Copilot:** import/data policy, KPI hierarchy, filters, trends, downtime, corrective actions and export.
- **InventoryIQ:** inventory metrics, risk table, material/planning/replenishment/integration tabs and warnings.
- **QualityVision:** explicit heuristic disclaimer, inspection upload, evidence review, pending status and history.
- **Predictive Maintenance:** explicit statistical-anomaly boundary, equipment registration, readings, alerts and work orders.
- **Energy Intelligence:** explicit kWh/kW and estimated-cost boundaries, meter/readings, anomalies, actions and export.

## Responsive and accessibility contract

- Verified viewports: 1440 × 960, 1280 × 800, 768 × 1024 and 390 × 844.
- Desktop/tablet screenshots exist for login, registration, bootstrap, dashboard, Team Access and every active product.
- No page-level horizontal overflow; wide tables scroll within their own container.
- Essential workflows remain visible on narrow layouts.
- Keyboard-visible focus is shared across links, forms, buttons and product navigation.
- Status and error regions receive appropriate live-region behavior.
- Existing field labels are associated with controls where the source markup permits deterministic association.

This design system does not change product calculations, authorization decisions, evidence, audit history or maker-checker behavior.
