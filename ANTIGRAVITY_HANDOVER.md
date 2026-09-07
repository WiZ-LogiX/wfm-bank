# WFM Knowledge Bank & Question Platform
# Antigravity Handover & Architectural Audit Report

**Date:** 2026-09-06  
**Auditor:** Antigravity (Senior WFM Consultant & Software Architect)  
**Workspace:** `/home/wiz/Documents/Codex/2026-09-04/WFM Knowledge Bank`  
**Status:** Discovery & Technical Audit Complete — Implementation Halted Awaiting User Instructions

---

## 1. Executive Summary

This repository contains a working, highly principled prototype of an internal **Workforce Management (WFM) Knowledge Bank and Assessment Platform**. It was developed incrementally with an emphasis on **evidence-first knowledge**, **closed-book retrieval**, **strict auditability**, and **zero invented numbers or policies**.

### Key Highlights
1. **Working Python Codebase**: The core pipeline is implemented across five modular packages (`wfm_ingestion`, `wfm_retrieval`, `wfm_ask`, `wfm_questions`, `wfm_quiz`).
2. **Deterministic & Lightweight**: The current running implementation uses Python 3.12 standard library components (`http.server.ThreadingHTTPServer`, `sqlite3`, `hashlib`, `urllib`) plus `openpyxl` for Excel ingestion. There are no heavy external framework dependencies installed yet (no FastAPI, Next.js, or PyTorch in the running environment).
3. **Comprehensive Ingestion Baseline**: An ingestion run over 74 source files produced **30,085 normalized knowledge records**, 526,517 formula occurrences, and tracked 123 workbook tables in `actual_ingestion_output/`.
4. **All Tests Pass**: 43 out of 43 unit tests run and pass in ~0.74 seconds.
5. **The "Cold-Start Approval Deadlock"**: Ingestion intentionally marks 100% of extracted records as `DRAFT` / `NOT_STARTED`. Because retrieval strictly enforces `APPROVED_ONLY`, the system in its current state will refuse 100% of natural-language queries and cannot generate or take quizzes until an approval/curation workflow is executed.
6. **Architecture vs. Implementation Gap**: `TECHNICAL_ARCHITECTURE.md` and `RAG_ARCHITECTURE.md` specify PostgreSQL, `pgvector`, FastAPI, Next.js, and Docker Compose. However, the existing code is built on SQLite, in-memory JSON, and vanilla HTML/JS. This is not broken—it is a functional stage of incremental development.

---

## 2. Current Architecture & Technologies Used

```text
┌─────────────────────────────────────────────────────────────────────────┐
│                           Client Web Browser                            │
│   • / (Ask WFM Chat)    • /questions (Question Bank)    • /quiz (Learner)│
│                 (Vanilla HTML5, CSS3, ES6 JavaScript)                   │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │ HTTP (JSON / Static Assets)
┌────────────────────────────────────▼────────────────────────────────────┐
│              Python Standard HTTP Server (wfm_ask/server.py)             │
│        ThreadingHTTPServer on 127.0.0.1:8080 (Daemon Threads)           │
├─────────────────────────────────────────────────────────────────────────┤
│                     Application Layer (wfm_ask/app.py)                  │
│                     AskWfmApplication Facade Container                   │
├──────────────────────────────┬──────────────────────────┬───────────────┤
│      wfm_ask/service.py      │   wfm_questions/service  │  wfm_quiz/    │
│      AskWfmService           │   QuestionBankService    │  QuizService  │
│  • Extractive Grounding      │   • Authoring Lifecycle  │  • Tokens     │
│  • Calculations Engine       │   • AI Draft Generation  │  • Scoring    │
│  • Citation Builder          │   • Source Provenance    │  • Progress   │
├──────────────────────────────┴──────────────────────────┴───────────────┤
│                  Retrieval Engine (wfm_retrieval/engine.py)             │
│   • KnowledgeIndex (In-Memory over 30,085 records from JSON)            │
│   • DeterministicEmbedding (256-dim SHA-256 hashed term vector)         │
│   • QueryProcessor (WFM synonym & phrase alias expansions)              │
│   • Hybrid Ranker (Weighted keyword overlap + cosine vector score)      │
├─────────────────────────────────────────┬───────────────────────────────┤
│             SQLite Database             │       Static JSON Storage     │
│            (ask_wfm.sqlite3)            │   (actual_ingestion_output/)  │
│  • conversations & messages             │  • knowledge_records.json     │
│  • question_items, versions, audit      │  • ingestion_report.json      │
│  • quiz_attempts, attempt_items, prog   │  • formula_inventory.jsonl.gz │
└─────────────────────────────────────────┴───────────────────────────────┘
```

### Technologies Currently in Use
- **Language**: Python 3.12 (`typing`, `dataclasses`, `sqlite3`, `http.server`, `urllib`, `decimal`).
- **File Ingestion**: `openpyxl` (v3.1.5) for reading `.xlsx` files; custom parsers for Markdown and CSV.
- **Data Persistence**: 
  - SQLite 3 (WAL mode enabled, foreign keys enabled).
  - JSON / Compressed JSONL (`gzip`) for bulk knowledge records and formula indexes.
- **Frontend**: Vanilla JavaScript (native fetch, DOM manipulation), responsive CSS (custom CSS properties, mobile-friendly layouts), accessible semantic HTML5. No node.js runtime or build step currently required.
- **Testing**: Python standard library `unittest` (43 tests).

---

## 3. Detailed Component Review

### 3.1 Database & Schema (`ask_wfm.sqlite3`)
The SQLite database houses 9 relational tables across three modules:

1. **Conversations (`wfm_ask/store.py`)**:
   - `conversations`: `(conversation_id PK, created_at, updated_at)`
   - `messages`: `(message_id PK, conversation_id FK, role CHECK('user','assistant'), content, response_json, created_at)`
   - Index: `idx_messages_conversation(conversation_id, created_at)`

2. **Question Bank (`wfm_questions/store.py`)**:
   - `question_items`: `(question_id PK, current_version_id, created_at, updated_at)`
   - `question_versions`: `(question_version_id PK, question_id FK, version_number, question_type, question_text, topic, subtopic, difficulty, correct_answer_json, distractors_json, explanation, tags_json, generation_metadata_json, status, created_by, reviewed_by, review_timestamp, review_comment, created_at)`
   - `question_source_references`: `(question_version_id FK, knowledge_version_id, source_document_id, source_revision_id, source_location_id, relationship_type, PK(question_version_id, source_location_id))`
   - `question_audit_log`: `(audit_id PK, question_id, question_version_id, action, from_status, to_status, actor, reason, created_at)`
   - Indexes: `idx_question_versions_status`, `idx_question_versions_topic`, `idx_question_sources_knowledge`, `idx_question_audit_question`.

3. **Quiz & Assessments (`wfm_quiz/store.py`)**:
   - `quiz_attempts`: `(attempt_id PK, user_id, access_token_hash, topic, difficulty, requested_count, status CHECK('IN_PROGRESS','SUBMITTED','ABANDONED'), started_at, submitted_at, score_percent, correct_count, total_questions)`
   - `quiz_attempt_questions`: `(attempt_id FK, position, question_id, question_version_id, question_type, topic, subtopic, difficulty, question_text, options_json, submitted_answer_json, is_correct, answered_at, PK(attempt_id, position), UNIQUE(attempt_id, question_version_id))`
   - `quiz_progress`: `(user_id, topic, attempts, questions_answered, correct_answers, score_percent_sum, last_score_percent, last_attempt_at, PK(user_id, topic))`
   - Indexes: `idx_quiz_attempts_user`, `idx_quiz_attempt_questions_version`.

*Note on Knowledge Records*: Normalized knowledge items (`KnowledgeItem`, `KnowledgeVersion`, `KnowledgeClaim`, etc.) are currently stored in `actual_ingestion_output/knowledge_records.json` rather than SQLite or PostgreSQL.

---

### 3.2 Ingestion Pipeline (`wfm_ingestion`)
- **Discovery** (`discovery.py`): Recursively traverses directories, ignores `.git`, `__pycache__`, `node_modules`, etc., computes SHA-256 file hashes, detects supported (`.xlsx`, `.md`, `.markdown`, `.csv`) and unsupported source-like formats (`.pdf`, `.xls`, `.docx`).
- **Excel Parser** (`excel_parser.py`): Uses `openpyxl` with data-only/formula inspection. Extracts sheets (visible vs. hidden), table definitions, formula strings, cell values, and defined names. Flags cached formula errors (`#REF!`, `#VALUE!`, `#DIV/0!`), external workbook links (`[...]`), and slicers/data validation.
- **Markdown Parser** (`markdown_parser.py`): Extracts headings (H1-H6), structural sections, markdown tables, code-block formulas, numbered procedures, examples, scenarios, and FAQs. Checks for prompt injection keywords (`ignore previous instructions`, etc.).
- **Normalization** (`normalize.py`): Produces uniform knowledge records with canonical keys (e.g., `definition.shrinkage`, `formula.fte_requirement`), sets authority (`GLOBAL_STANDARD`, `LOCAL_OPERATING_MODEL`, `RAW_OPERATIONAL`, etc.), sensitivity (`NORMAL_USER`, `WFM_ADMIN`, `DATA_PRIVILEGED`), and computes content hashes.
- **Pipeline Output** (`actual_ingestion_output/`):
  - `ingestion_report.json` (295 MB) & `ingestion_report.md` (381 KB)
  - `knowledge_records.json` (267 MB, 30,085 records)
  - `formula_inventory.jsonl.gz` (8.4 MB)
  - `source_locations.jsonl.gz` (2.2 MB)

---

### 3.3 Retrieval & RAG Architecture (`wfm_retrieval` & `wfm_ask`)
- **Closed-Book Approval Gate**: An item is only searchable/answerable if:
  - `lifecycle_status` ∈ `{'APPROVED', 'APPROVED_WITH_SCOPE'}`
  - `approval_status` ∈ `{'APPROVED', 'APPROVED_WITH_SCOPE'}`
  - Has at least one valid `source_reference`
  - Has no blocking quality flags and document is not blocked.
- **Query Processing**:
  - Token extraction & normalization.
  - Operation intent detection (`formula`, `procedure`, `example`, `faq`, `definition`, `general`).
  - Controlled WFM phrase & token aliases (e.g. "unproductive paid time" → "shrinkage", "conformance" → "adherence", "FTE" ↔ "full time equivalent").
- **Hybrid Scoring**:
  - Keyword score (term overlap, title overlap, exact phrase match, operation bonus).
  - Semantic score (cosine similarity of 256-dim hashed term vectors via `DeterministicEmbedding`).
  - Combined hybrid score: 70/30 keyword/semantic for formulas/procedures; 50/50 for general questions.
- **Refusal Contract**:
  - Returns strictly `"I couldn't find enough approved knowledge to answer this reliably."` when score threshold is not met, no approved evidence exists, ambiguity is detected, or unresolved conflicts exist.
- **Answer Generation**: Currently **extractive only** (`AnswerGenerator`). Extracts and formats normalized content strings and formula expressions from matching records. Does not call an LLM to synthesize prose.
- **Citation Builder**: Generates traceable citations including source filename, workbook sheet, cell range, section path, and line numbers.

---

### 3.4 WFM Calculators (`wfm_ask/calculations.py`)
Deterministic arithmetic engine supporting three formulas:
1. `fte_with_shrinkage`: $\text{Workload} \times \text{AHT} / \text{Interval} / (1 - \text{Shrinkage})$
2. `shrinkage_adjustment`: $\text{Net FTE} / (1 - \text{Shrinkage})$
3. `coverage_rate`: $\text{Capacity} / \text{Requirement}$

*Calculation Safety*: Only executes when an approved formula record contains a matching `calculation_key`, extracts numbers deterministically, validates bounds ($0 \le \text{shrinkage} < 1$, $\text{interval} > 0$, $\text{requirement} > 0$), and outputs step-by-step arithmetic. Never guesses missing inputs.

---

### 3.5 Question Bank (`wfm_questions`)
- **Authoring**: Supports `MULTIPLE_CHOICE`, `TRUE_FALSE`, `SCENARIO`, `CALCULATION`, `SHORT_ANSWER`.
- **Versioning**: Every edit creates a new immutable version (`version_number` incremented).
- **Workflow**: `DRAFT` $\to$ `IN_REVIEW` $\to$ `APPROVED` or `REJECTED` $\to$ `ARCHIVED`.
- **Validation**: Approval requires at least one valid link to an existing `knowledge_version_id` and `source_location_id` that is already approved.
- **AI Generation**:
  - `DeterministicGroundedProvider` (default template/extraction).
  - `OpenAICompatibleProvider` (configured via env vars `WFM_QUESTION_GENERATION_PROVIDER=api`, `WFM_QUESTION_LLM_BASE_URL`, `WFM_QUESTION_LLM_MODEL`).
  - `GeneratedQuestionValidator`: Rejects generated questions if answers or distractors cannot be found verbatim in source evidence, or if calculation results do not match programmatic verification. All generated questions are forced to `DRAFT`.

---

### 3.6 Quiz Engine (`wfm_quiz`)
- **Attempt Start**: Randomly samples approved questions matching topic/difficulty using `secrets.SystemRandom`, generates a 32-byte URL-safe `access_token` (stored only as SHA-256 hash).
- **Learner Protection**: Strips `correct_answer`, `explanation`, internal version IDs, and source links from learner payloads. Shuffles multiple-choice option order.
- **Server-Side Scoring**: Evaluates submitted answers against immutable server records; tolerates float delta ($\le 0.0001$) for calculations; rejects duplicate or partial submissions.
- **Progress Tracking**: Maintains user history and running accuracy percentage by topic in `quiz_progress`.

---

### 3.7 Authentication & Access Control (Current State)
- **Status**: **NOT IMPLEMENTED**.
- In the existing implementation:
  - `user_id` is supplied arbitrarily by the client in POST bodies and GET query params.
  - Admin endpoints (`/api/admin/*`) have no session or token check.
  - Per-attempt `access_token` in `wfm_quiz` secures in-progress quiz submissions against tampering, but does not identify or authenticate the user.

---

## 4. Test Suite & Verification Results

All tests run via standard library `unittest`:
```bash
python3 -m unittest discover -s tests -v
```

### Test Summary
- `test_ask_wfm.py`: 7 tests (grounded answers, refusal, calculation validation, draft isolation, conversation persistence).
- `test_generation.py`: 7 tests (grounded draft generation, calculation verification, distractor validation, provider rejection).
- `test_ingestion.py`: 8 tests (file discovery, openpyxl parsing, stable formula representations, markdown extraction, injection flagging, report artifacts).
- `test_questions.py`: 7 tests (question lifecycle, source validation, versioning, audit logging, search filters).
- `test_quiz.py`: 6 tests (quiz start, answer key stripping, draft exclusion, server-side scoring, attempt token validation).
- `test_retrieval.py`: 8 tests (exact match, draft exclusion, synonym aliases, ambiguous query handling, conflict warnings, refusal messages).
- **Total**: **43 tests, 0 failures, 0 errors, duration: 0.741s**.
- **Syntax check**: All `.py` files compiled cleanly via `python3 -m py_compile`.

---

## 5. Critical Issues, Bugs & Gaps Identified

### 5.1 The "Approval Deadlock" (Critical Blocker for Production Use)
- **Symptom**: Out-of-the-box, running `python3 -m wfm_ask` results in Ask WFM returning `"I couldn't find enough approved WFM knowledge to answer this reliably"` for every question, Quiz returning zero questions, and Question Generation failing.
- **Root Cause**: `wfm_ingestion` properly sets `lifecycle_status = "DRAFT"` and `approval_status = "NOT_STARTED"` on all 30,085 extracted records. However, there is no UI, endpoint, or CLI command to approve or curate knowledge records (only question records have an approval UI).
- **Impact**: Without an approval mechanism or curated seed data, the platform's normal user capabilities cannot be used.

### 5.2 Documentation Inconsistency
- `QUESTION_BANK.md` line 3 states: *"It is deliberately separate from AI question generation, which is not implemented."*
- However, lines 15 and 108–129 document AI generation, and `wfm_questions/generation.py` is fully implemented and tested. The initial header note was simply never updated.

### 5.3 In-Memory Scaling Bottleneck
- `KnowledgeIndex.from_json()` reads a 267 MB JSON file into memory on startup. Loading takes **14.13 seconds** and allocates substantial RAM.
- Every retrieval query runs an $O(N)$ linear loop over all 30,085 items in pure Python. While fast enough for local testing (~50–100ms), this will degrade under concurrent query load.

### 5.4 Security Vulnerabilities in Current Local Server
1. **Unprotected Admin Surface**: All `/api/admin/*` endpoints can be called by anyone with network access to the port.
2. **User Impersonation**: Since `user_id` is an untrusted client string, any user can inspect `/api/users/{user_id}/quiz-history` or submit quizzes as any identity.
3. **Unvalidated Query Parameters**: In `server.py`, `int(query.get("limit", "50"))` can throw an unhandled `ValueError` on malformed inputs, returning a 500 error instead of a clean 422/400.

### 5.5 Missing WFM Calculators
The current calculation engine only handles 3 formulas. The internal WFM Reference Document requires:
- Erlang C (Workload, AHT, Interval, Target SLA, Target Seconds $\to$ Required Agents, Occupancy, ASA, Service Level)
- Erlang A (Queue sizing with Abandonment / Patience rate)
- Occupancy formula ($Handling\ Time / Logged\ In\ Productive\ Time$)
- Adherence vs. Conformance formulas
- A-O Hours Chain (Gross Paid $\to$ Contracted $\to$ Available $\to$ Productive)
- Vacation allocation model
- Direct Cost / PPH Billing Models

### 5.6 Extractive-Only Answering in Ask WFM
- `wfm_retrieval` only concatenates source texts. Unlike `wfm_questions/generation.py` which supports an OpenAI-compatible LLM endpoint, `wfm_ask/service.py` has no option to synthesize answers using an LLM while remaining strictly grounded in retrieved citations.

---

## 6. What Should NOT Be Changed

To preserve system stability and architectural intent, do **not** alter the following design invariants:
1. **The Approval Invariant**: Never lower or bypass the `APPROVED_ONLY` gate for normal users. Extracted content must remain unpublishable until explicitly approved.
2. **The Refusal Invariant**: Keep the exact refusal string: `"I couldn't find enough approved knowledge to answer this reliably."` When evidence is insufficient or conflicting, the system must refuse rather than hallucinate.
3. **Traceability Contract**: Maintain the complete provenance chain: `KnowledgeVersion` $\to$ `KnowledgeClaim` $\to$ `SourceLocation` $\to$ `SourceRevision` $\to$ `SourceDocument`.
4. **Server-Authoritative Quiz Scoring**: Never send correct answers or explanations to the client during an in-progress quiz. Never trust the client for scoring calculations.
5. **Deterministic Calculation Arithmetic**: Calculations must remain backed by programmatic Python functions with validated inputs, never left to LLM mental math.
6. **Immutable Versioning**: Question edits must continue creating new versions rather than mutating approved records.

---

## 7. Cost & Self-Hosting Alignment

The user's preference is for **free or very low-cost, self-hostable open-source infrastructure**:
- **Avoid**: Microsoft Azure OpenAI, Azure AI Search, Pinecone, Enterprise SaaS platforms, mandatory Azure Entra ID.
- **Preserve / Adopt**:
  - PostgreSQL (v16+) with native `pgvector` for unified relational, FTS, and vector search.
  - Local model runners (Ollama / `llama.cpp` / vLLM) via standard OpenAI-compatible HTTP interface.
  - Sentence Transformers (e.g. `all-MiniLM-L6-v2` or `bge-small-en-v1.5`) running locally.
  - Local authentication (passwords with bcrypt/Argon2 + JWT sessions) with Entra ID as an **optional** plugin rather than a hard dependency.
  - Single-host Docker Compose deployment.

---

## 8. Recommended Implementation Order (Phased Roadmap)

### Phase 1: Environment & Packaging (Zero breaking changes)
- Create `pyproject.toml` and `requirements.txt`.
- Add `.env.example` documenting all configuration keys (`WFM_KNOWLEDGE_JSON`, `WFM_ASK_DB`, `WFM_QUESTION_LLM_*`).
- Add a clean `Dockerfile` and `docker-compose.yml` for self-hosted local execution.

### Phase 2: Knowledge Curation & Approval Bridge (Resolves Blocker 5.1)
- Build a Knowledge Curation CLI/API (`wfm_knowledge/curation.py`) allowing administrators to:
  - Review extracted knowledge records.
  - Promote foundational WFM standards (terminology, core formulas, procedures) to `APPROVED`.
  - Provide a seed dataset of approved global WFM knowledge so the platform is immediately useful upon startup.

### Phase 3: Authentication & Role-Based Access Control (RBAC)
- Implement a provider-neutral auth layer:
  - Local username/password authentication with secure session cookies or JWT.
  - Roles: `LEARNER`, `WFM_PRACTITIONER`, `WFM_REVIEWER`, `ADMIN`.
  - Protect `/api/admin/*` routes to require `WFM_REVIEWER` or `ADMIN`.
  - Bind `user_id` to authenticated session identity across quiz and progress routes.
  - Keep Microsoft Entra ID as an optional OIDC provider setting.

### Phase 4: Expanded WFM Calculator Engine
- Implement the standard WFM formulas in `wfm_ask/calculations.py`:
  - Erlang C (agents, service level, ASA, occupancy, queue probability).
  - Erlang A (abandonment probability).
  - A-O Hours waterfall calculations.
  - Shrinkage category breakdown (planned vs. unplanned).
  - Unit tests for all calculation algorithms.

### Phase 5: Grounded Natural-Language Answer Synthesis (Ask WFM)
- Introduce an LLM answer generation adapter to `wfm_ask/service.py` (mirroring `wfm_questions/generation.py`):
  - Uses retrieved evidence packet as strict context.
  - Prompts model in closed-book mode with refusal instructions.
  - Post-generation grounding check verifying that claims and numbers match evidence citations.
  - Fallback to extractive generator if LLM is unavailable or disabled.

### Phase 6: Database & Vector Index Migration (PostgreSQL + pgvector)
- When ready to move beyond in-memory JSON and SQLite:
  - Implement PostgreSQL schema for knowledge items, versions, claims, question bank, and quiz engine.
  - Use `pgvector` for embedding storage and cosine similarity search.
  - Use PostgreSQL full-text search (`tsvector`) for lexical matching.
  - This eliminates the 14-second JSON startup delay and supports multi-worker concurrency.
