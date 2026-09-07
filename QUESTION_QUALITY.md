# WFM Question Quality & Pedagogical Architecture

## 1. Executive Overview

The WFM Scenario Intelligence and Question Quality subsystem establishes an enterprise-grade evaluation and assessment framework for Workforce Management (WFM) practitioners, analysts, and leaders. It transforms question authoring and generation from static rote recall into high-fidelity, grounded operational challenges based strictly on Global WFM Standards Procedure v24.0.0 and enterprise Center of Excellence (CoE) operating frameworks.

### Core Quality Pillars:
1. **Grounded Source Provenance**: 100% of questions link to approved knowledge records and specific source locations.
2. **Deterministic Mathematical Integrity**: All numerical scenario options are computed via the verified Python calculation engine (`wfm_calculations`). Zero LLM hallucination is tolerated.
3. **Diagnostic Pedagogical Distractors**: Every distractor option models an authentic, documented practitioner error or misconception.
4. **Cognitive Taxonomy Breadth**: Balanced assessment across 5 cognitive proficiency tiers (Bloom's Revised Taxonomy).
5. **Strict Human Approval Gate**: All AI- or engine-generated questions are created in `DRAFT` status, requiring formal multi-step review and approval before inclusion in the learner question pool.

---

## 2. Expanded Cognitive Taxonomy

WFM assessment is organized across five distinct, progressively rigorous cognitive tiers:

| Cognitive Level | Focus & Competency Tested | Typical Prompt Style | Example Question Focus |
| :--- | :--- | :--- | :--- |
| **`RECALL`** | Standard terminology, definitions, formulas, acronyms, and direct facts. | *"What does Erlang C assume...", "Define shrinkage..."* | Identifying the 3 tiers of shrinkage; defining ASA vs Service Level. |
| **`UNDERSTAND`** | Principles, causal relationships, model trade-offs, and boundary assumptions. | *"Why does overstaffing depress occupancy...", "Explain how..."* | Explaining why Poisson arrival assumptions break down during sudden viral marketing campaigns. |
| **`APPLY`** | Standard mathematical calculations, formula application, and routine operational adjustments. | *"Given workload of 150 call-hours and 20% shrinkage, calculate gross FTE..."* | Calculating required gross headcount from net workload using the reciprocal shrinkage complement. |
| **`ANALYZE`** | Diagnostic scenario investigation, metric anomaly root-cause analysis, and capacity waterfalls. | *"Dashboard telemetry shows 0 calls offered and 1500 fast-busy pegs. Diagnose the failure..."* | Distinguishing between telecom carrier SIP trunk outages vs agent queue logouts; analyzing attrition surge lag. |
| **`DECIDE`** | Tactical and strategic leadership decisions, policy trade-offs, incident management, and BCP execution. | *"During a sudden 40% volume surge, which tactical mitigation sequence must WFM command?"* | Prioritizing emergency protocol: deflection IVR, skill expansion, voluntary overtime, and vendor SLA waiver requests. |

---

## 3. Operational Scenario Taxonomy (12 Types)

The system supports 12 standardized operational scenario archetypes matching real contact center crises and operating dynamics:

1. **`SHRINKAGE_IMPACT`**: Underestimating non-productive time, applying additive markups instead of reciprocal compounding, or misallocating planned vs unplanned shrinkage.
2. **`OCCUPANCY_BURNOUT`**: Running agent occupancy above the 85% ergonomic sustainability threshold, inducing fatigue, long handling times, and intraday attrition.
3. **`SERVICE_LEVEL_DROP`**: Severe queue backlogs and SLA failure driven by sudden arrival peaks, delayed staffing response, or routing bottlenecks.
4. **`FORECAST_ERROR`**: Day-of-week, intraday interval, or trend estimation variance propagating into severe over/understaffing.
5. **`ADHERENCE_DEFICIT`**: Agent out-of-adherence state variance (e.g., late logons, unscheduled aux) impacting interval concurrency.
6. **`CONFORMANCE_DEFICIT`**: Discrepancies between total hours worked vs total scheduled hours, masking intraday interval coverage mismatch.
7. **`AHT_SPIKE`**: Sudden increases in handle time triggered by billing changes, IT system latency, complex promotional scripts, or new hire learning curves.
8. **`VOLUME_SURGE`**: Sudden external demand shock (e.g., weather events, marketing drops, billing glitches) overwhelming modeled queue capacity.
9. **`INTERVAL_COVERAGE_MISMATCH`**: Gross daily headcount appears balanced, but severe deficits exist at 10:00 AM while huge surpluses exist at 4:00 PM.
10. **`WORKLOAD_CAPACITY_MISMATCH`**: Mismatches between offered workload in Erlangs and available agent throughput capacity.
11. **`STAFFING_SHORTAGE`**: Frontline headcount deficits resulting from hiring lead-time lags, academy dropouts, or sudden attrition waves.
12. **`OVERSTAFFING`**: Excess scheduled capacity depressing agent occupancy, eroding BPO operating gross margins, and driving tactical release decisions.

---

## 4. Diagnostic Distractor Methodology

A question is only as good as its distractors. In standard multiple-choice tests, distractors are often arbitrary or obviously incorrect. In the WFM Knowledge Bank, **every distractor is designed around an authentic practitioner misconception or mathematical blunder**:

### Common Distractor Error Archetypes:
- **The Markup vs. Shrinkage Reciprocal Error**: Calculating Gross FTE as `Net * (1 + S)` instead of `Net / (1 - S)`. (e.g., for 80 Net FTE and 20% shrinkage, calculating 96.0 FTE instead of 100.0 FTE, producing a 3.2 FTE structural deficit).
- **The Conformance-for-Adherence Fallacy**: Assuming that because an agent worked 8 hours total (100% conformance), they were on the phones at the scheduled intervals (adherence).
- **The Zero-Abandonment Erlang Fallacy**: Believing that classic Erlang C models abandonment, leading to erroneous capacity assumptions in long wait queues.
- **The Telephony Telemetry Inversion**: Confusing network carrier fast-busy rejections with agent collective walkouts or customer demand drops.
- **The Additive Shrinkage Misconception**: Simply summing 10% in-office + 12% planned PTO + 8% unplanned = 30% rather than compounding sequential independent availability factors.

Every question payload stores a `distractor_explanations` mapping, where each distractor is keyed directly to a clear diagnosis of why a candidate might select it and why it is operationally fatal.

---

## 5. Automated Question Quality Validation

The `QuestionQualityValidator` class (`wfm_questions/validation.py`) enforces strict validation rules across all questions:

1. **Length & Detail Constraints**:
   - `question_text`: Minimum 15 characters (scenarios typically 150-300 characters).
   - `explanation`: Minimum 20 characters explaining the operational rationale and formula derivation.
2. **Options & Distractor Standards**:
   - Non-empty correct answer.
   - At least 2 non-empty distractors for multiple-choice and scenario items.
   - Zero duplication between correct answer and distractors.
3. **Source Grounding Gate**:
   - Every question must contain at least one valid source reference with an existing `knowledge_version_id` and `source_location_id`.
4. **Deterministic Calculation Verification**:
   - If `generation_metadata.calculation` is populated, the validator executes `execute_calculation(calc_key, **inputs)` and verifies that `expected_result` equals the deterministic calculation engine output. Any mismatch generates a validation failure.

---

## 6. Duplicate Detection Architecture

To maintain bank uniqueness and prevent question inflation, the `QuestionDuplicateDetector` evaluates candidates across three detection tiers:

1. **Exact Duplicate Detection**: String equality check on stripped question text within the topic.
2. **Normalized Canonical Detection**: Matching text using NFKC normalization, whitespace collapse, and case folding (`canonical_text`).
3. **Token Jaccard Similarity**:
   - Filters common stop words and short tokens.
   - Computes intersection over union of alphanumeric keywords.
   - Flags potential duplicates exceeding the similarity threshold (default `0.85`, configurable).
