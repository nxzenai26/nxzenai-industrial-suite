# NxZenAI guided synthetic demonstration

## Scenario and safety

This demonstration represents **Sri City Precision Components (Synthetic)**, Line 1, producing bearing assemblies. `BRG-10`, `BATCH-42`, `PRESS-01`, `LINE1-METER-01` and supplier `Sri City Components Ltd` are fictional. Use a disposable extraction or explicitly selected test databases. None of the preparation commands opens or populates an application database.

```bash
.venv/bin/python prepare_synthetic_demo.py
./start_all.sh
```

In another terminal, seed only the three products that have real integration contracts:

```bash
./demo_seed.sh
```

The script asks silently for a demo reviewer password. It does not display or log the password. Each product still has its own account and session; there is no centralized authentication.

## Guided journey

1. **DocFlow (actual connected event):** Sign in as admin/uploader and upload `docflow/samples/purchase_order.txt`, `goods_receipt.txt`, `invoice_good.txt`, and optionally the discrepancy example. Use `reviewer1` in a separate session to approve PO/GRN/invoice. Inspect matching quantities, source fingerprint, discrepancy state and review history.
2. **InventoryIQ receipt (actual connected event):** Seed the synthetic catalog, preview the approved GRN and import it. `BRG-10` moves from 80 to 130. Retry the identical request: the prior movement IDs return and stock remains 130.
3. **Industrial Copilot:** Upload `industrial-copilot/samples/production.csv`. Filter Line 1/shift A, inspect KPI/OEE and downtime, export the selected report, and create/close a corrective action.
4. **InventoryIQ consumption (actual connected event):** Preview the source production record and post `0.1 BRG-10` per finished unit for the record with actual output 470. Consumption is 47 and stock becomes 83. Retry: stock remains 83. Reconcile source fingerprints, movement IDs and correlation IDs.
5. **QualityVision (independent contextual example):** Upload `synthetic-demo/quality-reference.png` as `REFERENCE-01`, then compare `quality-inspection.png` as `BATCH-42` on `Line 1`. A different reviewer records the human decision. This is a deterministic reference heuristic, not a connected quality event or validated classifier.
6. **Knowledge Assistant (independent contextual example):** Upload `synthetic-demo/press-maintenance-sop.txt`, ask how PRESS-01 must be isolated, and open the cited evidence. Ask an unsupported question to observe the insufficient-evidence state. No LLM or semantic search is used.
7. **Predictive Maintenance (independent contextual example):** Register `PRESS-01`, site `Sri City Precision Components (Synthetic)`, line `Line 1`, sensor `vibration` in `mm/s` with range 0–50. Import `predictive-maintenance-readings.csv`, investigate the statistical anomaly, acknowledge it with a reviewer and create/close a work order. No failure date or RUL is produced.
8. **Energy Intelligence (independent contextual example):** Register cumulative meter `LINE1-METER-01`, the synthetic facility, 60-minute interval and ₹8.50/kWh estimate. Import `energy-readings.csv`; inspect missing interval, consumption, demand evidence and estimated cost. Record an action without claiming savings.
9. **Training Hub (manual competency handoff):** Assign the Predictive Maintenance pathway to a learner. Submit `training-evidence.txt`; assess it in a separate trainer session. Progress is local. Studio SSO/progress synchronization is not implemented.

## What is genuinely integrated

| Handoff | Status | Mechanism |
|---|---|---|
| DocFlow approved GRN → InventoryIQ stock | Connected and tested | Authenticated HTTP, source fingerprint, idempotency key, correlation ID |
| Copilot production record → InventoryIQ consumption | Connected and tested | Authenticated HTTP, source fingerprint, idempotency key, correlation ID |
| Quality/knowledge/maintenance/energy/training context | Manual only | Shared fictional identifiers and documented human handoff; no fake synchronization |

The executable 12-stage version of the connected journey is `verify_live.py`. The three Chromium harnesses exercise all eight products against disposable databases and credentials.
