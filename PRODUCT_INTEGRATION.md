# WFM Knowledge Bank & Question Platform
# Product Integration & Experience Architecture

**Date:** 2026-09-06  
**Status:** Completed & Verified  
**Auditor / Architect:** Antigravity (Senior WFM Consultant & Software Architect)  
**Workspace:** `/home/wiz/Documents/Codex/2026-09-04/WFM Knowledge Bank`

---

## 1. Executive Summary

Prior to this phase, the WFM Knowledge Bank platform comprised seven powerful but siloed subsystems:
1. **Source Ingestion Engine** (`wfm_ingestion`): 30,085 normalized knowledge records extracted from 74 files.
2. **Knowledge Curation & Approval** (`wfm_curation`): 1,004 foundational records approved, with an approved-only gate.
3. **Question Bank** (`wfm_questions`): Versioned, source-linked question items with approval workflows.
4. **Assessment & Quiz Engine** (`wfm_quiz`): Server-authoritative scoring and attempt tracking.
5. **Deterministic Calculation Engine** (`wfm_calculations`): 9 verified mathematical modules (21 formulas) with zero LLM hallucinations.
6. **Grounded Ask WFM Intelligence** (`wfm_ask`): Closed-book retrieval, optional LLM synthesis, and citation provenance.
7. **Authentication & RBAC** (`wfm_auth`): Scrypt password security, session management, and role-based permissions (`LEARNER`, `PRACTITIONER`, `ADMIN`).

While functionally robust in isolation, users experienced significant friction: dead-end answers, an obsolete manual `user-id` text field on quizzes, no central dashboard answering *"What should I do next?"*, no browser for approved knowledge, and no dedicated UI for running the 21 deterministic calculators.

The **Product Integration & UX Phase** resolves these gaps, transforming disconnected endpoints into a unified, seamless platform for **Learners**, **Practitioners**, and **Administrators**.

---

## 2. Information Architecture & Navigation

The platform now features a unified topbar navigation component (`wfm_ask/static/auth_nav.js`) styled in `wfm_ask/static/styles.css`, grouping pages into three distinct operational zones:

```
+---------------------------------------------------------------------------------------------------+
|  [W] WFM Platform  |  LEARN: Dashboard • Knowledge Bank • Quizzes • Progress  |  WORK: Ask WFM • Calculators  |  ADMIN: Curation • Questions • Users  |  [User Pill] [Logout]  |
+---------------------------------------------------------------------------------------------------+
```

### Navigation Structure
- **LEARN**:
  - `/dashboard`: Unified entry point answering "What should I do next?", displaying learning metrics and quick tools.
  - `/knowledge`: Browsable approved knowledge catalog with topic pills, search, and provenance inspector.
  - `/quiz`: Practice quizzes with session binding, pre-selected topics, and remediation review.
  - `/progress`: Dedicated topic mastery progress bars, strongest/weakest topics, and attempt history.
- **WORK**:
  - `/`: Grounded Ask WFM natural language interface with mode badges and cross-subsystem action buttons.
  - `/calculators`: Interactive deterministic calculator suite categorized by operational domain.
- **ADMIN** (Conditional: visible only to `ADMIN` and `PRACTITIONER` according to RBAC permissions):
  - `/curation`: Knowledge lifecycle review console and bulk approval.
  - `/questions`: Question Bank management and SME review workflows.
  - `/admin`: User accounts, role assignment, and security audit log.

---

## 3. Subsystem Integrations & User Journeys

### Journey A: Learner (Skill Development & Mastery)
1. **Entry via Dashboard (`/dashboard`)**:
   - The learner is greeted with four non-vanity metrics: *Quizzes Completed*, *Average Accuracy*, *Weakest Topic*, and *Strongest Topic*.
   - The *"What Should I Do Next?"* card evaluates their lowest-performing topic (or baseline topic if no attempts exist) and provides a direct one-click CTA: *"Start Practice Quiz in [Topic] ↗"*.
2. **Exploration via Knowledge Bank (`/knowledge`)**:
   - The learner browses approved institutional standards filtered by topic pills (e.g. *Capacity Planning*, *Erlang C*, *Adherence*).
   - Clicking any card opens a modal displaying the full definition/standard, formula, source provenance (workbook, sheet, cell, line), and actionable next steps:
     - *"Ask WFM about this topic"*
     - *"Practice this topic in Quiz Engine"*
3. **Assessment via Quiz Engine (`/quiz`)**:
   - The manual `user-id` text field has been eliminated; user identity is automatically bound to the authenticated server session.
   - When arriving from a knowledge record, dashboard card, or Ask WFM message, the topic selector automatically pre-selects that topic via `?topic=...`.
   - On completion, any incorrect answers render actionable links (*"Review topic in Knowledge Bank"*, *"Practice topic"*).
4. **Progress Tracking (`/progress`)**:
   - Visual progress bars depict percentage accuracy per WFM knowledge topic.
   - A full history table lists attempt dates, scores, topic breakdown, and review links.

---

### Journey B: Practitioner (Operational Analysis & Verification)
1. **Grounded Query via Ask WFM (`/`)**:
   - The practitioner enters a natural language query (e.g., *"How to calculate shrinkage?"* or *"What is the difference between occupancy and utilization?"*).
   - Responses display clear visual delineation between the synthesized answer, key points, deterministic calculation steps, and citations.
   - **Response Action Buttons**: Every response provides seamless cross-system shortcuts:
     - `✏️ Practice this topic`: Launches a quiz pre-filtered to the query topic.
     - `📖 Open Source Record`: Jumps directly to the source record in the Knowledge Bank browser (`/knowledge?id=...`).
     - `🧮 Run in Calculator`: Opens the related interactive calculator (`/calculators?calc=...`).
   - Clicking citations or related knowledge cards opens the exact approved record in the Knowledge Bank.
2. **Deterministic Calculations (`/calculators`)**:
   - The practitioner accesses the calculator landing page, grouped into 4 operational domains:
     - **Staffing**: FTE with Shrinkage, Base FTE, Headcount-to-FTE, Coverage Rate, Shrinkage Rate, Single-Tier Inflation, Multi-Tier Compound Shrinkage, Erlang C Staffing Solver.
     - **Performance**: Agent Occupancy, Agent Availability, Required Production Hours, Agent Utilization, Schedule Adherence, Schedule Conformance.
     - **Workload**: Comprehensive Workload & Erlangs, Traffic Intensity ($u$), Effective AHT with Concurrency.
     - **Finance**: Direct Cost per PPH, Estimated Gross Margin, Gross Margin Sensitivity Modeling.
   - Dynamic form generation loads default values, units, step sizes, and constraints.
   - Clicking *"Execute Verified Calculation"* runs the deterministic Python engine (zero LLM) and returns:
     - Final formatted result with units.
     - Step-by-step mathematical calculation trace.
     - Explicit assumptions and Global WFM Standards citations.

---

### Journey C: Administrator (Governance & Quality Assurance)
1. **Review Queues on Dashboard**:
   - When an administrator logs in, the dashboard displays the **Admin Review Queues** sidebar card:
     - *Pending Knowledge Curation*: Unreviewed draft records awaiting review.
     - *Pending Question Reviews*: Question Bank submissions awaiting SME approval.
     - *Total Platform Users*: Direct link to user administration.
2. **Curation & Question Management**:
   - Direct shortcuts navigate to `/curation` and `/questions` to approve, reject, or request revisions on knowledge and assessments.

---

## 4. API Endpoints Added & Enhanced

| Method | Path | Auth Gate | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/dashboard` | Authenticated | Returns deterministic user learning summary, weakest topic, next action, and admin queue counts. |
| `GET` | `/api/knowledge` | Authenticated | Lists approved-only knowledge records with optional `?topic=...`, `?q=...`, and pagination. |
| `GET` | `/api/knowledge/<id>` | Authenticated | Retrieves full details, provenance, and related records for an approved knowledge record (strictly returns 404 for unapproved/draft records). |
| `GET` | `/api/calculators` | Public / Authed | Returns metadata catalog for all 21 deterministic calculators, with optional `?domain=...` filtering. |
| `POST` | `/api/calculators/<key>/calculate` | Public / Authed | Executes verified calculation with parameter aliasing and validation error handling (returns 200, 422, or 404). |
| `GET` | `/dashboard`, `/knowledge`, `/calculators`, `/progress` | Browser | Static HTML page routing served with strict `Cache-Control: no-store, no-cache, must-revalidate`. |

---

## 5. Automated Verification & Testing

A comprehensive integration test suite has been implemented in `tests/test_product_integration.py` containing 19 test cases:
- `test_dashboard_unauthenticated_returns_401`
- `test_dashboard_learner_summary`
- `test_dashboard_admin_summary`
- `test_knowledge_list_unauthenticated_returns_401`
- `test_knowledge_list_strictly_excludes_draft_records` (security/integrity gate)
- `test_knowledge_list_filtering_and_search`
- `test_knowledge_get_record_approved_returns_200`
- `test_knowledge_get_draft_record_returns_404`
- `test_knowledge_get_nonexistent_record_returns_404`
- `test_calculators_catalog_listing`
- `test_calculators_catalog_domain_filter`
- `test_calculator_execute_fte_with_shrinkage_valid`
- `test_calculator_execute_erlang_c_staffing_valid`
- `test_calculator_execute_with_spec_aliases`
- `test_calculator_execute_validation_error_returns_422`
- `test_calculator_execute_unknown_calculator_returns_404`
- `test_static_routes_served_with_no_store_cache_control`
- `test_app_dashboard_summary_deterministic_behavior`
- `test_app_approved_knowledge_facade`

### Complete Test Suite Status
All **153 automated tests** across the entire platform pass with zero errors and zero regressions:
```
Ran 153 tests in 20.301s
OK
```
