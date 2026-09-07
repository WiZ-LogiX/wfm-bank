# Question Bank, Quiz, User, and Progress Schema

**Status:** design baseline; the implemented question bank uses a focused SQLite subset described in `QUESTION_BANK.md`.  
**Depends on:** `KNOWLEDGE_SCHEMA.md` for source, knowledge, taxonomy, approval, and audit entities

## 1. Purpose and Invariants

This schema supports curated and AI-generated WFM questions, answer keys, quizzes, assessment attempts, learner progress, and evidence-bound feedback. It treats a question as versioned learning content, not as an unchangeable row of text.

The following invariants are mandatory:

1. A released question version must point to one or more approved knowledge versions and, for factual questions, approved atomic claims.
2. A generated question must retain its generation run, prompt-policy version, input sources, and reviewer decision.
3. A quiz points to immutable question versions, so a later question edit cannot silently change historical assessments.
4. Correct answers and scoring rubrics are separated from learner-visible question text.
5. A question with unresolved conflicting source claims cannot be released as a single-answer item unless the conflict is intentionally the learning objective and the answer explains the scope.
6. User progress is derived from recorded attempts/responses and may be cached for reporting; it must not be the only evidence of completion.
7. Raw operational data, contacts, internal URLs, private staffing details, and unapproved workbook results cannot become normal-user question content.

The implemented AI-assisted generation path adds `generation_metadata` to a question version.
It records the provider identity, approved source version IDs, deterministic calculation inputs,
expected result, verification status, formula, and calculation steps. Generated versions always
start as `DRAFT`; the existing human review workflow remains the only path to `APPROVED`.

## 2. Shared Types

### Question types

`DEFINITION`, `FORMULA`, `CALCULATION`, `PROCEDURE`, `SCENARIO`, `DIAGNOSTIC`, `GOVERNANCE`, `DATA_QUALITY`, `CONFLICT_AWARE`.

### Answer modes

`SINGLE_CHOICE`, `MULTI_CHOICE`, `TRUE_FALSE`, `SHORT_TEXT`, `NUMERIC`, `FORMULA_ENTRY`, `ORDERING`, `MATCHING`, `FREE_RESPONSE`.

### Difficulty

`FOUNDATION`, `PRACTITIONER`, `ADVANCED`, `EXPERT`.

### Question lifecycle

`DRAFT`, `IN_REVIEW`, `APPROVED`, `RELEASED`, `RETIRED`, `REJECTED`, `QUARANTINED`.

### Attempt and progress states

Attempt: `NOT_STARTED`, `IN_PROGRESS`, `SUBMITTED`, `GRADED`, `ABANDONED`.  
Progress: `NOT_STARTED`, `IN_PROGRESS`, `MASTERED`, `NEEDS_REVIEW`, `EXEMPT`.

## 3. Question Bank Schema

### 3.1 `QuestionBank`

**Purpose:** Groups questions for discovery, ownership, and reuse, such as a WFM foundations bank or a formula-practice bank.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `question_bank_id` | UUID | Required | Primary key. |
| `bank_key` | STRING(160) | Required | Stable key. |
| `title` | STRING(240) | Required | Display title. |
| `purpose` | TEXT | Required | Intended learning/use case. |
| `owner_user_id` | UUID | Required | Bank owner. |
| `default_sensitivity` | ENUM | Required | Maximum normal visibility. |
| `status` | ENUM | Required | `ACTIVE`, `ARCHIVED`, `DRAFT`. |
| `created_at` | TIMESTAMPTZ | Required | Creation time. |
| `retired_at` | TIMESTAMPTZ | Optional | Archive/retire time. |

**Relationships:** One-to-many `Question`; optional topic/category/tag links.

**Validation rules:** `bank_key` unique; owner required; a released bank may contain only approved/released questions; sensitivity cannot be less restrictive than all contained questions.

**Example:** `bank_key=wfm-foundations`, `title=WFM Foundations`, `purpose=Definitions, hourly model, and core capacity concepts`, `default_sensitivity=NORMAL_USER`.

### 3.2 `Question`

**Purpose:** Stable identity for a question across revisions.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `question_id` | UUID | Required | Primary key. |
| `question_bank_id` | UUID | Required | Owning bank. |
| `question_key` | STRING(180) | Required | Stable semantic key. |
| `question_type` | ENUM | Required | Learning/question type. |
| `answer_mode` | ENUM | Required | Expected response mode. |
| `default_difficulty` | ENUM | Required | Default level. |
| `default_sensitivity` | ENUM | Required | Default visibility. |
| `current_version_id` | UUID | Optional | Current released version pointer. |
| `owner_user_id` | UUID | Required | Question owner. |
| `created_at` | TIMESTAMPTZ | Required | Creation time. |

**Relationships:** `QuestionBank`; one-to-many `QuestionVersion`; topic/category/tag links; quiz items.

**Validation rules:** `question_key` unique; question type and answer mode changes require a new identity if scoring semantics change; current version must be released; answer mode must match version answer structure.

**Example:** `question_key=coverage-rate.definition`, `question_type=DEFINITION`, `answer_mode=SHORT_TEXT`.

### 3.3 `QuestionVersion`

**Purpose:** Immutable question text, learning metadata, and generation status for one revision.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `question_version_id` | UUID | Required | Primary key. |
| `question_id` | UUID | Required | Parent identity. |
| `version_label` | STRING(40) | Required | e.g. `1.0`. |
| `stem` | TEXT | Required | Question prompt. |
| `instructions` | TEXT | Optional | Response instructions and units. |
| `learning_objective` | TEXT | Required | Observable learning outcome. |
| `explanation` | TEXT | Required | Why answer is correct/incorrect. |
| `difficulty` | ENUM | Required | Difficulty. |
| `estimated_seconds` | INTEGER | Optional | Expected answer time. |
| `points_possible` | DECIMAL(8,2) | Required | Maximum score. |
| `lifecycle_status` | ENUM | Required | Question lifecycle. |
| `sensitivity` | ENUM | Required | Visibility. |
| `content_hash` | HASH | Required | Immutable content hash. |
| `created_by` | UUID | Required | Author or generator service. |
| `created_at` | TIMESTAMPTZ | Required | Creation time. |
| `generation_run_id` | UUID | Optional | Set for AI-generated versions. |

**Relationships:** `Question`; options, answer key, rubrics, source links, formula links, approval case, topic/category/tag links.

**Validation rules:** Stem, objective, explanation, source links, and scoring model required before approval; `RELEASED` requires approved content case and evidence; content hash changes require a new version; generated questions must have a generation run.

**Example:** Version 1.0 of “What does 100% capacity coverage mean?”, with a short-text answer and explanation tied to the production-hours coverage definition.

### 3.4 `QuestionOption`

**Purpose:** Learner-visible answer option for choice-based questions.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `question_option_id` | UUID | Required | Primary key. |
| `question_version_id` | UUID | Required | Parent question version. |
| `option_key` | STRING(20) | Required | e.g. `A`, `B`, `C`. |
| `option_text` | TEXT | Required | Option text. |
| `display_order` | INTEGER | Required | Display order. |
| `is_active` | BOOLEAN | Required | Whether shown. |

**Relationships:** `QuestionVersion`; answer key option links.

**Validation rules:** Option key/order unique per version; at least two active options for choice questions; correct status is not stored here so learner APIs cannot accidentally expose it.

**Example:** Option A “Capacity divided by requirement” for a coverage-rate question.

### 3.5 `QuestionAnswerKey`

**Purpose:** Stores scoring semantics without mixing them into the question stem or option presentation.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `answer_key_id` | UUID | Required | Primary key. |
| `question_version_id` | UUID | Required | Parent. |
| `answer_mode` | ENUM | Required | Must match question. |
| `answer_text` | TEXT | Optional | Canonical answer for text/formula/free-response. |
| `numeric_value` | DECIMAL(28,10) | Optional | Numeric answer. |
| `tolerance` | DECIMAL(28,10) | Optional | Numeric tolerance. |
| `scoring_rule` | TEXT | Required | Exact/partial/rubric scoring rule. |
| `max_score` | DECIMAL(8,2) | Required | Max score. |
| `feedback_text` | TEXT | Required | Learner feedback. |
| `reviewer_note` | TEXT | Optional | Restricted review note. |

**Relationships:** One-to-one/one-to-many with `QuestionVersion`; option links and rubrics.

**Validation rules:** Exactly the appropriate answer representation is populated; numeric answers require units/tolerance; formula answers require formula binding; answer keys are never included in learner question payloads.

**Example:** Numeric answer `0.90`, tolerance `0.0001`, scoring rule `capacity / requirement`, units `percentage`.

### 3.6 `AnswerKeyOption`

**Purpose:** Normalized many-to-many answer key membership for single/multi-choice questions.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `answer_key_option_id` | UUID | Required | Primary key. |
| `answer_key_id` | UUID | Required | Answer key. |
| `question_option_id` | UUID | Required | Option. |
| `is_correct` | BOOLEAN | Required | Correctness. |
| `score_weight` | DECIMAL(8,4) | Required | Partial-score weight. |

**Relationships:** `QuestionAnswerKey`, `QuestionOption`.

**Validation rules:** Option must belong to the same question version; single-choice has exactly one correct option; multi-choice defines partial-credit behavior explicitly.

**Example:** Option A marked correct with weight 1.0.

### 3.7 `AnswerRubric`

**Purpose:** Criterion-level scoring for short text, formula entry, scenario, or free-response questions.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `rubric_id` | UUID | Required | Primary key. |
| `question_version_id` | UUID | Required | Parent. |
| `criterion_key` | STRING(100) | Required | Stable criterion key. |
| `criterion_text` | TEXT | Required | What response must show. |
| `expected_element` | TEXT | Required | Expected term/formula/step. |
| `points` | DECIMAL(8,2) | Required | Criterion points. |
| `required` | BOOLEAN | Required | Required to pass. |
| `display_order` | INTEGER | Required | Order. |

**Relationships:** `QuestionVersion`; optional formula parameter binding.

**Validation rules:** Total points cannot exceed question points; required criteria must be source-supported; scenario recommendations must account for scope/assumption conflicts.

**Example:** Criterion “Names the production-hours comparison rung” worth 1 point for a coverage question.

### 3.8 `QuestionSourceLink`

**Purpose:** Evidence link that makes the question traceable to approved knowledge and source records.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `question_source_link_id` | UUID | Required | Primary key. |
| `question_version_id` | UUID | Required | Question version. |
| `knowledge_version_id` | UUID | Required | Approved source knowledge version. |
| `claim_id` | UUID | Optional | Atomic claim used. |
| `source_location_id` | UUID | Optional | Direct evidence location. |
| `support_type` | ENUM | Required | `ANSWER_SUPPORT`, `DISTRACTOR_SUPPORT`, `CONTEXT`, `COUNTEREVIDENCE`, `FORMULA_INPUT`. |
| `citation_order` | INTEGER | Required | Evidence order. |
| `approved_at_generation` | BOOLEAN | Required | Frozen approval check. |
| `lineage_note` | TEXT | Optional | How question was derived. |

**Relationships:** `QuestionVersion`, `KnowledgeVersion`, `KnowledgeClaim`, `SourceLocation`.

**Validation rules:** The knowledge version must be approved at generation/release; claim must belong to it; at least one `ANSWER_SUPPORT` is required; counterevidence requires conflict-aware question type or explicit scope.

**Example:** Link to the approved coverage-rate definition and its PDF page location as `ANSWER_SUPPORT`.

### 3.9 `QuestionFormulaLink`

**Purpose:** Connects calculation/formula questions to the exact formula specification and selected parameters.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `question_formula_link_id` | UUID | Required | Primary key. |
| `question_version_id` | UUID | Required | Question. |
| `formula_version_id` | UUID | Required | Approved formula version. |
| `expected_unit` | STRING(80) | Required | Expected output unit. |
| `intermediate_steps_required` | BOOLEAN | Required | Whether scoring requires steps. |
| `sanity_check` | TEXT | Optional | Expected reasonableness check. |

**Relationships:** Question version, formula version, and one-to-many `QuestionFormulaParameter` records.

**Validation rules:** Formula must be approved/tested; units must match; every parameter supplied by the question has a child link; formula errors and invalid-rate behavior must be included in explanation; no account-local formula is used without scope.

**Example:** Coverage question linked to `capacity.coverage_rate`, output unit `%`, intermediate steps not required for a definition question.

### 3.10 `QuestionFormulaParameter`

**Purpose:** Normalized mapping of a question's stated inputs or expected outputs to formula parameters.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `question_formula_parameter_id` | UUID | Required | Primary key. |
| `question_formula_link_id` | UUID | Required | Parent formula link. |
| `formula_parameter_id` | UUID | Required | Formula parameter. |
| `question_role` | ENUM | Required | `GIVEN_INPUT`, `REQUIRED_INPUT`, `EXPECTED_OUTPUT`, `INTERMEDIATE`. |
| `presented_value` | DECIMAL(28,10) | Optional | Value stated in the question. |
| `presented_text` | TEXT | Optional | Text/date/category value. |
| `unit` | STRING(80) | Required | Unit presented/expected. |
| `is_required_for_scoring` | BOOLEAN | Required | Whether it must appear in answer. |

**Relationships:** `QuestionFormulaLink` to `FormulaParameter`.

**Validation rules:** Exactly one of `presented_value` or `presented_text` is set for a supplied value; parameter belongs to linked formula; units match; expected output cannot have a presented input value; no delimited parameter list.

**Example:** `formula_parameter_id=required_production_hours`, `question_role=GIVEN_INPUT`, `presented_value=1000`, `unit=hours`.

### 3.11 `QuestionTaxonomyLink`

**Purpose:** Applies topic/category/tag navigation to questions without duplicating taxonomy definitions.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `question_taxonomy_link_id` | UUID | Required | Primary key. |
| `question_version_id` | UUID | Required | Question version. |
| `taxonomy_type` | ENUM | Required | `TOPIC`, `CATEGORY`, `TAG`. |
| `taxonomy_id` | UUID | Required | Typed taxonomy ID. |
| `is_primary` | BOOLEAN | Required | Primary assignment. |

**Relationships:** Question version to topic/category/tag.

**Validation rules:** Unique typed pair; at most one primary of each type; topic must be source-validated for released questions unless the question is explicitly a taxonomy-learning/admin question.

**Example:** AHT formula question linked to `workload-and-contact-metrics` and `formula` tag.

## 4. Generation and Evidence Schema

### 4.1 `GenerationRun`

**Purpose:** Records one controlled AI generation operation for questions or answer content.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `generation_run_id` | UUID | Required | Primary key. |
| `run_type` | ENUM | Required | `QUESTION_GENERATION`, `ANSWER_GENERATION`, `FEEDBACK_GENERATION`, `DISTRACTOR_GENERATION`. |
| `requested_by_user_id` | UUID | Optional | User or owner. |
| `model_identifier` | STRING(160) | Required | Model/version. |
| `prompt_template_version` | STRING(100) | Required | Prompt/policy version. |
| `generation_constraints` | TEXT | Required | Required type, difficulty, scope, and exclusions. |
| `started_at` | TIMESTAMPTZ | Required | Start time. |
| `completed_at` | TIMESTAMPTZ | Optional | Completion time. |
| `status` | ENUM | Required | `STARTED`, `COMPLETED`, `PARTIAL`, `FAILED`, `BLOCKED`. |
| `safety_result` | ENUM | Required | `PASS`, `REVIEW`, `BLOCK`. |
| `error_summary` | TEXT | Optional | Failure/warning. |

**Relationships:** One-to-many generated question versions and generation source links; audit events.

**Validation rules:** A generation run cannot use unapproved knowledge versions as answer evidence; source scope and sensitivity are captured at start; blocked runs cannot release artifacts.

**Example:** Run to create ten foundation questions from approved terminology and coverage claims, with raw operational data explicitly excluded.

### 4.2 `GenerationSourceLink`

**Purpose:** Freezes the approved source set supplied to a generation run.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `generation_source_link_id` | UUID | Required | Primary key. |
| `generation_run_id` | UUID | Required | Run. |
| `knowledge_version_id` | UUID | Required | Approved input knowledge version. |
| `claim_id` | UUID | Optional | Claim supplied. |
| `source_location_id` | UUID | Optional | Direct source location. |
| `selection_reason` | TEXT | Required | Why source was included. |
| `approved_at_run` | BOOLEAN | Required | Approval snapshot. |

**Relationships:** `GenerationRun`, approved knowledge/claims/source locations.

**Validation rules:** `approved_at_run` must be true for released question; source scope must satisfy run scope; no raw/admin source enters a normal-user generation run.

**Example:** Coverage-rate claim and capacity-planning source location selected as direct answer evidence.

## 5. Quiz and Assessment Schema

### 5.1 `Quiz`

**Purpose:** Stable identity for a quiz or assessment.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `quiz_id` | UUID | Required | Primary key. |
| `quiz_key` | STRING(160) | Required | Stable key. |
| `title` | STRING(240) | Required | Display title. |
| `purpose` | TEXT | Required | Learning/assessment purpose. |
| `owner_user_id` | UUID | Required | Owner. |
| `audience` | ENUM | Required | `ALL`, `LEARNER`, `WFM_PRACTITIONER`, `MANAGER`, `ADMIN`. |
| `default_pass_percent` | DECIMAL(5,2) | Required | Passing score. |
| `status` | ENUM | Required | `DRAFT`, `ACTIVE`, `ARCHIVED`. |
| `created_at` | TIMESTAMPTZ | Required | Creation time. |

**Relationships:** One-to-many `QuizVersion`; user attempts.

**Validation rules:** Key unique; pass percent 0–100; active quiz requires an active/released version and approved question items.

**Example:** `quiz_key=wfm-capacity-foundations`, `title=Capacity Planning Foundations`, `default_pass_percent=80.00`.

### 5.2 `QuizVersion`

**Purpose:** Immutable quiz composition and rules for a release.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `quiz_version_id` | UUID | Required | Primary key. |
| `quiz_id` | UUID | Required | Parent. |
| `version_label` | STRING(40) | Required | Version label. |
| `instructions` | TEXT | Optional | Learner instructions. |
| `time_limit_seconds` | INTEGER | Optional | Time limit. |
| `shuffle_questions` | BOOLEAN | Required | Shuffle behavior. |
| `shuffle_options` | BOOLEAN | Required | Option shuffle behavior. |
| `pass_percent` | DECIMAL(5,2) | Required | Version-specific pass score. |
| `status` | ENUM | Required | `DRAFT`, `IN_REVIEW`, `RELEASED`, `RETIRED`. |
| `content_hash` | HASH | Required | Composition hash. |
| `created_by` | UUID | Required | Creator. |
| `created_at` | TIMESTAMPTZ | Required | Timestamp. |

**Relationships:** `Quiz`; one-to-many `QuizItem`, `QuizRule`; approval case; attempts.

**Validation rules:** Questions must be released at quiz release; pass percent 0–100; time limit positive if set; composition is immutable after release.

**Example:** Version 1.0 with 20 approved foundation questions and 80% pass mark.

### 5.3 `QuizItem`

**Purpose:** Places a specific question version into a quiz with scoring/order rules.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `quiz_item_id` | UUID | Required | Primary key. |
| `quiz_version_id` | UUID | Required | Quiz version. |
| `question_version_id` | UUID | Required | Immutable question version. |
| `display_order` | INTEGER | Required | Order. |
| `points_override` | DECIMAL(8,2) | Optional | Override if allowed. |
| `required` | BOOLEAN | Required | Required item. |
| `random_pool_key` | STRING(120) | Optional | Pool selection group. |

**Relationships:** Quiz version and question version.

**Validation rules:** Unique question/version per quiz unless deliberate repetition; question sensitivity must be allowed for quiz audience; points override cannot exceed answer-key maximum; random pools need enough eligible questions.

**Example:** Item 1 points to the coverage-rate definition question, required, 1 point.

### 5.4 `QuizRule`

**Purpose:** Stores optional selection, attempt, feedback, and mastery rules without embedding them in a quiz title.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `quiz_rule_id` | UUID | Required | Primary key. |
| `quiz_version_id` | UUID | Required | Parent. |
| `rule_type` | ENUM | Required | `QUESTION_SELECTION`, `ATTEMPTS`, `PASSING`, `FEEDBACK`, `MASTERY`. |
| `rule_expression` | TEXT | Required | Human-readable structured rule. |
| `rule_value` | DECIMAL(12,4) | Optional | Numeric threshold. |
| `is_active` | BOOLEAN | Required | Active rule. |

**Relationships:** `QuizVersion`.

**Validation rules:** Rules must be deterministic and reviewable; selection rules cannot include restricted data; mastery rules cannot overwrite source-backed progress history.

**Example:** `rule_type=MASTERY`, `rule_expression=Master topic when two attempts reach at least 80%`, `rule_value=80`.

## 6. User and Progress Schema

### 6.1 `User`

**Purpose:** Minimal learner identity and authorization anchor. The platform should integrate with company identity rather than duplicate passwords or unnecessary personal data.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `user_id` | UUID | Required | Internal ID. |
| `identity_provider_key` | STRING(240) | Required | SSO/directory key. |
| `display_name` | STRING(200) | Required | Display name. |
| `email` | STRING(320) | Optional | Only if needed; protected. |
| `status` | ENUM | Required | `ACTIVE`, `SUSPENDED`, `DELETED`, `PENDING`. |
| `locale` | STRING(20) | Optional | Language/locale. |
| `timezone` | STRING(64) | Optional | Learning/reporting timezone. |
| `created_at` | TIMESTAMPTZ | Required | Created time. |
| `last_seen_at` | TIMESTAMPTZ | Optional | Activity timestamp. |

**Relationships:** `UserRole`, scope permissions, quiz attempts, progress, approvals, audit events.

**Validation rules:** Identity key unique; do not store source-file or employee record data here; deletion/anonymization policy must retain only legally necessary assessment/audit history; role changes are audited.

**Example:** `identity_provider_key=<sso-key>`, `display_name=Learning User`, `status=ACTIVE`.

### 6.2 `UserRole`

**Purpose:** Assigns platform roles and scope-limited permissions.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `user_role_id` | UUID | Required | Primary key. |
| `user_id` | UUID | Required | User. |
| `role_key` | ENUM | Required | `NORMAL_USER`, `LEARNER`, `WFM_PRACTITIONER`, `WFM_ADMIN`, `FINANCE_CONTRACT`, `HR_LEGAL`, `DATA_PRIVILEGED`, `AUDIT_ADMIN`, `CONTENT_REVIEWER`. |
| `scope_id` | UUID | Optional | Role scope; null means role-wide only where authorized. |
| `granted_by` | UUID | Required | Granting administrator. |
| `granted_at` | TIMESTAMPTZ | Required | Time granted. |
| `expires_at` | TIMESTAMPTZ | Optional | Expiry. |
| `status` | ENUM | Required | `ACTIVE`, `REVOKED`, `EXPIRED`. |

**Relationships:** `User`, `Scope`, audit log.

**Validation rules:** Least privilege; restricted roles require expiry/review where practical; a user cannot see a source or content version outside role scope; grant/revoke events audited.

**Example:** User assigned `WFM_PRACTITIONER` for one account scope until a review date.

### 6.3 `QuizAttempt`

**Purpose:** Immutable learning/assessment session record.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `quiz_attempt_id` | UUID | Required | Primary key. |
| `quiz_version_id` | UUID | Required | Exact quiz release. |
| `user_id` | UUID | Required | Learner. |
| `attempt_number` | INTEGER | Required | Sequence for user/quiz version. |
| `started_at` | TIMESTAMPTZ | Required | Start. |
| `submitted_at` | TIMESTAMPTZ | Optional | Submission. |
| `status` | ENUM | Required | Attempt state. |
| `score` | DECIMAL(8,2) | Optional | Earned points. |
| `percent_score` | DECIMAL(5,2) | Optional | Percentage. |
| `passed` | BOOLEAN | Optional | Final result. |
| `grading_version` | STRING(40) | Required | Scoring algorithm/rubric version. |

**Relationships:** User, quiz version, one-to-many `QuizResponse`, progress records, audit events.

**Validation rules:** Attempt references released quiz version; only one active attempt unless policy allows; score cannot exceed possible points; passed is derived from version pass rule; updates after grading are audited.

**Example:** Attempt 1 for a learner on quiz version 1.0, submitted at 92%, passed true.

### 6.4 `QuizResponse`

**Purpose:** Stores learner response, grading result, feedback, and question version used.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `quiz_response_id` | UUID | Required | Primary key. |
| `quiz_attempt_id` | UUID | Required | Attempt. |
| `quiz_item_id` | UUID | Required | Item. |
| `question_version_id` | UUID | Required | Snapshot of question version. |
| `response_text` | TEXT | Optional | Text/formula response. |
| `numeric_response` | DECIMAL(28,10) | Optional | Numeric response. |
| `selected_option_id` | UUID | Optional | Single option convenience; multi-select uses child table. |
| `submitted_at` | TIMESTAMPTZ | Required | Response time. |
| `score` | DECIMAL(8,2) | Optional | Earned score. |
| `grading_status` | ENUM | Required | `UNGRADED`, `AUTO_GRADED`, `HUMAN_REVIEW`, `GRADED`, `DISPUTED`. |
| `feedback_text` | TEXT | Optional | Learner feedback. |
| `grader_user_id` | UUID | Optional | Human grader. |
| `graded_at` | TIMESTAMPTZ | Optional | Grade time. |

**Relationships:** Attempt, quiz item, question version, option, grader, optional multi-select/rubric response.

**Validation rules:** Exactly valid response representation; question version must match item; human review required for unstructured/scenario responses unless an approved auto-rubric exists; private grader notes are not learner-visible.

**Example:** Learner answers `capacity / requirement`; auto-graded as correct with 1.0 point.

### 6.5 `QuizResponseOption`

**Purpose:** Normalized many-to-many selection for multi-choice responses.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `quiz_response_option_id` | UUID | Required | Primary key. |
| `quiz_response_id` | UUID | Required | Response. |
| `question_option_id` | UUID | Required | Selected option. |

**Relationships:** `QuizResponse`, `QuestionOption`.

**Validation rules:** Option belongs to response's question version; no duplicate selection; unavailable/inactive options are rejected.

**Example:** Response selects options A and C for a multi-choice shrinkage question.

### 6.6 `UserProgress`

**Purpose:** Tracks a user's learning state for a topic, knowledge item, question, or quiz without replacing detailed attempts.

**Fields:**

| Field | Type | Req/Opt | Description |
|---|---|---|---|
| `progress_id` | UUID | Required | Primary key. |
| `user_id` | UUID | Required | Learner. |
| `target_type` | ENUM | Required | `TOPIC`, `KNOWLEDGE_ITEM`, `QUESTION`, `QUIZ`. |
| `target_id` | UUID | Required | Typed target. |
| `state` | ENUM | Required | Progress state. |
| `mastery_score` | DECIMAL(5,2) | Optional | 0–100. |
| `attempt_count` | INTEGER | Required | Derived count. |
| `last_activity_at` | TIMESTAMPTZ | Optional | Last activity. |
| `completed_at` | TIMESTAMPTZ | Optional | Completion/mastery time. |
| `source_attempt_id` | UUID | Optional | Latest supporting attempt. |
| `updated_at` | TIMESTAMPTZ | Required | Update timestamp. |

**Relationships:** User; typed target; optional quiz attempt.

**Validation rules:** Unique user/target; mastery score 0–100; completion requires a rule-supported event; target must be authorized; cached progress can be rebuilt from attempts and responses.

**Example:** User has `MASTERED` progress for topic `capacity-planning`, mastery `92`, based on quiz attempt 1.

## 7. Evidence-Bound AI Answer and Question Contract

The general `AIOutput` and `AIOutputSource` entities in `KNOWLEDGE_SCHEMA.md` cover runtime answer traceability. Question-specific rules are:

| Artifact | Required evidence |
|---|---|
| Curated question | `QuestionSourceLink` to approved knowledge version and claim. |
| AI-generated question | `GenerationRun` + `GenerationSourceLink` + `QuestionSourceLink` + approval case. |
| Calculation question | Above plus `QuestionFormulaLink` and tested formula version. |
| Quiz feedback | `AIOutput` + source links to the question's approved answer key/explanation and source claims. |
| Normal-user answer | `AIOutput` + one or more approved source links; no source, no authoritative display. |

If a source is conflicted, stale, image-only, broken, or outside the user's scope, the output must carry `CONFLICT_WARNING`, `PARTIAL_EVIDENCE`, or `BLOCKED` state and be routed to review rather than presented as a single reliable answer.

## 8. Example End-to-End Record Set

1. `KnowledgeVersion`: approved definition of coverage rate.
2. `KnowledgeClaim`: atomic claim defining capacity divided by requirement.
3. `Question`: `coverage-rate.definition`.
4. `QuestionVersion`: short-text prompt with explanation and one source link.
5. `QuestionAnswerKey`: accepted answer and scoring rule.
6. `QuizVersion`: foundations quiz 1.0.
7. `QuizItem`: includes the released question version.
8. `QuizAttempt` and `QuizResponse`: learner answer and score.
9. `UserProgress`: topic mastery updated from the attempt.
10. `AuditLog`: question approval, quiz release, attempt, and AI/feedback events.
