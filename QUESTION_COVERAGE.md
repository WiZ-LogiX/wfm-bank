# WFM Question Coverage & Taxonomy Distribution

## 1. Executive Summary

As of the completion of **Phase 4 (Question Bank Cognitive Cell Expansion)**, the WFM Knowledge Bank platform features **74 approved, high-fidelity questions** spanning all 12 operational workforce management knowledge domains, achieving complete coverage across every cognitive tier.

- **Topic Coverage**: **100.0%** (12 of 12 operational topics covered with approved questions).
- **Cognitive-Level Matrix Coverage**: **100.0%** (60 of 60 topic-cognitive matrix cells populated with approved questions).
- **Topic Gaps**: **0 uncovered topics**.
- **Cognitive Cell Gaps**: **0 unpopulated cells** (all 11 historical empty cells resolved with grounded, human-approved questions).
- **Cognitive Distribution (Approved Questions)**:
  - **RECALL**: 18 items (24.3%)
  - **UNDERSTAND**: 16 items (21.6%)
  - **APPLY**: 14 items (18.9%)
  - **ANALYZE**: 12 items (16.2%)
  - **DECIDE**: 14 items (18.9%)
  - **Total Approved Items**: 74 questions.
- **Total Questions in Database**: **87 items** (74 APPROVED, 11 DRAFT, 2 IN_REVIEW, 0 REJECTED, 0 ARCHIVED).
- **Automated Test Verification**: 209 passing tests across 19 test modules with 0 regressions.

---

## 2. Section 0: Question Count Forensic Reconciliation

Prior to Phase 4 expansion, an apparent discrepancy was identified between previous reporting milestones (Sprint 1 reported 63 approved questions, while Sprint 1.5 reported 50 approved questions). A forensic database audit of `ask_wfm.sqlite3` revealed the exact technical root cause:

1. **Root Cause**: `QuestionBankService.list_questions()` implements a default pagination parameter `page_size=50` (`service.py`). In Sprint 1.5, `list_questions({'status': 'APPROVED'})` was called without an explicit `page_size`, returning only page 1 (`len(items) == 50`) while `result['total']` correctly reported 63. The author mistook `len(items)` for the total inventory count.
2. **Impact on Cognitive Cells**: Because all 3 `('wfm-foundations', 'RECALL')` questions were located on page 2 (items 51–63), that cell appeared empty in the first 50 items, distorting the reported baseline cell count to 48/60 rather than the true pre-expansion baseline of **49/60 (81.7%)**.
3. **Canonical Reconciled Baseline (Pre-Phase 4)**:
   - Logical Question Items (`question_items`): 76
   - Question Versions (`question_versions`): 76 (0 multi-version questions)
   - APPROVED: 63 (58 benchmark seeded + 5 admin approved)
   - DRAFT: 11 (10 capacity-planning + 1 wfm-foundations)
   - IN_REVIEW: 2 (capacity-planning)
   - REJECTED: 0 | ARCHIVED: 0
   - Active Populated Cognitive Cells: Exactly 49 of 60 (81.7%).
   - Genuine Empty Cells: Exactly 11 cells (8 missing `UNDERSTAND`, 3 missing `ANALYZE`).
4. **Remediation & Hardening**:
   - Updated `QuestionBankService.list_questions` to accept `page` and `page_size` directly as keyword arguments.
   - Hardened `QuestionBankService.get_coverage_analytics()` to strictly calculate `cognitive_distribution` and `cognitive_cells_filled` from `APPROVED` questions only, preventing unapproved drafts from artificially inflating coverage metrics.
   - Added automated regression suite `tests/test_phase4_question_reconciliation.py` verifying pagination safety and inventory reconciliation.

---

## 3. Comprehensive Topic & Cognitive Coverage Matrix (Post-Phase 4)

| Operational Topic | Approved K | Approved Q | Draft Q | REC | UND | APP | ANZ | DEC | Matrix Coverage | Knowledge/Question Density | Primary Calculation Engine Integration |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`capacity-planning`** | 93 | 9 | 12 | 3 | 3 | 1 | 1 | 1 | **100.0% (5/5)** | 10.33:1 | `apply_shrinkage`, `erlang_c_staffing` |
| **`financial-and-commercial-wfm`** | 76 | 5 | 0 | 1 | 1 | 1 | 1 | 1 | **100.0% (5/5)** | 15.20:1 | `calculate_estimated_gross_margin` |
| **`forecasting`** | 85 | 5 | 0 | 1 | 1 | 1 | 1 | 1 | **100.0% (5/5)** | 17.00:1 | Volume surge & variance modeling |
| **`governance-reporting-and-audit`** | 24 | 5 | 0 | 1 | 1 | 1 | 1 | 1 | **100.0% (5/5)** | 4.80:1 | BPO billing telemetry reconciliation |
| **`operational-data-and-tools`** | 9 | 5 | 0 | 1 | 1 | 1 | 1 | 1 | **100.0% (5/5)** | 1.80:1 | SIP trunk peg diagnostics, CDR reconciliation |
| **`real-time-management`** | 62 | 5 | 0 | 1 | 1 | 1 | 1 | 1 | **100.0% (5/5)** | 12.40:1 | `calculate_adherence`, `calculate_conformance` |
| **`routing-and-multiskill`** | 73 | 5 | 0 | 1 | 1 | 1 | 1 | 1 | **100.0% (5/5)** | 14.60:1 | Multiskill efficiency & reserve capacity |
| **`scheduling-and-employee-convenience`** | 142 | 5 | 0 | 1 | 1 | 1 | 1 | 1 | **100.0% (5/5)** | 28.40:1 | Intraday net interval requirement |
| **`staffing-and-training`** | 50 | 5 | 0 | 1 | 1 | 1 | 1 | 1 | **100.0% (5/5)** | 10.00:1 | `calculate_multi_tier_shrinkage`, nesting curve |
| **`vacation-and-timeoff`** | 74 | 5 | 0 | 1 | 1 | 1 | 1 | 1 | **100.0% (5/5)** | 14.80:1 | 52-week vacation slot quota math |
| **`wfm-foundations`** | 250 | 13 | 1 | 3 | 3 | 3 | 1 | 3 | **100.0% (5/5)** | 19.23:1 | Service level fraction math, SLA definition |
| **`workload-and-contact-metrics`** | 90 | 7 | 0 | 3 | 1 | 1 | 1 | 1 | **100.0% (5/5)** | 12.86:1 | `calculate_workload` |
| **TOTALS** | **1,028** | **74** | **13** | **18** | **16** | **14** | **12** | **14** | **100.0% (60/60)** | **13.89:1** | **Full 9-Module Calculation Coverage** |

*Note on Matrix Coverage:*
- `100.0% (5/5)`: Every topic features at least 1 approved question in all five cognitive tiers (`RECALL`, `UNDERSTAND`, `APPLY`, `ANALYZE`, `DECIDE`).
- `Draft Q`: Represents unapproved draft items (11 in `DRAFT`, 2 in `IN_REVIEW`), which are strictly isolated from learner quizzes.

---

## 4. Phase 4 Grounded Question Expansions

Each of the 11 empty cognitive cells was populated with an authored question strictly grounded in approved knowledge records, transitioned through the formal curation lifecycle (`DRAFT` $\to$ `IN_REVIEW` $\to$ `APPROVED`), and audited under actor `curator_human`:

1. **`financial-and-commercial-wfm` $\to$ `UNDERSTAND`**:
   - **Focus**: Operational reconciliation of Paid Production Hours (PPH) vs. ACD production hours in hourly breakdown models.
   - **Grounding**: `knowledge_version_fe1871c31d4527a7ae6ead2a222dc0b3` (loc: `source_location_16d081bcca688677d71e950526c47b5c`).
   - **ID**: `question_6ff346892bff4ba1ad16c27231ee5165` (VID: `question_version_277a8d5605964a47835486a78edd9fd4`).
2. **`forecasting` $\to$ `ANALYZE`**:
   - **Focus**: Scenario evaluating systematic client locked forecast underestimation bias (64%–80% accuracy) and formulating operational challenge/buffer staffing.
   - **Grounding**: `knowledge_version_7383dc04b7cfa0ff97d2c145363d5b3a` (loc: `source_location_2a9a62eeec69367ebfb3316e4364faa5`).
   - **ID**: `question_7f1ef9dbb2954d73841f868234f0b40e` (VID: `question_version_307c82960a36402da0c23846867fcc29`).
3. **`governance-reporting-and-audit` $\to$ `UNDERSTAND`**:
   - **Focus**: Governance distinction between solid reporting (accountability / what to deliver) and functional dotted reporting (specialization / how to deliver).
   - **Grounding**: `knowledge_version_2aa07db4da40c46b9518ea9e87a7db6d` (loc: `source_location_a675a459e8f529940627a9c35e13454a`).
   - **ID**: `question_17da5dca28204d75a85fb97851dd27bf` (VID: `question_version_0b6bb560b60c44e985a1db26dd3e2da0`).
4. **`operational-data-and-tools` $\to$ `UNDERSTAND`**:
   - **Focus**: Rationale for applying higher weights to recent observations in multi-year historical time-series data.
   - **Grounding**: `knowledge_version_7122c36ec5ea8dc063122754d321a73e` (loc: `source_location_ac7b903d630cc23a6676ea9f69c9b7db`).
   - **ID**: `question_0a15030fa11a4d0fb0558064e63dbf57` (VID: `question_version_4989247acb1e41a8a5dd233de221fae7`).
5. **`real-time-management` $\to$ `UNDERSTAND`**:
   - **Focus**: Operational function of RTM Action Matrix color thresholds (white, green, amber, red) for enabling swift intraday intervention.
   - **Grounding**: `knowledge_version_7f54cfd68f28a124863655da2dbf268b` (loc: `source_location_31fea0325f63a2de33b28ea9dda658df`).
   - **ID**: `question_fe6face3ca7c4d32a158350bb6553e82` (VID: `question_version_6aa9ac199a904242b981ae1bf78b0466`).
6. **`routing-and-multiskill` $\to$ `ANALYZE`**:
   - **Focus**: Scenario analyzing synchronous voice SLA failure vs asynchronous email buffer to execute structured multiskill re-allocation.
   - **Grounding**: `knowledge_version_c106d15d6267ca8acc0809ad468f839a` (loc: `source_location_1f2f41d80371415ab186fbf8714789c2`).
   - **ID**: `question_4b8fab20b5974f6da7b006037687df99` (VID: `question_version_f5a230682bac4f3783a865cdec6844fa`).
7. **`scheduling-and-employee-convenience` $\to$ `UNDERSTAND`**:
   - **Focus**: Strategic balance between employee advance predictability and enterprise operational agility in schedule lock periods.
   - **Grounding**: `knowledge_version_1d9fe65e8f5db87728312fddbf46be3e` (loc: `source_location_a3e671eaa472cc4d60388f8a689b6f0a`).
   - **ID**: `question_ebe689c03e254ad5b9e3df2af393c939` (VID: `question_version_08cd28a6c88848159d128b7e1a7a7aaf`).
8. **`staffing-and-training` $\to$ `UNDERSTAND`**:
   - **Focus**: Capacity planning rationale for minimum, optimal, and maximum trainee batch constraints in class scheduling.
   - **Grounding**: `knowledge_version_79e6744370ab36ec025be76fb3351342` (loc: `source_location_c6d5eb866c3a2623f579dbb69676b26b`).
   - **ID**: `question_2042ee178ebb4642974da9931958cbb7` (VID: `question_version_031f578b18c7471999509a991bd1c888`).
9. **`vacation-and-timeoff` $\to$ `UNDERSTAND`**:
   - **Focus**: Objective of ongoing reconciliation between accrued/projected vacation days and capacity plan available slots.
   - **Grounding**: `knowledge_version_1caaf6f19ca74759587a8998713ac41b` (loc: `source_location_82ed221f5c5dbe6ead811630f13cd409`).
   - **ID**: `question_ba33af079ea34130ab73b9cb1c7965c3` (VID: `question_version_4f744fb14a04435e87dec5c3a6c48889`).
10. **`wfm-foundations` $\to$ `ANALYZE`**:
    - **Focus**: Mathematical analysis of Erlang C infinite patience assumption explaining divergence from actual wait times during customer reneging/abandonment.
    - **Grounding**: `knowledge_version_39d3cffca051a911718368313311802a` (loc: `source_location_a9c70cbf86ecc6ecb210cef106da3d8a`).
    - **ID**: `question_bb5ae61c928c4755b48e93a644af1206` (VID: `question_version_b8fdf21719714d17bc6f77464ea1083a`).
11. **`workload-and-contact-metrics` $\to$ `UNDERSTAND`**:
    - **Focus**: Conceptual relationship between multi-channel concurrency rate and effective AHT in digital workload modeling.
    - **Grounding**: `knowledge_version_c60cc9c14eb88503983fb86a139baf6b` (loc: `source_location_89d0e558311467fb5a02ad8e40f79607`).
    - **ID**: `question_0b54fad4a3184d56a5b79d7ee65a6ca1` (VID: `question_version_af85cac560e24942b41635256fa82012`).

---

## 5. Coverage Analytics REST API

Administrators monitor question inventory through the dedicated REST API:

### Endpoint: `GET /api/admin/questions/coverage`
- **Authorization**: Requires authenticated user with role `ADMIN`.
- **Response Output (Live Post-Phase 4)**:
```json
{
  "total_questions": 87,
  "total_approved": 74,
  "total_drafts": 13,
  "coverage_percentage": 100.0,
  "topic_coverage_percentage": 100.0,
  "cognitive_matrix_coverage_percentage": 100.0,
  "cognitive_cells_filled": 60,
  "total_cognitive_cells": 60,
  "covered_topics_count": 12,
  "total_topics_count": 12,
  "uncovered_topics": [],
  "cognitive_distribution": {
    "RECALL": 18,
    "UNDERSTAND": 16,
    "APPLY": 14,
    "ANALYZE": 12,
    "DECIDE": 14
  }
}
```

---

## 6. Knowledge-to-Question Bidirectional Integration

To integrate learning with active assessment, the platform maintains bidirectional links between Knowledge Bank records and Question Bank items:

### Endpoint: `GET /api/knowledge/<knowledge_version_id>/questions`
- **Function**: Retrieves all approved questions that cite the specified knowledge version as a primary or direct source reference.
- **Integrity**: 100% of the 74 approved questions cite verified `APPROVED` knowledge version IDs with exact source location IDs. 0 citations link to draft, archived, or non-existent records.

---

## 7. Tri-Axial Coverage Analysis

Workforce management assessment quality is governed across three distinct axes:

1. **Axis 1: Topic Coverage (Breadth)**:
   - **Score**: **100.0%** (12 of 12 operational domains).
   - Confirms that no major functional domain of enterprise WFM is neglected.
2. **Axis 2: Cognitive Matrix Coverage (Depth)**:
   - **Score**: **100.0%** (60 of 60 cognitive cells populated).
   - Guarantees that every domain tests learners across all levels of Bloom's revised taxonomy, from foundational terminology (`RECALL`) to executive trade-off evaluation (`DECIDE`).
3. **Axis 3: Knowledge-to-Question Density (Volume Ratio)**:
   - **Overall Ratio**: **13.89:1** (1,028 approved knowledge records to 74 approved questions).
   - **Domain Variance**: Reflects natural operational documentation volume. While core principles and mathematical foundations require extensive documentation (e.g., 250 records in `wfm-foundations`), questions focus on critical operational decisions. The lowest ratio is in `operational-data-and-tools` (1.80:1), and the highest is in `scheduling-and-employee-convenience` (28.40:1).
