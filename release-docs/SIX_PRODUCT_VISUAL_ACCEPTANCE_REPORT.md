# Six-product visual acceptance report

Real Chromium was run against six disposable backend services and the unified gateway. Desktop (1440×960) and tablet (820×1180) screenshots were captured for the dashboard, Team Access and every active product.

| Surface | Desktop | Tablet | Shared navigation | Page overflow | Result |
|---|---|---|---|---|---|
| Unified dashboard | Captured | Captured | Native portal header | None | PASS |
| Team Access | Captured | Captured | Native portal header | None | PASS |
| DocFlow | Captured | Captured | Gateway utility bar | None | PASS |
| Industrial Copilot | Captured | Captured | Gateway utility bar | None | PASS |
| InventoryIQ | Captured | Captured | Gateway utility bar | None | PASS |
| QualityVision | Captured | Captured | Gateway utility bar | None | PASS |
| Predictive Maintenance | Captured | Captured | Gateway utility bar | None | PASS |
| Energy Intelligence | Captured | Captured | Gateway utility bar | None | PASS |

The browser harness also checks same-origin navigation, missing suite bars, page-level horizontal overflow, disabled products, console exceptions and unexpected HTTP errors. Generated evidence is kept outside the release archive because it contains disposable account identifiers and runtime state.

Before-reference images are the prior local-auth acceptance screenshots under `acceptance-evidence/20261130T162005Z` and the corresponding checkpoint evidence for the three expansion products. Final after-screenshots are stored outside the source/release archive at `/Users/mbhargav/Downloads/NxZenAI_Team_UI_Evidence_20261202` (16 images). The frozen unified Chromium run passed 66/66 checks with no unexpected console/page errors.

Remaining visual limitations: charts are lightweight HTML visualizations rather than a shared charting library; very wide operational tables intentionally scroll inside their table container; no external accessibility certification or assistive-technology lab test has been performed.
