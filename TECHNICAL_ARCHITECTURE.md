# WFM Knowledge Bank and Question Platform
# Technical Architecture

**Design date:** 2026-09-05  
**Status:** technical architecture only; no application implementation  
**Scope:** self-hosted WFM knowledge, source ingestion, search, RAG, questions, quizzes, and progress

## 1. Executive Recommendation

Build the first production version as a small, portable Docker Compose deployment:

- **Frontend:** Next.js with TypeScript.
- **Backend and ingestion:** FastAPI with Python.
- **Database:** PostgreSQL with full-text search and `pgvector` in the same database.
- **Source files:** immutable, content-addressed files on a private local filesystem volume.
- **Background work:** a Python worker backed by a PostgreSQL jobs table; no Redis initially.
- **RAG:** a thin in-house orchestration layer using hybrid PostgreSQL lexical/vector retrieval, followed by an AI provider adapter.
- **LLM:** local model runner by default where hardware permits, with an OpenAI-compatible/API adapter for optional hosted models.
- **Embeddings:** local Sentence Transformers model by default, with an embedding-provider adapter and versioned model metadata.
- **Authentication:** provider-neutral OIDC/local-auth abstraction; no authentication provider is foundational at this stage.
- **Deployment:** one Linux host, Docker Compose, Caddy reverse proxy, and encrypted restic backups.
- **Scaling:** add Redis, object storage, a dedicated vector engine, or managed services only when measurements justify the operational cost.

This stack keeps the durable data model and source lineage under the owner's control. PostgreSQL, `pgvector`, Docker, Caddy, FastAPI, Sentence Transformers, and restic are portable/self-hostable choices. Microsoft 365 and Microsoft Entra ID remain optional future identity integrations, not platform dependencies.

## 2. Architectural Principles

1. **Source-first:** original files are immutable evidence; derived knowledge and embeddings never replace them.
2. **Approval-gated retrieval:** only approved, in-scope knowledge versions are eligible for normal-user search, RAG, question generation, or calculator use.
3. **Provider-neutral AI:** the application depends on interfaces for chat, embeddings, reranking, and vector search—not on one model vendor or SDK.
4. **One deployable unit first:** start with a small number of containers and a single database; split only when a measured bottleneck or security boundary requires it.
5. **PostgreSQL as the system of record:** structured content, provenance, approvals, questions, progress, full-text search, and vectors remain queryable together.
6. **No hidden coupling:** model IDs, embedding dimensions, source locations, external URLs, and provider-specific response fields are stored as metadata/adapters, not embedded in business entities.
7. **Failure is explicit:** ingestion errors, stale caches, broken workbook references, unresolved conflicts, low-confidence extraction, and missing approved evidence have states that block unsafe use.
8. **Privacy by design:** raw workbook rows, contacts, internal URLs, account financial data, and admin material remain restricted even if a source workbook marks a sheet visible.
9. **Reproducibility:** every generation, retrieval, calculation, approval, and index build records versions and inputs.
10. **Portable exit:** source files, normalized content, claims, metadata, and embeddings can be exported without exporting a proprietary platform state.

## 3. Validated Architectural Context

The completed audit found:

- no user-authored Markdown or CSV files in the repository;
- four supplied XLSX workbooks with 53 sheets and approximately 266,176 stored formula cells;
- one 108-page WFM procedure PDF;
- an exact duplicate of the definition sheet in two workbook locations;
- account-specific, local, draft, historical, raw, hidden, and reporting artifacts mixed in the workbooks;
- broken/external references, cached errors, and an image-based audit KPI table.

The technical architecture therefore must support both `Markdown → structured knowledge` and `Excel → structured knowledge`, but must not treat a parser output as approved truth. The source registry and provenance model in `KNOWLEDGE_SCHEMA.md` is the logical contract for this architecture.

## 4. Target Logical Architecture

```text
                         ┌──────────────────────────────┐
                         │        User browser           │
                         └──────────────┬───────────────┘
                                        │ HTTPS
                         ┌──────────────▼───────────────┐
                         │ Caddy reverse proxy / TLS    │
                         └───────┬────────────────┬──────┘
                                 │                │
                    ┌────────────▼───────┐  ┌─────▼─────────────┐
                    │ Next.js web        │  │ FastAPI API       │
                    │ TypeScript UI      │  │ auth/context      │
                    │ admin/learning     │  │ knowledge/RAG     │
                    └────────────────────┘  │ questions/quizzes │
                                             └──────┬─────┬─────┘
                                                    │     │
                          ┌─────────────────────────▼─┐ ┌─▼──────────────────┐
                          │ PostgreSQL + pgvector     │ │ Private file volume │
                          │ normalized data           │ │ immutable originals  │
                          │ FTS / vector / jobs       │ │ derived artifacts    │
                          └───────────┬───────────────┘ └────────────────────┘
                                      │
                         ┌────────────▼─────────────┐
                         │ Python worker             │
                         │ ingest / curate / embed  │
                         │ index / backup checks     │
                         └──────────┬───────────────┘
                                    │ provider interfaces
             ┌──────────────────────┼──────────────────────────┐
             │                      │                          │
   ┌─────────▼─────────┐  ┌─────────▼──────────┐   ┌───────────▼─────────┐
   │ Local LLM runner   │  │ Embedding runtime  │   │ Optional API adapter │
   │ Ollama/llama.cpp   │  │ SentenceTransformers│  │ hosted LLM/embeddings│
   └────────────────────┘  └────────────────────┘   └─────────────────────┘
```

The API is the only component allowed to read source files or reveal protected content. The browser never receives database credentials, source-volume paths, or unrestricted raw file access.

## 5. Recommended Stack

| Layer | Recommendation | Why it fits this project |
|---|---|---|
| Web UI | Next.js + TypeScript | Good internal-app routing, server/client rendering options, mature TypeScript ecosystem, and straightforward Docker/self-hosting. |
| API | FastAPI + Python | Strong fit for workbook/Markdown parsing, embeddings, calculation validation, and a clean HTTP API. |
| Database | PostgreSQL | Handles concurrent users, relational approvals/provenance, reporting, full-text search, and future scale in one system. |
| Vector extension | `pgvector` | Keeps vectors beside chunks, approvals, scope, and source metadata; a dedicated vector service is not needed initially. |
| Lexical search | PostgreSQL `tsvector`/`tsquery` + GIN; `pg_trgm` for identifiers/typos | No second search service; exact WFM terms and abbreviations remain strong. |
| Source storage | Private local filesystem, content-addressed by SHA-256 | Zero service cost, simple backup, portable; access stays behind the API. |
| Ingestion | Python parsers: workbook structure reader, Markdown parser, PDF text/OCR only when approved | Preserves sheet/cell/range and heading/line locations; keeps extraction separate from curation. |
| Background work | Python worker + PostgreSQL `jobs` table with row locking | Avoids a queue/cache dependency at low volume. |
| Cache | In-process bounded TTL cache plus PostgreSQL indexes | Sufficient for one API instance; avoids invalidation and persistence complexity. |
| RAG | Small custom retrieval/orchestration service | Full control of approval, scope, conflict, and citation policy; avoids framework lock-in. |
| Local LLM | Ollama for ease of operation or `llama.cpp` for a smaller runtime footprint | Both can sit behind the same chat interface; model license and hardware fit must be checked per model. |
| Embeddings | Sentence Transformers with a small multilingual model selected by evaluation | Local, reproducible, replaceable, and appropriate for mixed English/LOB/language labels. |
| Auth boundary | OIDC adapter plus optional local-account adapter | Future Entra ID/Google OAuth without coupling the knowledge platform to either provider. |
| Reverse proxy | Caddy | Simple TLS/reverse proxy for a self-hosted deployment. |
| Deployment | Docker Compose on one Linux host | Small operational footprint and easy migration to another host. |
| Backup | Encrypted restic snapshots to a second local target and optional offsite target | Portable backup format, encrypted, and independent of one cloud provider. |

## 6. Technology Choices: Self-Hosted versus Managed

For every option below, Option A is the free/self-hosted path and Option B is a managed/cloud path. The recommendation is for the first independently hosted release, not a permanent ban on managed services.

| Component | Option A — free/self-hosted | Option B — managed/cloud | Recommendation |
|---|---|---|---|
| Frontend | Next.js in a Docker container behind Caddy; alternatively a static Next.js export | Hosted frontend/CDN/PaaS | **A.** The app is internal and does not need a hosted frontend to operate. |
| Backend | FastAPI container with Python worker | Managed container/PaaS/serverless API | **A.** Keeps ingestion and AI calls under the owner's control and avoids per-request platform coupling. |
| Database | PostgreSQL + `pgvector` in Docker with persistent volume | Managed PostgreSQL/vector-enabled database | **A initially.** Move the same schema to managed PostgreSQL only when backup/availability burden exceeds the value of self-hosting. |
| Authentication | Provider-neutral OIDC adapter; self-host Keycloak later or local accounts through a mature library | Managed identity/auth service | **Defer provider choice.** Design the interface now; add self-hosted or managed OIDC only when real users need it. |
| File storage | Private local filesystem, SHA-256 names, immutable originals | S3-compatible object storage or managed blob storage | **A initially.** Add an object-store adapter before storage size or multi-host deployment makes local files inconvenient. |
| Full-text search | PostgreSQL FTS and trigram indexes | Algolia, hosted Elasticsearch/OpenSearch, or a hosted search service | **A.** Exact terms, acronyms, formulas, and source labels matter; a second search service is unnecessary at first. |
| Vector/semantic search | `pgvector` in the primary PostgreSQL database | Qdrant Cloud, Pinecone, hosted vector DB, or a managed Postgres vector tier | **A.** Same data/permission transaction and easy export; move only after vector scale or latency proves it necessary. |
| RAG orchestration | Thin Python retrieval + context + citation layer | Managed RAG/agent platform or framework-hosted pipeline | **A.** Approval, scope, conflict, and provenance are domain rules that should remain owned by the application. |
| LLM | Local Ollama/`llama.cpp` model, optionally on a separate host | Hosted API provider | **A default where hardware is adequate; B optional fallback.** Local reduces recurring cost and data movement; hosted models can improve quality/latency. |
| Embeddings | Local Sentence Transformers runtime | Hosted embeddings API | **A default.** Embedding cost is avoidable and the model can be versioned/rebuilt; B is useful when local compute is too slow. |
| Background jobs | PostgreSQL jobs table + worker | Redis/Celery, managed queue, or hosted task runner | **A.** Add Redis only for multiple workers, high event volume, or rate-limit coordination. |
| Caching | In-process TTL cache plus database indexes | Redis Cloud/managed cache | **A.** No cache is more reliable than a stale cache for approval/scope-sensitive content; add Redis when multiple API instances need shared cache. |
| Logging | JSON logs to stdout, local rotation, optional Loki/Grafana | Managed log aggregation/APM | **A.** Start with searchable structured logs and backup; add hosted observability when operational volume or alerting needs justify it. |
| Deployment | Docker Compose + Caddy on existing Linux host or low-cost VPS | Managed Kubernetes/PaaS/serverless deployment | **A.** Compose is easier to maintain and enough for the first workload. |
| Backups | restic, encrypted local snapshots, second target, restore drills | Managed database/object backups and point-in-time recovery | **A plus optional B.** Self-hosted backups are portable; managed backups can improve recovery if the database becomes business-critical. |

### 6.1 Frontend

**Recommended:** Next.js and TypeScript, deployed as a Node container behind Caddy. Use it as the presentation/application shell, not as the owner of domain persistence or ingestion logic.

**Why:** The platform needs multiple views—knowledge search, article reading, source review, question bank, quiz-taking, progress, and admin approval. Next.js supports a Node server, Docker, or static export, so deployment can change without changing the UI architecture. A reverse proxy should sit in front of a self-hosted Next.js server.

**Alternative:** React + Vite served as static files by Caddy is simpler if the UI becomes a pure client-side internal application. Choose it if SSR, server actions, and Next.js routing provide no value. The backend contract remains unchanged.

**Managed tradeoff:** Hosted frontend platforms reduce deployment work and provide CDN/build conveniences, but introduce account, build, runtime, and pricing dependencies. They are not technically needed for an internal knowledge application.

### 6.2 Backend and ingestion runtime

**Recommended:** FastAPI + Python in a separate API container and one worker container using the same application package.

Python is the practical choice for parsing XLSX structures, extracting Markdown, handling PDF fallbacks, running embeddings, validating calculations, and communicating with local model runners. Keep the API stateless except for database/file access; long-running parse, embedding, and indexing work belongs in the worker.

**Alternative:** A single Next.js/TypeScript backend is viable for a small CRUD-only knowledge app, but it makes spreadsheet/ML ingestion less natural and encourages AI logic to be coupled to the web runtime. Django is a strong all-Python alternative when a built-in admin and server-rendered forms are more important than a separate API; it is not necessary if FastAPI plus the planned UI meets the need.

**Managed tradeoff:** A managed API platform can simplify TLS, deployment, and scaling, but background tasks, local model access, private source volumes, and provider-neutral AI still need explicit design.

### 6.3 Database

**Recommended:** PostgreSQL as the production system of record with:

- normalized tables from `KNOWLEDGE_SCHEMA.md` and `QUESTION_SCHEMA.md`;
- relational scope, approval, provenance, conflict, source, and progress data;
- `tsvector`/GIN indexes for lexical retrieval;
- `pg_trgm` for abbreviations, identifiers, and spelling variations;
- `pgvector` for dense embeddings;
- a jobs table for ingestion/embedding/indexing;
- database migrations and regular logical backups.

**SQLite:** Use SQLite for parser tests, small offline fixtures, or a single-user demo. It is not the recommended production store because this system has concurrent approvals, ingestion jobs, user progress, full-text search, and future vector search. The application should keep a database interface so SQLite fixtures remain possible.

**Managed tradeoff:** Managed PostgreSQL reduces patching, failover, and backup operations. It also creates monthly cost, network dependency, provider-specific extensions/versions, and possible egress costs. The normalized schema remains portable if PostgreSQL-specific search/vector features are isolated behind repositories.

## 7. AI Provider Abstraction

No business rule, knowledge workflow, or API endpoint should call a model vendor directly. AI capabilities should be behind internal interfaces with canonical request and response objects.

```text
ChatModel
  generate(messages, generation_policy, tools?) -> ChatResult

EmbeddingModel
  embed_documents(texts, embedding_policy) -> EmbeddingBatch
  embed_query(text, embedding_policy) -> Embedding

Reranker (optional)
  score(query, candidate_texts, policy) -> RankedCandidates

VectorStore
  upsert(chunk_id, embedding, metadata)
  search(query_embedding, filters, top_k)
  delete_by_revision(revision_id)

AuthProvider
  authenticate(request) -> Identity
  verify(token_or_session) -> Identity
  logout(request)

ObjectStore
  put_immutable(content, digest, metadata)
  get(digest)
  stream(digest)
  delete_only_after_retirement_policy(digest)
```

The application owns the canonical contracts. Adapter-specific JSON, error formats, tool-call formats, and retry behavior must not leak into the domain model. Each AI operation should retain provider, model, model revision, embedding dimension where applicable, latency, token/usage information when available, and policy version.

### 7.1 Chat-model adapters

1. **OpenAI-compatible HTTP adapter:** configurable base URL, model name, API key, timeout, streaming, structured-output, and tool-call capabilities. The base URL may point to a local runner or a hosted API.
2. **Optional native adapter:** add only when a provider has a necessary capability that cannot be represented by the compatibility contract.
3. **Mock adapter:** deterministic responses for parser tests, RAG tests, question-generation tests, and development without network access.

Ollama's compatibility layer makes a local runner practical, but compatibility does not mean complete feature parity. The adapter should negotiate or explicitly record support for tool calls, vision, structured output, streaming, context length, and JSON mode rather than assuming them.

### 7.2 Embedding adapters

1. **Local Sentence Transformers adapter** for the default self-hosted path.
2. **OpenAI-compatible embedding adapter** for a selected hosted or self-hosted compatible endpoint.
3. **Mock embedding adapter** for deterministic unit and migration tests.

An embedding index is identified by at least:

```text
(embedding_model_id,
 model_revision,
 dimension,
 distance_metric,
 chunking_policy_version)
```

Changing any of these values creates a new index version or rebuild job. Existing vectors should not be silently interpreted as if they came from a different model.

### 7.3 Vector-store adapters

Use `pgvector` first. Keep vector operations behind `VectorStore` so a future Qdrant or other vector engine can be introduced if measured corpus size, latency, filtering, or operational needs justify it. PostgreSQL remains authoritative for knowledge, approval, provenance, and access-control metadata; a vector engine is a derived, rebuildable index.

## 8. AI and RAG Architecture

### 8.1 Retrieval and answer flow

```text
User question
     |
     v
Normalize question and resolve identity/scope
     |
     +--> Lexical search: PostgreSQL FTS + trigram
     |
     +--> Semantic search: query embedding + pgvector
              |
              v
Filter: approved + effective + authorized + non-quarantined + source-complete
     |
     v
Fuse and rank candidates; optionally rerank after measurement
     |
     v
Expand selected chunks to claims, formulas, conflicts, and source locations
     |
     v
Build bounded, labeled context
     |
     v
ChatModel adapter
     |
     v
Validate evidence, scope, conflicts, formulas, and restricted-content policy
     |
     +--> Answer with source locations
     +--> Persist AIOutput + AIOutputSource + AuditLog
```

### 8.2 Retrieval policy

Filter before semantic ranking wherever possible. The active retrieval policy should enforce:

- approval status, effective dates, and supersession state;
- user role, business-unit scope, site/process scope, and sensitivity;
- source revision availability and provenance completeness;
- quarantine, conflict, draft, historical, and restricted-content rules;
- topic, content type, and calculator/formula readiness where relevant.

Use hybrid retrieval by default because WFM questions contain exact abbreviations, metric names, formula symbols, sheet labels, and identifiers that lexical search handles well. Reciprocal rank fusion or another explainable fusion method is sufficient for the first release. Add a reranker only after a small evaluation set demonstrates a meaningful improvement.

### 8.3 Chunking and indexing

Chunking is type-aware and must preserve source locations:

- PDF: chapter, section, paragraph, table, and page boundaries;
- Markdown: heading path, paragraph, list, table, and line range;
- Excel: definition row, formula row, contiguous labeled block, table row, and calculation section.

Each searchable chunk should retain a stable ID and:

```text
chunk_id
knowledge_version_id or claim_id
source_revision_id
source_location
normalized_text and display_text policy
topic/scope/sensitivity
lexical search representation
embedding model/revision/dimension/vector
approval/effective snapshot
quality and conflict flags
```

Embeddings and search indexes are derived artifacts. Rebuilds must be deterministic from approved knowledge, source revision, chunking policy, and model metadata.

### 8.4 Answer contract

The answer service should:

- answer factual or policy questions only from approved, authorized context;
- state when evidence is insufficient instead of filling gaps from model memory;
- distinguish global guidance, local/process-specific guidance, worked examples, assumptions, and unresolved conflicts;
- show formulas and assumptions when a calculation is discussed;
- show source labels and precise locations appropriate to the user's role;
- avoid exposing restricted paths, raw rows, hidden/admin content, or prompt text;
- never present a cached value as a newly recalculated result;
- persist the source records used for the answer.

A validator should block or downgrade unsupported claims. Calculator requests should use a validated formula/calculation path, not free-form model arithmetic.

### 8.5 Question generation

Question generation may use only approved knowledge, approved formulas, and sanitized worked examples. Every generated question draft should retain its generation run, prompt/policy version, source knowledge versions, content type, difficulty, learning objective, answer key, and review state. Raw spreadsheet rows, unresolved formulas, unresolved conflicts, and restricted material must not become normal-user questions.

## 9. Knowledge Ingestion Architecture

### 9.1 Pipeline

```text
Register/upload source
        |
        v
Fingerprint and create immutable source revision
        |
        v
Parse structure and content
        |
        v
Create source locations, observations, and quality flags
        |
        v
Create candidate claims, typed content, formulas, and examples
        |
        v
Detect duplicates and conflicts
        |
        v
Human curation and approval
        |
        +--> Approved search index
        +--> Formula tests/calculator registry
        +--> Question-generation inputs
        +--> Restricted/admin catalog
```

### 9.2 Excel ingestion

The Excel parser should:

1. fingerprint the file and record file metadata, source classification, and revision lineage;
2. capture workbook and worksheet visibility, including hidden sheets;
3. inspect used dimensions, tables, named ranges, validations, merged cells, formulas, cached values, and relevant formatting;
4. create stable sheet/cell/range/table locators;
5. classify sheets as definition, calculation, report, raw input, export, training, history, dashboard, helper, draft, or admin/internal;
6. raise quality flags for broken or external references, cached formula errors, duplicate headers, inflated dimensions, missing values, unit mismatches, and ambiguous labels;
7. produce candidate definitions, formulas, calculations, examples, assumptions, and source observations;
8. never execute arbitrary workbook code or macros. If recalculation is needed, use a controlled copy in an isolated environment and record the engine/version and recalculation status;
9. exclude raw, hidden, draft, and restricted content from normal-user embeddings unless explicitly approved and sanitized.

Formulas are data and must be treated as untrusted input. The system should preserve the original formula text, cached value, formula location, dependencies when available, and whether the result was verified.

### 9.3 Markdown ingestion

The Markdown parser should hash the file, preserve heading hierarchy, paragraph/list/table boundaries, and create line- or block-level locators. It should classify definitions, formulas, procedures, examples, rules, scenarios, and FAQs. Front matter and file metadata should be retained separately from article content. Raise flags for external links, unsafe HTML, missing headings, ambiguous scope, and duplicated terms.

### 9.4 Curation and approval

Extraction creates `EXTRACTED` or `DRAFT` content only. Review should confirm the source location and revision, authority, scope, units, assumptions, duplicate/conflict status, sensitivity, draft or historical status, and formula-test readiness. Approval is a content-governance operation, not an automatic consequence of successful parsing.

### 9.5 Indexing

Only approved, searchable content enters the active retrieval index. Rejected, superseded, expired, or revoked content is removed from active retrieval while its lineage and approval history remain available to authorized reviewers. A change should re-index the affected source revision, knowledge versions, scopes, topics, and dependent question/calculator records.

## 10. Data and Storage Strategy

### 10.1 PostgreSQL responsibilities

PostgreSQL should store the normalized content, source registry, immutable revision metadata, provenance, approvals, conflicts, taxonomy, questions, quizzes, user progress, chunks, FTS representations, vector metadata, model metadata, job state, idempotency keys, and application configuration that is not secret.

Secrets, raw API keys, and private credentials do not belong in the database unless they are encrypted with a separately managed key and there is a clear operational reason.

### 10.2 File storage

Use a private, content-addressed filesystem volume initially:

```text
data/
  sources/<sha256>/<original-filename>
  derived/<source-revision-id>/extracts/
  exports/<approved-export-id>/
  backups/
```

The original filename remains metadata; the digest is the integrity identity. Files are streamed through an authorization-controlled API and are never exposed by filesystem path.

### 10.3 When to add object storage

Introduce an S3-compatible or managed object store when any of these become true:

- API and workers run on multiple hosts and need shared files;
- source or backup volume size makes local storage fragile;
- retention, immutability, lifecycle, or off-site replication is required;
- external workers or model hosts need controlled access;
- restore testing shows the single-host volume is an unacceptable risk.

Use the `ObjectStore` abstraction from the first design so the move does not change knowledge or provenance records.

## 11. Background Jobs

Start with a PostgreSQL-backed job queue. A job record should include `id`, `type`, a small payload/reference, `status`, attempts, `next_run_at`, lease/heartbeat fields, idempotency key, source/content scope, error summary, correlation ID, and timestamps. Jobs should reference source, revision, or knowledge IDs rather than carrying large content blobs.

The worker claims jobs using row locking and a lease, renews the lease for long work, records retryable versus terminal failures, and safely requeues expired leases. Each job handler must be idempotent.

Initial job types:

```text
SOURCE_REGISTER
SOURCE_EXTRACT
CANDIDATE_CLASSIFY
DUPLICATE_CHECK
CONFLICT_CHECK
EMBED_KNOWLEDGE_VERSION
BUILD_SEARCH_INDEX
GENERATE_QUESTION_DRAFT
RECALCULATE_TEST_COPY
REBUILD_REVISION_INDEX
BACKUP_VERIFY
```

Add Redis only when PostgreSQL jobs become a measured throughput or coordination bottleneck, or when multiple independent workers need shared queues, rate limits, or high-volume transient events. Redis should not become the source of truth for ingestion or approvals.

## 12. Authentication and Authorization Strategy

Authentication is intentionally not implemented in this phase.

### 12.1 Provider-neutral boundary

The application should work with an internal identity object containing an internal user ID, optional name/email, roles, scopes, authentication provider and subject, authentication time, and session context. Implement adapters for:

- `LocalAuthProvider`;
- `OIDCAuthProvider` for Google, Microsoft Entra ID, Keycloak, or another conforming provider;
- `TestAuthProvider` for development and automated tests.

Store internal user IDs and explicit role/scope grants. Treat provider claim mapping as configuration that is reviewed and audited; do not use provider-specific subject IDs as the primary business identity.

### 12.2 Local authentication

Local accounts are useful for a standalone deployment or initial administrator access, but they create a password lifecycle and security burden. If enabled, use a mature authentication library, Argon2id password hashing, secure HttpOnly sessions, CSRF protection, rate limits, password reset controls, and audit events. Do not implement cryptography or password flows from scratch.

### 12.3 OIDC options

**Option A — self-hosted OIDC:** Keycloak or another self-hosted OIDC provider avoids a paid identity subscription but adds a stateful service, upgrades, configuration, backup, and recovery work.

**Option B — managed identity:** a managed provider reduces identity operations and improves enterprise onboarding, but introduces an external dependency, possible recurring cost, and provider-specific configuration.

Recommendation: defer the provider decision, define the OIDC boundary now, and start with a minimal local/admin mode only if needed. Add Entra ID later when company policy, lifecycle management, or single sign-on makes it worthwhile; it is not a foundation for the platform.

### 12.4 Authorization

Authorization is enforced in the backend and retrieval layer using role, scope, sensitivity, approval/effective state, source/raw policy, and operation. Frontend visibility is only a usability feature and is not a security boundary.

## 13. Full-Text and Vector Search

### 13.1 Full-text search

Use PostgreSQL full-text search over approved chunk text and controlled metadata. Index titles, terms, body text, formulas, sheet/table labels, synonyms, and taxonomy terms with field weighting. Use `pg_trgm` for misspellings, abbreviations, identifiers, and short labels. This avoids a second search service while the corpus is small to medium.

### 13.2 Vector search

Use `pgvector` with chunk metadata, embedding model identity, dimension, and distance metric. Apply approval and authorization filters before returning candidates. Start with exact search or the simplest suitable index; move to approximate indexing only after measuring corpus size and latency. The selected distance metric must match the embedding model's evaluation and normalization policy.

### 13.3 Alternatives

- **Meilisearch:** simple search experience, but adds synchronization and permission-filtering responsibility.
- **OpenSearch/Elasticsearch:** powerful at larger search scale, but operationally heavy and unnecessary for the first release.
- **Qdrant:** a practical dedicated vector store, but adds a service, backup, authorization metadata synchronization, and another upgrade path.

None of these should be introduced without evidence from a search evaluation or operational requirement.

## 14. Local LLM and Embedding Strategy

### 14.1 Local LLM

Use a local model runner such as Ollama or llama.cpp behind the `ChatModel` adapter. Keep model files outside the application image, record model name/revision/license, and isolate the runner from the public network where practical.

Before selecting a model, create a small gold evaluation set covering:

- definitions and synonyms;
- metric and calculation relationships;
- time-interval or waterfall reasoning;
- units and assumptions;
- conflicting definitions;
- restricted-content refusal;
- source-location completeness;
- generated-question correctness and distractor quality.

CPU-only inference may be usable for small models but can be slow. GPU memory, electricity, model download size, and model license terms are practical constraints. A larger model is not automatically better for this source corpus.

### 14.2 Embeddings

Start with a small multilingual Sentence Transformers model because the audited corpus contains English material, abbreviations, labels, and potentially mixed-language operational terms. Benchmark at least one small and one stronger candidate against the gold query set. Record model ID, revision, license, dimensionality, query/document encoding mode, normalization, distance metric, supported languages, and evaluation score.

Do not assume that the largest embedding model is the best tradeoff. Re-embedding must be an explicit versioned migration.

### 14.3 Hosted fallback

A hosted model can be appropriate when local hardware is unavailable, quality or latency is materially better, traffic is bursty, and the data classification allows the selected approved context to leave the host. Redact restricted metadata, minimize context, retain provider/model traceability, and make the policy explicit. The adapter makes this a configuration decision rather than an application rewrite.

## 15. Deployment Architecture

### 15.1 Recommended topology

```text
Linux host
└── Docker Compose project
    ├── Caddy (only public listener; TLS/reverse proxy)
    ├── web (Next.js)
    ├── api (FastAPI)
    ├── worker (Python ingestion/embedding jobs)
    ├── postgres (database + pgvector)
    ├── private data volume (sources and derived artifacts)
    ├── optional local-llm (Ollama/llama.cpp)
    └── encrypted restic backup target
```

Only Caddy publishes host ports. Application containers communicate on a private Docker network. The first production deployment should use one API process, one worker, and a resource-limited local model runner where available.

### 15.2 Environment separation

- **Development:** synthetic fixtures, mock AI providers, isolated database, and no production source files.
- **Staging:** sanitized sources and production-like migrations/configuration.
- **Production:** real identity, approved content, protected volumes, backups, and operational monitoring.

Do not copy production sources into development without explicit authorization.

### 15.3 TLS and exposure

Caddy can terminate HTTPS and manage certificates when the deployment has a resolvable domain. For a private internal host, use a VPN or private network and still use TLS where practical. If the application is public, add strong authentication, restrictive origins, rate limits, security headers, and an explicit threat model.

### 15.4 Managed deployment alternative

A managed container platform simplifies patching, TLS, restarts, and scaling, but introduces variable volumes, network boundaries, deployment conventions, and recurring costs. Keep container images, environment configuration, migrations, and data export procedures portable so a later move is straightforward.

## 16. Logging, Monitoring, and Operations

### 16.1 Logging

Emit structured JSON logs to standard output. Useful fields include timestamp, level, service, correlation ID, operation, duration, source/revision/knowledge ID, job ID, provider/model ID, result status, and a redacted error code. Never log raw source contents, full restricted prompts, credentials, API keys, or unnecessary personal data.

### 16.2 Metrics

Track:

- ingestion success, duration, and extraction counts;
- candidate-to-approved ratios and conflict/quality-flag counts;
- indexing backlog and embedding failures;
- search/RAG latency and evidence-bound versus blocked answers;
- question approval/rejection and quiz completion aggregates;
- database, disk, memory, worker, and backup health;
- hosted model usage and cost when applicable.

Start with structured logs, health endpoints, restart policies, disk alerts, and a small operational dashboard. Add Prometheus/Grafana or a hosted APM product only when the deployment or troubleshooting need justifies the extra components.

## 17. Backup and Recovery Architecture

### 17.1 What must be backed up

Back up PostgreSQL dumps or base backups, original source revisions, derived extracts, model/prompt/policy metadata, approval and audit history, deployment configuration without secrets, and the information required to reprovision secrets. Search vectors can be rebuilt, but retaining them can shorten recovery time.

### 17.2 Initial self-hosted backup

Use encrypted restic repositories. Begin with a daily database dump and source-volume backup, a second local disk or host, optional off-site replication, defined retention, and a quarterly restore test. If ingestion is active throughout the day, increase database backup frequency or use filesystem/database volume snapshots appropriate to the host.

The backup owner, restore owner, recovery point objective, and recovery time objective must be recorded before production use.

### 17.3 Managed backup alternative

Managed database and object-storage backups reduce operational work, but they do not automatically cover application metadata, source policy, derived files, deployment configuration, or cross-provider recovery. Maintain an independent export and restore procedure regardless of where the primary database runs.

## 18. Security Considerations

### 18.1 Source and data protection

Classify source content as global, local/process-specific, draft, historical, raw, restricted, or admin/internal. Enforce role and scope at the backend. Use private volumes, TLS, encryption at rest where practical, export restrictions, access audits, and separate handling for raw and restricted artifacts. Do not expose filesystem paths, internal contacts, external URLs, financial/raw operational details, or hidden-sheet content to ordinary users unless explicitly approved.

### 18.2 Parser isolation

Validate file size, type, and signatures; scan uploads; limit worker CPU, memory, and execution time; and never execute macros, external links, or arbitrary workbook code. Treat formulas, HTML, and source text as untrusted input. Isolate OCR and model processes if introduced.

### 18.3 RAG prompt injection

Retrieved text may contain instructions. Delimit it as evidence, not executable instructions. Ignore instructions inside source content unless they are explicitly reviewed as an approved procedure. Do not give the model filesystem, network, database, or shell access. Allowlist any future tools by operation and scope, keep evidence separate from tool instructions, refuse unsupported claims, and log source IDs rather than raw restricted prompts.

### 18.4 Availability and abuse controls

Use rate limits, request and provider timeouts, job leases, idempotency keys, bounded prompt/context sizes, restricted CORS/origins, secure cookies and headers, and tested restore procedures. Cap expensive embedding and generation batches to prevent accidental or abusive resource consumption.

## 19. Cost Considerations

If an existing Linux host is available, the recommended stack can run with approximately zero incremental software-license cost: Docker Compose, Caddy, PostgreSQL, pgvector, local embeddings, and a local model runner are all self-hostable. A small VPS can keep fixed costs low, but local LLM inference may require a separate machine or an API fallback.

The main cost drivers are model inference, embedding rebuilds, disk and backup storage, high availability, and human review time. Hosted API calls may be cheaper than buying hardware for low-volume use, while local inference may be cheaper and more private for repeated workloads. Optimize total operating cost and maintenance time, not only API fees.

## 20. Vendor-Lock-In Considerations

Portability is protected by:

- keeping source files, structured knowledge, approvals, questions, quizzes, progress, and audit events in exportable application-owned formats;
- separating domain interfaces from provider clients;
- storing embedding model, revision, dimension, metric, and chunking metadata;
- versioning prompts, policies, extraction rules, and model configuration;
- providing exports for knowledge, provenance, questions, quiz content, progress, approvals, and audit history;
- using OIDC rather than embedding a single identity vendor's claims throughout the application;
- packaging the application with Docker and documented migrations/backups.

PostgreSQL plus pgvector is a reasonable first-release coupling because PostgreSQL remains the authoritative store and vectors are derived. A future vector-store migration then requires a new adapter and index rebuild rather than a knowledge-model rewrite.

Consider migration when there is measured search/index latency, a multi-host availability requirement, unacceptable backup time, a policy or data-residency requirement, a sustained hosted-model quality advantage, or a total-cost advantage—not simply because another service is popular.

## 21. Scaling Strategy

### Phase 0 — design and validation

Build only the data contracts and evaluation fixtures: source registry, provenance model, formula-test conventions, a small retrieval gold set, and mock AI providers. Validate search and approval rules against the audited corpus.

### Phase 1 — single-host production

Use Docker Compose with one web container, one API, one worker, PostgreSQL/pgvector, private local storage, local or optional hosted AI, and tested backups. This is the recommended initial target.

### Phase 2 — measured scale

Move source files to shared object storage when required, add more workers or a worker host, consider managed PostgreSQL, and introduce Redis or a read replica only when measurements show the need. Keep the database as the source of truth.

### Phase 3 — larger corpus or organization

Consider a dedicated vector store, dedicated search service, model-serving host, multiple API replicas, and stronger orchestration only when concurrency, corpus size, availability, or operational boundaries require them.

Measure chunk and vector count, ingestion throughput, concurrent requests, database CPU/IO, backup/restore time, model latency, embedding batch behavior, and answer-quality metrics before each promotion.

## 22. Alternative Stack Patterns

### Pattern A — Django + HTMX + PostgreSQL

This is a strong all-Python alternative with a built-in administrative experience and server-rendered forms. It may reduce frontend complexity, but provides a less rich client experience and is not necessary if the planned Next.js UI and FastAPI API remain small.

### Pattern B — React/Vite static frontend + FastAPI

This reduces frontend runtime requirements and can be served entirely as static assets behind Caddy. It is attractive if server-side rendering and Next.js conventions provide no value, but client-side authentication and routing must be designed explicitly.

### Pattern C — independently scaled search/AI platform

Next.js + FastAPI + PostgreSQL + Qdrant + OpenSearch + Redis + S3-compatible storage can scale components independently. It also multiplies deployments, backups, authorization synchronization, monitoring, and failure modes. It is too much for the first release without measured need.

### Pattern D — managed-first cloud

Managed containers, database, object storage, search, identity, and model APIs can minimize infrastructure operations and shorten time to a polished service. They add recurring cost, provider configuration, egress considerations, and migration work. This remains an optional later path, not a foundational assumption.

## 23. Future Implementation Boundaries

Keep the first codebase as a modular deployable system with explicit boundaries:

```text
web
api
worker
db/repositories
storage
providers (AI, embeddings, vector, auth, object store)
retrieval/policy
evaluation
```

Do not split these into microservices initially. Separate them as modules and containers only where the operational boundary is useful. The API should remain stateless, the worker should be restartable, and all durable workflow state should be recoverable from PostgreSQL and source storage.

## 24. Decision Checklist Before Implementation

Confirm these decisions with evidence from the target environment:

- where the first host will run and who owns operations;
- whether local LLM inference is practical on available hardware;
- the supported PostgreSQL and pgvector installation path;
- source sensitivity and whether any approved context may leave the host;
- expected roles, scopes, and future identity provider;
- embedding benchmark results and index-version policy;
- model/provider outage and fallback behavior;
- backup target, retention, restore owner, and restore test schedule;
- the minimum first release (ingestion, approval, search, RAG, questions, or quizzes);
- measurable triggers for Redis, object storage, a dedicated vector store, managed database, or hosted AI.

## 25. Technical References Consulted

The recommendation was checked against the relevant official project documentation:

- [Next.js self-hosting](https://nextjs.org/docs/app/guides/self-hosting) and [Next.js deployment](https://nextjs.org/docs/app/getting-started/deploying)
- [FastAPI deployment](https://fastapi.tiangolo.com/deployment/) and [FastAPI containers](https://fastapi.tiangolo.com/deployment/docker/)
- [PostgreSQL full-text search](https://www.postgresql.org/docs/current/textsearch.html)
- [pgvector](https://github.com/pgvector/pgvector)
- [Sentence Transformers semantic search](https://www.sbert.net/examples/sentence_transformer/applications/semantic-search/README.html)
- [Ollama OpenAI compatibility](https://docs.ollama.com/api/openai-compatibility)
- [Docker Compose](https://docs.docker.com/compose/)
- [Caddy automatic HTTPS](https://caddyserver.com/docs/automatic-https)
- [restic documentation](https://restic.readthedocs.io/en/latest/)
- [Keycloak guides](https://www.keycloak.org/guides)

These references inform technology capabilities only. The audited WFM content and its source provenance remain governed by `AUDIT.md` and the source records described in the schema documents.
