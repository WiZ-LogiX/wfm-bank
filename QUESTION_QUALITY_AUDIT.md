# WFM Knowledge Bank & Question Platform
# Question Quality & Generation Audit

**Date:** 2026-09-06  
**Auditor:** Antigravity (Senior WFM Consultant & Software Architect)  
**Workspace:** `/home/wiz/Documents/Codex/2026-09-04/WFM Knowledge Bank`  
**Database:** `ask_wfm.sqlite3`  
**Knowledge Base:** 30,085 Total Records / 1,004 Approved Foundational Records  

---

## 1. Executive Summary

This audit evaluates the current state of question generation, question schemas, question bank storage, quiz composition, and assessment quality across the WFM Knowledge Bank platform.

While the technical foundation (monotonic versioning, source-linking integrity, approval lifecycle state machine, and SQLite persistence) is sound and secure, the **content quality, cognitive depth, topic coverage, and scenario intelligence of the current question bank are severely deficient**:

1. **Massive Topic Coverage Vacuum**: Of the 12 approved foundational WFM knowledge topics (comprising 1,004 approved records), **11 topics have zero questions (91.7% topic absence)**.
2. **Current Active Pool Size**: The active database contains only **2 approved questions total** (both are multiple-choice definitions in `workload-and-contact-metrics`).
3. **Absence of Real Operational Scenarios**: Currently, **0 real scenario questions exist**. The existing `SCENARIO` generator is a pseudo-template that merely prefixes an excerpt with *"Scenario: You are applying [Concept] in a WFM context..."*.
4. **Primitive Distractor Quality**: In multiple-choice generation, distractors are chosen by taking verbatim excerpts from unrelated knowledge records. They do not represent realistic WFM misconceptions, unit conversion errors, or operational mistakes.
5. **Disconnected Calculation Pipeline**: Calculation generation is hardcoded to 3 legacy inputs and does not leverage the 9 verified deterministic calculation modules (21 formulas) in `wfm_calculations`.
6. **No Cognitive Taxonomy**: Questions are categorized solely by superficial question format (`MULTIPLE_CHOICE`, `SHORT_ANSWER`, etc.) and difficulty (`BEGINNER`–`EXPERT`), with no tracking of cognitive depth (Recall, Understand, Apply, Analyze, Decide).

---

## 2. Quantitative Inventory: Current State

### Database Question Inventory (`ask_wfm.sqlite3`)
- **Total Question Items**: 2
- **Total Question Versions**: 2
- **Approved Questions**: 2 (100% of existing pool)
- **Draft / In-Review Questions**: 0
- **Archived Questions**: 0

### Breakdown by Question Type
| Question Type | Count | % of Pool | Notes |
| :--- | :--- | :--- | :--- |
| `MULTIPLE_CHOICE` | 2 | 100.0% | Verbatim definition recall |
| `TRUE_FALSE` | 0 | 0.0% | None in active DB |
| `SHORT_ANSWER` | 0 | 0.0% | None in active DB |
| `CALCULATION` | 0 | 0.0% | None in active DB |
| `SCENARIO` | 0 | 0.0% | None in active DB |

### Breakdown by Question Nature & Cognitive Depth
| Dimension | Count | Assessment |
| :--- | :--- | :--- |
| **Definitions / Fact Recall** | 2 (100%) | Passive memory check of text excerpts |
| **Formula / Calculations** | 0 (0%) | No math-backed numerical assessments |
| **Operational Scenarios** | 0 (0%) | No real-world contact center problem-solving |
| **Comparison / Disambiguation** | 0 (0%) | No questions distinguishing Occupancy vs. Utilization, etc. |
| **Multi-Step Reasoning** | 0 (0%) | No sequential analysis or waterfall troubleshooting |
| **Decision-Making / Action Choice** | 0 (0%) | No RTM triage, staffing mitigation, or variance response |

---

## 3. Approved Knowledge vs. Question Bank Coverage Gap

The platform contains **1,004 approved foundational knowledge records** across 12 operational domains. The table below illustrates the stark discrepancy between available institutional knowledge and question bank coverage:

| Approved Knowledge Topic | Approved Records | Approved Questions | Coverage Ratio | Status |
| :--- | :--- | :--- | :--- | :--- |
| `wfm-foundations` | 240 | 0 | 0.0% | **CRITICAL GAP (0 questions)** |
| `scheduling-and-employee-convenience` | 137 | 0 | 0.0% | **CRITICAL GAP (0 questions)** |
| `capacity-planning` | 93 | 0 | 0.0% | **CRITICAL GAP (0 questions)** |
| `workload-and-contact-metrics` | 86 | 2 | 2.3% | **MINIMAL COVERAGE (2 questions)** |
| `forecasting` | 85 | 0 | 0.0% | **CRITICAL GAP (0 questions)** |
| `financial-and-commercial-wfm` | 75 | 0 | 0.0% | **CRITICAL GAP (0 questions)** |
| `routing-and-multiskill` | 73 | 0 | 0.0% | **CRITICAL GAP (0 questions)** |
| `vacation-and-timeoff` | 72 | 0 | 0.0% | **CRITICAL GAP (0 questions)** |
| `real-time-management` | 61 | 0 | 0.0% | **CRITICAL GAP (0 questions)** |
| `staffing-and-training` | 49 | 0 | 0.0% | **CRITICAL GAP (0 questions)** |
| `governance-reporting-and-audit` | 24 | 0 | 0.0% | **CRITICAL GAP (0 questions)** |
| `operational-data-and-tools` | 9 | 0 | 0.0% | **CRITICAL GAP (0 questions)** |
| **TOTAL** | **1,004** | **2** | **0.2%** | **11 of 12 Topics Empty** |

### Approved Knowledge by Record Type
- `CONCEPT`: 441 records (rich conceptual foundations)
- `DEFINITION`: 221 records (precise metric formulas and terminology)
- `FORMULA`: 141 records (mathematical equations, inputs, and boundaries)
- `PROCEDURE`: 115 records (step-by-step operating guidelines)
- `WORKED_EXAMPLE`: 86 records (concrete numerical case studies)

---

## 4. Inspection of Existing Question Generation Subsystem

### 4.1 Schema and Models (`wfm_questions/models.py`)
- Question types are constrained to: `MULTIPLE_CHOICE`, `TRUE_FALSE`, `SCENARIO`, `CALCULATION`, `SHORT_ANSWER`.
- Difficulty levels: `BEGINNER`, `INTERMEDIATE`, `ADVANCED`, `EXPERT`.
- Statuses: `DRAFT`, `IN_REVIEW`, `APPROVED`, `REJECTED`, `ARCHIVED`.
- **Gaps Identified**:
  - Lacks a `cognitive_level` field (Bloom's Revised Taxonomy / WFM Proficiency).
  - Lacks `scenario_type` metadata (e.g. `STAFFING_DEFICIT`, `SHRINKAGE_SPIKE`, `OCCUPANCY_BURNOUT`, `SCHEDULE_VARIANCE`).
  - Lacks structured `distractor_misconceptions` (why each wrong choice is wrong).
  - Lacks explicit `calculation_dependencies` linking questions to deterministic calculators in `wfm_calculations`.

### 4.2 Generation Provider (`wfm_questions/generation.py`)
The generator currently supports two providers:
1. `DeterministicGroundedProvider`:
   - `SHORT_ANSWER`: Formats `"What is {title}?"` with correct answer as the verbatim excerpt.
   - `TRUE_FALSE`: Formats `"True or false: {title} is described in the approved WFM knowledge as follows: {excerpt}"` with `correct_answer = True`.
   - `SCENARIO`: Formats `"Scenario: You are applying {title} in a WFM context. Based only on the approved knowledge, what guidance applies?"` with `correct_answer = excerpt`.
   - `MULTIPLE_CHOICE`: Formats `"Which answer best describes {title}...?"` and pulls distractors from random other records.
   - `CALCULATION`: Relies on 3 hardcoded prompt dictionaries for `fte_with_shrinkage`, `shrinkage_adjustment`, and `coverage_rate`.
2. `OpenAICompatibleProvider`:
   - An optional provider stub making an external HTTP request to a chat completions API.

### 4.3 Validation Engine (`GeneratedQuestionValidator`)
- Enforces that source references belong to approved knowledge records.
- For calculation questions, verifies that the expected numerical result matches `CalculationEngine`.
- **Validation Architectural Flaw**:
  - Line 409 requires `canonical_text(question["correct_answer"]) in combined_source_texts`.
  - While intended as a prompt-injection and hallucination guard, this strict verbatim substring rule actively prevents genuine scenario synthesis, problem-solving, multi-step deductions, and actionable decision-making, forcing questions to remain passive excerpt copies.

---

## 5. Summary of Deficiencies & Root Causes

1. **Superficial Question Generation**: Current generation does not test real operational competencies; it tests reading comprehension of isolated paragraphs.
2. **Distractors Lack Diagnostic Value**: A learner choosing an incorrect option learns nothing about *why* their thinking was flawed (e.g. failing to account for shrinkage vs. using the wrong interval denominator).
3. **Disconnection from Deterministic Math**: Despite having an enterprise-grade calculation engine (`wfm_calculations`), question generation does not dynamically parameterize operational staffing problems.
4. **No Progressive Difficulty Architecture**: Questions do not progress from foundational recall up to multi-interval scenario analysis and real-time operational triage.
5. **Empty Quiz Experience**: Because 11 of 12 topics have zero approved questions, quiz generation fails or returns empty pools for nearly all WFM domains.

---

## 6. Target Improvements for This Phase

1. **Taxonomy Extension**: Introduce 5 cognitive levels (`RECALL`, `UNDERSTAND`, `APPLY`, `ANALYZE`, `DECIDE`), scenario categories, and misconception metadata while maintaining 100% backward compatibility.
2. **Operational Scenario Engine**: Implement grounded scenario generation across 12 contact center operational situations (staffing shortage, shrinkage spike, occupancy burnout, SLA decline, forecast variance, etc.).
3. **Deterministic Math Parameterization**: Connect scenario generation to `wfm_calculations` so numerical parameters produce verified ground-truth results and diagnostic distractors.
4. **Diagnostic Distractors**: Generate distractors representing identifiable practitioner mistakes (e.g. multiplying by $1+S$ instead of dividing by $1-S$, confusing occupancy with utilization).
5. **Automated Quality & Duplicate Validation**: Implement multi-tier validation rules and duplicate detection.
6. **Coverage Expansion**: Seed and generate high-quality, review-ready questions across all 12 approved topics.
