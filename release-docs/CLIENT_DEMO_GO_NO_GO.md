# NxZenAI client-demo GO/NO-GO checklist

Audit basis: commit `9843e42bd8c735afe8b7d378e43dbe0af5a8e441`, 2026-12-02.

## Decision

**Platform: CONDITIONAL GO** for a supervised, synthetic-data demonstration with the exclusions below.

| Product | Decision | Permitted demo scope |
|---|---|---|
| DocFlow | CONDITIONAL GO | Disposable PO/GRN/invoice upload, match and evidence; provision separate central maker/reviewer first |
| Industrial Copilot | GO | Populated KPIs, filters, downtime/Pareto, OEE qualification, actions and export |
| InventoryIQ | CONDITIONAL GO | Stock, ledger, demand, forecast, scenario and integrations; **do not demonstrate Reviewer requisition decision through port 8100** |
| QualityVision | CONDITIONAL GO | Reference comparison and evidence only with heuristic disclaimer; use a preverified disposable v2 flow |
| Predictive Maintenance | NO-GO for anomaly journey | Current seven-row fixture produces no detector-v2 alert; do not improvise claims |
| Energy Intelligence | CONDITIONAL GO | Read-only populated totals, demand, tariff estimates, incidents and evidence; do not claim savings |

## Must complete before the meeting

- [ ] Use an isolated copy; never seed the live databases.
- [ ] Correct or explicitly avoid the InventoryIQ central Reviewer approval route.
- [ ] Provision disposable central Operator and Reviewer accounts through invitations; never share the Super Admin password.
- [ ] Replace the Predictive Maintenance sample with a detector-v2-compatible fixture, or remove that journey from the script.
- [ ] Replace stale demo instructions; do not run `demo_seed.py` against standard gateway mode.
- [ ] Preflight `./test_all.sh`, `.venv/bin/python verify_live.py`, and `./tests/run_unified_live.sh`.
- [ ] Confirm port 8100 health and that ports 8105/8108 are absent.
- [ ] Confirm the demo machine already has the virtual environment and Chromium; first-run pip installation is not offline-safe.
- [ ] Preverify any scanned OCR document if OCR will be presented.
- [ ] Keep all content clearly labeled synthetic.

## Presenter guardrails

- [ ] Enter only through `http://localhost:8100`.
- [ ] Never expose internal product credentials, session cookies, invitation links or signing keys.
- [ ] Do not show Knowledge Assistant or Training Hub.
- [ ] Do not call QualityVision a trained defect classifier.
- [ ] Do not claim Predictive Maintenance predicts failures or remaining useful life.
- [ ] Do not call Industrial Copilot a conversational AI assistant.
- [ ] Describe InventoryIQ forecasts as synthetic decision support, not validated customer forecasts.
- [ ] Describe Energy cost as an estimate and do not claim measured savings.
- [ ] State that customer organizations require separate deployment/database sets.

## Stop conditions

Stop or skip the affected workflow if:

- the intended reviewer receives 403 on InventoryIQ requisition decision;
- the maintenance import creates no alert;
- a sample is already present and a duplicate action could change valuable state;
- a role, product grant or invitation is not prepared in the disposable environment;
- a product redirects to an internal port;
- Knowledge Assistant or Training Hub becomes reachable;
- the browser console reports an unexpected error;
- the presenter cannot establish that the data is synthetic.

## Evidence

- Automated: **60/60 PASS**.
- Clean-room integration: **12/12 PASS**.
- Original product Chromium: **57/57 PASS**.
- Unified Chromium: **92/92 PASS**, zero recorded page/console errors.
- Direct-backend rejection: **6/6 PASS**.
- Protected artifacts: **22/23 byte-identical**; DocFlow DB hash changed while the live service held the file, with no detected logical record/event delta. Attribution remains unresolved.
- Current legacy QualityVision browser harness: **FAIL due obsolete expected model label**.
- Current legacy Maintenance/Energy browser harness: **FAIL at Maintenance due obsolete seven-row anomaly fixture; Energy browser segment NOT RUN**.
- Screenshots/results: `/private/tmp/nxzenai-client-demo-audit-20261202/`.

This checklist approves only a supervised local synthetic demonstration, not an industrial production deployment.
