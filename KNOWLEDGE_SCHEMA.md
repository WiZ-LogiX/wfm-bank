# Normalized Knowledge and Provenance Schema

**Status:** design only; no database or application implementation  
**Scope:** WFM knowledge, source documents, provenance, taxonomy links, approval, conflicts, AI traceability, and audit logging

## 1. Modeling Conventions

### 1.1 Normalization rules

- Each entity has a stable identifier. Human-readable keys are unique within their entity but are not foreign keys.
- A knowledge item is an identity; its text and meaning live in one or more immutable `KnowledgeVersion` records.
- Typed content tables hold fields specific to definitions, procedures, formulas, and so on. A typed row has the same primary key as its `KnowledgeVersion`.
- Claims, procedure steps, formula parameters, calculation values, source links, approvals, and taxonomy links are separate records.
- Many-to-many relationships never use comma-separated values or persisted arrays.
- Source files are never overwritten by curation. Corrections create a new source revision or a new knowledge version.
- JSON is permitted only for non-authoritative rendering metadata or extractor diagnostics. It must not be the only place for formula inputs, permissions, approvals, or source lineage.

### 1.2 Common data types

| Type | Meaning |
|---|---|
| `UUID` | Stable random identifier. ULID is an acceptable implementation equivalent. |
| `STRING(n)` | Bounded short text. |
| `TEXT` | Long text, formula expression, or excerpt. |
| `INTEGER` | Whole number. |
| `DECIMAL(p,s)` | Exact numeric value; use for hours, rates, percentages, and scores. |
| `BOOLEAN` | True/false. |
| `DATE` | Calendar date without time. |
| `TIMESTAMPTZ` | Timestamp with timezone. |
| `ENUM` | Controlled value from the enum table in this document. |
| `JSON` | Non-authoritative structured metadata only. |
| `HASH` | Hexadecimal content or file digest. |

### 1.3 Shared enum values

**Knowledge type:** `ARTICLE`, `CONCEPT`, `DEFINITION`, `PROCEDURE`, `FORMULA`, `CALCULATION`, `WORKED_EXAMPLE`, `SCENARIO`, `FAQ`.

**Lifecycle:** `DRAFT`, `IN_REVIEW`, `APPROVED`, `APPROVED_WITH_SCOPE`, `REJECTED`, `QUARANTINED`, `SUPERSEDED`, `RETIRED`.

**Authority:** `GLOBAL_STANDARD`, `ACCOUNT_RULE`, `LOCAL_OPERATING_MODEL`, `DERIVED_MODEL`, `ILLUSTRATIVE_EXAMPLE`, `RAW_OPERATIONAL`, `DRAFT`, `HISTORICAL`, `ADMINISTRATIVE`.

**Sensitivity:** `NORMAL_USER`, `WFM_PRACTITIONER`, `WFM_ADMIN`, `FINANCE_CONTRACT`, `HR_LEGAL`, `DATA_PRIVILEGED`, `AUDIT_ADMIN`.

**Source format:** `PDF`, `XLSX`, `XLS`, `CSV`, `MARKDOWN`, `DOCX`, `OTHER`.

## 2. Scope and Knowledge Content Entities

### 2.1 `Scope`

**Purpose:** Defines where a rule or knowledge item applies without embedding account, site, LOB, language, channel, or role in the title.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `scope_id` | UUID | Required | Primary key. |
| `scope_key` | STRING(160) | Required | Stable key, e.g. `GLOBAL`, `ACCOUNT_X_SITE_Y`. |
| `scope_type` | ENUM | Required | `GLOBAL`, `REGION`, `COUNTRY`, `ACCOUNT`, `SITE`, `LOB`, `LANGUAGE`, `CHANNEL`, `CONTRACT`, `ROLE`, `COMPOSITE`. |
| `display_name` | STRING(240) | Required | Human-readable name. |
| `parent_scope_id` | UUID | Optional | Parent scope for hierarchy. |
| `external_key` | STRING(160) | Optional | Source-system identifier. |
| `effective_from` | DATE | Optional | Start of applicability. |
| `effective_to` | DATE | Optional | End of applicability. |
| `status` | ENUM | Required | `ACTIVE`, `INACTIVE`, `PROPOSED`. |
| `created_at` | TIMESTAMPTZ | Required | Audit timestamp. |

**Relationships:** Self-parenting hierarchy; `KnowledgeVersion`, `SourceDocument`, and `ContentApproval` may reference one or more scopes through junction tables.

**Validation rules:** `scope_key` unique; parent cannot be itself or a descendant; `effective_to` cannot precede `effective_from`; a `GLOBAL` scope has no parent; composite scope members must be explicit.

**Example:** `scope_key=GLOBAL`, `scope_type=GLOBAL`, `display_name=Global WFM standard`, `status=ACTIVE`.

### 2.2 `KnowledgeItem`

**Purpose:** Stable identity for a knowledge object across versions.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `knowledge_item_id` | UUID | Required | Primary key. |
| `canonical_key` | STRING(180) | Required | Stable semantic key, e.g. `metric.coverage_rate`. |
| `knowledge_type` | ENUM | Required | Typed content kind. |
| `display_title` | STRING(300) | Required | Current display title; version title remains authoritative for history. |
| `owner_user_id` | UUID | Optional | Content owner. |
| `owner_team` | STRING(160) | Required | Owning function, e.g. WFM CoE. |
| `default_sensitivity` | ENUM | Required | Default visibility classification. |
| `default_authority` | ENUM | Required | Default source authority. |
| `current_version_id` | UUID | Optional | Approved/current pointer; derived and denormalized for retrieval only. |
| `created_at` | TIMESTAMPTZ | Required | Creation time. |
| `retired_at` | TIMESTAMPTZ | Optional | Retirement time. |

**Relationships:** One-to-many `KnowledgeVersion`; one-to-many scope, topic, category, tag, and relation links.

**Validation rules:** `canonical_key` unique; `knowledge_type` cannot change after creation; `current_version_id` must belong to the item and have an approved state; no current pointer for a draft-only item.

**Example:** `canonical_key=metric.coverage_rate`, `knowledge_type=DEFINITION`, `display_title=Requirement coverage rate`, `default_authority=GLOBAL_STANDARD`, `default_sensitivity=NORMAL_USER`.

### 2.3 `KnowledgeVersion`

**Purpose:** Immutable versioned content and the common approval/provenance anchor.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `knowledge_version_id` | UUID | Required | Primary key. |
| `knowledge_item_id` | UUID | Required | Parent identity. |
| `version_label` | STRING(40) | Required | Human version, e.g. `1.0`, `24.0-source-derived`. |
| `title` | STRING(300) | Required | Version-specific title. |
| `summary` | TEXT | Optional | Short abstract. |
| `authority_class` | ENUM | Required | Authority of this version. |
| `lifecycle_status` | ENUM | Required | Content lifecycle. |
| `sensitivity` | ENUM | Required | Most restrictive applicable sensitivity. |
| `effective_from` | DATE | Optional | Start of validity. |
| `effective_to` | DATE | Optional | End of validity. |
| `supersedes_version_id` | UUID | Optional | Previous version. |
| `change_summary` | TEXT | Optional | What changed and why. |
| `created_by` | UUID | Required | Author/curator. |
| `created_at` | TIMESTAMPTZ | Required | Creation time. |
| `content_hash` | HASH | Required | Hash of normalized content. |
| `review_due_at` | DATE | Optional | Review date for local/temporary content. |

**Relationships:** One-to-one at most with a typed content table; one-to-many claims, approvals, source links, scope links, taxonomy links, and knowledge relations.

**Validation rules:** Version content is immutable after approval; `effective_to >= effective_from`; superseding version must belong to the same item; only approved versions can be current or retrievable; `APPROVED_WITH_SCOPE` requires at least one scope; content hash changes require a new version.

**Example:** `version_label=1.0`, `title=Coverage rate`, `authority_class=GLOBAL_STANDARD`, `lifecycle_status=APPROVED`, `sensitivity=NORMAL_USER`, `content_hash=<hash>`.

### 2.4 `KnowledgeScopeLink`

**Purpose:** Applies one or more scopes to a specific knowledge version.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `knowledge_scope_link_id` | UUID | Required | Primary key. |
| `knowledge_version_id` | UUID | Required | Knowledge version. |
| `scope_id` | UUID | Required | Applicable scope. |
| `scope_role` | ENUM | Required | `APPLIES_TO`, `OVERRIDES`, `EXCLUDES`. |
| `effective_from` | DATE | Optional | Link-specific start. |
| `effective_to` | DATE | Optional | Link-specific end. |
| `inherit_to_children` | BOOLEAN | Required | Whether child scopes inherit. |

**Relationships:** `KnowledgeVersion` to `Scope`.

**Validation rules:** At least one `APPLIES_TO` scope for scoped approval; `EXCLUDES` cannot be the only scope; dates must be valid; an `OVERRIDES` link requires a broader source/rule to override.

**Example:** Local 38+2 productive/downtime definition linked to one account scope as `OVERRIDES`, while the global 40-hour concept remains separately approved.

### 2.5 `KnowledgeArticle`

**Purpose:** Curated narrative article that may assemble multiple approved claims and related typed entities.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `knowledge_version_id` | UUID | Required | PK/FK to `KnowledgeVersion`. |
| `body_markdown` | TEXT | Required | Curated article body. |
| `audience_level` | ENUM | Required | `FOUNDATION`, `PRACTITIONER`, `ADMIN`, `EXECUTIVE`. |
| `reading_time_minutes` | INTEGER | Optional | Estimated reading time. |
| `learning_objective` | TEXT | Optional | What a learner should understand. |
| `render_metadata` | JSON | Optional | Headings/formatting only; not source lineage. |

**Relationships:** One-to-one with `KnowledgeVersion`; claims and links to concepts, formulas, procedures, examples, and topics.

**Validation rules:** Markdown must render without unsafe HTML; every factual paragraph must be represented by one or more claims; no external link becomes an authority without a registered source.

**Example:** Article “How the capacity and requirement waterfalls connect”, containing claims linked to the procedure's capacity-planning section and approved formula records.

### 2.6 `Concept`

**Purpose:** Stores a conceptual explanation that may be broader than a one-line definition.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `knowledge_version_id` | UUID | Required | PK/FK. |
| `concept_name` | STRING(200) | Required | Canonical name. |
| `explanation` | TEXT | Required | Conceptual explanation. |
| `scope_note` | TEXT | Optional | When the concept applies. |
| `common_misconception` | TEXT | Optional | Known confusion, such as occupancy versus utilization. |
| `prerequisite_concept_id` | UUID | Optional | Primary prerequisite; additional prerequisites use relations. |

**Relationships:** `KnowledgeVersion`; optional relation to definitions, formulas, procedures, and topics.

**Validation rules:** Name must be unique under the selected scope; a concept cannot claim a formula result unless linked to an approved formula; misconceptions must not be written as authoritative definitions.

**Example:** Concept “Shrinkage layers”, explaining in-office, unplanned out-of-office, and planned out-of-office shrinkage and their waterfall positions.

### 2.7 `Definition`

**Purpose:** Atomic, searchable meaning of a WFM term, metric, status, or field.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `knowledge_version_id` | UUID | Required | PK/FK. |
| `term` | STRING(180) | Required | Canonical term. |
| `definition_text` | TEXT | Required | Approved meaning. |
| `unit` | STRING(80) | Optional | Hours, percentage, FTE, transactions, etc. |
| `calculation_basis` | TEXT | Optional | Formula or denominator description. |
| `scope_note` | TEXT | Optional | Account/channel/contract limits. |
| `abbreviation` | STRING(40) | Optional | Short form. |
| `is_metric` | BOOLEAN | Required | Whether metric metadata is relevant. |
| `is_source_field` | BOOLEAN | Required | Whether it also maps a raw field/status. |

**Relationships:** Optional one-to-one/one-to-many links to `Formula`, `SourceLocation`, `Topic`, and related definitions.

**Validation rules:** `term` plus scope must be unique; metric definitions require numerator/denominator claims or a formula link; definitions marked `NORMAL_USER` cannot expose restricted raw field values; duplicate term candidates create a conflict or alias, not a silent merge.

**Example:** `term=Requirement coverage rate`, `definition_text=Capacity divided by requirement, normally measured at production hours`, `unit=percentage`, `is_metric=true`.

### 2.8 `Procedure`

**Purpose:** Versioned process with purpose, trigger, actors, inputs, outputs, and ordered steps.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `knowledge_version_id` | UUID | Required | PK/FK. |
| `purpose` | TEXT | Required | Intended outcome. |
| `trigger` | TEXT | Required | Event or cadence that starts the process. |
| `preconditions` | TEXT | Optional | Required data/approvals. |
| `expected_output` | TEXT | Required | Deliverable or decision. |
| `roles_involved` | TEXT | Required | Narrative only; role links can be added later. |
| `cadence` | STRING(100) | Optional | Weekly, monthly, daily, event-driven. |
| `exception_policy` | TEXT | Optional | What happens when inputs are missing or conflicting. |

**Relationships:** One-to-many `ProcedureStep`; claims; role/topic/scope links; related formulas and reports.

**Validation rules:** Step sequence must be gap-free within a procedure version; trigger, output, and owner/accountability must exist; procedure cannot be approved if every step is untraceable.

**Example:** Procedure “Weekly capacity-planning review”, with stakeholders, assumption review, coverage review, recruitment tracker update, minutes, and sign-off output.

### 2.9 `ProcedureStep`

**Purpose:** Ordered, auditable procedure instruction.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `procedure_step_id` | UUID | Required | Primary key. |
| `procedure_version_id` | UUID | Required | FK to `Procedure` version. |
| `sequence_no` | INTEGER | Required | Order, unique within procedure. |
| `step_title` | STRING(200) | Required | Short label. |
| `instruction` | TEXT | Required | Action to perform. |
| `actor_role` | STRING(120) | Required | Responsible role. |
| `input_description` | TEXT | Optional | Needed data/material. |
| `output_description` | TEXT | Optional | Produced artifact/decision. |
| `decision_condition` | TEXT | Optional | Branch condition. |
| `source_note` | TEXT | Optional | Local implementation note. |

**Relationships:** Belongs to `Procedure`; can link to claims, formulas, reports, or questions.

**Validation rules:** No duplicate sequence; actor role must be a controlled role or explicitly marked local; decision branches must have an outcome; no step may instruct a user to expose restricted data without sensitivity authorization.

**Example:** Sequence 6 of capacity review: “Update recruitment tracker after consensus”, actor `WFM lead`, output `approved recruitment actions`.

### 2.10 `Formula`

**Purpose:** Approved, executable-independent specification of a formula, its semantic meaning, and its assumptions.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `knowledge_version_id` | UUID | Required | PK/FK. |
| `formula_key` | STRING(180) | Required | Stable key, e.g. `capacity.coverage_rate`. |
| `formula_kind` | ENUM | Required | `METRIC`, `WATERFALL_STEP`, `CONVERSION`, `RATIO`, `FINANCIAL`, `VALIDATION`. |
| `expression_text` | TEXT | Required | Human-readable formula. |
| `normalized_expression` | TEXT | Required | Canonical expression independent of spreadsheet coordinates. |
| `input_unit_basis` | TEXT | Required | Unit and period expectations. |
| `output_unit` | STRING(80) | Required | Unit of result. |
| `anchor_level` | STRING(100) | Optional | Production hours, present hours, scheduled gross, etc. |
| `billing_model_scope` | TEXT | Optional | Contract models where it applies. |
| `assumptions` | TEXT | Required | Preconditions and exclusions. |
| `limitations` | TEXT | Optional | Known limitations, such as Erlang C assumptions. |
| `calculation_order` | INTEGER | Optional | Order in a waterfall. |
| `executable_status` | ENUM | Required | `SPEC_ONLY`, `TESTED`, `PRODUCTION_APPROVED`, `RETIRED`. |

**Relationships:** One-to-many `FormulaParameter`; one-to-many `Calculation`; links to definition, source claims, examples, and questions.

**Validation rules:** Every variable in `normalized_expression` must have a `FormulaParameter`; units and period basis must reconcile; percentages must declare whether stored as decimal or percentage points; divide-by-zero and rate bounds must be defined; `PRODUCTION_APPROVED` requires test cases and reviewer approval.

**Example:** `formula_key=capacity.coverage_rate`, `expression_text=Capacity production hours / Requirement production hours`, `output_unit=percentage`, `anchor_level=production_hours`, `executable_status=TESTED`.

### 2.11 `FormulaParameter`

**Purpose:** Normalized input/output parameter definition for a formula.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `formula_parameter_id` | UUID | Required | Primary key. |
| `formula_version_id` | UUID | Required | FK to formula version. |
| `parameter_key` | STRING(120) | Required | Variable name. |
| `label` | STRING(180) | Required | User-facing meaning. |
| `direction` | ENUM | Required | `INPUT`, `OUTPUT`, `INTERMEDIATE`. |
| `data_type` | ENUM | Required | `DECIMAL`, `INTEGER`, `DATE`, `DURATION`, `TEXT`, `BOOLEAN`. |
| `unit` | STRING(80) | Required | Hours, FTE, rate, transactions, etc. |
| `period_basis` | STRING(80) | Optional | Interval, day, week, month, year. |
| `required` | BOOLEAN | Required | Whether caller must supply it. |
| `default_value` | DECIMAL(20,8) | Optional | Only for approved illustrative defaults. |
| `min_value` | DECIMAL(20,8) | Optional | Inclusive lower bound. |
| `max_value` | DECIMAL(20,8) | Optional | Inclusive upper bound. |
| `source_parameter_note` | TEXT | Optional | Local/source mapping. |

**Relationships:** Belongs to `Formula`; referenced by `CalculationValue`.

**Validation rules:** Parameter keys unique per formula; input/output direction matches expression; rate bounds are explicit; defaults cannot silently substitute for required production inputs; source parameter note cannot override the formula authority.

**Example:** `parameter_key=required_production_hours`, `direction=INPUT`, `data_type=DECIMAL`, `unit=hours`, `period_basis=week`, `required=true`.

### 2.12 `Calculation`

**Purpose:** A named calculation template or preserved calculation run based on an approved formula.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `calculation_id` | UUID | Required | Primary key. |
| `calculation_key` | STRING(180) | Required | Stable key. |
| `formula_version_id` | UUID | Required | Approved formula used. |
| `calculation_kind` | ENUM | Required | `TEMPLATE`, `WORKED_RUN`, `SOURCE_REPRODUCTION`, `TEST_CASE`. |
| `scope_id` | UUID | Optional | Scope for local calculations. |
| `run_date` | DATE | Optional | Period/run date. |
| `status` | ENUM | Required | `DRAFT`, `VALIDATED`, `REJECTED`, `ARCHIVED`. |
| `input_snapshot_label` | STRING(160) | Optional | Human-readable snapshot identifier. |
| `output_summary` | TEXT | Optional | Explanation of result. |
| `created_by` | UUID | Required | Creator. |
| `created_at` | TIMESTAMPTZ | Required | Timestamp. |

**Relationships:** Belongs to `Formula`; one-to-many `CalculationValue`; may be used by `WorkedExample`, `Scenario`, or `QuestionVersion`.

**Validation rules:** Formula version must be approved or the calculation must be test-only; all required inputs present; result status cannot be `VALIDATED` when source inputs are broken/unresolved; scope and period must match formula.

**Example:** A test-case run of the coverage formula with capacity `9,000` hours and requirement `10,000` hours, producing `90%`.

### 2.13 `CalculationValue`

**Purpose:** Stores one normalized input, intermediate, or output value for a calculation without hiding it in JSON.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `calculation_value_id` | UUID | Required | Primary key. |
| `calculation_id` | UUID | Required | Parent calculation. |
| `formula_parameter_id` | UUID | Required | Semantic parameter. |
| `sequence_no` | INTEGER | Required | Step/order. |
| `numeric_value` | DECIMAL(28,10) | Optional | Numeric value. |
| `text_value` | TEXT | Optional | Non-numeric value. |
| `date_value` | DATE | Optional | Date input. |
| `unit` | STRING(80) | Required | Stored unit. |
| `value_role` | ENUM | Required | `INPUT`, `INTERMEDIATE`, `OUTPUT`. |
| `source_location_id` | UUID | Optional | Direct source location when value is source-derived. |
| `is_validated` | BOOLEAN | Required | Whether reviewer checked it. |

**Relationships:** `Calculation`, `FormulaParameter`, optional `SourceLocation`.

**Validation rules:** Exactly one typed value field is populated; unit matches parameter; output is recomputable from inputs; source-derived values must have a source location; no user-visible result if `is_validated=false` unless marked example/test.

**Example:** `parameter_key=coverage_rate`, `numeric_value=0.90`, `unit=percentage`, `value_role=OUTPUT`, `is_validated=true`.

### 2.14 `WorkedExample`

**Purpose:** Teaches a formula, process, or concept with explicit inputs, intermediate steps, and result.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `knowledge_version_id` | UUID | Required | PK/FK. |
| `example_title` | STRING(240) | Required | Title. |
| `problem_statement` | TEXT | Required | Starting context. |
| `calculation_id` | UUID | Optional | Structured calculation if applicable. |
| `narrative_steps` | TEXT | Required | Human-readable intermediate reasoning. |
| `result_statement` | TEXT | Required | Final result and interpretation. |
| `is_synthetic` | BOOLEAN | Required | Synthetic or source-real. |
| `is_illustrative_only` | BOOLEAN | Required | Prevents operational interpretation. |
| `source_data_scope_note` | TEXT | Optional | Account/time limitations. |

**Relationships:** `KnowledgeVersion`; optional `Calculation`, `Formula`, `Scenario`, claims, and source links.

**Validation rules:** Inputs and units must be explicit; illustrative examples cannot be presented as current actuals; source-real examples require source links and sensitivity approval; result must pass formula test if formula-linked.

**Example:** The procedure's AHT improvement example, represented as an approved illustrative example with the billing model, baseline, changed AHT, held-constant assumptions, and revenue/GM result.

### 2.15 `Scenario`

**Purpose:** Represents a situation, decision, action, and expected outcome for WFM reasoning or question generation.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `knowledge_version_id` | UUID | Required | PK/FK. |
| `scenario_title` | STRING(240) | Required | Name. |
| `context` | TEXT | Required | Situation and relevant scope. |
| `trigger` | TEXT | Required | Event causing analysis. |
| `objective` | TEXT | Required | Desired outcome/KPI. |
| `constraints` | TEXT | Optional | Legal, contract, resource, or timing constraints. |
| `decision_options` | TEXT | Required | Options considered. |
| `recommended_action` | TEXT | Optional | Only when approved and unambiguous. |
| `expected_outcome` | TEXT | Required | Result or learning. |
| `assumption_set_id` | UUID | Optional | Future link to reusable assumptions. |
| `review_status` | ENUM | Required | `DRAFT`, `APPROVED`, `CONFLICTED`. |

**Relationships:** `KnowledgeVersion`; formulas, calculations, procedures, claims, scope, and questions.

**Validation rules:** Every option and recommendation must state scope; unresolved conflicts require `CONFLICTED`; no recommendation can be generated from raw operational data without aggregation/privacy review.

**Example:** “Under-capacity at production hours”: requirement exceeds capacity, assumptions are checked, overtime/reallocation/recruitment are compared, and the selected action is logged with the billing-model caveat.

### 2.16 `FAQ`

**Purpose:** Curated question-and-answer pair for repeated user needs.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `knowledge_version_id` | UUID | Required | PK/FK. |
| `question_text` | TEXT | Required | User question. |
| `answer_text` | TEXT | Required | Approved answer. |
| `short_answer` | TEXT | Optional | Search/result snippet. |
| `answer_type` | ENUM | Required | `DEFINITION`, `PROCEDURE`, `FORMULA`, `POLICY`, `CONFLICT_AWARE`, `HOW_TO`. |
| `follow_up_condition` | TEXT | Optional | What context is needed for a precise answer. |
| `related_formula_version_id` | UUID | Optional | Formula used. |

**Relationships:** `KnowledgeVersion`, claims, source links, formulas, topics, and question-bank links.

**Validation rules:** FAQ cannot have a definitive answer if required scope is missing; answer must be supported by approved claims; conflicting answers require `CONFLICT_AWARE` treatment.

**Example:** Question “What does 100% capacity coverage mean?” Answer explains capacity equals requirement at the declared comparison rung and asks for the rung if not specified.

## 3. Source-Document Schema

### 3.1 `SourceDocument`

**Purpose:** Immutable logical identity and metadata for an original file or authoritative source record.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `source_document_id` | UUID | Required | Primary key. |
| `source_key` | STRING(180) | Required | Stable logical key. |
| `title` | STRING(300) | Required | Display title. |
| `original_filename` | STRING(300) | Required | Exact filename as received. |
| `original_uri` | TEXT | Optional | Original path/URI, restricted by policy. |
| `format` | ENUM | Required | Source format. |
| `document_kind` | ENUM | Required | `PROCEDURE`, `WORKBOOK`, `DATA_EXPORT`, `DEFINITION_SET`, `DRAFT_MODEL`, `OTHER`. |
| `publisher` | STRING(200) | Optional | Organization/function named by source. |
| `authority_class` | ENUM | Required | Source authority. |
| `classification` | ENUM | Required | Sensitivity. |
| `owner_team` | STRING(160) | Required | Source owner. |
| `status` | ENUM | Required | `REGISTERED`, `ACTIVE`, `SUPERSEDED`, `ARCHIVED`, `QUARANTINED`. |
| `created_at` | TIMESTAMPTZ | Required | Registration time. |
| `notes` | TEXT | Optional | Intake notes. |

**Relationships:** One-to-many `SourceRevision`; scope links; source-to-source supersession relation.

**Validation rules:** Exact filename and format required; external path does not grant user access; an `ACTIVE` source needs an owner and classification; a source cannot be both `GLOBAL_STANDARD` and `DRAFT` without an explicit conflict record.

**Example:** `source_key=BEST-WFM-REF-24`, `original_filename=BEST WFM reference document 24.0.0.pdf`, `format=PDF`, `document_kind=PROCEDURE`, `authority_class=GLOBAL_STANDARD`, `classification=ADMINISTRATIVE`.

### 3.2 `SourceRevision`

**Purpose:** Immutable fingerprinted snapshot of a source document at a point in time.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `source_revision_id` | UUID | Required | Primary key. |
| `source_document_id` | UUID | Required | Parent document. |
| `revision_label` | STRING(80) | Required | Source-declared or intake label. |
| `content_hash` | HASH | Required | SHA-256 or equivalent. |
| `captured_at` | TIMESTAMPTZ | Required | Snapshot time. |
| `source_modified_at` | TIMESTAMPTZ | Optional | File-system/source timestamp. |
| `effective_from` | DATE | Optional | Declared effective date. |
| `effective_to` | DATE | Optional | Declared end date. |
| `page_count` | INTEGER | Optional | PDF/document pages. |
| `sheet_count` | INTEGER | Optional | Workbook sheets. |
| `visible_sheet_count` | INTEGER | Optional | Workbook visible sheets. |
| `hidden_sheet_count` | INTEGER | Optional | Workbook hidden sheets. |
| `extraction_status` | ENUM | Required | `NOT_STARTED`, `EXTRACTED`, `PARTIAL`, `FAILED`, `VALIDATED`. |
| `recalculation_status` | ENUM | Required | `NOT_APPLICABLE`, `NOT_RECALCULATED`, `RECALCULATED`, `FAILED`. |
| `supersedes_revision_id` | UUID | Optional | Previous source snapshot. |

**Relationships:** `SourceDocument`; many `SourceLocation` records; revisions form a supersession chain.

**Validation rules:** Same source hash means same revision unless intake metadata differs and an explicit duplicate flag is recorded; `VALIDATED` requires extraction checks; `RECALCULATED` must identify the calculation environment; a partial extraction cannot support normal-user approval for affected content.

**Example:** Revision of the 108-page procedure with `revision_label=24.0.0`, page count `108`, extraction status `PARTIAL` because the audit KPI graphic requires manual transcription.

### 3.3 `SourceScopeLink`

**Purpose:** Records the operational scope that a source document or revision covers, without treating every source as global.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `source_scope_link_id` | UUID | Required | Primary key. |
| `source_revision_id` | UUID | Required | Source snapshot. |
| `scope_id` | UUID | Required | Covered scope. |
| `scope_role` | ENUM | Required | `APPLIES_TO`, `CONTAINS_DATA_FOR`, `REFERENCE_ONLY`. |
| `confidence` | DECIMAL(5,4) | Required | Confidence in inferred/declared scope. |
| `note` | TEXT | Optional | Evidence for scope assignment. |

**Relationships:** `SourceRevision` to `Scope`.

**Validation rules:** Scope should be declared by the source or reviewed by an owner; inferred account/site/LOB scope has a review flag; a source covering multiple scopes has one row per scope.

**Example:** Capacity workbook revision linked to an account/LOB/site composite scope as `CONTAINS_DATA_FOR`.

### 3.4 `SourceLocation`

**Purpose:** Exact location and captured evidence within a source revision.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `source_location_id` | UUID | Required | Primary key. |
| `source_revision_id` | UUID | Required | Parent revision. |
| `locator_type` | ENUM | Required | `PDF_PAGE`, `PDF_SECTION`, `MARKDOWN_HEADING`, `MARKDOWN_LINE`, `XLSX_SHEET`, `XLSX_CELL`, `XLSX_RANGE`, `CSV_ROW`, `TABLE`, `DEFINED_NAME`, `FORMULA`. |
| `page_number` | INTEGER | Optional | PDF page. |
| `section_path` | STRING(400) | Optional | Heading/section hierarchy. |
| `sheet_name` | STRING(200) | Optional | Exact workbook sheet name, including trailing spaces if present. |
| `cell_reference` | STRING(40) | Optional | Cell address. |
| `range_reference` | STRING(80) | Optional | Range address. |
| `table_name` | STRING(180) | Optional | Excel/CSV table name. |
| `row_key` | STRING(180) | Optional | Stable row identifier if available. |
| `excerpt` | TEXT | Optional | Captured text/value excerpt. |
| `raw_formula` | TEXT | Optional | Original formula text. |
| `raw_value` | TEXT | Optional | Stored/cached value. |
| `extraction_confidence` | DECIMAL(5,4) | Required | 0–1 confidence. |
| `is_machine_readable` | BOOLEAN | Required | Whether extraction is text/structured. |

**Relationships:** Belongs to `SourceRevision`; one-to-many `SourceQualityFlag`; supports `ClaimSourceLink`, `KnowledgeSourceLink`, and `AIOutputSource`.

**Validation rules:** Locator fields must match `locator_type`; page/sheet/cell must be in source bounds when known; formula and cached value are stored separately; image-based content cannot be marked machine-readable; `extraction_confidence < 1` requires review for approval; quality conditions use child flags rather than a delimited field.

**Example:** `locator_type=PDF_SECTION`, `page_number=39`, `section_path=3.2 Capacity Planning`, `excerpt=Requirement waterfall`, `is_machine_readable=true`.

### 3.4 `SourceQualityFlag`

**Purpose:** Normalized data-quality or extraction condition attached to one source location.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `source_quality_flag_id` | UUID | Required | Primary key. |
| `source_location_id` | UUID | Required | Location with the issue. |
| `flag_code` | ENUM | Required | `BROKEN_REF`, `EXTERNAL_REFERENCE`, `CACHED_VALUE`, `IMAGE_BASED`, `DUPLICATE_HEADER`, `MISSING_VALUE`, `PARSE_WARNING`, `INFLATED_RANGE`, `STALE_DATE`, `AMBIGUOUS_LABEL`. |
| `severity` | ENUM | Required | `INFO`, `WARNING`, `ERROR`, `BLOCKING`. |
| `note` | TEXT | Required | Explanation. |
| `detected_at` | TIMESTAMPTZ | Required | Detection time. |
| `cleared_at` | TIMESTAMPTZ | Optional | Review/repair time; evidence remains. |
| `cleared_by` | UUID | Optional | Reviewer. |

**Relationships:** Belongs to `SourceLocation`; may be referenced by approval/conflict records.

**Validation rules:** A `BLOCKING` flag prevents production approval of derived content that depends on the location; clearing a flag requires an explanation and never deletes the original finding; one flag code may occur more than once only when notes differ.

**Example:** `flag_code=BROKEN_REF`, `severity=BLOCKING`, `note=Stored formula result is #REF! and depends on an unresolved external range`.

### 3.5 `KnowledgeClaim`

**Purpose:** Atomic factual, normative, formula, example, or scope statement that can be independently traced and cited.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `claim_id` | UUID | Required | Primary key. |
| `knowledge_version_id` | UUID | Required | Parent content version. |
| `claim_sequence` | INTEGER | Required | Order within version. |
| `claim_text` | TEXT | Required | Atomic claim. |
| `claim_type` | ENUM | Required | `FACT`, `DEFINITION`, `RULE`, `FORMULA`, `ASSUMPTION`, `EXAMPLE`, `PROCEDURE_STEP`, `LIMITATION`, `CONFLICT_NOTICE`. |
| `normative_level` | ENUM | Required | `MANDATORY`, `RECOMMENDED`, `ILLUSTRATIVE`, `DESCRIPTIVE`, `UNKNOWN`. |
| `answerable` | BOOLEAN | Required | Eligible for answer generation. |
| `displayable` | BOOLEAN | Required | Eligible for direct user display, subject to sensitivity. |
| `confidence` | DECIMAL(5,4) | Required | Curator confidence. |
| `review_note` | TEXT | Optional | Review caveat. |

**Relationships:** One-to-many `ClaimSourceLink`; many-to-many conflict membership; used by AI output and question evidence.

**Validation rules:** Atomic enough to be supported by one or more locations; `answerable=true` requires approved version and at least one source link; `normative_level=MANDATORY` requires an authoritative approved source; conflicting claims cannot both be presented as one universal rule.

**Example:** Claim “Requirement coverage rate is capacity divided by requirement, normally measured at production hours.”

### 3.6 `ClaimSourceLink`

**Purpose:** Many-to-many evidence relationship between an atomic claim and exact source location.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `claim_source_link_id` | UUID | Required | Primary key. |
| `claim_id` | UUID | Required | Claim. |
| `source_location_id` | UUID | Required | Evidence location. |
| `evidence_role` | ENUM | Required | `PRIMARY`, `CORROBORATING`, `EXAMPLE`, `COUNTEREVIDENCE`, `DERIVATION_INPUT`. |
| `evidence_excerpt` | TEXT | Optional | Exact/normalized excerpt. |
| `transformation_note` | TEXT | Optional | How source became claim. |
| `verified_by` | UUID | Optional | Human verifier. |
| `verified_at` | TIMESTAMPTZ | Optional | Verification timestamp. |
| `display_order` | INTEGER | Required | Citation order. |

**Relationships:** `KnowledgeClaim` and `SourceLocation`.

**Validation rules:** The source revision must be registered; primary evidence required for approval; transformation note required for derived claims; counterevidence cannot be omitted from conflict records.

**Example:** Claim `coverage_rate` linked to PDF page 45 as `PRIMARY` and a validated definition-table row as `CORROBORATING`.

### 3.7 `KnowledgeSourceLink`

**Purpose:** Version-level source relationship for an entire artifact when atomic claims are not enough, such as a workbook-derived calculation or a whole worked example.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `knowledge_source_link_id` | UUID | Required | Primary key. |
| `knowledge_version_id` | UUID | Required | Curated version. |
| `source_location_id` | UUID | Required | Source location. |
| `relationship_type` | ENUM | Required | `DIRECT`, `DERIVED_FROM`, `EXAMPLE_FROM`, `VALIDATED_AGAINST`, `DUPLICATE_OF`, `CONTEXT_ONLY`. |
| `source_priority` | INTEGER | Required | Ordering within the version. |
| `lineage_note` | TEXT | Optional | Transformation/selection explanation. |
| `approved_for_citation` | BOOLEAN | Required | Whether UI may expose this link. |

**Relationships:** `KnowledgeVersion`, `SourceLocation`.

**Validation rules:** `DIRECT` requires a readable excerpt or structured location; `DERIVED_FROM` requires lineage note; `DUPLICATE_OF` must reference a duplicate/identity decision; restricted source links cannot be exposed without permission.

**Example:** Definition-table `Definitions!A3:C3` linked to a curated definition as `DIRECT` with the exact workbook cell range retained.

## 4. Taxonomy and Knowledge Relations

### 4.1 `Topic`

**Purpose:** Controlled semantic hierarchy for WFM subject matter.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `topic_id` | UUID | Required | Primary key. |
| `topic_key` | STRING(160) | Required | Stable key. |
| `parent_topic_id` | UUID | Optional | Hierarchical parent. |
| `label` | STRING(180) | Required | Display label. |
| `topic_level` | ENUM | Required | `DOMAIN`, `CAPABILITY`, `SUBTOPIC`, `CONCEPT`. |
| `coverage_status` | ENUM | Required | `SOURCE_VALIDATED`, `SOURCE_PARTIAL`, `CANDIDATE`, `DEPRECATED`. |
| `description` | TEXT | Optional | Scope statement. |
| `sort_order` | INTEGER | Required | Navigation order. |

**Relationships:** Self-hierarchy; many-to-many knowledge links; `TopicRelation` for non-tree relationships.

**Validation rules:** No cycles; one parent except root domains; labels and keys unique among siblings; `SOURCE_VALIDATED` requires source-backed claims; candidate topics cannot be used as mandatory quiz categories.

**Example:** `topic_key=capacity-planning`, `topic_level=DOMAIN`, `coverage_status=SOURCE_VALIDATED`.

### 4.2 `TopicRelation`

**Purpose:** Explicit semantic relationship outside the parent-child tree.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `topic_relation_id` | UUID | Required | Primary key. |
| `from_topic_id` | UUID | Required | Source topic. |
| `to_topic_id` | UUID | Required | Target topic. |
| `relation_type` | ENUM | Required | `RELATED`, `PREREQUISITE`, `OVERLAPS`, `CONTRASTS`, `USED_WITH`. |
| `approved` | BOOLEAN | Required | Human-approved relationship. |

**Relationships:** Two `Topic` records.

**Validation rules:** No self-links; `PREREQUISITE` must be acyclic; `CONTRASTS` requires a rationale claim; reverse links are stored deliberately if the UI needs them.

**Example:** `forecasting` `USED_WITH` `capacity-planning`.

### 4.3 `Category`

**Purpose:** Navigation and audience-oriented grouping, distinct from semantic topics.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `category_id` | UUID | Required | Primary key. |
| `category_key` | STRING(160) | Required | Stable key. |
| `parent_category_id` | UUID | Optional | Navigation hierarchy. |
| `label` | STRING(180) | Required | UI label. |
| `audience` | ENUM | Required | `ALL`, `LEARNER`, `WFM_PRACTITIONER`, `MANAGER`, `ADMIN`. |
| `sort_order` | INTEGER | Required | Display order. |
| `status` | ENUM | Required | `ACTIVE`, `DEPRECATED`. |

**Relationships:** Self-hierarchy; `KnowledgeCategory`.

**Validation rules:** No cycles; a category can organize content without changing its semantic topic; restricted categories cannot be assigned to normal users.

**Example:** `category_key=wfm-foundations-for-learners`, `audience=LEARNER`.

### 4.4 `Tag`

**Purpose:** Orthogonal controlled label for filtering, not a substitute for taxonomy or authority.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `tag_id` | UUID | Required | Primary key. |
| `tag_key` | STRING(120) | Required | Stable key. |
| `label` | STRING(160) | Required | Display label. |
| `tag_group` | ENUM | Required | `CONTENT_TYPE`, `AUTHORITY`, `SENSITIVITY`, `TIME_BASIS`, `CHANNEL`, `WORKFORCE_STAGE`, `QUALITY`, `AUDIENCE`, `STATUS`. |
| `controlled` | BOOLEAN | Required | Whether free assignment is disallowed. |
| `status` | ENUM | Required | `ACTIVE`, `DEPRECATED`. |

**Relationships:** `KnowledgeTag`, optionally questions/quizzes.

**Validation rules:** A tag belongs to one group; deprecated tags cannot be applied to new versions; `restricted`, `draft`, `conflict`, and `data-quality-issue` tags require corresponding structured status as well.

**Example:** `tag_key=needs-owner-review`, `tag_group=QUALITY`, `controlled=true`.

### 4.5 `KnowledgeTopic`, `KnowledgeCategory`, `KnowledgeTag`

**Purpose:** Normalized junctions between a `KnowledgeItem` or a specific `KnowledgeVersion` and the taxonomy/navigation labels.

**Fields:**

| Entity | Fields | Req/Opt |
|---|---|---|
| `KnowledgeTopic` | `knowledge_topic_id UUID`, `knowledge_version_id UUID`, `topic_id UUID`, `is_primary BOOLEAN`, `confidence DECIMAL(5,4)` | All required except confidence optional. |
| `KnowledgeCategory` | `knowledge_category_id UUID`, `knowledge_version_id UUID`, `category_id UUID`, `is_primary BOOLEAN` | All required. |
| `KnowledgeTag` | `knowledge_tag_id UUID`, `knowledge_version_id UUID`, `tag_id UUID`, `assigned_by UUID`, `assigned_at TIMESTAMPTZ` | All required. |

**Relationships:** Each junction points to one `KnowledgeVersion` and one taxonomy record.

**Validation rules:** Unique pair per version/taxonomy record; at most one primary topic and one primary category; approved content must have at least one topic; sensitivity/authority tags must match structured fields.

**Example:** Coverage-rate definition linked to primary topic `workload-and-contact-metrics`, category `wfm-foundations-for-learners`, and tags `formula`, `global-standard`, `normal-user`.

### 4.6 `KnowledgeRelation`

**Purpose:** Relates knowledge versions without duplicating their content.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `knowledge_relation_id` | UUID | Required | Primary key. |
| `from_version_id` | UUID | Required | Source version. |
| `to_version_id` | UUID | Required | Target version. |
| `relation_type` | ENUM | Required | `PREREQUISITE`, `DERIVED_FROM`, `USES_FORMULA`, `EXAMPLE_OF`, `APPLIES_TO`, `CONTRADICTS`, `SUPERSEDES`, `RELATED`. |
| `rationale` | TEXT | Optional | Why relation exists. |
| `approved` | BOOLEAN | Required | Human-approved. |

**Relationships:** Two `KnowledgeVersion` records.

**Validation rules:** No self-links; `PREREQUISITE` and `DERIVED_FROM` must not create cycles; `CONTRADICTS` should normally have a `ConflictSet`; `SUPERSEDES` must agree with version supersession fields.

**Example:** Requirement-waterfall formula `USES_FORMULA` coverage-rate definition.

## 5. Content Approval Schema

### 5.1 `ContentApproval`

**Purpose:** Approval case and current approval state for any approvable versioned content, including a `KnowledgeVersion`, `QuestionVersion`, or `QuizVersion`.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `content_approval_id` | UUID | Required | Primary key. |
| `content_type` | ENUM | Required | `KNOWLEDGE_VERSION`, `QUESTION_VERSION`, or `QUIZ_VERSION`; formulas/calculations are typed `KnowledgeVersion` records. |
| `content_id` | UUID | Required | Typed ID of the version under review. |
| `required_authority` | ENUM | Required | Minimum authority needed. |
| `required_sensitivity_review` | ENUM | Required | Review level. |
| `approval_state` | ENUM | Required | `NOT_STARTED`, `IN_REVIEW`, `APPROVED`, `APPROVED_WITH_SCOPE`, `REJECTED`, `EXPIRED`. |
| `opened_at` | TIMESTAMPTZ | Required | Review start. |
| `closed_at` | TIMESTAMPTZ | Optional | Decision close. |
| `due_at` | TIMESTAMPTZ | Optional | Review deadline. |
| `decision_summary` | TEXT | Optional | Decision reason. |
| `scope_requirement` | TEXT | Optional | Required scope if not global. |

**Relationships:** One-to-many `ApprovalDecision`; typed content version and scope links.

**Validation rules:** `content_type` and `content_id` must resolve to exactly one supported version table; approval cannot close as approved without all required decisions; restricted content requires sensitivity reviewer; global claims require global authority; expired approval blocks new retrieval until re-review.

**Example:** Approval case for coverage rate requiring WFM CoE review, state `APPROVED`, no local scope.

### 5.2 `ApprovalDecision`

**Purpose:** Individual reviewer decision that preserves who approved what and in which role.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `approval_decision_id` | UUID | Required | Primary key. |
| `content_approval_id` | UUID | Required | Parent case. |
| `reviewer_user_id` | UUID | Required | Reviewer. |
| `reviewer_role` | STRING(120) | Required | WFM SME, Finance, HR/Legal, Security, etc. |
| `decision` | ENUM | Required | `APPROVE`, `APPROVE_WITH_SCOPE`, `REQUEST_CHANGES`, `REJECT`, `ABSTAIN`. |
| `decision_note` | TEXT | Required | Evidence/reason. |
| `decided_at` | TIMESTAMPTZ | Required | Timestamp. |
| `scope_id` | UUID | Optional | Scope of approval. |
| `conditions` | TEXT | Optional | Conditions or review date. |

**Relationships:** `ContentApproval`, `User` (defined in `QUESTION_SCHEMA.md`), `Scope`.

**Validation rules:** Reviewer cannot be the sole author for high-risk content; approval with scope requires scope; rejection requires note; a decision cannot be edited after closure—amendment creates a new decision event.

**Example:** WFM CoE reviewer approves global terminology; local model reviewer approves a 38+2 hour convention only for an account scope.

## 6. Conflict Schema

### 6.1 `ConflictSet`

**Purpose:** Groups two or more claims or source statements that overlap and differ, without deleting or choosing evidence.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `conflict_set_id` | UUID | Required | Primary key. |
| `conflict_key` | STRING(180) | Required | Stable key. |
| `subject` | STRING(240) | Required | Concept in dispute. |
| `severity` | ENUM | Required | `LOW`, `MEDIUM`, `HIGH`, `BLOCKING`. |
| `status` | ENUM | Required | `OPEN`, `SCOPED`, `RESOLVED`, `ACCEPTED_DIFFERENCE`, `RETIRED`. |
| `description` | TEXT | Required | Why statements conflict/overlap. |
| `owner_user_id` | UUID | Optional | Resolution owner. |
| `opened_at` | TIMESTAMPTZ | Required | Time identified. |
| `resolved_at` | TIMESTAMPTZ | Optional | Time resolved. |

**Relationships:** One-to-many `ConflictMember`; zero/one `ConflictResolution`.

**Validation rules:** At least two members; `BLOCKING` conflicts block single-answer generation/calculation; status cannot be `RESOLVED` without resolution record; accepted differences require scope or rationale.

**Example:** Conflict set `hours.fte_basis` covering global 40-hour standard, local 38+2 productive/downtime convention, and local 40/6 distributor formula.

### 6.2 `ConflictMember`

**Purpose:** Preserves each competing statement and its evidence.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `conflict_member_id` | UUID | Required | Primary key. |
| `conflict_set_id` | UUID | Required | Parent. |
| `claim_id` | UUID | Optional | Knowledge claim if curated. |
| `source_location_id` | UUID | Required | Original evidence. |
| `statement` | TEXT | Required | Competing statement. |
| `scope_id` | UUID | Optional | Applicability. |
| `authority_class` | ENUM | Required | Source authority. |
| `member_role` | ENUM | Required | `POSITION_A`, `POSITION_B`, `CONTEXT`, `COUNTEREVIDENCE`. |

**Relationships:** Conflict set, optional claim, source location, scope.

**Validation rules:** Each member needs a source location; if two statements are actually different scopes, mark scope rather than forcing a conflict; member role is not a ranking.

**Example:** Member A: 40 hours/week global standard; Member B: 38 productive + 2 downtime in an account requirement model.

### 6.3 `ConflictResolution`

**Purpose:** Records a human decision while retaining all competing evidence.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `conflict_resolution_id` | UUID | Required | Primary key. |
| `conflict_set_id` | UUID | Required | Parent conflict. |
| `resolution_type` | ENUM | Required | `GLOBAL_RULE`, `SCOPED_RULES`, `SOURCE_SUPERSEDED`, `REMAIN_UNRESOLVED`, `DATA_ERROR_CONFIRMED`. |
| `selected_claim_id` | UUID | Optional | Only if one claim is selected for a scope. |
| `rationale` | TEXT | Required | Decision reasoning. |
| `effective_from` | DATE | Required | When decision applies. |
| `decided_by` | UUID | Required | Approver. |
| `decided_at` | TIMESTAMPTZ | Required | Timestamp. |
| `review_due_at` | DATE | Optional | Revisit date. |

**Relationships:** One conflict set; optional claim; reviewer/user and scope.

**Validation rules:** `REMAIN_UNRESOLVED` cannot select a claim; a selected claim requires scope and approval; resolution never deletes members; global selection requires global authority approval.

**Example:** Resolve 38+2 versus 40 as `SCOPED_RULES`, retaining both and requiring the calculator caller to select the contract/account scope.

## 7. AI Output Traceability Schema

### 7.1 `AIOutput`

**Purpose:** Records a generated answer, explanation, or question artifact and its evidence policy outcome.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `ai_output_id` | UUID | Required | Primary key. |
| `output_type` | ENUM | Required | `ANSWER`, `QUESTION`, `EXPLANATION`, `QUIZ_FEEDBACK`, `REFUSAL`. |
| `request_id` | UUID | Required | User/request trace. |
| `user_id` | UUID | Optional | Null for approved batch generation. |
| `model_identifier` | STRING(160) | Required | Model/version identifier. |
| `prompt_policy_version` | STRING(80) | Required | Generation policy. |
| `output_text` | TEXT | Required | Generated content. |
| `created_at` | TIMESTAMPTZ | Required | Timestamp. |
| `evidence_state` | ENUM | Required | `EVIDENCE_BOUND`, `PARTIAL_EVIDENCE`, `NO_APPROVED_EVIDENCE`, `CONFLICT_WARNING`, `BLOCKED`. |
| `display_state` | ENUM | Required | `DISPLAYED`, `REVIEW_ONLY`, `WITHHELD`, `REJECTED`. |
| `uncertainty_note` | TEXT | Optional | Missing data/conflict explanation. |

**Relationships:** One-to-many `AIOutputSource`; one user/request; optional generated `QuestionVersion`.

**Validation rules:** `EVIDENCE_BOUND` requires one or more approved sources at generation time; normal-user `DISPLAYED` requires sensitivity authorization; `NO_APPROVED_EVIDENCE` cannot be displayed as authoritative; output is immutable.

**Example:** A definition answer with `evidence_state=EVIDENCE_BOUND`, two approved source claims, and `display_state=DISPLAYED`.

### 7.2 `AIOutputSource`

**Purpose:** Links an AI output to approved knowledge versions, atomic claims, and exact source locations.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `ai_output_source_id` | UUID | Required | Primary key. |
| `ai_output_id` | UUID | Required | Output. |
| `knowledge_version_id` | UUID | Required | Approved knowledge version used. |
| `claim_id` | UUID | Optional | Atomic claim used. |
| `source_location_id` | UUID | Optional | Direct location for verification. |
| `citation_order` | INTEGER | Required | Display/trace order. |
| `support_type` | ENUM | Required | `DIRECT_SUPPORT`, `CONTEXT`, `CALCULATION_INPUT`, `COUNTEREVIDENCE`. |
| `approved_at_generation` | BOOLEAN | Required | Frozen evidence check. |

**Relationships:** AI output, knowledge version, optional claim/source location.

**Validation rules:** Knowledge version must be approved and effective at generation time; if claim is supplied it must belong to version; `approved_at_generation=false` blocks display; counterevidence requires conflict warning.

**Example:** Output linked to `coverage_rate` claim and the PDF capacity-planning page location as `DIRECT_SUPPORT`.

## 8. Audit-Log Schema

### 8.1 `AuditLog`

**Purpose:** Append-only record of content, provenance, approval, permission, generation, and retrieval events.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `audit_event_id` | UUID | Required | Primary key. |
| `event_time` | TIMESTAMPTZ | Required | Event time. |
| `actor_user_id` | UUID | Optional | User/service actor. |
| `actor_role` | STRING(120) | Optional | Role at event time. |
| `event_type` | ENUM | Required | `SOURCE_REGISTERED`, `SOURCE_EXTRACTED`, `CONTENT_CREATED`, `CONTENT_EDITED`, `CONTENT_APPROVED`, `CONTENT_REJECTED`, `CONTENT_SUPERSEDED`, `CONTENT_RETIRED`, `CONFLICT_OPENED`, `CONFLICT_RESOLVED`, `PERMISSION_CHANGED`, `AI_GENERATED`, `AI_DISPLAYED`, `AI_BLOCKED`, `QUIZ_ATTEMPTED`, `DATA_EXPORTED`. |
| `object_type` | STRING(120) | Required | Entity type. |
| `object_id` | UUID | Required | Entity ID. |
| `source_request_id` | UUID | Optional | Correlation/request ID. |
| `change_summary` | TEXT | Required | Human-readable event description. |
| `before_hash` | HASH | Optional | Prior content snapshot hash. |
| `after_hash` | HASH | Optional | New content snapshot hash. |
| `sensitivity` | ENUM | Required | Sensitivity of event/object. |
| `metadata` | JSON | Optional | Non-sensitive diagnostics only. |

**Relationships:** Polymorphic reference to source/content/approval/AI/quiz object; correlation to user request.

**Validation rules:** Append-only; no updates/deletes by ordinary users; sensitive raw content is not copied into the log; every approval, generated output, source change, and permission change must produce an event; object IDs must be resolvable.

**Example:** `event_type=AI_BLOCKED`, `object_type=AIOutput`, `change_summary=Blocked answer because only unresolved local/global hour conventions were available`, `sensitivity=NORMAL_USER`.

## 9. Required Integrity Rules Across the Model

1. An approved knowledge version must have at least one verified source link and one claim for each answerable assertion.
2. An approved formula must have parameter definitions, unit checks, guardrails, and validated test cases.
3. A question or quiz item may reference only approved knowledge/formula versions and must inherit their scope and sensitivity restrictions.
4. Source revisions and knowledge versions are immutable after approval. Corrections create new versions.
5. A duplicate source may be marked `DUPLICATE_OF`, but its original fingerprint and source locations remain.
6. A conflict is a first-class record. It cannot be removed because a curator prefers one statement.
7. A source formula with `#REF!`, `#N/A`, `#VALUE!`, unresolved external references, or low extraction confidence is not a production-approved formula.
8. A cached workbook value is stored as evidence with a `CACHED_VALUE` flag and is never treated as a recalculated result without validation.
9. Account/local calculations must carry an explicit scope and cannot be retrieved as global guidance.
10. Restricted source paths, raw rows, contact data, and internal administrative material are traceable internally but redacted from normal-user citations.
