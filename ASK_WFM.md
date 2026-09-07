# Ask WFM

## Purpose

Ask WFM is the employee-facing conversational interface for the approved internal WFM
knowledge base. It answers from `wfm_retrieval.KnowledgeIndex` and does not perform generic
internet search.

The interface returns:

- a direct grounded answer;
- an explanation where a comparison or formula needs context;
- an approved formula and deterministic calculation steps when applicable;
- source citations with workbook/sheet/range or Markdown section/line context;
- related approved knowledge; and
- deterministic related-question suggestions.

If evidence is not sufficient, the exact response is:

> I couldn't find enough approved WFM knowledge to answer this reliably.

## Components

| Component | File | Responsibility |
|---|---|---|
| Application | `wfm_ask/app.py` | Loads the normalized index and wires the service/store |
| Ask service | `wfm_ask/service.py` | Retrieval, grounding, citations, related content, response composition |
| Calculations | `wfm_ask/calculations.py` | Validated deterministic calculations linked to approved formula records |
| Conversation state | `wfm_ask/store.py` | SQLite conversations and messages |
| Question bank | `wfm_questions/` | Versioned question authoring, source linking, review workflow, and audit history |
| Question generation | `wfm_questions/generation.py` | Approved-source-only draft generation and deterministic calculation verification |
| Quiz engine | `wfm_quiz/` | Approved question selection, protected attempts, scoring, results, and progress |
| HTTP API and server | `wfm_ask/server.py` | JSON endpoints, static-file serving, request limits, security headers |
| Browser UI | `wfm_ask/static/` | Responsive Ask WFM chat and Question Bank management interfaces |

## Run locally

From the project directory:

```text
python3 -m wfm_ask --knowledge-json actual_ingestion_output/knowledge_records.json --database ask_wfm.sqlite3
```

Then open `http://127.0.0.1:8080/`.

Environment variables may be used instead:

- `WFM_KNOWLEDGE_JSON`: normalized knowledge JSON or a complete ingestion report;
- `WFM_ASK_DB`: SQLite conversation database path.

The default source is `actual_ingestion_output/knowledge_records.json` and the default database
is `ask_wfm.sqlite3` in the working directory.

## API

### `GET /api/health`

Returns service readiness, approval mode, and indexed record count. It does not expose source
paths or source content.

### `POST /api/ask`

Request:

```json
{
  "question": "What is shrinkage?",
  "conversation_id": "optional-existing-id",
  "inputs": {
    "workload": 1000,
    "aht_seconds": 300,
    "interval_minutes": 60,
    "shrinkage_percent": 30
  },
  "filters": {
    "topics": ["capacity-planning"]
  }
}
```

`inputs` is optional. Natural-language numeric values are extracted for supported calculations;
explicit inputs are preferred for client integrations. Filters narrow approved retrieval and
cannot bypass the approval gate.

Response shape:

```json
{
  "status": "ANSWERED",
  "answer": "...",
  "explanation": "...",
  "formula": null,
  "calculation": null,
  "citations": [],
  "related_knowledge": [],
  "related_questions": [],
  "conversation_id": "conv_...",
  "message_id": "msg_...",
  "grounded": true,
  "retrieval": {
    "approval_gate": "APPROVED_ONLY",
    "hybrid": true
  }
}
```

### `GET /api/conversations/{conversation_id}`

Returns the bounded conversation history persisted in SQLite. The API stores the user question
and assistant response, not unrestricted source files or model prompts.

## Calculation safety

The calculation engine never decides a formula from general knowledge. It runs only when:

1. retrieval selects an approved `FORMULA` or `CALCULATION` record;
2. that record declares a supported `calculation_key`; and
3. all required numeric inputs are present and valid.

Current deterministic calculation keys are:

- `fte_with_shrinkage`: workload, AHT minutes, interval minutes, and shrinkage rate;
- `shrinkage_adjustment`: net FTE and shrinkage rate; and
- `coverage_rate`: capacity and requirement.

The formula record remains the authority for the user-visible formula and citation. The code
performs only the arithmetic associated with that explicitly approved calculation key. Missing
inputs result in `INPUTS_REQUIRED`; invalid values result in `INVALID_INPUTS`; no value is
guessed.

Example calculation response:

```text
Workload minutes = 1000 × 5 = 5000
Base FTE = 5000 ÷ 60 = 83.3333
Adjusted FTE = 83.3333 ÷ (1 − 0.3) = 119.0476
```

## Grounding and citations

The service first retrieves approved evidence. It then composes an extractive response from the
selected normalized content and attaches citations generated from the source reference chain.
The browser displays the source filename and precise section, line, sheet, cell, range, or row
context where available.

Draft, unapproved, blocked, prompt-injection-flagged, unsafe-markup, external-reference, and
cached-formula-error records cannot reach a normal answer. Conflicting approved evidence returns
the refusal answer with conflict citations for review rather than a silently merged answer.

## Conversation behavior

Conversation state is stored for continuity and UI history. Retrieval remains evidence-driven for
each question; prior messages are not silently treated as knowledge or appended as facts. This
prevents an earlier unsupported statement from becoming evidence for a later answer.

## Deployment boundary

The included server is a portable standard-library HTTP server for self-hosting and local use.
For an internet-facing deployment, put it behind a TLS reverse proxy, authentication, request
logging, and a process supervisor. The application core can be mounted behind FastAPI later
without changing the retrieval, calculation, provenance, or response contracts.

The current implementation deliberately has no authentication dependency. Authentication should
be added at the reverse proxy or API boundary before exposing the service outside the trusted
internal network.

## Question Bank

The management interface is available at `/questions`. It supports versioned question authoring,
search and filters, source selection, preview, submission, approval, rejection, archiving, and
review audit history. See `QUESTION_BANK.md` for the question model, API routes, transition rules,
source-approval gate, and AI-assisted generation safeguards. Generation is available from the
same screen and creates drafts only. The learner quiz is available at `/quiz`; see
`QUIZ_ENGINE.md` for server-side scoring and attempt security.

## Actual corpus behavior

The actual ingestion corpus is indexed by the default configuration, but its extracted records
are still `DRAFT` / `NOT_STARTED`. Therefore the running interface correctly returns the
insufficient-approved-knowledge response until human approval is performed. This is a safety
state, not a UI or retrieval failure.
