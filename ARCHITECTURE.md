# WFM Knowledge Bank Information Architecture

**Design date:** 2026-09-04  
**Status:** information architecture only; no application implementation  
**Depends on:** `AUDIT.md` and the supplied local source files

## 1. Executive Summary

The recommended architecture is a source-first, normalized knowledge system. Source documents are immutable evidence; curated knowledge is a versioned interpretation of that evidence; questions, quizzes, calculators, and AI answers are downstream artifacts that may use only approved knowledge versions and must retain a machine-readable trace back to their claims and source locations.

The model deliberately separates global WFM policy from account/site/LOB practice, derived calculations, worked examples, historical data, drafts, and restricted administrative content. It also preserves conflicts instead of flattening them into one answer. The detailed entity definitions are in `KNOWLEDGE_SCHEMA.md`, `QUESTION_SCHEMA.md`, and `TAXONOMY.md`.

## 2. Design Goals and Non-Goals

### Goals

- Support articles, definitions, concepts, procedures, formulas, calculations, examples, scenarios, FAQs, questions, quizzes, user progress, approval, versioning, taxonomy, and source references.
- Preserve the original source of every claim, formula, assumption, and answer.
- Distinguish normative global guidance from local operational models and raw data.
- Prevent unapproved or unresolved content from entering normal-user retrieval.
- Enable multiple source records to support one knowledge item and one source record to support many items.
- Make conflict, supersession, scope, and effective dates first-class data.
- Support generated content without making generated content authoritative by default.
- Permit safe recalculation later without binding the product to workbook formulas or spreadsheet layout.

### Non-goals for this phase

- No application code, database migration, search index, UI, API, or calculator engine.
- No repair of workbook formulas or source-file normalization.
- No silent selection between conflicting global and local definitions.
- No automatic OCR or reconstruction of the image-based audit KPI list.

## 3. Source-Validated Design Basis

The audit found the following source classes:

| Source class | Observed evidence | Architectural treatment |
|---|---|---|
| Global procedure | A 108-page released WFM procedure, version 24.0.0, with terminology, hourly model, forecasting, capacity planning, scheduling, RTM, routing, vacation, finance, governance, and audit chapters | Highest apparent policy authority; still versioned and approval-gated. |
| Definition table | One standalone workbook and one embedded sheet with 193 populated rows; exact cell-level duplicate | One canonical logical definition set with two source revisions/locations. |
| Account capacity model | Three repeated capacity sheets plus an FTE distributor; monthly/weekly FTE, shrinkage, hours, training, seats, assets, and coverage | Account-local calculations, assumptions, and worked examples; restricted by default. |
| Multi-year capacity/staffing model | 37 sheets, 23 visible and 14 hidden, 9 formal tables, raw data, training, requirements, staffing, exports, dashboards, and transformations | Separate raw/source-data records from curated formula specifications and operational reports. |
| Staffing prototype | Assumptions, daily interval sheets, support ratios, schedule calculations, and draft analysis | Draft/local example; never treated as global policy without approval. |

The workbooks contain 53 sheets and approximately 266,176 formula cells in total. The large workbook contains broken/external reference patterns and the account capacity workbook contains cached formula errors and a duplicated month header. These findings make source provenance and validation status mandatory rather than optional.

## 4. Architectural Principles

### 4.1 Source is evidence, not automatically knowledge

Every source is registered as a `SourceDocument` and immutable `SourceRevision`. Every extracted item is linked to one or more exact `SourceLocation` records. A spreadsheet cell containing a formula, a PDF page paragraph, a Markdown heading, and a table row are all evidence locations—not automatically approved answers.

### 4.2 Authority and recency are separate

A newer local workbook does not automatically override an older global standard. The model stores authority class, scope, effective dates, approval state, and supersession independently. When two claims apply to different scopes, both remain valid. When they overlap and disagree, a conflict record is required.

### 4.3 Curated content is versioned

Knowledge identity is stable; content changes create a new `KnowledgeVersion`. Questions, quizzes, formula specifications, and answers reference a specific approved version, not a mutable title or current pointer.

### 4.4 Normalized core, flexible presentation

The core model is relational and normalized:

- many-to-many relationships use junction entities;
- procedure steps, formula parameters, claims, options, quiz items, and evidence links are separate records;
- repeated labels are IDs or controlled vocabulary values;
- JSON is limited to non-authoritative presentation/configuration metadata, not formula inputs, source lineage, approvals, or permissions.

### 4.5 Every generated answer is evidence-bound

An AI answer or generated question may be persisted or shown only when it has one or more links to approved knowledge versions and, where available, atomic claims and source locations. If no approved evidence exists, the system must return a controlled “insufficient approved source” response or mark the output as human-review-only; it must not invent authority.

### 4.6 Restricted content is excluded by policy, not by workbook visibility

Hidden spreadsheet sheets, internal contacts, raw exports, internal URLs, financial/contract data, audit controls, employee records, and implementation formulas are separately classified. A visible spreadsheet sheet is not automatically normal-user content.

## 5. Logical Information Model

```text
SourceDocument ──< SourceRevision ──< SourceLocation
                                      │
                                      └──< ClaimSourceLink >── KnowledgeClaim
                                                               │
KnowledgeItem ──< KnowledgeVersion ──< KnowledgeClaim             │
       │                 │                                       │
       ├── typed content │                                       ├── ConflictMember
       ├── Scope links   ├──< ContentApproval                    │
       ├── Topic links   ├──< KnowledgeRelation                   │
       ├── Category links└──< AIOutputSource                      │
       └── Tag links                                             │

KnowledgeVersion ──< Formula ──< FormulaParameter
                 ├──< Calculation ──< CalculationValue
                 ├──< Procedure ──< ProcedureStep
                 ├──< WorkedExample
                 ├──< Scenario
                 ├──< FAQ
                 ├──< Concept
                 ├──< Definition
                 └──< KnowledgeArticle

QuestionBank ──< Question ──< QuestionVersion ──< QuestionOption
                                             ├──< AnswerRubric
                                             ├──< QuestionSourceLink
                                             └──< QuestionApproval
Quiz ──< QuizVersion ──< QuizItem >── QuestionVersion
User ──< QuizAttempt ──< QuizResponse
User ──< UserProgress
```

The arrows mean “one record has many related records.” The detailed table and field definitions are intentionally separated into the schema documents so that this architecture remains a system map rather than an implementation specification.

## 6. Content Layers

| Layer | What it contains | Searchable by normal users? | Approval requirement |
|---|---|---:|---|
| Source evidence | Original file metadata, extracted text/formulas/values, locations, fingerprints | No direct raw search by default | Source registration and extraction validation. |
| Curated knowledge | Articles, concepts, definitions, procedures, formula specifications, examples, scenarios, FAQs | Yes when approved and in scope | WFM SME; additional owners for financial, legal, or restricted content. |
| Derived calculation | Reusable calculation templates and validated example runs | Yes only when calculator/formula is approved | WFM SME plus domain owner where applicable. |
| Question bank | Curated or generated questions and answer keys | Through quizzes or learning views | Question reviewer; source trace required. |
| Assessment | Quiz versions, item selection, scoring, attempts, progress | User-specific | Quiz owner and question approval. |
| Operational/admin | Raw history, exports, dashboards, hidden sheets, contacts, audit administration | No, unless role-scoped | Admin/data owner and explicit policy. |
| AI output | Runtime answers, explanations, generated questions, citations | Only the user’s authorized response | Evidence policy check plus response logging. |

## 7. Authority, Lifecycle, and Approval

### 7.1 Authority classes

Use a controlled enum, not free text:

| Code | Meaning |
|---|---|
| `GLOBAL_STANDARD` | Organization-wide procedure or approved global WFM standard. |
| `ACCOUNT_RULE` | Account/client/contract-specific approved rule. |
| `LOCAL_OPERATING_MODEL` | Site, country, LOB, language, channel, or team practice. |
| `DERIVED_MODEL` | Calculation or transformation derived from one or more sources. |
| `ILLUSTRATIVE_EXAMPLE` | Worked example or synthetic teaching case. |
| `RAW_OPERATIONAL` | Exported or historical operational data. |
| `DRAFT` | Not approved for operational reliance. |
| `HISTORICAL` | Retained for evidence, not current guidance. |
| `ADMINISTRATIVE` | Contacts, access paths, audit controls, or implementation details. |

### 7.2 Lifecycle states

`INGESTED`, `EXTRACTED`, `DRAFT`, `IN_REVIEW`, `APPROVED`, `APPROVED_WITH_SCOPE`, `REJECTED`, `QUARANTINED`, `SUPERSEDED`, `RETIRED`.

`APPROVED_WITH_SCOPE` is important: a definition can be approved for one account or local model without becoming global policy.

### 7.3 Approval gates

1. Source document is registered and fingerprinted.
2. Extraction is validated, including sheet/page/range location.
3. Curator creates a knowledge version and atomic claims.
4. Required reviewers are identified from content type, authority, sensitivity, and scope.
5. Approval decisions are recorded independently of the content author.
6. Only approved content versions are eligible for normal retrieval or generation.
7. Any superseding version preserves the old version and its approval history.

### 7.4 Suggested reviewer matrix

| Content | Minimum reviewer |
|---|---|
| Global terminology/process | WFM CoE or global WFM owner |
| Local/account formulas | WFM owner for the account plus formula reviewer |
| Contract/billing/GM | WFM owner plus Financial Controlling/contract owner |
| Scheduling/vacation/legal rules | WFM owner plus local HR/legal owner where applicable |
| Raw operational data | Data owner and privacy/security owner |
| Questions/quizzes | WFM learning owner or designated question reviewer |
| Restricted/admin content | Data/security owner and authorized process owner |

## 8. Scope and Visibility Model

Scope is explicit and composable. A knowledge version may be global, account-specific, site-specific, LOB-specific, language-specific, channel-specific, contract-specific, role-specific, or time-bounded. Use `Scope` and junction tables rather than encoding scope into titles.

### Visibility policies

| Policy | Examples |
|---|---|
| `NORMAL_USER` | Approved definitions, concepts, basic procedures, public-to-company WFM learning, sanitized examples. |
| `WFM_PRACTITIONER` | Formula specifications, staffing logic, RTM actions, planning scenarios, approved local overrides. |
| `WFM_ADMIN` | Source lineage, extraction warnings, dashboard architecture, hidden-sheet interpretation, formula diagnostics. |
| `FINANCE_CONTRACT` | Billing models, rate-sensitive GM, commercial assumptions. |
| `HR_LEGAL` | Vacation/legal constraints, local labor rules, employee-impacting policies. |
| `DATA_PRIVILEGED` | Raw history, attendance, schedule, trainee, contact, and row-level operational data. |
| `AUDIT_ADMIN` | Audit grid evidence, scoring, restricted contacts, internal control metadata. |

The UI may show a friendly category while the authorization layer enforces the actual visibility policy. Source filenames and paths may be stored for traceability but redacted from ordinary user-facing citations where policy requires it.

## 9. Traceability Contract

### 9.1 Minimum trace for a knowledge item

Every approved `KnowledgeVersion` must have:

- at least one `KnowledgeClaim` for answerable content;
- at least one `ProvenanceLink` or claim-level source link;
- exact source location: PDF page/section, Markdown heading/line, or workbook sheet/cell/range;
- source revision fingerprint;
- authority, scope, effective dates, and approval state;
- transformation note if the item is derived rather than copied.

### 9.2 Minimum trace for an AI answer

Every `AIOutput` of type `ANSWER` must have:

- request/response ID;
- user and authorization context;
- generation timestamp and model/prompt policy version;
- one or more `AIOutputSource` links to approved `KnowledgeVersion` records;
- claim IDs when the answer makes multiple factual assertions;
- source locations for citations or internal verification;
- refusal/uncertainty marker when evidence is incomplete or conflicted.

### 9.3 Minimum trace for an AI-generated question

Every generated question must record:

- generation run and prompt-template version;
- approved input knowledge versions and claims;
- source locations inherited from those claims;
- question version, answer key/rubric, and reviewer approval;
- any conflict or scope warning;
- whether the question is released, review-only, or rejected.

## 10. Conflict Handling

Conflicting claims are stored in `ConflictSet`, with each statement linked to its source and scope. The system must not choose one merely because it is newer, appears in a visible sheet, or is easier to parse.

When a conflict is unresolved:

- both statements remain available to authorized reviewers;
- normal-user retrieval excludes a single definitive answer or labels it explicitly as unresolved;
- a generated question with one correct answer is blocked unless the conflict is scoped or approved;
- a calculator refuses to use the conflicting parameter without an explicit scope/assumption selection.

When a conflict is resolved, the decision records the selected scope, rationale, approver, effective date, and the non-selected statements. Resolution never deletes evidence.

Known first-class conflicts from the audit include the 40-hour global FTE convention versus local 38+2 and 40/6 patterns; NHT and break treatment; actual/forecast/projection semantics; shrinkage categories; global versus local staffing ratios; and account-specific versus global formula interpretation.

## 11. Source-Ingestion Boundaries

### Curate

- PDF terminology, formulas, processes, examples, governance, and role guidance.
- Definition-table rows after exact-duplicate consolidation.
- Validated formula families from requirement/staffing/capacity sheets.
- Sanitized worked examples with explicit local/illustrative labels.

### Catalog but restrict

- Raw history, EPS exports, PBI transformations, dashboard backing data, named ranges, hidden sheets, external links, training rows, and employee-level data.
- Contacts, internal URLs, audit administration, financial rates, and contract-specific values.

### Quarantine pending review

- Rows or formulas with `#REF!`, `#N/A`, `#VALUE!`, missing external links, or ambiguous scope.
- The image-based audit KPI table until the exact wording is transcribed and reviewed.
- Draft prototype assumptions that are not explicitly approved.

## 12. Retrieval and Answer Behavior

The future retrieval layer should filter in this order:

1. User authorization and role.
2. Scope/account/site/LOB/language/channel.
3. Content lifecycle and approval state.
4. Effective date and supersession.
5. Authority and confidence.
6. Conflict status.
7. Topic/category/tag relevance.
8. Source traceability completeness.

Answer composition should distinguish:

- **Policy:** approved global or scoped rule.
- **Definition:** approved term or metric meaning.
- **Calculation:** formula plus assumptions and intermediate values.
- **Example:** illustrative values, clearly labeled.
- **Local practice:** scoped operational model.
- **Conflict:** competing approved statements or unresolved source issue.
- **Data warning:** stale, broken, incomplete, or non-recalculated source.

## 13. Governance and Auditability

All create, edit, approve, reject, supersede, retire, scope-change, permission-change, generation, and answer-citation events write to an append-only `AuditLog`. The log must support before/after references without storing more sensitive raw content than needed.

The source and content models should support audit questions such as:

- Which approved source records support this answer?
- Which version was active when the answer was generated?
- Who approved this formula and for what scope?
- Which questions were generated from a source later superseded?
- Which normal users could have seen a restricted record?
- Which unresolved conflicts are blocking calculator or quiz release?

## 14. Recommended Initial Release Boundaries

### Release 1: safe learning foundation

- Global terminology, hourly-breakdown concepts, core definitions, high-level procedures, approved formulas, sanitized examples, and basic FAQs.
- Source references visible as internal citation labels with page/sheet/range metadata filtered by permission.
- No raw operational data and no live account results.

### Release 2: controlled WFM practitioner support

- Requirement/capacity calculators with explicit assumption profiles.
- Local/account scope, staffing/training scenarios, RTM action matrices, scheduling metrics, and approved question bank.
- Human-reviewed local overrides and conflict-aware answers.

### Release 3: governed operational learning and analytics

- Curated account scenarios, role-based quizzes, progress reporting, and approved aggregated operational examples.
- Restricted admin/data catalog and formula diagnostics.

## 15. Document Map

| Document | Responsibility |
|---|---|
| `ARCHITECTURE.md` | System-level information architecture, lifecycle, traceability, access, and boundaries. |
| `KNOWLEDGE_SCHEMA.md` | Normalized knowledge, source, provenance, taxonomy-link, approval, conflict, AI-output, and audit entities. |
| `QUESTION_SCHEMA.md` | Question bank, question versions, answer keys, quiz versions/items, users, attempts, progress, and question trace. |
| `TAXONOMY.md` | Validated WFM topic hierarchy, category/tag model, aliases, relationship rules, and coverage decisions. |

## 16. Decision Gate Before Implementation

Implementation should not begin until the project owner approves:

1. source authority and access matrix;
2. canonical Definitions record set;
3. global-versus-local metric and FTE conventions;
4. handling of broken/external workbook references;
5. audit KPI transcription policy;
6. user roles and restricted-content rules;
7. formula test cases and expected results;
8. question-review and AI-output evidence policy.
