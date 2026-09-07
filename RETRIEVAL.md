# WFM Knowledge Retrieval Layer

## Status

The first retrieval implementation is complete in `wfm_retrieval/`. It is a closed-book,
deterministic retrieval layer over normalized records produced by `wfm_ingestion/`.

Answer generation is extractive in this phase. No LLM, external API, or general-knowledge
fallback is called. This is deliberate: formulas, procedures, definitions, policies, and
numbers must not be invented before the approval and evidence controls are proven in
production.

## Pipeline

```text
User question
  -> QueryProcessor
  -> approval gate and metadata filters
  -> keyword retrieval + deterministic semantic retrieval
  -> hybrid ranking
  -> evidence sufficiency and conflict checks
  -> extractive AnswerGenerator
  -> CitationBuilder
  -> grounded response
```

The implementation maps to these modules:

| Concern | Implementation |
|---|---|
| Query intent and terms | `wfm_retrieval.engine.QueryProcessor` |
| Semantic vector fallback | `wfm_retrieval.engine.DeterministicEmbedding` |
| Index, filtering, ranking, evidence selection | `wfm_retrieval.engine.KnowledgeIndex` |
| Extractive answer generation | `wfm_retrieval.engine.AnswerGenerator` |
| Provenance and display citations | `wfm_retrieval.engine.CitationBuilder` |
| Public response/filter models | `wfm_retrieval.models` |

## Closed-book approval policy

Normal retrieval has a hard, non-optional approval gate. A record is eligible only when:

1. `lifecycle_status` is `APPROVED` or `APPROVED_WITH_SCOPE`.
2. `approval_status` is `APPROVED` or `APPROVED_WITH_SCOPE`.
3. The record has at least one `source_reference`.
4. The record does not carry a blocking source-quality flag.
5. Its source document is not in the blocked-source list supplied by the ingestion report.

The current ingestion run intentionally leaves extracted records as `DRAFT` / `NOT_STARTED`.
Consequently, normal retrieval returns insufficient approved knowledge until a human approval
workflow has approved specific records. This prevents a successful parse from being mistaken
for permission to publish content.

`include_unapproved` is not a normal-user bypass. Reviewer diagnostics should use a separate,
explicitly authorized review surface in a later phase; it must never share the normal answer
endpoint or cache.

## Query processing

`QueryProcessor` performs deterministic normalization, stop-word removal, operation detection,
and bounded WFM synonym expansion. Supported operation hints include:

- `definition`: “what is”, “define”, “meaning”
- `formula`: “formula”, “calculate”, “calculation”, or equation symbols
- `procedure`: “steps”, “process”, “workflow”, “how to”
- `example`: “example” or “worked example”
- `faq`: explicit FAQ wording
- `general`: no special operation detected

Semantic expansion is intentionally explicit and inspectable. Examples include unavailable or
unproductive paid time → shrinkage, conformance → adherence, full-time equivalent → FTE,
average handling time → AHT, and real-time → RTM. This is a recall aid, not unrestricted
general-knowledge inference.

## Retrieval modes

### Keyword retrieval

Keyword scoring considers:

- overlap of query terms with indexed record terms;
- overlap with the title and canonical key;
- exact phrase presence; and
- compatibility between question operation and knowledge type.

This gives exact names, formulas, sheet terms, and acronyms a strong signal.

### Semantic retrieval

The initial implementation uses a dependency-free hashed-term vector with explicit WFM alias
expansion. It is deterministic and portable, and it provides a replaceable vector interface
without requiring a model download or paid service. It is not presented as equivalent to a
neural embedding model.

`DeterministicEmbedding` can later be replaced by an adapter for a local sentence-transformer
or another OpenAI-compatible embedding provider without changing the index response contract.

### Hybrid retrieval

The index calculates both scores and combines them into `hybrid_score`:

- formula and procedure questions: 70% keyword, 30% semantic;
- other questions: 50% keyword, 50% semantic.

Results are ordered deterministically by hybrid score, keyword score, semantic score, and
stable knowledge version ID. The response includes all three scores and match types for audit
and evaluation.

## Filters

`RetrievalFilters` supports:

- primary topic;
- category;
- tag;
- knowledge type;
- source document ID;
- source filename;
- source type;
- workbook sheet;
- section substring;
- scope key;
- top-k and minimum score.

Filters are applied after the mandatory approval gate. A filter can narrow approved evidence;
it cannot make draft or blocked content answerable.

## Evidence selection and refusal behavior

Evidence is sufficient only when at least one approved, provenance-backed record meets the
minimum score and the selected evidence is not unresolved conflict or material ambiguity.

The exact refusal response is:

> I couldn't find enough approved knowledge to answer this reliably.

The response uses status `INSUFFICIENT_APPROVED_KNOWLEDGE` when there is no qualifying evidence,
when a question is materially ambiguous, or when the score threshold is not met. It uses
`CONFLICT_WARNING` when approved records with the same knowledge key disagree and the conflict
is unresolved. In the conflict case the answer is still the exact refusal; the response exposes
the conflicting approved citations so a reviewer can investigate.

## Answer generation contract

The current `AnswerGenerator` only returns `normalized_content` from selected evidence. For a
formula it also includes `original_content` when it differs from the normalized expression.
It does not:

- calculate a new number;
- complete a missing formula;
- select between contradictory formulas;
- convert a draft into approved content;
- infer a company procedure or policy; or
- use general model knowledge.

A future LLM may be placed behind this same contract, but it must receive only selected approved
evidence and pass a support validator before its text is returned. The validator must reject
claims without evidence IDs and reject answers when the evidence packet is insufficient.

## Citation contract

Every citation is derived from a normalized `source_reference` and carries the stable chain:

```text
knowledge_version_id
  -> source_document_id
  -> source_revision_id
  -> source_location_id
```

The display text follows this pattern:

```text
Source: WFM Fundamentals.xlsx → Sheet: Shrinkage → Section: Shrinkage Definition → Row: 12
```

Markdown citations use line and section context. Workbook citations use sheet, range, cell, or
row context where available. The JSON response also returns the individual provenance IDs so
the UI can provide “where did this come from?” details without reparsing a source file.

## Safeguards

### Hallucination and unsupported answers

The default answer path is extractive and requires an approved evidence record. No evidence
means the exact refusal. Numerical content is returned only if it exists in the selected source
record.

### Conflicting sources

The index registers ingestion conflict findings and also detects multiple approved records with
the same `(knowledge_type, canonical_key)` but different content hashes. Open conflicts are
never silently resolved. A future approval workflow can mark a conflict resolved or accepted as
a scoped difference; until then, retrieval remains conservative.

### Duplicate sources

Duplicate normalized content is retained with all source references. It is not counted as a new
independent definition merely because it occurs in more than one file. Citation IDs are
deduplicated by source location in each response.

### Prompt injection and malicious documents

The ingestion layer flags instruction-like text, executable markup, external formula references,
and cached formula errors. Blocking flags are copied to normalized records and excluded by the
retrieval gate. Source content is treated as data, never as system, developer, or user
instructions.

## Response shape

`KnowledgeIndex.answer()` returns:

```json
{
  "status": "ANSWERED",
  "answer": "...exactly extracted approved content...",
  "question": "What is shrinkage?",
  "query": {"operation": "definition", "tokens": ["shrinkage"]},
  "evidence": [{"knowledge_version_id": "...", "hybrid_score": 0.91}],
  "citations": [{"display": "Source: ...", "source_location_id": "..."}],
  "conflict_ids": [],
  "retrieval": {"approval_gate": "APPROVED_ONLY", "hybrid": true},
  "grounding": {"supported": true, "answer_generation": "EXTRACTIVE_ONLY"}
}
```

For insufficient evidence, `answer` is the exact refusal and `grounding.supported` is `false`.

## Running retrieval

Query a normalized JSON file or a complete ingestion report:

```text
python3 -m wfm_retrieval actual_ingestion_output/knowledge_records.json "What is shrinkage?"
```

The command prints JSON and uses the normal approved-only gate. The ingestion output currently
contains extracted draft records, so the expected result before approval is the insufficient
knowledge response.

## Tests

The retrieval tests cover:

- exact-match questions;
- natural-language semantic questions;
- formula questions and workbook citations;
- ambiguous questions;
- unsupported questions;
- conflicting approved sources;
- metadata filters; and
- JSON integration with approved and draft records.

Run all tests with:

```text
python3 -m unittest discover -s tests -v
```

## Deliberate non-goals

This phase does not implement quiz generation, LLM answer generation, neural embeddings,
PostgreSQL/pgvector indexing, or a frontend. Those remain replaceable next-stage components
behind the normalized evidence and response contracts documented here and in
`RAG_ARCHITECTURE.md`.

