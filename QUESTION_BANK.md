# WFM Question Bank

The question bank is the authoring and review layer for WFM assessment content. Question generation operates as an isolated draft-only pipeline (`wfm_questions/generation.py`), requiring human review and approval before any generated item can enter active use.

## Implemented scope

- Multiple-choice, true/false, scenario, calculation, and short-answer questions.
- SQLite persistence shared with the Ask WFM conversation store.
- Versioned question items: each edit creates a new draft version rather than mutating an approved version.
- Source references linked to an exact normalized knowledge version and source location.
- Search and filters for management users.
- Public approved-only question listing and detail retrieval.
- Review audit events for all status changes.
- Source validation before approval.
- Closed-book draft generation from approved, non-privileged knowledge only.
- Deterministic calculation-question generation and programmatic verification.

## Question record

Each version stores:

| Field | Meaning |
| --- | --- |
| `question_id` | Stable identity of the question across versions. |
| `question_version_id` | Identity of one immutable authoring version. |
| `version_number` | Monotonic version number per question. |
| `question_type` | `MULTIPLE_CHOICE`, `TRUE_FALSE`, `SCENARIO`, `CALCULATION`, or `SHORT_ANSWER`. |
| `question_text` | The employee-facing prompt. |
| `topic`, `subtopic` | Taxonomy classification. |
| `difficulty` | `BEGINNER`, `INTERMEDIATE`, `ADVANCED`, or `EXPERT`. |
| `correct_answer` | JSON value so boolean and text answers are supported. |
| `distractors` | JSON array for multiple-choice options. |
| `explanation` | Explanation shown with the answer or review preview. |
| `tags` | JSON array of searchable labels. |
| `status` | Workflow status. |
| `created_by` | Author identity supplied by the authoring client. |
| `reviewed_by`, `review_timestamp`, `review_comment` | Review metadata. |
| `source_references` | One or more canonical provenance links. |
| `generation_metadata` | Provider, source IDs, and calculation verification data for generated drafts. |

## Validation

- All question types require question text, topic, subtopic, difficulty, correct answer, explanation, and author.
- Multiple-choice questions require at least two distinct distractors, and the correct answer cannot duplicate a distractor.
- True/false questions accept only `true` or `false` and cannot have distractors.
- Tags and distractors are normalized, deduplicated, and bounded.
- A source link must identify an existing `knowledge_version_id` and a `source_location_id` that belongs to that knowledge record.
- If optional document or revision IDs are supplied, they must match the canonical provenance.
- Approval requires at least one valid source link and requires the linked knowledge record to be approved in both lifecycle and approval status.
- Approval therefore cannot be achieved by linking to a draft, an unreviewed record, or a made-up location ID.
- Generated questions are always written with `DRAFT` status, regardless of any requested status value.
- Generated calculation questions must carry `VERIFIED` metadata and reproduce the expected result through the deterministic calculation engine.

Draft authoring may begin without a source link, but that version cannot pass approval until a valid source is added. The current UI adds the source link when creating a version; this preserves the original draft and creates an auditable correction.

## Workflow

```text
DRAFT ──submit──> IN_REVIEW ──approve──> APPROVED ──archive──> ARCHIVED
  ▲                  │  │  │
  │                  │  │  └──────────> ARCHIVED
  │                  │  └─reject──────> REJECTED ──edit──> DRAFT
  └──────────────────┘
```

Allowed transitions are enforced in the service layer. A question version is never silently promoted by changing a request field.

Only `APPROVED` versions are returned by the normal `/api/questions` endpoints. Management endpoints can inspect all versions. A future authentication layer must protect management endpoints before the service is exposed beyond a trusted local environment.

## API surface

Normal approved-only access:

- `GET /api/questions` — search and filter approved versions.
- `GET /api/questions/{question_id}` — approved versions for one question.

Management access:

- `GET /api/admin/questions` — all versions with `q`, `topic`, `subtopic`, `difficulty`, `question_type`, `status`, `page`, and `page_size` filters.
- `GET /api/admin/questions/{question_id}` — all versions and the current version pointer.
- `GET /api/admin/questions/{question_id}/audit` — status-change audit events.
- `GET /api/admin/knowledge-sources?q=...` — source catalog search for linking.
- `POST /api/admin/questions` — create a new draft question.
- `POST /api/admin/questions/generate` — generate source-grounded draft questions using `topic`, `difficulty`, `question_type`, `number`, and `created_by`.
- `POST /api/admin/questions/{question_id}/versions` — create a new draft version.
- `POST /api/admin/questions/{question_id}/versions/{version_id}/submit` — submit for review.
- `POST /api/admin/questions/{question_id}/versions/{version_id}/review` — approve or reject; approval requires valid approved sources.
- `POST /api/admin/questions/{question_id}/versions/{version_id}/archive` — archive a version.

Generation request example:

```json
{
  "topic": "capacity-planning",
  "difficulty": "INTERMEDIATE",
  "question_type": "CALCULATION",
  "number": 2,
  "created_by": "wfm-author"
}
```

The response includes the created draft versions, exact source references, provider name,
`approval_required: true`, and—when applicable—verified calculation inputs, result, formula, and
steps.

The management UI is available at `/questions`. It is a local management surface only until authentication and authorization are added.

## AI-assisted generation safeguards

The default provider is `deterministic-grounded-v1`. It creates source-backed templates without
calling a general-purpose model. The provider boundary is replaceable, but every future provider
must return through the same validator. The validator requires:

- every source reference to resolve to an approved knowledge version and exact source location;
- the correct answer to be present in the approved source evidence for non-calculation questions;
- every multiple-choice distractor to be supported by the approved source context;
- calculation questions to use an approved supported calculation key, deterministic inputs, and a
  verified result; and
- no privileged, admin-only, blocked, or prompt-injection-flagged source to be selected.

Provider output is treated as untrusted data. A malformed or unsupported candidate fails the entire
generation request before any draft is saved. No generated question can transition directly to
`APPROVED`; it must pass the existing human review workflow.

An optional OpenAI-compatible provider can be selected with `WFM_QUESTION_GENERATION_PROVIDER=api`
and `WFM_QUESTION_LLM_BASE_URL`, `WFM_QUESTION_LLM_MODEL`, plus an optional
`WFM_QUESTION_LLM_API_KEY`. The default remains deterministic and local. The adapter treats source
text as untrusted data and still cannot bypass validation or the human approval workflow.

## Storage

The SQLite schema has four logical areas:

- `question_items`: stable question identity and current version pointer.
- `question_versions`: content and review metadata.
- `question_source_references`: normalized provenance links.
- `question_audit_log`: append-only review events.

Source content is not copied into the question row. The question stores canonical IDs, so displaying a source preview can always resolve to the current normalized knowledge catalog and retain traceability to the original file, workbook sheet, range, section, or line.

## Current corpus behavior

The existing normalized corpus is intentionally not treated as approved automatically. As a result, source search in management mode can find it, while approval will correctly reject a question until the linked knowledge record has passed the knowledge approval workflow.
