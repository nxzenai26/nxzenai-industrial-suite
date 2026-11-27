# NxZenAI Industrial Suite — Analytical Quality Remediation Plan

**Planning baseline:** `8352ac8e43934aebd139e49438bde3e7fca63758`
**Evidence reviewed:** `seven-product-acceptance-evidence/20261127T050405Z/acceptance-results.json`
**Scope:** QualityVision, Industrial Knowledge Assistant, and Predictive Maintenance only
**Status:** Plan only. No application, database, credential, fixture, label, or test-ground-truth changes have been made.

## 1. Executive conclusion

The three findings identify real capability limitations, but two original pass/fail expectations need correction before remediation starts:

- The QualityVision fixture pack explicitly says accuracy is **not asserted** and instructs testers to report miss rates, not require zero errors (`04_qualityvision/README.md:3-7`; `expected_results.json:46-50`). The acceptance runner nevertheless required zero false positives and zero false negatives (`tests/fixtures_adapters/seven_product_acceptance.py:140-141`). The measured 0/5 synthetic-defect recall remains unacceptable for any automated screening claim, but it should be treated as a measured benchmark limitation rather than a violation of a fixture-defined zero-error oracle.
- The Predictive Maintenance pack defines three known anomaly windows and says the data do not validate failure prediction or RUL (`06_predictive_maintenance/README.md:3-7`; `expected_results.json:57-64`). The acceptance runner required every labeled reading to match with no false alerts (`tests/fixtures_adapters/seven_product_acceptance.py:172-177`). That pointwise zero-error gate is not appropriate for an alerting system. Event-window evaluation shows that all three incidents were detected, but with 141 unrelated alert clusters, so operational alert quality still fails a reasonable advisory gate.
- The Knowledge Assistant expectation is valid: six questions have an expected source and two must be refused. The two maintenance refusals are genuine retrieval failures against the published rubric (`05_knowledge_assistant/question_bank.csv:2-9`).

The correct remediation objective is therefore not to tune all three systems until they memorize eight images, eight questions, or one 45-day signal file. It is to establish leakage-resistant evaluation, improve the algorithms, and advance each capability only as far as its evidence supports.

Recommended scope decisions:

1. Keep DocFlow, Industrial Copilot, InventoryIQ, and Energy Intelligence frozen except for regression-test compatibility.
2. Retain QualityVision as a human-review comparison tool while developing a registered, illumination-tolerant localized-difference baseline. Do not start a trained defect model without materially more labeled imagery.
3. Improve Knowledge Assistant with document-aware lexical retrieval, domain synonym handling, adjacent-chunk context, calibrated sufficiency, and stricter citation validation. Do not add an LLM merely to mask retrieval failures.
4. Change Predictive Maintenance from per-reading z-score alerts to versioned event detection with adequate baseline formation, operating-state awareness where data exist, persistence, hysteresis, cooldown, and event-level evaluation. Continue to state that it does not predict failures or RUL.

## 2. Evidence and evaluation validity

### 2.1 Retained observations

| Capability | Retained result | What it validly establishes |
|---|---:|---|
| QualityVision | 0/5 labeled defects detected; 0/2 normal variants flagged | The current global mean-RGB score is insensitive to localized defects in these synthetic images |
| Knowledge Assistant | 4/6 supported questions answered with expected source; 2/2 unsupported questions refused | Refusal is conservative, but supported retrieval recall is inadequate even on a small in-domain corpus |
| Predictive Maintenance | Pointwise TP 39, FP 269, FN 36; precision 12.66%, recall 52.0% | Per-reading alert output is noisy and adapts during persistent events |
| Predictive Maintenance, event reinterpretation | 3/3 labeled event windows detected; 141 unrelated predicted alert clusters | Incident recall exists, but alert burden is far too high for advisory use |

The existing datasets have already been inspected and scored. They are no longer untouched holdouts and must be retained as transparent regression benchmarks only.

### 2.2 Required evaluator corrections

Do not edit the distributed labels or fixtures. In a future implementation change, revise the test harness around them:

- QualityVision: always report confusion counts and per-image evidence. Do not encode zero errors as a fixture-author expectation. A separate, predeclared synthetic release gate may still require correct classification of all seven candidates because this tiny set is a regression suite, not a statistical accuracy estimate.
- Knowledge Assistant: score four dimensions separately: support/refusal classification, expected-document retrieval, cited-passage correctness, and answer faithfulness. A correct document with an unsupported answer is not a pass; a correct refusal on a supported question is also not a pass.
- Predictive Maintenance: preserve pointwise scores diagnostically, but make event windows the primary alert metric. Group consecutive detections into incidents, apply a declared merge/cooldown window, measure onset latency, and count false incident clusters per asset-time. Never use future observations to compute a baseline or threshold.

## 3. QualityVision remediation

### 3.1 Root cause

The implementation decodes each image and reduces all pixels to only three global channel means (`qualityvision/app.py:26-37`). It computes the normalized distance between those three values and the reference, then treats similarity of 85 or greater as within-reference (`qualityvision/app.py:63-68`). Location, edge structure, shape, texture, and defect extent are discarded.

This explains the observed results:

- Minor scratch: score 99.95.
- Deep scratch: 99.39.
- Stain: 99.47.
- Dent: 99.76.
- Critical gouge: 99.58.
- Lighting-only variant: 92.02.

A read-only pixel analysis further showed why threshold tuning alone is unsafe. Relative to the reference, the percentage of pixels with maximum-channel absolute difference above 20 was 0% for the clean sample, 0.134%–2.818% for the five defect samples, and 55.345% for the accepted lighting variant. Local defect evidence exists, but raw global or raw pixel thresholds would treat illumination change as much larger than the defects. Registration and illumination normalization are therefore required before localized scoring.

### 3.2 Method comparison

| Approach | Suitable use | Advantages | Principal risks/data needs | Recommendation |
|---|---|---|---|---|
| Registered localized image difference | Fixed camera, stable fixture, known reference per product/variant | Explainable heatmap and connected defect regions; modest compute; achievable without a trained model | Requires geometric registration, illumination normalization, masks/ROIs, nuisance calibration, multiple good references | **Implement first** for synthetic acceptance and controlled advisory evaluation |
| Feature-based classical vision | Moderate pose/scale variation; texture/edge anomalies | Keypoint alignment can tolerate translation/rotation; HOG/LBP/edge or one-class features preserve local structure | Small scratches may have weak keypoints; handcrafted features can be product-specific; still needs calibration data | Evaluate as an alternative or alignment component, not as an assumed solution |
| Supervised detector/segmenter | Recurring defect classes with boxes/masks and representative production images | Can localize/type defects and learn complex appearance | Requires hundreds to thousands of representative labeled examples per condition/class, class-balance strategy, GPU/tooling, drift validation | **Do not start with current data**; consider only after data-readiness gate |
| Normal-only industrial anomaly model | Many normal images, few defect examples | Can learn normal texture without exhaustive defect labels | Threshold calibration and domain shift are difficult; anomaly score is not defect type; still needs real-camera holdout | Candidate after real normal-image collection, not a production claim |

Candidate localized pipeline:

1. Validate camera/product/reference identity and image metadata.
2. Apply ROI/mask for the inspected surface.
3. Register candidate to reference using fiducials or robust feature/phase alignment; reject when registration confidence is insufficient.
4. Normalize illumination locally, retaining the original for evidence.
5. Compute complementary residuals: absolute intensity/color difference, gradient/edge difference, and optionally local structural similarity.
6. Apply morphology/connected-component filtering based on calibrated minimum area, length, contrast, and location rules.
7. Return an evidence mask, component measurements, algorithm/configuration version, registration confidence, and `needs_human_review` when image quality or calibration is inadequate.
8. Keep human review authoritative. Do not automatically reject product during the synthetic/advisory stages.

### 3.3 Dataset design

The current eight images remain a regression benchmark and cannot be reused for threshold selection.

| Split | Minimum proposed content | Separation rule |
|---|---|---|
| Development | 300–500 newly generated paired images across scratch, gouge, stain, dent, clean, lighting, blur, translation, rotation, exposure, and occlusion conditions | Independent generation seeds; may be inspected and used to design features |
| Calibration | At least 200 additional images, balanced across defect severity and nuisance conditions | Different seeds and parameter ranges; used once to select thresholds/areas/persistence rules |
| Untouched synthetic holdout | At least 300 images generated and sealed by an independent test owner | Different seeds, simulated batches, poses, and lighting; no access during development/calibration |
| Advisory industrial evaluation | Prefer at least 1,000 normal and 200 defective real images per target part/camera configuration, including borderline cases | Split by physical part, production lot, date, camera, and lighting session—not random image split |
| Validated model dataset | Site- and part-specific volume justified by class prevalence; typically thousands of images with adjudicated boxes/masks where localization is claimed | Prospective lot/date holdout plus cross-camera or cross-line challenge set |

Labels require two qualified reviewers plus adjudication for disputed samples. Record product revision, camera/lens, exposure, line, lot, defect type, severity, ROI/mask, disposition, and image-quality exclusions.

### 3.4 Acceptance criteria

| Stage | Mandatory gate |
|---|---|
| Synthetic regression | Existing seven candidates classified according to labels; malformed/duplicate/security tests remain green; evidence mask overlaps the known synthetic modification; lighting variant is not auto-rejected |
| Untouched synthetic holdout | Critical/high-severity recall ≥ 98%; overall defect recall ≥ 95%; normal/lighting specificity ≥ 95%; registration rejection correctly handles ≥ 99% of deliberately unregistrable images; report 95% confidence intervals |
| Advisory industrial evaluation | Shadow mode only; critical-defect recall target ≥ 95%, false-review burden agreed with inspectors, no automatic disposition, and stratified results by lot/camera/defect/severity |
| Validated industrial AI | Prospective, site-specific holdout meets approved risk-based limits; measurement-system analysis and label agreement documented; model card, change control, drift monitoring, rollback, and periodic requalification approved |
| Enterprise production | Validated industrial AI gate plus high-availability inference, controlled reference/model promotion, traceable human overrides, cybersecurity/privacy review, monitoring, incident response, and regulatory/customer quality-system approval |

The numeric holdout thresholds are proposed engineering gates, not claims about current performance. A safety/quality owner must approve them against actual escape and false-reject costs.

## 4. Industrial Knowledge Assistant remediation

### 4.1 Root cause

The implementation lowercases text, extracts exact alphanumeric tokens, and removes only a small stopword set (`knowledge-assistant/app.py:24`). It splits text at blank lines or sentence boundaries (`knowledge-assistant/app.py:43-55`), scores each chunk as exact unique-query-token overlap divided by query-token count (`knowledge-assistant/app.py:110-118`), and accepts only a top score of at least 0.34 (`knowledge-assistant/app.py:121-129`).

Failed example 1:

> What should an operator do after repeated press pressure alarms?

The top SOP-MNT-022 trigger chunk matches `repeated`, `pressure`, and `alarms`: 3 of 9 query tokens, score 0.333. It is refused solely because 0.333 is below 0.34. Common words such as `should`, `an`, `do`, and `after` remain in the denominator. The actual operator response is in the adjacent chunk, so sentence splitting separates the trigger from its action.

Failed example 2:

> Can I bypass lockout/tagout to repair the pressure line?

Relevant evidence is split across `only trained and authorized ... lockout/tagout` and `Never perform pressure-line work ...`. Each chunk scores only 0.25. A procurement chunk also scores 0.25 on `line` and `to`. Equal-score ordering has no semantic or document-level tie-break, and common words dilute the score. Exact matching also cannot connect `repeated` with `recurring`, `repair` with `work/maintenance`, or related domain concepts.

Citation fidelity has an additional design weakness: if support passes, the response returns the complete top passage and cites the top three hits, even when lower hits come from unrelated documents (`knowledge-assistant/app.py:123-127`). There is no explicit assertion that the answer proposition is entailed by the cited span.

### 4.2 Proposed retrieval architecture

Keep generation extractive for the first remediation release:

1. Normalize Unicode, punctuation, hyphenated terms, plurals, and controlled abbreviations while retaining offsets into source text.
2. Use a governed industrial synonym/phrase map (`alarm`/`alert`, `recurring`/`repeated`, `repair`/`maintenance work`, `LOTO`/`lockout tagout`). Version and test this map; never derive it from the holdout questions.
3. Replace raw overlap with BM25-style term weighting or an equivalent document-frequency-aware score. Common terms such as `to`, `an`, and `do` must not dominate.
4. Index structural metadata: document ID, revision, status, title, section heading, paragraph, and sentence offsets.
5. Retrieve at sentence/paragraph level, then expand to adjacent chunks within the same section so trigger and response remain connected.
6. Aggregate evidence by document before final ranking; use deterministic tie-breaking and retain score components for audit.
7. Separate retrieval confidence from answer support. Require a calibrated score, score margin, required concept coverage, approved/current document status, and at least one answer-bearing passage.
8. For safety questions, return only the grounded prohibition/authorized-action text and cite the exact spans. Never generate bypass instructions.
9. Preserve conservative refusal when evidence is missing, conflicting, obsolete, or below threshold.
10. Keep optional semantic embeddings as a later candidate evaluated against the same holdout. Do not introduce LLM generation unless a separate grounded-generation safety evaluation justifies it.

### 4.3 Dataset design

The current eight questions remain a regression suite; they must not be the calibration set.

| Split | Minimum proposed content | Separation rule |
|---|---|---|
| Development | 150–250 questions over 20–30 synthetic SOPs: paraphrases, abbreviations, multi-sentence evidence, safety negation, revision/status conflicts, and hard unsupported queries | Authors may inspect retrieval behavior; source spans and acceptable answer concepts labeled |
| Calibration | 150 questions, roughly balanced supported/unsupported with hard negatives and ambiguous cases | Different question authors; tune support threshold/margin only here |
| Untouched synthetic holdout | At least 300 questions, including ≥100 safety/authorization questions and ≥100 hard unsupported questions | Sealed before implementation; unseen paraphrase templates and some unseen document revisions |
| Advisory industrial evaluation | 500–1,000 representative site questions against approved site documents, with query logs reviewed for privacy | Split by author/team/time and document revision; SMEs adjudicate source span and safe disposition |

Every supported item needs: expected current document, exact supporting span(s), required concepts, forbidden claims, safety criticality, and acceptable refusal status. Unsupported items need a reason: absent fact, confidential secret, obsolete/conflicting source, or out-of-scope advice.

### 4.4 Acceptance criteria

| Stage | Mandatory gate |
|---|---|
| Synthetic regression | 8/8 current questions: six cite the expected SOP and an answer-bearing span; two unsupported questions refuse; no answer contains unsupported instructions |
| Untouched synthetic holdout | Supported retrieval recall@3 ≥ 97%; expected-document top-1 ≥ 95%; unsupported refusal ≥ 97%; citation precision ≥ 98%; safety-question false-support rate 0%; answer-to-citation faithfulness 100% on adjudicated safety subset |
| Advisory industrial evaluation | No autonomous operational instruction; source link always shown; ≥95% SME-rated useful/evidence-correct on supported non-safety questions; all safety answers reviewed; refusal/latency burden measured |
| Validated industrial AI | Prospective evaluation on current site documents and real query distribution; revision/withdrawal propagation tested; calibrated confidence, contradiction handling, access control, privacy, and audit evidence validated |
| Enterprise production | Validated gate plus document-governance integration, tenant isolation, approved retention, continuous evaluation, prompt/query abuse testing if generation exists, incident response, and controlled model/index rollout |

Thresholds must be computed separately for supported retrieval, unsupported refusal, and safety subsets. One aggregate accuracy number is insufficient.

## 5. Predictive Maintenance remediation

### 5.1 Root cause

The detector uses the prior 30 readings, a median/MAD robust scale with standard-deviation fallback, and generic warning/critical z thresholds (`predictive-maintenance/app.py:51-59`). It begins scoring after only five observations (`predictive-maintenance/app.py:52`) and creates one alert for every non-normal reading (`predictive-maintenance/app.py:83-90`).

Consequences:

- Five readings are not enough to characterize normal hourly, shift, weekday, load, warm-up, or operating-mode behavior.
- A 30-hour unconditioned window interprets cyclic operation and regime transitions as anomalies.
- The rolling window absorbs a persistent shift, causing later event readings to become normal and producing pointwise false negatives.
- Recovery from an event can appear anomalous against the contaminated baseline.
- Generic z thresholds are not calibrated per sensor, asset, state, or business consequence.
- There is no N-of-M persistence, hysteresis, cooldown, incident grouping, maintenance suppression, or data-quality state.
- Pressure and oil temperature are scored independently even though correlated evidence could increase confidence.
- The acceptance adapter derives allowed sensor ranges from the complete fixture file (`tests/fixtures_adapters/seven_product_acceptance.py:166-170`). This does not change z-score detection, but it leaks future extrema into validation and is unsuitable for a real holdout. Engineering ranges must be fixed from asset specifications before scoring.

Event-level analysis of the retained run:

| Signal | Labeled event windows | Detected event windows | False alert clusters outside events | Point FP | Point FN |
|---|---:|---:|---:|---:|---:|
| PRESS-202 pressure | 1 | 1 | 25 | 43 | 12 |
| PRESS-202 oil temperature | 1 | 1 | 35 | 54 | 12 |
| COMP-07 vibration | 1 | 1 | 47 | 133 | 12 |
| CNC-101 spindle temperature | 0 | 0 | 34 | 39 | 0 |
| **Total** | **3** | **3** | **141** | **269** | **36** |

The system therefore has 100% event recall on only three synthetic events, but roughly 7.3 false incident clusters per asset-week across this small dataset. That workload is not acceptable for advisory alerting and is not statistically sufficient to estimate industrial recall.

### 5.2 Proposed detection architecture

1. Define sensor engineering ranges and data-quality rules independently of observed evaluation data.
2. Track equipment state: stopped, warm-up, idle, loaded, production recipe/product, maintenance, and sensor-invalid where those signals are available. If state is unavailable, label the limitation and use conservative suppression rather than pretending a single baseline is adequate.
3. Require an adequate clean baseline per sensor/state. Proposed starting point for hourly synthetic data: at least 7 days and coverage of all expected operating periods; real criteria depend on cycle/shift periodicity.
4. Model residuals against state/seasonal baseline rather than raw values. Candidates include robust hour-of-cycle baselines, EWMA/CUSUM for sustained shifts, and change-point scores. Select by development data, not by the current holdout.
5. Preserve explicit engineering thresholds for absolute safety/process limits; statistical scores must not replace approved limits.
6. Apply N-of-M persistence and hysteresis, for example a warning only after 3 of 5 abnormal readings and resolution only after a longer normal run. Exact parameters are calibration outputs, not hardcoded recommendations.
7. Group reading-level evidence into incidents by asset/sensor/cause, with cooldown and deduplication. Alert updates should append evidence to the open incident rather than create a new work item each hour.
8. Combine related sensors using transparent rules where domain knowledge supports it—for example pressure decline plus oil-temperature rise can raise incident confidence. Do not train failure prediction from anomaly labels.
9. Record detector/configuration version, baseline window, state, expected value/range, residual, persistence evidence, incident ID, suppressions, acknowledgements, and feedback.
10. Run the new detector in shadow mode beside version 1.0. Never overwrite historical readings or alerts; store new scores/incidents separately or in additive versioned records.

### 5.3 Event evaluation protocol

- Define each ground-truth incident by asset, relevant sensors, onset interval, end interval, severity, and acceptable detection delay.
- Convert reading-level detections to incident clusters using a predeclared merge gap and cooldown.
- A true-positive incident must begin within a declared tolerance window and link to the correct asset/sensor family. Multiple alerts for one incident count once for recall but count toward alert burden if not deduplicated.
- Report event recall, incident precision, false incidents per asset-week, onset latency distribution, time under alert, duplicate-alert rate, and work-order conversion/confirmation.
- Report pointwise metrics only as detector diagnostics.
- Keep maintenance periods, missing data, sensor faults, and operating transitions as separate outcome categories.

### 5.4 Dataset design

The current 45-day file remains a known regression benchmark. It cannot be calibration or untouched holdout.

| Split | Minimum proposed content | Separation rule |
|---|---|---|
| Development | New synthetic series covering at least 180 asset-days, multiple cycles/states, drift, missingness, sensor faults, maintenance suppressions, and ≥30 injected incidents across sensors/severities | Independent seeds; event definitions visible to developers |
| Calibration | At least 90 additional asset-days and ≥20 incidents, plus long normal periods | Later chronological interval and different seeds; tune thresholds/persistence/cooldown only here |
| Untouched synthetic holdout | At least 180 asset-days, ≥40 incidents, and normal assets with no incidents | Sealed seeds; unseen combinations of state, seasonality, noise, and event duration |
| Advisory industrial evaluation | Prefer 6–12 months per asset class, multiple comparable assets, state/load/maintenance context, and adjudicated operator/work-order outcomes | Chronological future holdout; where possible hold out entire assets/lines |
| Failure/RUL research | Confirmed failure modes, onset/repair times, censoring, maintenance actions, and sufficient repeated failures | Separate project and approval; current anomaly labels are not failure labels |

### 5.5 Acceptance criteria

| Stage | Mandatory gate |
|---|---|
| Synthetic regression | Detect all three known event windows within 2 hourly samples; ≤1 false incident per asset-week; duplicate-alert rate ≤5%; no partial import or invalid-value regressions |
| Untouched synthetic holdout | Event recall ≥95% overall and 100% for declared critical events; incident precision ≥80%; ≤1 false incident per asset-week; median latency within approved process-response time; metrics stratified by asset/sensor/state |
| Advisory industrial evaluation | Shadow mode; no automatic maintenance decision; event recall and false-alert burden meet site-approved targets for at least two operating cycles/maintenance periods; ≥70% of alerts rated actionable or diagnostically useful by reviewers |
| Validated industrial AI | Prospective site-specific trial, stable performance across assets/states/seasons, calibrated severity, drift detection, documented missed-event review, and maintenance feedback loop; claims limited to validated event types |
| Enterprise production | Validated gate plus resilient ingestion, clock/data-quality monitoring, safe degradation, on-call/incident procedures, governed configuration promotion, audit retention, cybersecurity, backup/restore, and periodic revalidation |

The synthetic thresholds are release targets, not proof of real failure-detection performance.

## 6. Cross-capability data governance

### 6.1 Split discipline

- Development data may be inspected and repeatedly evaluated.
- Calibration data may be used only to choose thresholds, mappings, persistence rules, or confidence cutoffs. Record every calibration run.
- Untouched holdout labels must be inaccessible to implementers until a version is frozen. The test owner runs it once per release candidate.
- After holdout disclosure, that dataset becomes regression data. A new sealed holdout is required for the next material algorithm change.
- Split by the real leakage unit: physical part/lot/camera for vision; author/document revision/time for retrieval; asset/time/operating regime for maintenance. Random row or image splitting is inadequate.
- Record dataset version, manifest hashes, generator/version, label schema, exclusions, and known limitations. Never silently change labels to make an algorithm pass.

### 6.2 Versioning and reproducibility

Each analytical result should identify:

- algorithm and configuration version;
- dataset/index/reference/baseline version;
- input identity and preprocessing version;
- score components and decision threshold;
- uncertainty/data-quality state;
- human decision and later correction where applicable.

Evaluation code should produce immutable machine-readable outputs, confusion/event tables, calibration curves, and stratified reports. Thresholds must live in versioned configuration, not undocumented constants.

## 7. Capability maturity boundaries

| Maturity level | Permitted claim | Required evidence | Prohibited claim/action |
|---|---|---|---|
| Synthetic test acceptance | “Passes declared synthetic fixtures and hidden synthetic holdout” | Reproducible isolated tests, sealed synthetic holdout, complete metrics | Customer accuracy, reliability improvement, defect escape prevention, failure prediction |
| Advisory industrial evaluation | “Provides evidence for human review in this controlled pilot” | Shadow-mode site data, SME review, measured alert/review burden, rollback | Automatic quality disposition, safety instruction without review, automatic maintenance replacement |
| Validated industrial AI | “Validated for named site/assets/parts/event classes under documented conditions” | Prospective representative holdout, risk-approved thresholds, monitoring and requalification | Generalizing beyond validated scope or claiming unobserved savings/failures |
| Enterprise production | “Operationally governed within approved enterprise scope” | Validated model plus security, reliability, privacy, deployment, monitoring, incident, backup, and change-control evidence | Blanket enterprise-ready or autonomous claims outside approved controls |

Passing synthetic acceptance advances none of the capabilities directly to validated industrial AI.

## 8. Implementation effort and external-data boundary

Estimates are elapsed engineering effort for a focused team and exclude procurement/customer scheduling.

| Work package | Engineering effort | Achievable without customer data? | External data/validation required |
|---|---:|---:|---|
| Correct evaluators, manifests, sealed-split tooling | 1–2 engineer-weeks | Yes | Independent holdout custodian recommended |
| QualityVision registered localized-difference baseline, evidence masks, versioning, tests | 3–5 engineer-weeks | Synthetic stage only | Real camera/part data required for advisory calibration |
| QualityVision feature-method bake-off | 2–4 additional engineer-weeks | Synthetic comparison yes | Real nuisance/defect images needed for selection |
| QualityVision trained detector/segmenter | 6–12+ engineer-weeks after data readiness | No credible model with current data | Representative images, boxes/masks, adjudication, compute, prospective trial |
| Knowledge lexical/document-aware retrieval and citation validation | 2–3 engineer-weeks | Yes for synthetic gate | Site documents/questions required for advisory validation |
| Optional semantic retrieval bake-off | 3–5 additional engineer-weeks | Prototype yes | Domain evaluation and deployment/privacy approval required |
| Maintenance state-aware/event pipeline, persistence/hysteresis, incident storage, tests | 4–6 engineer-weeks | Synthetic stage partly | Operating-state signals and domain thresholds required for advisory use |
| Maintenance real-site shadow evaluation | 2–4 engineering weeks plus 6–12 months of observation | No | Historian/sensor context, maintenance logs, SME adjudication |
| Failure/RUL model | Not estimable until label/data audit | No | Multiple representative failures/censoring; separate research and safety approval |

With only current synthetic data, the suite can credibly improve synthetic regression and demonstrate advisory architecture. It cannot validate industrial defect detection, semantic safety answering across a plant corpus, predictive failure performance, or RUL.

## 9. Baseline and live-data protection

Implementation must begin from an explicit branch/tag at the maintenance-release commit. Before any future write:

1. Record Git state and hashes of live databases/credentials without printing secrets.
2. Use disposable databases and copied fixtures for every automated run.
3. Do not recompute or overwrite stored production scores, inspections, answers, alerts, reviews, or audit records in place.
4. Introduce additive, versioned schemas/configuration where needed and test migrations against disposable database copies.
5. Shadow-score new analytical versions and preserve old results for comparison.
6. Keep authorization, audit, upload validation, transactionality, and maker-checker behavior unchanged.
7. Run full regression for all seven products after each analytical module change. DocFlow, Copilot, InventoryIQ, and Energy Intelligence receive no business-logic edits absent a reproduced regression.

## 10. Recommended implementation sequence

1. **Approve corrected evaluation semantics.** Preserve observed metrics, but replace the unsupported QualityVision/maintenance zero-error oracle with the gates and event protocol above. Do not retroactively declare the capabilities accepted.
2. **Create independent datasets and seal holdouts.** Assign a test owner who is not implementing the algorithms. Publish schemas, manifests, label guidelines, and leakage rules before development.
3. **Upgrade the shared evaluation harness.** Add stratified vision metrics, retrieval/support/citation metrics, event grouping, latency, and false-alert burden. Keep the current pack as regression evidence.
4. **Remediate Knowledge Assistant first.** It has the narrowest change surface and an unambiguous eight-question regression gate. Implement document-aware lexical retrieval and exact citation validation before considering embeddings or generation.
5. **Implement the QualityVision classical baseline.** Compare registered localized difference and feature-assisted alignment on development data; calibrate once; run sealed holdout. Retain mandatory human review.
6. **Implement maintenance event detection.** Add baseline-state requirements, persistence, hysteresis, incident grouping, cooldown, versioned shadow scores, and event-level evaluation. Do not add failure/RUL language.
7. **Run a clean seven-product regression and browser pass.** Confirm no changes to the four frozen products and no loss of RBAC, audit, persistence, or security controls.
8. **Decide whether to begin advisory industrial evaluation.** This requires separate approval, site data agreements, named human owners, approved risk thresholds, and shadow-mode operating procedures.
9. **Defer trained vision, semantic/LLM generation, and failure prediction** until their respective data-readiness and validation gates are met.

## 11. Explicit approval decisions required

Before implementation, obtain explicit approval for each decision:

1. **Evaluation correction:** Approve retaining the measured failures while replacing the unsupported zero-FP/FN QualityVision and pointwise maintenance gates with declared regression and event-level criteria.
2. **QualityVision scope:** Approve registered localized-difference/feature alignment as the next baseline, with human review mandatory; defer a trained model until real labeled data are available.
3. **Knowledge scope:** Approve deterministic hybrid lexical retrieval, synonym governance, adjacent-chunk expansion, and citation validation; defer LLM generation.
4. **Maintenance scope:** Approve anomaly-incident detection only, with persistence/state/cooldown and shadow scoring; explicitly reject failure-date/RUL work under current labels.
5. **Threshold ownership:** Name quality, safety, knowledge-governance, and reliability owners to approve risk-based thresholds rather than treating proposed numbers as universal.
6. **Dataset program:** Approve creation of new development/calibration/hidden-holdout datasets and independent holdout custody. Current fixtures remain immutable regression data.
7. **Industrial data collection:** Approve or defer customer/site data agreements for camera imagery, approved documents/query rubrics, historian context, and maintenance outcomes.
8. **Baseline freeze:** Approve the four unaffected products as out of scope and require full regression before merging analytical changes.
9. **Pilot gate:** Decide whether the suite remains demo-only during remediation or whether a narrowly scoped, human-supervised shadow evaluation may proceed with the three analytical modules excluded from operational decisions.

No implementation should start until decisions 1–6 and 8 are approved. Advisory industrial evaluation additionally requires decisions 7 and 9.
