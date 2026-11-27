# Known limitations

## P1

- Knowledge Assistant retrieved the correct source for only 1/3 fresh synthetic supported holdout questions. It remains lexical/extractive, has no semantic model or LLM, and is not approved for safety-critical guidance.

## P2

- Dense Copilot records and Maintenance/Energy alert histories need pagination/virtualization for large customer datasets.
- Long-period chart zoom, tablet regression, screen-reader testing and assistive-technology validation are incomplete.
- QualityVision is a translational registered-difference heuristic, not a trained classifier; real optics, pose, contamination and part revisions are unvalidated.
- Maintenance lacks operating state/load/recipe context and does not predict failures or RUL.
- Energy uses estimated flat tariffs; TOU, demand charges, taxes, power factor and verified savings are not implemented.
- Inventory forecasts have synthetic chronological validation only, not customer out-of-sample validation.

Enterprise infrastructure, tenant isolation, target-environment DR, security testing and customer integrations remain future work.
