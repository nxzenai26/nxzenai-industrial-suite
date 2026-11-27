# Analytical quality datasets

This directory defines deterministic synthetic development, calibration and holdout evaluations for the three remediated analytical modules.

- Each split has a different fixed seed and generated asset/image/query identities.
- Development and calibration may be rerun while implementing a candidate.
- `evaluate_splits.py --split holdout` refuses to overwrite an existing holdout result in the supplied evidence directory.
- The previously distributed seven-product fixture pack is not modified and remains a known regression benchmark, not an untouched holdout.
- These synthetic evaluations do not validate customer-site or industrial-production accuracy.

The holdout is statistically separated by seed, identity and generated observations. It is not independently custodied; a genuinely independent test owner and customer-representative data are still required before advisory or validated-industrial claims.

Run a split with:

```bash
.venv/bin/python tests/analytical_quality/evaluate_splits.py --split development --output /private/tmp/nx-analytical-development.json
```
