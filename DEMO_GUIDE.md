# NxZenAI guided six-product synthetic demonstration

The active client experience uses one local email/password login and one browser origin: `http://localhost:8100`. Knowledge Assistant and Training Hub are preserved but inactive. Never sign in directly to a product service or use the retired `demo_seed.sh`.

Use a clean extraction or disposable database set. Prepare separate Super Admin, Operator, Reviewer and Viewer identities outside the repository:

```bash
.venv/bin/python prepare_client_demo.py --database /private/tmp/nxzenai-demo/platform.db
```

The utility prompts for four distinct passwords, uses the existing bootstrap/invitation/registration paths, stores only hashes, and refuses to overwrite an existing database. Set `NXZENAI_PLATFORM_DB` to that isolated path before starting the isolated suite. See `release-docs/CLIENT_DEMO_RUNBOOK.md` for the complete environment and safety checklist.

## Guided journey

1. **DocFlow:** Operator uploads the synthetic PO, GRN and invoice samples. Reviewer independently approves PO and GRN, verifies the three-way match, then approves the invoice. Show retained original bytes, fingerprint, review history, price exception and CSV export.
2. **InventoryIQ:** Operator creates synthetic material/stock and a draft requisition. Reviewer or Manager approves it; Operator, Viewer and self-approval attempts remain rejected. Show ledger, demand, scenario, replenishment and audit evidence.
3. **Industrial Copilot:** Operator uploads `industrial-copilot/samples/production.csv`. Show filters, source-backed KPIs/OEE, downtime, corrective actions, source download and filtered export.
4. **QualityVision:** Operator uploads `synthetic-demo/quality-reference.png` and the candidate image. A different Reviewer records the human decision and inspects retained image evidence/difference mask. This is a deterministic heuristic, not validated defect classification.
5. **Predictive Maintenance:** Operator registers the synthetic pump and imports `predictive-maintenance-readings.csv`. Show the detector-v2 seasonal baseline, one persistent anomaly event, recovery, Reviewer acknowledgment, assigned work order, closure and export. No failure prediction or RUL is provided.
6. **Energy Intelligence:** Operator registers a cumulative meter and imports `energy-readings.csv`. Show kWh consumption versus kW demand, missing interval, anomaly incident, tariff estimate, Reviewer decision, evidence-backed action, closure and export. Do not claim measured savings.

## Actual integrations

- Approved DocFlow GRN → explicit InventoryIQ receipt, with fingerprint, correlation ID and idempotent retry.
- Copilot production record → explicit InventoryIQ consumption, with the same recovery controls.
- Quality, Maintenance and Energy remain independent contextual workflows; no synchronization is implied.

Run `verify_live.py` for the 12-stage integration contract and `tests/run_unified_live.sh` for stateful single-origin browser acceptance. All demonstration records must remain synthetic and isolated from live databases.
