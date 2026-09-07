# Ask WFM Subsystem Audit

**Date:** 2026-09-06  
**Auditor:** Antigravity AI Engineering Pair  
**Phase:** Grounded Ask WFM Intelligence  

---

## 1. Overview and Architecture Summary

The **Ask WFM** subsystem provides question answering against an ingested and curated workforce management knowledge repository. It operates under strict enterprise governance:
1. **Mandatory Approval Gate:** Only records with `approval_status in {"APPROVED", "APPROVED_WITH_SCOPE"}` are eligible for retrieval and synthesis. Unapproved (DRAFT, IN_REVIEW, REJECTED, ARCHIVED) records are strictly excluded.
2. **Zero-LLM Extractive Baseline:** The current answer generation is purely extractive, concatenating normalized text statements and formula snippets directly from approved records.
3. **Deterministic Calculation Decoupling:** Calculations are decoupled from language generation; an engine executes deterministic math rather than allowing language models to perform arithmetic.

---

## 2. Component Inventory

| Component | File Path | Core Role |
| :--- | :--- | :--- |
| **HTTP API Server** | `wfm_ask/server.py` | Exposes REST endpoints (`POST /api/ask`, `GET /api/conversations/<id>`), handles session authentication, RBAC authorization, and CSRF protection. |
| **Application Facade** | `wfm_ask/app.py` | Dispatches requests to underlying domain services (`AskWfmService`, `QuestionBankService`, `QuizService`, `KnowledgeCurationService`, `AuthService`). |
| **Ask WFM Service** | `wfm_ask/service.py` | Orchestrates query retrieval, calculations, extractive answer generation, citation compilation, conversation persistence, and response modeling. |
| **Hybrid Knowledge Index** | `wfm_retrieval/engine.py` | Enforces closed-book retrieval, tokenization, synonym alias expansion, BM25-style keyword scoring, cosine-style deterministic semantic scoring, and candidate filtering. |
| **Answer Generator (Extractive)** | `wfm_retrieval/engine.py` | Concatenates normalized content from approved retrieval results. Contains zero generative LLM calls. |
| **Citation Builder** | `wfm_retrieval/engine.py` | Resolves provenance locators (`sheet_name`, `cell_reference`, `range_reference`, `section_path`, `line_start`, `line_end`) into user-facing audit trails. |
| **Legacy Calculation Adapter** | `wfm_ask/calculations.py` | Regex-based input extraction for 3 basic calculations (`fte_with_shrinkage`, `shrinkage_adjustment`, `coverage_rate`). |
| **Deterministic Calculation Engine** | `wfm_calculations/` | Enterprise calculation suite across 9 core modules (shrinkage, staffing, workload, occupancy, Erlang C, adherence, scheduling, waterfall, finance). |
| **Conversation Store** | `wfm_ask/store.py` | SQLite persistence for conversation threads and message history. |
| **Frontend UI** | `wfm_ask/static/app.js` & `index.html` | Chat UI rendering answers, calculation cards, citations, related knowledge, and related questions. |

---

## 3. End-to-End Request & Execution Flow

### Current Request Pipeline:
```
1. Client HTTP POST /api/ask
   ├─ Request Body: { question: str, conversation_id?: str, inputs?: dict, filters?: dict }
   └─ Security Gate: Session verification, Role verification (LEARNER, PRACTITIONER, ADMIN), CSRF validation

2. AskWfmHttpServer.do_POST()
   └─ Dispatches to AskWfmApplication.ask(payload)

3. AskWfmService.ask(request)
   ├─ 3.1 Session / Threading: Store appends user message to ConversationStore.
   ├─ 3.2 Closed-Book Retrieval: KnowledgeIndex.retrieve(question, filters)
   │     ├─ Tokenizes & expands aliases (e.g. "unproductive" -> "shrinkage").
   │     ├─ Filters candidate pool: status in {"APPROVED", "APPROVED_WITH_SCOPE"}.
   │     ├─ Computes hybrid keyword + deterministic semantic scores.
   │     ├─ Filters by score threshold (min_score: 0.30).
   │     ├─ Detects conflicts & ambiguity.
   │     └─ Returns EvidencePacket(status, results, reason).
   │
   ├─ 3.3 Sufficiency Check:
   │     If packet.status != "ANSWERED" (e.g. INSUFFICIENT_APPROVED_KNOWLEDGE or CONFLICT_WARNING):
   │       Returns AskResponse(status, answer=INSUFFICIENT_APPROVED_KNOWLEDGE, citations).
   │
   ├─ 3.4 Calculation Branching:
   │     If CalculationEngine.is_calculation_question(question):
   │       - Finds approved formula record in retrieved results.
   │       - Extracts inputs from question text and supplied inputs dictionary.
   │       - Executes deterministic calculation.
   │       - Builds calculation response with formula, inputs, outputs, and steps.
   │
   ├─ 3.5 General Answer Generation:
   │     - AnswerGenerator.generate(packet) concatenates normalized text of results.
   │     - CitationBuilder.build() compiles provenance citations.
   │     - Assembles related knowledge and related follow-up questions.
   │
   └─ 3.6 Persistence & Output:
         - Appends assistant response to ConversationStore.
         - Returns AskResponse JSON dictionary to client.
```

---

## 4. Citation and Provenance Formation

Provenance tracking is an essential strength of the existing architecture:
- Every ingested record retains its `source_references` array with:
  - `source_document_id`, `source_revision_id`, `source_location_id`
  - `source_file`, `source_type` (`XLSX`, `MD`, `PDF`)
  - `locator`:
    - Excel: `sheet_name`, `cell_reference`, `range_reference`, `row_number`
    - Markdown: `section_path`, `line_start`, `line_end`
- `CitationBuilder.build(result)`:
  - Generates a deterministic `citation_id` via `stable_id("citation", knowledge_version_id, location_id)`.
  - Emits human-readable display string, e.g.:
    - `Source: Global WFM Standards Procedure v24.0.0.xlsx → Sheet: Shrinkage Standards → Cell: C14`
    - `Source: wfm-reference-24.md → Section: Erlang C Staffing → Lines: 120-145`

---

## 5. Current Failure Modes and Limitations

1. **No Natural-Language Synthesis:**
   - The extractive `AnswerGenerator` merely concatenates raw database strings. When multiple records are retrieved (e.g. a definition + an operational rule + an exception), the answer is disjointed rather than coherent.
2. **Fragile Calculation Question Detection & Parsing in `wfm_ask/calculations.py`:**
   - The legacy `CalculationEngine` in `wfm_ask` uses simple string regexes to detect questions and parse parameters. It only recognizes 3 calculation keys (`fte_with_shrinkage`, `shrinkage_adjustment`, `coverage_rate`), ignoring the broader 9 modules in `wfm_calculations`.
3. **Lack of Structured Synthesis Contract:**
   - The existing response structure lacks key points, explicit grounding confidence, grounding verification status, and structured intermediate calculation artifacts.
4. **Vulnerability to Injection in Ingested Content (if unconstrained LLM were added):**
   - Untrusted or hostile text embedded in ingested sources could act as prompt injections if passed directly into an LLM prompt without strict framing (treating source text strictly as passive data).

---

## 6. Extension Points for Grounded LLM Intelligence

To add grounded LLM intelligence without compromising deterministic guarantees:

1. **Evidence Packet Preparation (`wfm_ask/ai_evidence.py`):**
   - Transform `EvidencePacket` into a structured, sanitized data representation.
   - Strictly include only approved records.
   - Enforce document encapsulation delimiters (`<evidence id="...">...</evidence>`) to neutralize prompt injections.

2. **LLM Provider Abstraction (`wfm_ask/ai_providers.py`):**
   - Abstract `LLMProvider` with standard completion interface:
     - `NoOpProvider` (extractive fallback when `WFM_LLM_PROVIDER=none` or unconfigured)
     - `OllamaProvider` (local Ollama REST API `/api/generate` or `/api/chat`)
     - `OpenAICompatibleProvider` (OpenAI, vLLM, LiteLLM `/v1/chat/completions`)
   - Configurable via standard environment variables with zero mandatory external dependencies.

3. **Grounded Synthesis & Server-Side Validation (`wfm_ask/ai_synthesizer.py`):**
   - System prompt enforcing strict grounding, rejection of unsupported questions, and instruction-defense.
   - Server-side validation of LLM output:
     - Verify returned citations exist in the retrieved evidence packet.
     - Validate JSON schema (`answer`, `key_points`, `citations`, `confidence`, `grounding_status`).
     - Compare numerical claims against deterministic calculation engine outputs.
     - Gracefully fall back to extractive generation if validation fails or LLM is unreachable.

4. **Three Answer Modes (`AskResponse.mode`):**
   - `EXTRACTIVE`: Deterministic extraction (current behavior, baseline).
   - `GROUNDED_LLM`: Extractive retrieval + grounded LLM synthesis.
   - `DETERMINISTIC_CALCULATION`: Calculation engine math + grounded LLM explanation.

5. **Calculation Engine Upgrade in Service:**
   - Bridge `wfm_ask/service.py` to the full `wfm_calculations/` engine so any of the 9 calculation categories can be deterministically calculated and explained.

---

## 7. Audit Conclusion & Readiness

The foundation is rock-solid:
- Retrieval approval filtering is clean and non-bypassable.
- Citation provenance coordinates are fully intact and available.
- Deterministic calculation math is verified and complete.
- We can seamlessly attach the grounded AI synthesis layer without breaking existing contracts or tests.
