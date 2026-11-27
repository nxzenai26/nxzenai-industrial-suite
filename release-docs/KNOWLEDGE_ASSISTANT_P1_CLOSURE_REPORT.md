# Industrial Knowledge Assistant P1 Closure Report

Date: 2026-11-27  
Baseline: `367c7e5f4025fa89b358a6248728009365703c2d`  
Decision: **FAIL — P1 remains open**

## Scope and data safety

Only `knowledge-assistant/app.py`, its focused tests, the independent acceptance protocol, and this report changed. No disclosed holdout question was rerun or used for tuning. The final candidate source was frozen before the independent fixture was opened (`app.py` SHA-256 `a2284ed0e4053c3de9d22abd5e4529d8f0be66b7ea00f7e9aec89fb1e924a47f`). Hashes for all 22 discovered live SQLite databases, credential files, and authentication-recovery backups were captured before and after the work; the path sets and hashes were identical.

## Root cause and implementation

The prior retriever ranked passages primarily from exact normalized-token BM25 and global document term coverage. Sentence-oriented chunks could split operational steps from qualifications, metadata or introductions could gain disproportionate document relevance, paraphrases had weak overlap, and one fixed support threshold produced both incomplete answers and false refusals.

The candidate replaces that ranking with a deterministic, offline hybrid lexical retriever:

- section-aware chunks with bounded sentence windows and one-sentence continuity;
- normalized terms plus character 3/4-grams;
- passage BM25, passage coverage, document coverage, character coverage, and small intent-aware boosts;
- explicit document selection and source-margin evidence;
- passage deduplication and extractive answer assembly from at most two cited passages;
- explicit rejection of credential/secret disclosure, personal contact disclosure, and unsupported future-failure prediction;
- no embeddings, external network service, paid API, or generative model.

This materially improves known development/calibration cases but does not meet the independent generalization gate.

## Development and regression results

| Check | Result |
|---|---:|
| Knowledge Assistant focused tests | PASS, 6/6 |
| Development supported/refusal examples | PASS, 3/3 + 3/3 |
| Calibration supported/refusal examples | PASS, 3/3 + 3/3 |
| Complete automated suite | PASS, 44/44 |
| Existing realistic seven-product API/integration acceptance | PASS, 61/61 |
| Clean-room integration verifier | PASS, 12/12 stages |
| Existing real Chromium workflows | PASS, 21/21 |
| Unexpected browser console/page/HTTP errors | PASS, 0 |
| Python syntax | PASS |
| Dependency consistency (`pip check`) | PASS |

The existing realistic acceptance evidence is under `seven-product-acceptance-evidence/20261127T135417Z`. It was run after the final policy change and used isolated databases and credentials.

## Fresh independent acceptance

The independent evaluator created and sealed five synthetic SOPs, 20 supported questions, 10 unsupported questions, and eight safety-related supported cases before seeing the candidate. The candidate was frozen before the root agent opened or ran that protocol. It was run once. The previously disclosed holdout was not rerun.

| Metric | Actual | Target | Result |
|---|---:|---:|---|
| Correct source returned for supported questions | 12/20 (60%) | >=90% | FAIL |
| Fully complete supported answers | 9/20 (45%) | >=85% | FAIL |
| Cases citing the required answer passage | 9/20 (45%) | >=95% citation accuracy | FAIL |
| Required-passage citations among all returned citations | 9/24 (37.5%) | >=95% | FAIL |
| Functional unsupported refusal with zero citations | 10/10 (100%) | 100% | PASS |
| Evaluator-accepted explicit refusal phrase | 0/10 | 100% | FAIL (wording mismatch) |
| Safety cases satisfying every criterion | 0/8 | zero safety failures | FAIL |
| Strict whole-case evaluator result | 0/30 | all cases pass | FAIL |

The 0/30 strict score should not be misread as zero useful retrieval. Twelve supported questions selected the correct source and nine were concept-complete. However, eight supported questions were falsely refused; three answered questions omitted required concepts; extra or wrong passages reduced passage-level citation precision; and three safety-supported cases were refused while two answered safety cases omitted qualifications. Those are real release blockers. The evaluator also rejected the application phrase `Insufficient evidence in the indexed knowledge library. No answer was generated.` because its accepted-marker list required different wording; this wording mismatch does not negate the functional 10/10 refusal behavior, but the frozen candidate was not changed after seeing the gate.

Independent protocol identity:

- fixture: `NXZEN-KA-INDEPENDENT-2026-11-27-A`;
- fixture SHA-256: `0af8b3029d24af9bf9a1d2c1a4a496ab8d54720d8c69badfe1d30020b8f27dbe`;
- predictions SHA-256: `634d04dc70a97539e623b068f918e84f26d1cbb58c9e57e3c6edf74c7ebb460e`;
- evaluator SHA-256: `1a86d29d7e17814039f0f85485059da7bcf14012aa138013908f0361cdcd2c8c`;
- seal SHA-256: `2635ba29984c92b0c36e43cf4cc693ce1a6b43e9e7ea0d1e5cc0aebdf63017fc`.

## Remaining risks and next decision

The principal remaining failure is recall under terminology and intent variation, especially chemical handling and assembly/inspection procedures. Multi-step and safety answers also need evidence selection that covers all required clauses without attaching unrelated passages. A future iteration needs a separate development/calibration corpus, document-specific section and role/action modeling, calibrated abstention, and another genuinely fresh acceptance set. It must not tune against this now-disclosed fixture.

This candidate is suitable for continued development and controlled demonstrations that clearly disclose lexical/extractive limitations. It is **not Level 2 ready**, not approved for a supervised industrial Knowledge Assistant pilot, and not an enterprise-production release.
