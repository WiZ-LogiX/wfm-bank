# WFM Knowledge Bank & Question Platform

An enterprise Workforce Management (WFM) Knowledge Platform, Cognitive Assessment Engine, and Deterministic Calculation Suite built for contact centers and BPO operations.

## Features

- **Knowledge Bank & Ask WFM**: Hybrid approved-only semantic/lexical retrieval engine indexing 1,028 verified WFM foundational records with 100% citation grounding.
- **Deterministic WFM Calculation Engine**: 21 production-grade calculation models across Staffing, Shrinkage, Attendance, Scheduling, Capacity Planning, and BPO Financial Modeling.
- **Cognitive Question Bank**: 87 curated questions spanning all 12 WFM operational domains and 5 cognitive complexity levels (Bloom's Taxonomy: Remember, Understand, Apply, Analyze, Evaluate) with 100% cell coverage.
- **Interactive Quiz Engine**: Dynamic quiz generation, multi-question assessment sessions, instant scoring, per-topic performance tracking, and gap analysis.
- **Role-Based Access Control (RBAC)**: Secure authentication system with CSRF protection, session management, audit trails, and strict role segregation (`ADMIN`, `PRACTITIONER`, `LEARNER`).
- **Knowledge Curation Workspace**: Multi-tiered review queues, conflict detection, record versioning, and auditable approval workflows.
- **Pure Python Standard Library + SQLite**: Lightweight zero-external-dependency deployment architecture with sub-50ms retrieval latency.

## Quick Start

### 1. Requirements
- Python 3.10+
- Git LFS (for large ingestion artifacts)

### 2. Run the Development Server
```bash
python3 -m wfm_ask.server --host 0.0.0.0 --port 8088
```

Open your browser to:
- **Application Portal**: [http://localhost:8088/](http://localhost:8088/)
- **Login**: [http://localhost:8088/login](http://localhost:8088/login)
- **Health Check**: [http://localhost:8088/api/health](http://localhost:8088/api/health)

### 3. Run Automated Tests
```bash
python3 -m unittest discover -s tests -p "test_*.py"
```
*(All 209 tests across 19 modules run in ~27 seconds.)*

## Default User Accounts

| Role | Username | Password | Permitted Views & Capabilities |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `AdminPass2026!` | Full platform control, User management (`/admin`), Curation queue (`/curation`), Question approvals |
| **Admin (Secondary)** | `wfmadmin` | `AdminPass2026!` | Backup administrator credentials |
| **Practitioner** | `practitioner` | `PractitionerPass@2026!` | Ask WFM, Calculators, Knowledge Bank, Question authoring |
| **Learner** | `learner` | `LearnerPass@2026!` | Ask WFM, Calculators, Knowledge Bank, Taking Quizzes, Progress tracking |

## Documentation Reference

- [`ARCHITECTURE.md`](ARCHITECTURE.md): System architecture, component interfaces, and failure domains.
- [`TECHNICAL_ARCHITECTURE.md`](TECHNICAL_ARCHITECTURE.md): Deep-dive into storage, caching, and concurrency models.
- [`CALCULATION_ENGINE.md`](CALCULATION_ENGINE.md): Mathematical formulations for all 21 WFM calculation models.
- [`QUESTION_BANK.md`](QUESTION_BANK.md): Question bank architecture, cognitive levels, and operational scenario types.
- [`AUTHENTICATION.md`](AUTHENTICATION.md): Security architecture, scrypt password hashing, session tokens, and RBAC matrix.
- [`KNOWLEDGE_CURATION.md`](KNOWLEDGE_CURATION.md): Curation tiers, editorial policies, and record governance.
