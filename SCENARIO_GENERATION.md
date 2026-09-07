# WFM Scenario Generation Engine Architecture

## 1. Executive Overview

The WFM Scenario Generation Engine (`wfm_questions/scenario_engine.py`) generates complex, real-world workforce management operational scenarios. Rather than relying on unconstrained LLM text generation—which frequently produces mathematical hallucinations, unrealistic operational parameters, or superficial distractors—the Scenario Engine combines:

1. **Approved Knowledge Records**: Grounded in 1,004 curated, approved records across 12 core operational categories.
2. **Deterministic Calculation Verification**: 100% of mathematical outputs are calculated and verified through the deterministic `wfm_calculations` Python engine.
3. **Diagnostic Pedagogical Distractors**: Systematic inclusion of authentic operational errors (e.g. markup vs shrinkage reciprocal, conformance vs adherence conflation).
4. **Structured Operational Data**: Complete scenario telemetry parameters embedded in `operational_data` for downstream simulations or practice exercises.
5. **Multi-Tier Human Review Workflow**: All generated questions originate as `DRAFT` and must be formally reviewed and approved by WFM leads.

---

## 2. Engine Architecture & Builder Registry

The engine provides 16 specialized scenario builder functions registered in `SCENARIO_BUILDERS`:

| Builder Function | Scenario Type | Default Cognitive Tier | Target Operational Category | Mathematical Engine Integration |
| :--- | :--- | :--- | :--- | :--- |
| `build_shrinkage_scenario` | `SHRINKAGE_IMPACT` | `APPLY` / `ANALYZE` | `capacity-planning` | `apply_shrinkage` |
| `build_occupancy_burnout_scenario` | `OCCUPANCY_BURNOUT` | `ANALYZE` | `capacity-planning` | `calculate_occupancy` |
| `build_adherence_vs_conformance_scenario` | `CONFORMANCE_DEFICIT` | `APPLY` / `ANALYZE` | `real-time-management` | `calculate_adherence`, `calculate_conformance` |
| `build_staffing_shortage_action_scenario` | `STAFFING_SHORTAGE` | `DECIDE` | `real-time-management` | Queue capacity modeling |
| `build_aht_spike_scenario` | `AHT_SPIKE` | `ANALYZE` | `workload-and-contact-metrics` | `calculate_workload` |
| `build_volume_surge_forecast_scenario` | `VOLUME_SURGE` | `DECIDE` | `forecasting` | Volume variance modeling |
| `build_overstaffing_tactical_scenario` | `OVERSTAFFING` | `DECIDE` | `real-time-management` | Occupancy / VTO sizing |
| `build_interval_coverage_mismatch_scenario` | `INTERVAL_COVERAGE_MISMATCH` | `APPLY` | `scheduling-and-employee-convenience` | Intraday net requirement |
| `build_financial_margin_scenario` | `WORKLOAD_CAPACITY_MISMATCH` | `APPLY` / `DECIDE` | `financial-and-commercial-wfm` | `calculate_estimated_gross_margin` |
| `build_service_level_calculation_scenario` | `SERVICE_LEVEL_DROP` | `APPLY` | `wfm-foundations` | Service level fraction math |
| `build_multiskill_routing_scenario` | `STAFFING_SHORTAGE` | `DECIDE` | `routing-and-multiskill` | Skill-based routing overflow |
| `build_vacation_planning_scenario` | `INTERVAL_COVERAGE_MISMATCH` | `APPLY` / `ANALYZE` | `vacation-and-timeoff` | 52-week quota distribution |
| `build_telephony_outage_scenario` | `SERVICE_LEVEL_DROP` | `ANALYZE` / `DECIDE` | `operational-data-and-tools` | Telemetry peg diagnostics |
| `build_attrition_capacity_scenario` | `STAFFING_SHORTAGE` | `ANALYZE` | `staffing-and-training` | Capacity waterfall & ramp curves |
| `build_scheduling_efficiency_scenario` | `INTERVAL_COVERAGE_MISMATCH` | `APPLY` | `scheduling-and-employee-convenience` | Schedule fit & shift flexibility |
| `build_governance_reconciliation_scenario` | `WORKLOAD_CAPACITY_MISMATCH` | `DECIDE` | `governance-reporting-and-audit` | BPO billing telemetry audit |

---

## 3. Deterministic Math & Zero-Hallucination Pipeline

LLMs are notoriously prone to arithmetic hallucinations (e.g., claiming 80 / 0.80 = 96, or calculating Erlang C wait times incorrectly). The Scenario Engine guarantees **100% mathematical precision**:

### Step-by-Step Execution Trace:
```
Source Knowledge Record (Approved)
           │
           ▼
Scenario Builder (e.g. build_shrinkage_scenario)
           │
           ├── Inputs: net_fte = 80, shrinkage = 0.20
           │
           ├── Calls: execute_calculation(apply_shrinkage, net_value=80, shrinkage_rate=0.20)
           │
           ├── Calculation Result: 100.0 Gross FTEs (steps recorded deterministically)
           │
           ├── Distractor 1 (Markup error): 80 * 1.20 = 96.0 FTEs
           ├── Distractor 2 (Deflation error): 80 * 0.80 = 64.0 FTEs
           └── Distractor 3 (Reciprocal inversion): 80 / 0.20 = 160.0 FTEs
           │
           ▼
Verification Gate (GeneratedQuestionValidator / QuestionQualityValidator)
           ├── Re-executes calculation independently
           └── Asserts expected_result == calculated_result
```

If any discrepancy is detected between the question answer and the deterministic calculation output, the generator raises `QuestionGenerationError` and refuses to persist the question.

---

## 4. Grounding & Provenance Tracing

Every generated scenario is strictly bound to an approved knowledge version in the Knowledge Bank. The engine extracts:
- `knowledge_version_id`
- `source_document_id`
- `source_revision_id`
- `source_location_id`

These are persisted in the `question_source_references` database table with relationship type `DIRECT`. This ensures that learners and administrators can navigate directly from any question to the exact underlying standard procedure, Excel cell, or Markdown guideline that justifies the answer.

---

## 5. Workflow & Curation Integration

1. **Draft Inception**: When invoked via `POST /api/questions/generate` or CLI tools, questions are stored with status `DRAFT`.
2. **Review Submission**: Authors/leads invoke `submit_for_review` transitioning the version to `IN_REVIEW`.
3. **Approval Validation**: When an admin or subject matter expert approves the item:
   - The system checks that all referenced source records remain `APPROVED`.
   - The question becomes visible to learners in quiz generation and practice modes.
   - Status transitions are recorded in `question_reviews` with full actor auditing.
