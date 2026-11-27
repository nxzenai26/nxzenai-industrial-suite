# Client demo guide

Start with `./start_all.sh`, open `http://127.0.0.1:8100`, and keep the system on localhost. Initialize only isolated demo credentials; never publish credential files.

1. **DocFlow:** upload synthetic PO, GRN and invoice; demonstrate wrong-supplier rejection, matching evidence and independent approval.
2. **InventoryIQ:** preview/import the approved GRN once; retry and show the prior committed result and unchanged balance.
3. **Industrial Copilot:** import synthetic production, filter line/shift, compare KPIs, export the current scope and create/close an action.
4. **InventoryIQ consumption:** import one production record using an explicitly confirmed units-per-finished-unit factor; retry exactly once.
5. **QualityVision:** compare a synthetic candidate with a reference, view the difference mask, and record an independent human decision. Call it a heuristic, not a trained defect detector.
6. **Knowledge Assistant:** ask named SOP questions and inspect citations. Explicitly disclose the failed fresh holdout and require users to verify source text; do not present answers as safety authority.
7. **Predictive Maintenance:** import synthetic sensor readings via configured name/alias, review an anomaly incident and complete a work order. Do not claim failure prediction or RUL.
8. **Energy Intelligence:** import interval/cumulative readings, show reset/backfill protection, estimated cost, grouped alert evidence and an action with no savings claim.

Training Hub is not part of this seven-product package.
