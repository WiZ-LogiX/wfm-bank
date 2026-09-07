# WFM Knowledge Bank & Question Platform: Product UX & Integration Audit

**Date:** September 6, 2026  
**Auditor:** WFM Center of Excellence & Product Engineering  
**Scope:** Full application inspection across authenticated roles (Learner, Practitioner, Administrator), APIs, web interface (`wfm_ask/static`), responsive viewports, and end-to-end user workflows.

---

## 1. Executive Summary

The WFM Knowledge Bank platform possesses a robust, mathematically sound, and rigorously grounded backend foundation:
- **30,085 normalized knowledge records** with **1,004 approved foundational records**.
- **Deterministic WFM Calculation Engine** with 21 registered formulas spanning Staffing, Shrinkage, Erlang C, Performance, Workload, Scheduling, and Finance.
- **Grounded Ask WFM intelligence** with source-grounded retrieval and strict approved-only gates.
- **Role-based access control (RBAC)**, session management, CSRF defense, and user data isolation.

However, prior to this integration phase, the user experience suffered from **subsystem fragmentation**. The features functioned as isolated silos rather than an integrated product:
1. **No Authenticated Dashboard:** Navigating to `/` loaded the Ask WFM chat directly, leaving users without orientation, recent history, weak-topic alerts, or guidance on "What should I do next?"
2. **Incoherent Navigation:** Navigation links were hardcoded differently across `index.html`, `quiz.html`, `questions.html`, `curation.html`, and `admin.html`, lacking a unified Learn / Work / Admin information architecture.
3. **Missing Knowledge Bank Browser:** While 1,004 records are approved, learners and practitioners had no UI to browse, search, or filter approved knowledge articles or inspect source provenance outside of free-text chat queries or admin curation.
4. **Unreachable Calculation Engine:** The 21 deterministic calculation modules existed only as backend Python functions and natural-language regex triggers, with no dedicated interactive calculator workspace.
5. **Disconnected Learning Loop:** After taking a quiz, learners saw mistakes but could not click to learn the underlying knowledge topic, ask Ask WFM about their errors, or track long-term topic mastery on a dedicated progress page.
6. **Confusing & Inconsistent Form Inputs:** For example, `quiz.html` contained an editable `<input id="user-id">`, asking authenticated users to type an arbitrary user ID, conflicting with session authentication and risking data leakage.

---

## 2. Evaluation of Core User Journeys

### Journey A — New WFM Learner
**Intended Path:**  
Login → Dashboard → Learn a topic → Read knowledge → Ask WFM → Practice questions → Take quiz → Review mistakes → View progress

* **Step 1: Login (`/login`)**
  - *Current State:* Functional username/password form with CSRF and error messages.
  - *Friction:* Redirects by default to `/` (Ask WFM chat) rather than a learning dashboard.
* **Step 2: Dashboard**
  - *Current State:* **Broken / Missing.** No dashboard existed. User landed on chat prompt with no guidance on where to start.
* **Step 3 & 4: Learn a Topic & Read Knowledge**
  - *Current State:* **Broken / Inaccessible.** No knowledge browsing interface existed for Learners. `/curation` is role-gated to Admins (403 Forbidden). Learners had no way to explore topics like Erlang C, Occupancy, or Shrinkage systematically.
* **Step 5: Ask WFM (`/`)**
  - *Current State:* Works well for specific queries. Returns citations and related items.
  - *Friction:* Lacked direct action buttons ("Practice this topic in a quiz", "Open related knowledge article", "Run calculator").
* **Step 6: Practice Questions & Take Quiz (`/quiz`)**
  - *Current State:* Generates quiz attempts from approved question pool.
  - *Friction:* Form demanded manual typing of `user_id` (pre-filled with `local-user`). Required users to guess topics; no dropdown of available approved topics.
* **Step 7: Review Mistakes**
  - *Current State:* Incorrect questions displayed with explanation and correct answer.
  - *Friction:* Did not link back to the Knowledge Bank source record or offer an "Ask WFM about this mistake" shortcut.
* **Step 8: View Progress**
  - *Current State:* Curbed inside an aside column on `/quiz`. No dedicated progress overview, no historical trend analysis, and no clear answer to "What WFM topics do I need to improve?"

---

### Journey B — WFM Practitioner
**Intended Path:**  
Login → Search for WFM concept → Ask WFM → Inspect sources → Run calculator → Create a question → Submit for review

* **Step 1 & 2: Search for WFM concept & Ask WFM**
  - *Current State:* Functional via chat query.
  - *Friction:* Practitioners wanting to look up standard definitions or formulas had to type full conversational prompts rather than browsing an indexed reference catalog.
* **Step 3: Inspect Sources**
  - *Current State:* Citations show markdown files or spreadsheet names and line/range coordinates.
  - *Friction:* No modal or drawer to view the full source context and metadata in-app.
* **Step 4: Run Calculator**
  - *Current State:* **Missing in UI.** If Ask WFM matched a formula intent (e.g. "How many FTE for workload 1000..."), it computed the result. But practitioners wanting to evaluate Erlang C staffing, calculate occupancy, model a multi-tier shrinkage waterfall, or test gross margin sensitivity had no interactive calculation tool.
* **Step 5 & 6: Create Question & Submit for Review (`/questions`)**
  - *Current State:* Accessible to Practitioners and Admins. Allows drafting questions and searching source records.
  - *Friction:* Creating a question version returned 404 due to URL path mismatch (`/api/admin/questions/versions/...` vs `/api/admin/questions/<id>/versions/...`).

---

### Journey C — Administrator
**Intended Path:**  
Login → Dashboard → Review knowledge → Approve knowledge → Review questions → Approve questions → Manage users → Review audit logs

* **Step 1: Login & Dashboard**
  - *Current State:* No executive dashboard showing pending review queues across Knowledge and Question Bank.
* **Step 2 & 3: Review & Approve Knowledge (`/curation`)**
  - *Current State:* Highly functional. Filtering, bulk approval, single approval, rejection, and audit trails work cleanly.
  - *Friction:* Curation UI is visually disconnected from the rest of the application. Topbar lacks links to user management.
* **Step 4 & 5: Review & Approve Questions (`/questions`)**
  - *Current State:* Filter by status (`DRAFT`, `IN_REVIEW`), approve/reject actions.
  - *Friction:* Missing direct link from curation approvals to question generation.
* **Step 6 & 7: Manage Users & Audit Logs (`/admin`)**
  - *Current State:* User listing, status toggle, role changes, and authentication audit logs work.
  - *Friction:* Isolated page not surfaced in navigation for administrators until injected by dynamic script.

---

## 3. Product Findings Matrix

| Dimension | Finding / Defect | Severity | Root Cause |
| :--- | :--- | :--- | :--- |
| **Information Architecture** | Topbar navigation varies across every HTML page; no clear grouping of LEARN vs WORK vs ADMIN. | **P0** | Hardcoded HTML topbars created incrementally across development phases. |
| **Navigation & Flow** | Missing authenticated Dashboard answering "What should I do next?" | **P1** | Platform started as single-page Ask WFM chat. |
| **Knowledge Access** | Learners and Practitioners cannot browse or search approved knowledge records. | **P0** | Curation endpoint `/api/admin/curation/records` is restricted to Admins; no public/learner endpoint exists. |
| **Calculators** | 21 deterministic WFM calculators exist in backend code but have no web UI. | **P1** | Calculation engine was built as Python library without web endpoints or UI landing page. |
| **Quiz UX & Security** | `quiz.html` has an open `<input id="user-id">` that contradicts authenticated session state. | **P0** | Leftover artifact from pre-authentication MVP. |
| **Integration: Ask WFM** | Ask WFM responses do not offer follow-up actions (practice, calculator, view knowledge). | **P1** | Chat response UI rendered plain text and citations without action hooks. |
| **Integration: Quiz Results** | Quiz results show mistakes but do not link to knowledge articles or provide remediation. | **P1** | Scoring output was isolated from knowledge retrieval catalog. |
| **Progress & Analytics** | Progress metrics were confined to a cramped sidebar on `quiz.html`. | **P1** | No dedicated Progress view synthesizing weak topics and historical attempts. |
| **Error / Empty States** | When search or quiz has no results, generic errors or blank states appear without actionable recovery. | **P2** | Missing standardized 3-part empty state component (What happened / Why / What next). |
| **Accessibility** | Interactive buttons lack descriptive ARIA labels; form controls lack clear label associations. | **P2** | Rapid prototype markup missing standard WCAG 2.1 AA attributes. |
| **Responsive Design** | Tables and two-column layouts on mobile screen widths (<768px) overflow horizontally. | **P2** | Static pixel min-widths and desktop-focused grid templates. |

---

## 4. Strengths of the Existing Platform

1. **Strict Grounding & Truthfulness:** Approved-only retrieval gate prevents hallucinated WFM guidance and keeps draft data completely sealed from end-users.
2. **Deterministic Calculation Core:** Zero-LLM math guarantees mathematical accuracy for critical contact center staffing formulas (Erlang C, shrinkage, occupancy).
3. **Rigorous Provenance:** Full citation traceability down to Excel workbook/sheet/cell ranges and markdown line numbers.
4. **Security & Data Isolation:** Strong CSRF token enforcement, session timeouts, role-based authorization, and user data isolation tests.
5. **Comprehensive Test Suite:** 134 automated unit and integration tests passing at 100%.

---

## 5. Prioritized Implementation Roadmap

- **P0 (Critical Architecture & Broken Flows):**
  1. Universal, role-aware topbar navigation via `auth_nav.js` with LEARN, WORK, and ADMIN sections.
  2. Implement `GET /api/knowledge` and `GET /api/knowledge/<id>` approved-only endpoints for learners and practitioners.
  3. Create `knowledge.html` Knowledge Bank browser with topic filtering, search, and provenance viewer.
  4. Fix `quiz.html` user ID binding to automatically use authenticated session user.
  5. Implement `GET /api/calculators` and `POST /api/calculators/<key>/calculate` backend facades and create `calculators.html`.

- **P1 (Core Product Integrations):**
  1. Build authenticated Dashboard (`dashboard.html`, `/api/dashboard`) highlighting "What should I do next?", weak topics, and quick actions.
  2. Integrate Ask WFM responses with action buttons: "Practice Topic", "Run Calculator", "Open Knowledge".
  3. Build dedicated Progress experience (`progress.html`) showing topic accuracy, strengths, weaknesses, and quiz history.
  4. Connect Quiz results to Knowledge Bank review.

- **P2 (Design Polish & Consistency):**
  1. Standardize Terminology across UI and documentation (`TERMINOLOGY.md`).
  2. Implement structured 3-part Error and Empty states (What Happened / Why / What Next).
  3. Enhance mobile responsiveness and keyboard accessibility.
