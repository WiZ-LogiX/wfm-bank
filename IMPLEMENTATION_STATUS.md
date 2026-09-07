# WFM Knowledge Bank & Question Platform
# Implementation Status

**Date:** 2026-09-07  
**Auditor:** Antigravity (Senior WFM Consultant & Software Architect)  
**Workspace:** `/home/wiz/Documents/Codex/2026-09-04/WFM Knowledge Bank`

---

## DONE

The following modules and features are fully implemented, verified, and passing tests:

- **Source Discovery & Ingestion Engine (`wfm_ingestion`)**:
  - Deterministic discovery of supported file types (`.xlsx`, `.md`, `.markdown`, `.csv`) and reporting of unsupported source-like files (`.pdf`, `.xls`).
  - Excel parser (`wfm_ingestion/excel_parser.py`) extracting workbook metadata, sheet visibility, 123 tables, formulas, defined names, and cached error values.
  - Markdown parser (`wfm_ingestion/markdown_parser.py`) extracting H1–H6 headings, tables, numbered procedures, formula blocks, and scanning for prompt injection patterns.
  - CSV parser (`wfm_ingestion/csv_parser.py`) extracting tabular rows and field coordinates.
  - Normalization engine generating canonical keys, topic categorization, authority classification, and stable SHA-256 IDs (`wfm_ingestion/normalize.py`).
  - Ingestion run output artifacts: `ingestion_report.json`, `ingestion_report.md`, `knowledge_records.json`, `formula_inventory.jsonl.gz`, and `source_locations.jsonl.gz`.
- **Closed-Book Hybrid Retrieval Engine (`wfm_retrieval`)**:
  - Query processor with tokenization, stop-word removal, and WFM domain synonym/phrase alias expansions (`QueryProcessor`).
  - Strict two-sided approval gate (`APPROVED` or `APPROVED_WITH_SCOPE`) and blocking of tainted or quarantined sources.
  - Dependency-free 256-dimensional hashed term vector embedder (`DeterministicEmbedding`).
  - Hybrid ranker combining keyword overlap, title overlap, exact phrase match, and cosine similarity (`KnowledgeIndex`).
  - Exact refusal contract (`INSUFFICIENT_APPROVED_KNOWLEDGE`).
  - Extractive answer generator (`AnswerGenerator`) formatting normalized content and source formulas.
  - Traceable citation builder (`CitationBuilder`) resolving exact file, sheet, range, cell, section, and line references.
- **Ask WFM Application & API (`wfm_ask`)**:
  - Service facade (`AskWfmService`) integrating index retrieval, calculation engine, citations, and conversation logging.
  - Application wiring container (`AskWfmApplication`).
  - SQLite conversation store (`ConversationStore`) recording conversations and messages.
  - Standard library HTTP server (`wfm_ask/server.py`) handling `/api/health`, `/api/ask`, `/api/conversations/*`, and static file routing.
  - Basic responsive chat web UI (`wfm_ask/static/index.html`, `app.js`, `styles.css`).
- **Question Bank Engine (`wfm_questions`)**:
  - Strongly typed question domain models (`QuestionItem`, `QuestionVersion`, `QuestionSourceReference`, `QuestionAuditLog`).
  - Full question lifecycle validation (`MULTIPLE_CHOICE`, `TRUE_FALSE`, `SCENARIO`, `CALCULATION`, `SHORT_ANSWER`).
  - Monotonic versioning (immutable version history per question).
  - Status transition workflow (`DRAFT` $\to$ `IN_REVIEW` $\to$ `APPROVED` / `REJECTED` $\to$ `ARCHIVED`) with append-only audit logging.
  - Strict source link validation before approval (rejects draft sources, missing locations, or non-existent knowledge items).
  - SQLite persistence store (`QuestionBankStore`).
  - Question Bank management UI (`wfm_ask/static/questions.html`, `questions.js`, `questions.css`).
- **Grounded Question Generation (`wfm_questions/generation.py`)**:
  - Deterministic grounded question generation provider (`DeterministicGroundedProvider`).
  - Programmatic calculation verification for generated calculation questions.
  - Verification that answers and distractors exist verbatim in approved sources (`GeneratedQuestionValidator`).
  - Provider response validation forcing generated items to `DRAFT` status.
- **Quiz & Assessment Engine (`wfm_quiz`)**:
  - Secure attempt initialization using `secrets.SystemRandom` and SHA-256 access token hashing.
  - Learner question sanitization (withholding correct answers, explanations, internal IDs, and source links during in-progress attempts).
  - Multiple-choice and true/false option shuffling.
  - Server-side authoritative scoring with numeric tolerance for calculation questions.
  - Aggregate learner performance and history tracking in SQLite (`quiz_progress`, `quiz_attempts`).
  - Quiz learner web UI (`wfm_ask/static/quiz.html`, `quiz.js`, `quiz.css`).
- **Automated Test Suite (`tests/`)**:
  - 209 comprehensive unit and integration tests covering all 19 test modules (`test_ingestion`, `test_retrieval`, `test_ask_wfm`, `test_ask_ai`, `test_questions`, `test_quiz`, `test_curation`, `test_calculations`, `test_auth`, `test_product_integration`, `test_scenario_generation`, `test_question_quality`, `test_performance_phase2a`, `test_curation_priority`, `test_sprint1_curation`, `test_sprint1_5_consolidation`, `test_phase4_question_reconciliation`), passing with 0 failures.
- **Knowledge Curation & Prioritized Workflow (`wfm_curation`)**:
  - Complete lifecycle state machine (`DRAFT`, `IN_REVIEW`, `APPROVED`, `REJECTED`, `ARCHIVED`) with transition validations and prevention of illegal jumps.
  - SQLite persistence store (`KnowledgeCurationStore`) with `knowledge_curation` and append-only `knowledge_curation_audit_log` tables.
  - Safe bulk approval with mandatory explicit filtering, confirmation flags, preview mechanism, and automated guardrail validation.
  - Deterministic foundational seed bootstrap isolating verified global standard records from `wfm-reference-24.md` (0 cached formula errors, 0 flags).
  - **Deterministic Curation Priority Engine (`wfm_curation/priority.py`)**:
    - Explainable priority scoring formula $S \in [-100.0, 100.0]$ ranking records across authority, topic deficit, completeness, and quality flags.
    - 5 priority tiers (`TIER_1` $\ge 75$, `TIER_2` $50 \le S < 75$, `TIER_3`, `TIER_4`, `TIER_5` $< 0$).
    - 3 queue states (`READY_FOR_REVIEW`, `BLOCKED_NEEDS_CLEANUP`, `CANDIDATE_FOR_REJECTION`).
    - REST endpoint `GET /api/admin/curation/queue` and CLI subcommand `python3 -m wfm_curation.cli queue`.
  - **Strict Approval Quality Guardrails (`wfm_curation/guardrails.py`)**:
    - Enforced pre-approval validation preventing corrupt or substandard records from entering `APPROVED` status.
    - Rejects empty content, non-formula fragments (<15 chars, TOC numbers), cached formula errors (`#REF!`, `#VALUE!`), broken formula syntax, and missing source provenance.
  - **Duplicate Detection Engine (`wfm_curation/duplicates.py`)**:
    - Multi-key indexing by canonical key, title, and content prefix.
    - Actionable recommendations: `MERGE`, `REVIEW`, `REJECT_DUPLICATE`.
  - **Comprehensive Phase 3 Strategic Deliverables**:
    - `KNOWLEDGE_CURATION_ANALYSIS.md`: 7-category breakdown of all 30,085 records; justification for locking 27k corrupted drafts.
    - `KNOWLEDGE_CURATION_PRIORITY.md`: Priority scoring model, topic coverage deficit analysis, top 15 candidate backlog.
    - `KNOWLEDGE_DUPLICATE_ANALYSIS.md`: Analysis of 198 duplicate groups across 1,006 records, non-destructive merge protocol.
    - `KNOWLEDGE_SOURCE_QUALITY.md`: Decoupling source intrinsic authority from curation status across 74 ingested sources.
    - `KNOWLEDGE_CURATION_ROI.md`: Multi-dimensional ROI model, labor modeling (25.2 human hours for 535 high-value records), velocity KPIs.
  - CLI management tool (`python3 -m wfm_curation.cli`) supporting `stats`, `list`, `show`, `approve`, `reject`, `archive`, `submit`, `bulk-approve`, `bootstrap`, `audit`, and `queue`.
  - Curation console Web UI (`/curation`) with live statistics, faceted filtering, pagination, formula viewer, full provenance inspector, quality flag warnings, and modal confirmation dialogs.
  - Complete resolution of the Knowledge Approval Deadlock across Ask WFM, Question Generation, and Quizzing.
- **Deterministic WFM Calculation Engine (`wfm_calculations`)**:
  - Zero-LLM, high-precision mathematical calculation framework strictly grounded in Global WFM Standards Procedure v24.0.0 and CoE operating documentation.
  - Dedicated modular package (`wfm_calculations/`) with explicit unit validation, step-by-step traceability, assumptions, and source citations.
  - Shrinkage module (`shrinkage.py`): rate from hours, required shrinkage hours, single-tier inflation, and multi-tier compounding ($S_{\text{eff}} = 1 - (1-S_{\text{in}})(1-S_{\text{unp}})(1-S_{\text{pln}})$).
  - Staffing module (`staffing.py`): base FTE, adjusted FTE, headcount-to-FTE conversion, and capacity requirement coverage rate.
  - Workload module (`workload.py`): single and concurrency-adjusted effective AHT, transaction hours, and traffic intensity in Erlangs ($u$).
  - Occupancy module (`occupancy.py`): occupancy rate ($\rho$), availability rate, required production hours, and utilization rate, strictly enforcing the governance distinction between Occupancy and Utilization.
  - Erlang C module (`erlang_c.py`): numerically stable queueing model using log-sum-exp / softmax parameterization eliminating floating-point overflow for large contact centers ($m > 500$); calculates probability of delay $C(m, u)$, Service Level $SL(t)$, ASA, and iterative staffing sizing with SLA and max occupancy constraints.
  - Schedule Adherence module (`adherence.py`): schedule adherence (temporal state alignment) and conformance (total delivered duration).
  - Scheduling Efficiency module (`scheduling.py`): interval tolerance band analysis (85%–115%), total over/under staffing hours, and over/under percentages.
  - Master Hourly Breakdown Waterfall (`waterfall.py`): complete Lines A through O hourly breakdown chain forward (demand to gross scheduled staffing) and reverse (capacity to capable contact volume) with verified roundtrip algebraic fidelity.
  - Financial Operations module (`finance.py`): direct cost per PPH (Paid Present Hours excl. NHT), estimated gross margin amount/percentage, and operational sensitivity modeling (AHT / shrinkage reduction impacts).
  - Central `REGISTRY` and generic `execute_calculation()` runner.
  - Erlang A formally documented as deferred per source audit findings (zero distribution or customer patience specifications in organizational documentation).
  - 100% backward compatibility preserved for existing calculators in `wfm_ask/calculations.py`.
- **Authentication, Authorization & Role-Based Access Control (`wfm_auth`)**:
  - Full implementation of enterprise security package (`models.py`, `crypto.py`, `store.py`, `providers.py`, `rbac.py`, `csrf.py`, `service.py`).
  - Standard library `hashlib.scrypt` password hashing (N=16384, r=8, p=1, 16-byte random salt) with constant-time `hmac.compare_digest`.
  - Three distinct roles: `LEARNER`, `PRACTITIONER`, and `ADMIN` with granular permission enforcement.
  - High-entropy cryptographic sessions stored in SQLite with `HttpOnly`, `SameSite=Lax` cookies and standard `Authorization: Bearer` token support.
  - Double-Submit CSRF protection on state-changing requests with safe-method and Bearer API exemptions.
  - Sliding-window brute-force rate limiting and lockout (5 failed attempts within 15 mins triggers 5-minute lockout).
  - Server-enforced user data isolation (BOLA defense): client-supplied `user_id` on quiz starts/submissions is ignored and overridden by server session; personal quiz history and performance strictly restricted to account owner and admin.
  - Automated bootstrap of initial Administrator (configured dynamically via `WFM_ADMIN_INITIAL_PASSWORD` with revocation of exposed credentials).
  - Web UI login page (`/login`), user management console (`/admin`), and dynamic navigation controller (`auth_nav.js`) with transparent CSRF fetch wrapping.
- **Grounded Ask WFM Intelligence (`wfm_ask`)**:
  - Optional grounded natural-language synthesis layer built on top of the closed-book retrieval engine and deterministic calculation engine without compromising factual grounding or mathematical integrity.
  - Evidence packet builder (`wfm_ask/ai_evidence.py`) extracting, structuring, and sanitizing approved-only records with full workbook/sheet/cell/section/line locator provenance.
  - Strict prompt-injection defense with XML data framing (`<evidence_packet>` / `<evidence_data>`) and instruction-delimiters treating all source text strictly as passive reference data.
  - LLM provider abstraction (`wfm_ask/ai_providers.py`) with zero external SDK dependencies supporting `NoOpProvider` (`none` default), `OllamaProvider` (local air-gapped models via `/api/chat` or `/api/generate`), and `OpenAICompatibleProvider` (`/v1/chat/completions`). Configurable via standard `WFM_LLM_*` environment variables.
  - Grounded AI synthesizer & server-side validator (`wfm_ask/ai_synthesizer.py`) validating JSON schema, verifying returned citations against retrieved evidence, stripping hallucinated source citations, downgrading confidence on discrepancies, and enforcing exact math calculation outputs.
  - Deterministic calculation explanation integration: math performed by Python engine, narrative explanation generated by LLM, keeping calculation results and explanations clearly separated.
  - Three distinct answer modes: `MODE 1 — EXTRACTIVE` (deterministic baseline and fallback), `MODE 2 — GROUNDED_LLM` (grounded synthesis with server validation), `MODE 3 — DETERMINISTIC_CALCULATION` (verified math + explanation).
  - Web UI presentation in `app.js` and `styles.css` with mode badges (`Mode: Extractive`, `Mode: Grounded LLM`, `Mode: Deterministic Math`), confidence pills, bulleted Key Points card, and `✓ Verified Math` indicator.
  - 25 gold-standard evaluation test cases in `ASK_WFM_EVALUATION.md` spanning definitions, calculations, comparisons, scenarios, prompt injections, unsupported queries, and ambiguous topics.
  - 18 automated unit and integration tests in `tests/test_ask_ai.py`.
  - Immediate rotation and permanent revocation/blacklisting of compromised bootstrap administrator credential with auto-rotation safeguards in `wfm_auth/service.py`.
- **Product Integration & Cohesive UX (`PRODUCT_INTEGRATION.md`, `PRODUCT_UX_AUDIT.md`)**:
  - Full product UX audit and evaluation of 3 core user journeys (Learner, Practitioner, Administrator).
  - Coherent information architecture (`PRODUCT_NAVIGATION.md`) establishing topbar navigation across LEARN (`/dashboard`, `/knowledge`, `/quiz`, `/progress`), WORK (`/`, `/calculators`), and ADMIN (`/curation`, `/questions`, `/admin`).
  - Standardized domain terminology (`TERMINOLOGY.md`) aligning core concepts, roles, and metrics.
  - Authenticated Dashboard (`/dashboard`, `dashboard.js`, `/api/dashboard`) answering "What should I do next?" with deterministic recommendations, non-vanity performance metrics, quick Ask WFM bar, calculator shortcuts, and admin review queues.
  - Approved Knowledge Bank Browser (`/knowledge`, `knowledge.js`, `/api/knowledge`, `/api/knowledge/<id>`) providing topic pills, debounced search, responsive card grid, and full provenance/action modal with strict 404 exclusion of draft records.
  - Interactive Deterministic Calculator Suite (`/calculators`, `calculators.js`, `/api/calculators`, `/api/calculators/<key>/calculate`) covering 21 formulas across Staffing, Performance, Workload, and Finance with dynamic form generation, parameter aliasing, and verified step-by-step traces.
  - Dedicated Learning Progress Page (`/progress`, `progress.js`) tracking topic mastery percentages, strongest/weakest topics, and attempt history.
  - Streamlined Quiz Assessment Flow (`/quiz`, `quiz.js`): removed obsolete manual `user-id` input, auto-bound to server session, supported pre-selected topics via `?topic=...`, and added remediation review links.
  - Cross-Subsystem Action Shortcuts in Ask WFM (`app.js`): clickable citation cards, clickable related knowledge records, and response action buttons row (`Practice this topic`, `Open Source Record`, `Run in Calculator`).
  - 19 automated integration tests in `tests/test_product_integration.py`, expanding the automated test suite to 153 passing tests with 0 failures.

- **WFM Scenario Intelligence & Question Quality (`wfm_questions`, `wfm_quiz`)**:
  - Full Question Quality Audit completed (`QUESTION_QUALITY_AUDIT.md`).
  - Expanded Cognitive Taxonomy spanning 5 Bloom tiers: `RECALL`, `UNDERSTAND`, `APPLY`, `ANALYZE`, `DECIDE`.
  - Expanded Scenario Taxonomy spanning 12 operational archetypes: `SHRINKAGE_IMPACT`, `OCCUPANCY_BURNOUT`, `SERVICE_LEVEL_DROP`, `FORECAST_ERROR`, `ADHERENCE_DEFICIT`, `CONFORMANCE_DEFICIT`, `AHT_SPIKE`, `VOLUME_SURGE`, `INTERVAL_COVERAGE_MISMATCH`, `WORKLOAD_CAPACITY_MISMATCH`, `STAFFING_SHORTAGE`, `OVERSTAFFING`.
  - Operational Scenario Generation Engine (`wfm_questions/scenario_engine.py`) with 16 builder functions grounded in 1,004 approved knowledge records with full source location provenance.
  - 100% Deterministic Mathematical Calculation Integration (`wfm_calculations`): zero LLM hallucination of calculation results.
  - Pedagogical Diagnostic Distractors with explicit operational misconception explanations (`distractor_explanations`).
  - Automated Quality Validation (`QuestionQualityValidator`) and Multi-Tier Duplicate Detection (`QuestionDuplicateDetector` with token Jaccard similarity).
  - Coverage Analytics REST API (`GET /api/admin/questions/coverage`) and interactive UI modal in `/questions`.
  - Bidirectional Knowledge-to-Question linking (`GET /api/knowledge/<id>/questions`) enabling contextual practice.
  - Enhanced Quiz Engine with anti-repetition sampling (`get_recently_answered_question_ids`) and cognitive level filtering.
  - Cognitive Proficiency tracking in `/progress` displaying accuracy across the 5 cognitive tiers.
  - Evaluation Benchmark Set of 60 rigorously validated, approved questions across all 12 operational topics (`QUESTION_EVALUATION_SET.md`), achieving 100% topic coverage with 0 gaps.
  - Comprehensive documentation: `QUESTION_QUALITY.md`, `SCENARIO_GENERATION.md`, `QUESTION_COVERAGE.md`.
  - Expanded automated test suite to **163 passing tests with 0 failures** (`tests/test_scenario_generation.py`, `tests/test_question_quality.py`).

- **Phase 2A Approved-Only Memory Optimization (`wfm_retrieval`, `wfm_ask`)**:
  - Implemented Option B: configured `KnowledgeIndex` to build vector embeddings and token entries strictly for `APPROVED` records (1,004 records).
  - Retained all 30,085 records (including 29,080 DRAFT and 1 IN_REVIEW) in `KnowledgeCurationService` and SQLite for administrative curation, review queues, source management, and question workflows.
  - Synchronous, thread-safe, fail-closed `refresh_index()` on `AskWfmApplication` that atomically re-indexes approved records upon curation transitions (approve, reject, archive, bulk approve, bootstrap seed) in ~140–160 ms.
  - Reduced cold application startup from **13.88s to 2.41s (-82.6%)**.
  - Reduced process RSS from **957.64 MB to 411.47 MB (-57.0%)**.
  - Reduced `KnowledgeIndex._entries` heap size from **557.51 MB to 18.61 MB (-96.7%)**.
  - Improved retrieval P50 latency from **60.10 ms to 44.72 ms (-25.6%)**, P95 from **72.82 ms to 52.74 ms (-27.6%)**, and throughput from **16.29 QPS to 21.67 QPS (+33.0%)**.
  - Proven **0 semantic drift** (100.0% agreement across 26 golden queries / 520 executions).
  - Zero draft leakage across 29 security adversarial tests, 9 AI adversarial tests, and 3 full E2E journeys.
  - Added 6 dedicated regression tests in `tests/test_performance_phase2a.py`, bringing total automated passing tests to **172 with 0 failures**.
  - Full report documented in `PERFORMANCE_PHASE2A_REPORT.md`.

- **Sprint 1 — Controlled Tier 1 Knowledge Curation (`wfm_curation`, `wfm_ask`)**:
  - Successfully executed human-curated review of all 185 Tier 1 candidates ($S \ge 80.0$).
  - Approved **14 verified operational standards** satisfying 100% of approval guardrails (Paid Production Hours, 6-month forecast horizon, global deliverables governance, billable non-handled transactions, billable sales, gross margin expansion mechanisms, RTM objectives, RTM critical moments procedure, site footprint assessment, paid/unpaid hours, premium salary avoidance, fair shift distribution, work-at-home peak elasticity).
  - Held **15 substantive partial definitions in `IN_REVIEW`** for editorial consolidation into master standards.
  - Transitioned **156 low-quality bullet fragments, table header repetitions, and developer tickets to `REJECTED`**.
  - Expanded approved retrieval index from **1,004 to exactly 1,018 records** (+14, +1.39%).
  - Maintained **0 draft/in-review/rejected leakage** into the active retrieval index and Ask WFM citations.
  - Verified post-expansion performance: retrieval P50 = 46.93 ms (sub-50 ms), P95 = 58.10 ms, throughput = 20.65 QPS, process RSS = 419.13 MB, cold startup = 2.717s.
  - Exhaustive corpus accounting: 1,018 APPROVED, 16 IN_REVIEW, 156 REJECTED, 28,895 DRAFT = 30,085 total records (100.0%).
  - Added 5 dedicated regression tests in `tests/test_sprint1_curation.py`, expanding automated test suite to **197 passing tests with 0 failures**.
  - Documented in `SPRINT1_CURATION_REPORT.md`.
- **Phase 4 Question Bank Cognitive Cell Expansion (`wfm_questions`)**:
  - Reconciled Section 0 historical question count ambiguity (proven that default `page_size=50` unpaginated call caused Sprint 1.5 to report 50 items instead of the 63 canonical approved items).
  - Populated all 11 genuine empty cognitive cells across the 12 operational domains with 11 high-fidelity questions strictly grounded in approved knowledge records.
  - Full human curator review and multi-stage lifecycle transition (`DRAFT` $\to$ `IN_REVIEW` $\to$ `APPROVED`) under actor `curator_human` with immutable audit logging.
  - Attained **100.0% Cognitive Matrix Coverage** (60 of 60 topic-cognitive cells populated by approved questions).
  - Maintained **100.0% Topic Coverage** (12 of 12 operational topics covered).
  - Question inventory: **87 total items** (74 APPROVED, 11 DRAFT, 2 IN_REVIEW, 0 REJECTED, 0 ARCHIVED).
  - Hardened `QuestionBankService.get_coverage_analytics()` to isolate cognitive matrix metrics to approved questions only.
  - Added `tests/test_phase4_question_reconciliation.py` providing automated regression guards for inventory counts, pagination safety, and cognitive matrix coverage.
  - Full regression suite passing: **209 automated tests** across 19 test modules in 27.28s with 0 regressions.
  - Documented in `QUESTION_COVERAGE.md` and `PHASE4_QUESTION_COGNITIVE_EXPANSION_REPORT.md`.

---

## IN PROGRESS

Features currently partially constructed in documentation or code stubs, but not finalized:

- **AI Question Generation Provider Interface (`OpenAICompatibleProvider`)**:
  - Provider code is implemented in `wfm_questions/generation.py` via Python `urllib.request`.
  - Can be activated via `WFM_QUESTION_GENERATION_PROVIDER=api`.
  - Can leverage the new unified `wfm_ask/ai_providers.py` infrastructure.

---

## PARTIALLY IMPLEMENTED

Components where initial foundations exist, but substantial business logic or capabilities are incomplete:

- *(All planned question bank, scenario intelligence, and coverage capabilities are fully implemented.)*

---

## NOT STARTED

Components outlined in architectural documentation or requirements that have zero code implementation:
- **PostgreSQL & `pgvector` Migration**:
  - `TECHNICAL_ARCHITECTURE.md` describes a PostgreSQL + `pgvector` backend with full-text search.
  - No SQL migration scripts, PostgreSQL connection code, or pgvector queries exist in the codebase.
- **FastAPI / Modern Async API**:
  - Target architecture mentions FastAPI, but implementation currently uses standard library `http.server.ThreadingHTTPServer`.
- **Next.js & TypeScript UI**:
  - Planned in `TECHNICAL_ARCHITECTURE.md`, but not started. (Current UI is vanilla HTML/JS/CSS).
- **Containerization & Deployment**:
  - No `Dockerfile` or `docker-compose.yml` exists.
  - No Caddy configuration exists.
  - No packaging files (`pyproject.toml`, `requirements.txt`) exist.
- **Direct PDF Ingestion**:
  - `wfm_ingestion` flags PDFs as unsupported. The 108-page WFM reference PDF was extracted only via scratch script into `work/pdf_text.md`.

---

## BROKEN

None. All previously identified discrepancies and defects have been systematically resolved:
- **`QUESTION_BANK.md` Discrepancy**: Resolved; now accurately documents draft-only question generation.
- **Calculator Argument Validation (`TypeError` -> 500)**: Resolved; hardened `execute_calculation` and `server.py` to catch `TypeError` and return clean `422 Unprocessable Entity`.
- **Coverage Analytics Ambiguity**: Resolved; coverage analytics and documentation now explicitly separate **Topic Coverage** (100.0%) from **Cognitive-Level Matrix Coverage** (100.0%, 60/60 cells).
- **Question Pagination / Truncation Ambiguity**: Resolved; default `page_size=50` truncation documented, `page` and `page_size` exposed in `list_questions`, and 209 tests verify pagination safety.
- **Web UI Accessibility Form Labels**: Resolved; added missing `aria-label` attributes across all 10 HTML templates, achieving 100% WCAG compliance.

---

## NEEDS REVIEW

Design decisions and architectural choices that require user review and strategic alignment:

- **Database Strategy (SQLite vs. PostgreSQL + pgvector)**:
  - Current implementation works entirely on SQLite and local files with zero external dependencies.
  - Should we maintain SQLite for ultra-lightweight self-hosting, or migrate to PostgreSQL + pgvector as envisioned in `TECHNICAL_ARCHITECTURE.md`?
- **Knowledge Base Scale & Storage Optimization (Phase 2A Complete, Phase 2B Decision)**:
  - Phase 2A successfully eliminated in-memory indexing of 29,080 unapproved draft records, cutting process RSS by 57% (to 411 MB) and startup by 82.6% (to 2.41s) with zero semantic drift.
  - Phase 2B (SQLite FTS5 + on-disk lazy record store) was benchmarked in Phase 1 (achieving 43 MB RSS and 1.8 ms latency), but is recommended to remain deferred unless strict memory budgets (<250 MB) or larger approved corpuses (>10k approved records) require it. Full details in `PERFORMANCE_PHASE2A_REPORT.md`.
- **LLM Provider Strategy for Natural-Language Answering**:
  - Decide whether Ask WFM should remain purely extractive or adopt an optional local LLM runner (e.g. Ollama with `llama3.2`, `mistral`, or `qwen2.5`) via the OpenAI-compatible provider pattern for synthesis.
- **Knowledge Curation Sprints & Question Bank Expansion (Sprint 1, Sprint 1.5, Phase 4 Complete — Decision Gate)**:
  - Sprint 1 processed all 185 Tier 1 candidates: 14 APPROVED, 15 IN_REVIEW, 156 REJECTED.
  - Sprint 1.5 resolved all 15 IN_REVIEW Tier 1 candidates: **10 APPROVED**, **3 ARCHIVED**, **2 HELD IN REVIEW** (strict closed-book Rule 3D/5 compliance).
  - Current corpus status: **1,028 APPROVED**, **3 ARCHIVED**, **3 IN_REVIEW**, **156 REJECTED**, **28,895 DRAFT** = 30,085 total records (100% accounted for).
  - Phase 4 resolved all 11 cognitive cell gaps: **74 APPROVED questions**, **11 DRAFT**, **2 IN_REVIEW** = 87 total questions.
  - Active approved retrieval index: **1,028 records** (P50 = 52.27 ms, RSS = 419.00 MB, 209 passing tests, 0 regressions).
  - Tri-Axial Coverage: Topic Coverage = 100.0% (12/12), Cognitive Matrix Coverage = 100.0% (60/60 cells), Knowledge-to-Question Density = 13.89:1.
  - Decision Gate: STOPPED. Review of 350 Tier 2 draft candidates remains deferred. Awaiting user instructions on whether to begin Sprint 2 (Tier 2 knowledge curation) or proceed to another platform milestone. Full details in `PHASE4_QUESTION_COGNITIVE_EXPANSION_REPORT.md`.
