# Sri City Precision Components — synthetic demonstration data

Every file in this directory is fictional and is labelled **SYNTHETIC**. The scenario connects only the two implemented HTTP integration contracts: DocFlow → InventoryIQ approved receipt posting and Industrial Copilot → InventoryIQ production consumption. Quality, knowledge, maintenance, energy and training records are deliberately independent contextual examples with documented manual handoffs.

Common identifiers:

- Company/site: `Sri City Precision Components (Synthetic)`
- Supplier: `Sri City Components Ltd (Synthetic supplier)`
- Line: `Line 1`
- Equipment: `PRESS-01`
- Material: `BRG-10`
- Production/inspection batch: `BATCH-42`
- Energy meter: `LINE1-METER-01`

Run `python prepare_synthetic_demo.py` from the repository root to generate the two deterministic PNG files used by QualityVision. Follow `DEMO_GUIDE.md`; preparation does not open or populate any application database.
