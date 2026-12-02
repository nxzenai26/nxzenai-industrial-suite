# NxZenAI Industrial Suite design system

## Evidence and direction

The public NxZenAI site was inspected on 2026-12-02. The verified hierarchy emphasizes an applied-AI ecosystem, compact workspace navigation, practical operations and a Build/Learn/Deploy progression. No repository-approved standalone logo artwork was found, so the implementation retains the existing text wordmark and does not invent an image logo.

## Tokens

- Navigation navy: `#07172f`; secondary navy: `#102b50`.
- Action blue: `#2368e8`.
- Accent cyan: `#35d4c1`.
- Workspace background: `#f3f6fb`; surface: white.
- Primary ink: `#17233b`; secondary text: `#63718a`.
- Borders: `#dce4f0`; success: `#087d62`; danger: `#a52f3d`.
- Typography: Inter where locally available, then system UI fallbacks. No remote font dependency.
- Corners: 8–10px controls, 15–19px cards and hero surfaces.
- Focus: visible 3px cyan focus ring with 2px offset.

## Shared structure

- Portal header: wordmark, Overview, role-authorized products, Team/My Access, sign-out, organization and role identity.
- Product utility bar: wordmark, product switcher, Team/My Access and current principal, injected by the gateway so all six products share one maintained component.
- Breadcrumbs on gateway pages.
- Cards, KPI blocks, responsive tables, alert surfaces, pills, primary/secondary/danger actions and clear empty states.
- Desktop: persistent product-local navigation plus suite utility bar.
- Tablet: product-local sidebars become top navigation; content grids collapse; tables scroll within their containers rather than overflowing the page.

The product utility component is applied only at the trusted gateway. Direct product listeners remain protected APIs and are not an alternative end-user interface.

## Accessibility and integrity

Native labels, buttons, tables, details/summary controls and dialog elements are retained. Keyboard focus is visible. Product data and controls remain intact; no workflow was replaced by a mockup. Loading and API errors use human-readable status regions, while gateway browser errors render an explanatory page instead of raw JSON.

## Capability boundaries

UI presentation does not change analytical claims: QualityVision remains heuristic comparison, Predictive Maintenance remains statistical anomaly detection, and Energy costs remain estimates. Synthetic/local-pilot disclosures remain visible.
