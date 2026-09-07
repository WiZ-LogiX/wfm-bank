# WFM Knowledge Curation & Approval Architecture

## 1. Executive Summary & Problem Solved

### The Knowledge Approval Deadlock
When the WFM Knowledge Bank was initially ingested, 74 source documents (including the official 108-page Global WFM Standards markdown document and complex operational spreadsheets like `CAP Booking TTT.xlsx`) produced **30,085 normalized knowledge records**.

By design, the platform enforces a strict, zero-hallucination approval gate (`APPROVED_ONLY` mode):
```
I couldn't find enough approved knowledge to answer this reliably.
```
Because the ingestion pipeline defaulted all extracted records to `DRAFT` / `NOT_STARTED`, and no curation workflow or approval interface existed:
1. **Ask WFM** refused 100% of user queries (even standard definitions like "What is shrinkage?").
2. **Question Generation** refused to generate questions due to lack of eligible sources.
3. **Assessment Engine** had no approved pool to draw from.

### The Solution
The `wfm_curation` subsystem delivers a complete governance, curation, approval, and audit workflow that safely resolves the deadlock without blind approval or architecture replacement.

---

## 2. Governance Lifecycle & State Machine

Every knowledge version moves through an explicit state machine with audit trails.

### Allowed Statuses (`KNOWLEDGE_STATUSES`)
| Status | Description | Retrieval Eligibility |
| :--- | :--- | :--- |
| `DRAFT` | Initial extracted state from parser / ingestion | Excluded |
| `IN_REVIEW` | Submitted for expert technical or pedagogical review | Excluded |
| `APPROVED` | Formally approved by authorized curator; verified against standards | **Eligible** |
| `REJECTED` | Deemed inaccurate, obsolete, or containing unverified errors | Excluded |
| `ARCHIVED` | Superseded by newer standards or deprecated | Excluded |

### Permitted Transitions (`STATUS_TRANSITIONS`)
Transitions are enforced in code; illegal transitions raise `CurationError`:
```mermaid
stateDiagram-v2
    [*] --> DRAFT
    DRAFT --> IN_REVIEW: Submit for Review
    DRAFT --> APPROVED: Curator Override (with notes)
    IN_REVIEW --> APPROVED: Approve
    IN_REVIEW --> REJECTED: Reject
    IN_REVIEW --> DRAFT: Reset to Draft
    APPROVED --> ARCHIVED: Deprecate / Supersede
    APPROVED --> IN_REVIEW: Re-open for Revision
    REJECTED --> IN_REVIEW: Re-evaluate
    REJECTED --> DRAFT: Revise
    ARCHIVED --> DRAFT: Reactivate as Draft
```

- **Guardrail**: A record in `REJECTED` or `ARCHIVED` cannot jump directly to `APPROVED`. It must return to `IN_REVIEW` or `DRAFT` for re-verification.
- **Auditing**: Every transition records `actor`, `from_status`, `to_status`, `action`, `reason/notes`, and UTC timestamp.

---

## 3. Architecture & Data Persistence

The curation system integrates seamlessly with the existing Python + SQLite + local-file architecture.

### SQLite Schema
Curations and audit entries are stored in the SQLite application database (`ask_wfm.sqlite3`):

```sql
CREATE TABLE IF NOT EXISTS knowledge_curation (
    knowledge_version_id TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    reviewed_by TEXT NOT NULL,
    review_timestamp TEXT NOT NULL,
    review_comment TEXT,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_knowledge_curation_status ON knowledge_curation(status);

CREATE TABLE IF NOT EXISTS knowledge_curation_audit_log (
    audit_id TEXT PRIMARY KEY,
    knowledge_version_id TEXT NOT NULL,
    action TEXT NOT NULL,
    from_status TEXT,
    to_status TEXT NOT NULL,
    actor TEXT NOT NULL,
    reason TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_knowledge_curation_audit_version ON knowledge_curation_audit_log(knowledge_version_id, created_at);
CREATE INDEX IF NOT EXISTS idx_knowledge_curation_audit_time ON knowledge_curation_audit_log(created_at DESC);
```

### In-Memory & Retrieval Synchronization
1. On application startup, `KnowledgeCurationStore.apply_to_records(index.records)` hydrates in-memory records with the persisted approval statuses.
2. When a record is approved via CLI, API, or Web UI, the service updates both the persistent SQLite store and the in-memory `KnowledgeIndex` entries immediately.
3. Because `KnowledgeIndex._eligible()` and `KnowledgeSourceCatalog` evaluate status dynamically on each request without stale caching, approved records become available for natural-language answers and question generation instantaneously.

---

## 4. Safety Guardrails Against Blind Mass Approval

Automated or blind approval of the entire 30,085 corpus would be catastrophic:
- `CAP Booking TTT.xlsx` accounts for 27,096 records consisting of raw operational logs, local roster sheets, and cached `#REF!`/`#VALUE!` formula errors.
- Bulk approving everything would introduce hallucinations, contradict global standards, and corrupt quiz generation.

### Built-in Guardrails
1. **No Blank Mass Approvals**: Both `bulk_approve` and the CLI reject requests that do not specify at least one filter criterion (e.g. `source_file`, `topic`, `knowledge_type`, or `authority_class`).
2. **Explicit Confirmation**: Bulk approval and bootstrap actions strictly require `confirm=True` (or `--confirm` in CLI). Omitting confirmation raises `CurationError`.
3. **Mandatory Preview**: The UI and API support `/api/admin/curation/bulk/preview` allowing curators to verify exact candidate counts and sample records before committing.
4. **Deterministic Bootstrap Criteria**: The bootstrap seeding strictly isolates verified standards:
   - Source: `wfm-reference-24.md` (the official Global WFM Standards Procedure v24.0.0).
   - `authority_class: GLOBAL_STANDARD`.
   - `sensitivity: NORMAL_USER`.
   - `source_quality_flags: []` (strictly 0 cached formula errors, 0 missing ranges, 0 parser warnings).
   - Knowledge types: `DEFINITION`, `FORMULA`, `PROCEDURE`, `CONCEPT`, `WORKED_EXAMPLE`.

---

## 5. Web Curation Console (`/curation`)

A dedicated management interface is accessible at `/curation` (linked directly in topbar navigation across Ask WFM, Take a Quiz, and Question Bank).

### Key Features
1. **Live Stats Bar**: Displays total records, approval percentage, and counts by status (`APPROVED`, `IN_REVIEW`, `DRAFT`, `REJECTED`, `ARCHIVED`).
2. **Faceted Filtering**: Search query, status dropdown, knowledge type, authority level, topic text, and source filename.
3. **Interactive Curation List**: Paginated browsing (50 per page) with status pills, type tags, authority badges, and quality flag indicators.
4. **Detail & Provenance Inspector**:
   - Canonical statement and formatted formula block.
   - Context and extended definitions.
   - Origin audit displaying exact source file, line ranges (for Markdown) or sheet names and cell coordinates (for Excel).
   - Ingestion warnings and quality flags.
   - Complete governance audit trail timeline.
5. **Action Controls**:
   - `Submit for Review`, `Approve`, `Reject`, `Archive` with curator actor and notes inputs.
   - Modals for **Bootstrap Standards** and **Bulk Approval** with mandatory confirmation checkboxes.

---

## 6. CLI Reference (`wfm_curation`)

The curation package includes a CLI accessible via:
```bash
python3 -m wfm_curation.cli [GLOBAL_OPTIONS] COMMAND [COMMAND_OPTIONS]
```

### Global Options
- `--knowledge-json PATH`: Path to normalized knowledge JSON (default: `actual_ingestion_output/knowledge_records.json` or `$WFM_KNOWLEDGE_JSON`).
- `--database PATH`: SQLite database path (default: `ask_wfm.sqlite3` or `$WFM_ASK_DB`).

### Commands

#### 1. Display Statistics
```bash
python3 -m wfm_curation.cli stats
```
Displays total records, approval percentage, status breakdown, top topics, and top source files.

#### 2. List Records
```bash
python3 -m wfm_curation.cli list --status DRAFT --source wfm-reference --page 1 --page-size 20
```

#### 3. Inspect a Single Record
```bash
python3 -m wfm_curation.cli show <version_id>
```

#### 4. Approve a Single Record
```bash
python3 -m wfm_curation.cli approve <version_id> --actor "curator_user" --notes "Verified formula against v24 standard"
```

#### 5. Reject or Archive a Record
```bash
python3 -m wfm_curation.cli reject <version_id> --actor "qa_lead" --notes "Conflicting local policy"
python3 -m wfm_curation.cli archive <version_id> --actor "curator_user" --notes "Superseded by 2026 version"
```

#### 6. Bulk Approve with Safeguards
```bash
python3 -m wfm_curation.cli bulk-approve --source "wfm-reference-24.md" --type FORMULA --actor "lead_curator" --notes "Approved all global formulas" --confirm
```

#### 7. Deterministic Bootstrap
```bash
python3 -m wfm_curation.cli bootstrap --actor "bootstrap_admin" --notes "Initial seed of foundational standards" --confirm
```

#### 8. Audit Trail Inspection
```bash
python3 -m wfm_curation.cli audit --version-id <version_id> --limit 20
```

---

## 7. REST API Endpoints

All curation endpoints are mounted on the HTTP server:

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/admin/curation/stats` | Aggregated statistics (totals, status breakdown, topics, sources) |
| `GET` | `/api/admin/curation/records` | Filtered, paginated list of knowledge records |
| `GET` | `/api/admin/curation/records/{version_id}` | Detailed record inspection with full provenance |
| `POST` | `/api/admin/curation/records/{version_id}/approve` | Approve a single record (`{actor, notes}`) |
| `POST` | `/api/admin/curation/records/{version_id}/reject` | Reject a single record (`{actor, notes}`) |
| `POST` | `/api/admin/curation/records/{version_id}/archive` | Archive a single record (`{actor, notes}`) |
| `POST` | `/api/admin/curation/records/{version_id}/submit` | Submit a record for review (`{actor, notes}`) |
| `POST` | `/api/admin/curation/bulk/preview` | Preview count and sample of records matching bulk filters |
| `POST` | `/api/admin/curation/bulk/approve` | Execute filtered bulk approval (`{filters, actor, notes, confirm: true}`) |
| `POST` | `/api/admin/curation/bootstrap` | Execute deterministic bootstrap (`{actor, notes, confirm: true}`) |
| `GET` | `/api/admin/curation/audit` | Fetch governance audit log entries |

---

## 8. Verification Results

### Test Suite
- **51 unit and integration tests** passing in `0.78s`.
- Test suite covers:
  - SQLite persistence and atomic bulk transactions.
  - State machine transition rules and rejection of illegal jumps.
  - Safe bulk approval guardrails and preview accuracy.
  - Deterministic foundational bootstrap execution and quality flag isolation.
  - Ask WFM deadlock reproduction and resolution verification.
  - Grounded question generation eligibility.
  - CLI commands and HTTP API contracts.

### Live Corpus Verification (30,085 Records)
1. **Initial state**: 30,085 records all in `DRAFT`.
2. **Deterministic bootstrap execution**:
   - Identified and approved **1,004 foundational global standards** from `wfm-reference-24.md`.
   - Excluded all spreadsheet formulas containing error tokens (`#REF!`, `#VALUE!`).
   - Kept all 27,096 operational records from `CAP Booking TTT.xlsx` in `DRAFT`.
3. **Ask WFM live test**:
   - Query: `"What is shrinkage?"`
   - Result: `STATUS: ANSWERED`, retrieved grounded content with **5 traceable citations** pointing to `wfm-reference-24.md`.
4. **Invariant verification**:
   - Query: `"What is the CAP Booking TTT macro script?"`
   - Result: `STATUS: INSUFFICIENT_APPROVED_KNOWLEDGE`, refused with `"I couldn't find enough approved knowledge to answer this reliably."` and 0 citations.
