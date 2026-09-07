# PERFORMANCE & STORAGE OPTIMIZATION: DECISION GATE REPORT

**Document Version:** 1.0.0  
**Phase:** Performance & Storage Optimization — Phase 1 (Diagnosis & Decision Gate)  
**Timestamp:** 2026-09-06T22:33:00+03:00  
**Author:** Antigravity AI Engineering Team  
**Status:** COMPLETE — DECISION GATE REACHED (Awaiting Human Authorization)

---

## 1. Executive Overview

This decision document concludes **Phase 1: Performance & Storage Optimization**. In accordance with Phase 1 instructions:
1. The 1-record data count discrepancy was investigated, reconciled, and proven with an automated regression test (`knowledge_version_32b7f40524fa44968650b67612a9206d` in status `IN_REVIEW`).
2. An exhaustive memory audit was executed and documented in `PERFORMANCE_MEMORY_AUDIT.md`.
3. A formal retrieval benchmark across 26 golden queries (520 executions) was executed and documented in `PERFORMANCE_RETRIEVAL_BENCHMARK.md`.
4. A 4-architecture Proof-of-Concept benchmark (including SQLite FTS5 standalone, FTS5 + Vector hybrid, approved-only in-memory, and current status quo) was built and measured.
5. Product semantics (approved-only retrieval, citation provenance, deterministic math authority, human curation mandatory) were strictly verified.
6. The web accessibility claim in `PLATFORM_VALIDATION_REPORT.md` was re-scoped to distinguish automated static ARIA parsing from dynamic WCAG testing.
7. All 166 automated tests pass with 0 failures and 0 regressions.

Per instructions, **no production architectural modifications have been applied yet**. This document provides the evidence-based decision matrix to select the Phase 2 optimization path.

---

## 2. Answers to Mandatory Decision Gate Questions

### Question 1: Why does the current system consume ~958 MB RSS?
- `MEASURED FACT`: The baseline Python runtime without data consumes **14.93 MB RSS**.
- `MEASURED FACT`: `knowledge_records.json` is 266.43 MB on disk. When read via `Path.read_text()`, Python allocates a temporary unicode string of **1,065.69 MB** (`sys.getsizeof`).
- `MEASURED FACT`: `json.loads` parses 30,085 dictionaries, requiring **355.69 MB** of heap memory.
- `MEASURED FACT`: `KnowledgeIndex.__init__` constructs an `_IndexEntry` object (with a 256-dimensional float vector, two frozensets of tokens, and canonical content text) for **all 30,085 records**, regardless of approval status. Deep heap size of `_IndexEntry` objects is **517.10 MB** (average 18,022 bytes per record).
- `MEASURED FACT`: **96.3% of data volume is draft records**:
  - 1,004 Approved Records consume only **7.53 MB** raw dict heap.
  - 1 In Review Record consumes **~7.8 KB**.
  - 29,080 Draft Records consume **195.52 MB** raw dict heap + **~499.8 MB** of index entry heap.
- `CONCLUSION`: ~700 MB (74%) of process RSS is consumed by 29,080 unapproved draft records that can never be retrieved under the approved-only policy.

---

### Question 2: Does the system have a memory leak during continuous operations?
- `MEASURED FACT`: **NO MEMORY LEAK EXISTS**.
  - 100 consecutive keyword/vector searches: **0.00 MB delta** (942.20 MB $	o$ 942.20 MB).
  - 100 consecutive Ask WFM grounded queries: **0.00 MB delta** (942.20 MB $	o$ 942.20 MB).
  - 520 retrieval benchmark queries: **0.00 MB delta** (941.78 MB $	o$ 941.78 MB).
  - 100 quiz submissions: **+8.18 MB delta**, completely attributable to 100 new rows inserted into SQLite `quiz_attempts` and SQLite WAL buffer allocations.
- `CONCLUSION`: The memory footprint is entirely static, front-loaded heap allocation.

---

### Question 3: What is the retrieval latency baseline (P50/P95/P99) and throughput?
- `MEASURED FACT` (Current In-Memory Hybrid, 30,085 records scanned):
  - **P50 Latency:** **60.05 ms** (SLA < 100 ms)
  - **P95 Latency:** **67.12 ms** (SLA < 150 ms)
  - **P99 Latency:** **73.25 ms** (SLA < 250 ms)
  - **Mean Latency:** **61.70 ms**
  - **Throughput:** **16.21 QPS** (single CPU core)
  - **Draft Leakage:** **0.0%** (0 draft records leaked across 100 draft-specific queries)
  - **Citation Validity:** **100.0%** (0 malformed or orphaned references)

---

### Question 4: Is SQLite FTS5 viable for this application? What are the tradeoffs?
- `MEASURED FACT`: SQLite FTS5 is natively available in the Linux environment without external dependencies.
- `MEASURED FACT`: FTS5 indexes all 30,085 records in **3.24 seconds**, producing a **354.91 MB** database file on disk.
- `MEASURED FACT`: FTS5 Standalone (BM25) delivers **P50 = 1.52 ms** and **157.86 QPS** (40x faster than current).
- `MEASURED FACT`: FTS5 + Hash Vector Hybrid delivers **P50 = 4.76 ms** and **114.44 QPS** (12x faster than current).
- `MEASURED FACT`: Neither FTS5 variant adds any persistent heap memory to Python (RSS Delta = **+0.0 MB**).
- `TRADEOFFS`:
  - *Advantage:* Instantaneous startup (0.001s vs 14.8s), near-zero Python RAM usage (~25–35 MB total RSS vs 942 MB), 10–40x faster retrieval.
  - *Disadvantage:* Pure BM25 lacks semantic term awareness (requires keeping the existing WFM query alias expansion layer in Python before executing the MATCH clause). Disk space increases by ~355 MB.

---

### Question 5: Can approved-only retrieval policy be preserved under FTS5 / hybrid?
- `MEASURED FACT`: **YES**. In the POC benchmark, FTS5 queries were constrained with `WHERE fts_records MATCH ? AND f.status = APPROVED`.
- `MEASURED FACT`: **0 draft records leaked** across all test runs. Citation validity remained at **100%**.

---

### Question 6: What happens to startup time and memory footprint under different architectures?
| Metric | Current In-Memory (30k) | Approved-Only In-Memory (1k) | SQLite FTS5 Standalone | SQLite FTS5 + Vector Hybrid |
| :--- | :--- | :--- | :--- | :--- |
| **Startup Time** | 12.82 s | **0.14 s** (92x faster) | **0.001 s** (12,000x faster) | **0.001 s** (12,000x faster) |
| **Peak Memory (HWM)** | 2,641 MB | ~70 MB (fresh process) | ~30 MB (fresh process) | ~30 MB (fresh process) |
| **Process RSS (Steady)** | 942–1,016 MB | **~50–70 MB** (15x less) | **~25–35 MB** (30x less) | **~25–35 MB** (30x less) |
| **P50 Latency** | 60.21 ms | **49.52 ms** | **1.52 ms** | **4.76 ms** |
| **Throughput** | 16.66 QPS | **19.81 QPS** | **157.86 QPS** | **114.44 QPS** |
| **Disk Overhead** | 0 MB (JSON file) | 0 MB (JSON file) | +354.91 MB SQLite | +354.91 MB SQLite |

---

### Question 7: How should draft records (29,080 records) be handled vs approved records (1,004 records)?
- `MEASURED FACT`: Approved records account for only 1,004 items (7.5 MB raw data). Draft records account for 29,080 items (195.5 MB raw data).
- `MEASURED FACT`: Learners, quizzes, and Ask WFM queries touch **only approved records**. Draft records are only accessed when an administrator reviews the curation queue (`/api/admin/curation/records`).
- `RECOMMENDATION`:
  1. Store all 30,085 records in SQLite table `knowledge_records` (indexed on `status`, `primary_topic`, `canonical_key`).
  2. The learner-facing retrieval index (in-memory or FTS5) should **strictly index the 1,004 approved records**.
  3. Curation administrative queries should paginate directly against the SQLite `knowledge_records` table using standard SQL `WHERE status = ? LIMIT ? OFFSET ?`.
  4. This eliminates ~200 MB of Python heap dictionaries and ~500 MB of unused vector structures completely.

---

## 3. Comprehensive Decision Matrix (Options A–E)

| Option | Architecture Description | Process RSS | Startup Time | P50 Latency | Complexity / Risk | Verdict |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Option A** | **Status Quo**: Load all 30,085 records from JSON into heap; index all in memory. | ~958 MB | 14.8 s | 60.1 ms | None (Current) | **REJECT** (High memory overhead, slow cold boot) |
| **Option B** | **Approved-Only In-Memory Index**: Load only 1,004 approved records into `KnowledgeIndex`; store draft records in SQLite for curation pagination. | **~50–70 MB** | **0.14 s** | **49.5 ms** | **Low risk**: Preserves exact verified code, 0 external dependencies, 15x RAM drop. | **RECOMMENDED (Phase 2 Immediate)** |
| **Option C** | **SQLite FTS5 Standalone**: Replace in-memory index with SQLite FTS5 virtual table using BM25 scoring. | ~25–35 MB | 0.001 s | 1.5 ms | Low-Medium: Needs query alias translation to match synonym recall. | **VIABLE (Alternate)** |
| **Option D** | **SQLite FTS5 + Vector Hybrid**: SQLite FTS5 filters top 20 candidates; in-memory vector cosine computes hybrid rerank. | **~25–35 MB** | **0.001 s** | **4.76 ms** | Medium: Combines FTS5 speed with exact hybrid semantic scoring. | **RECOMMENDED (Phase 2 Target)** |
| **Option E** | **PostgreSQL / External Engine**: Migrate to PostgreSQL + pgvector / Elasticsearch / Qdrant. | > 1,500 MB | Variable | Variable | **DISALLOWED**: Violates architecture constraints, adds Docker/network latency, unjustified for 30k records. | **DISALLOWED / REJECT** |

---

## 4. Definitive Recommendation for Phase 2 Implementation

We recommend a clean **Two-Stage Rollout** for Phase 2:

### Stage 2.1 (Immediate Win — Zero Semantic Risk):
- Modify `create_application()` to initialize `KnowledgeIndex` **only with approved records** (1,004 records).
- Move draft record persistence to the existing SQLite database (`ask_wfm.sqlite3`, table `knowledge_records`) so the Admin curation queue paginates directly via SQL.
- **Immediate Outcome:**
  - Process RSS drops from **958 MB $	o$ ~60 MB** (a **93% memory reduction**).
  - Application startup drops from **14.8s $	o$ 0.15s** (a **100x speedup**).
  - P50 retrieval latency drops from **60 ms $	o$ ~49 ms**.
  - 100% of existing 166 unit tests continue passing with zero modification to mathematical or retrieval logic.

### Stage 2.2 (Architectural Target — FTS5 + Vector Hybrid):
- Create an FTS5 virtual table for approved records in `ask_wfm.sqlite3`.
- Retrieval evaluates candidate matching via SQLite FTS5 and reranks top 20 candidates via `DeterministicEmbedding`.
- **Outcome:** Sub-5ms retrieval latency, 114+ QPS throughput, ~30 MB RSS footprint.

---

## 5. Phase 1 Sign-Off Checklist

- [x] Data-count discrepancy investigated and accounted for ($1,004 + 1 + 29,080 = 30,085$).
- [x] Automated regression test added to `tests/test_curation.py` (`test_curation_status_exhaustive_accounting`).
- [x] Full memory audit executed and documented (`PERFORMANCE_MEMORY_AUDIT.md`).
- [x] Golden query dataset constructed (`scratch/golden_retrieval_queries.json`, 26 queries).
- [x] Retrieval benchmark executed across 520 queries and documented (`PERFORMANCE_RETRIEVAL_BENCHMARK.md`).
- [x] SQLite FTS5 POC benchmark executed across 4 architectures (`scratch/poc_fts5_benchmark.py`).
- [x] Provenance, approved-only isolation, and deterministic math authority validated (0 leaks, 0 broken citations).
- [x] Accessibility claim in `PLATFORM_VALIDATION_REPORT.md` re-scoped to static ARIA structural validation.
- [x] 166 automated unit tests passing cleanly with 0 regressions.
- [x] Architectural changes paused at Decision Gate awaiting human authorization.
