# Seven-product test report

## Executed results

- `./test_all.sh`: **43 passed, 0 failed**. This includes two out-of-scope Training Hub regression tests; Training Hub code was unchanged.
- Realistic isolated acceptance: **61 passed, 0 failed, 0 not tested**.
- Real Chromium: **21/21 checks passed**, seven screenshots, zero unexpected console/page/HTTP errors.
- Clean-room connected workflow: **12/12 stages passed**, including concurrent receipt import, retry, restart and backup/restore.
- Development/calibration analytical splits: Knowledge 3/3 + 3/3 supported and 3/3 + 3/3 refusals; Quality 20/20 each split; Maintenance 2/2 events each split with two development and zero calibration false incidents.
- Frozen fresh Knowledge holdout: **1/3 supported source correct (FAIL)** and **3/3 unsupported refused (PASS)**. The candidate was not changed afterward.
- `pip check`: no broken requirements. Python compilation and JavaScript syntax: PASS.

Evidence:

- `seven-product-acceptance-evidence/20261127T125546Z/acceptance-results.json`
- `seven-product-acceptance-evidence/20261127T125546Z/browser-results.json`
- `analytical-quality-evidence/master-client-readiness/holdout.json`

All realistic datasets are synthetic. These results do not validate customer-site accuracy, load, failover, penetration resistance, or industrial model performance.
