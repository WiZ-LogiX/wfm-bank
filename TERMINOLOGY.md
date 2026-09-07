# WFM Platform Canonical Terminology Glossary

**Date:** September 6, 2026  
**Document:** `TERMINOLOGY.md`  
**Purpose:** Establish standardized, unambiguous terminology across UI copy, code symbols, API responses, and technical documentation.

---

## 1. Core Platform Concepts

| Canonical Term | Deprecated / Confused Terms | Definition | Context & Usage |
| :--- | :--- | :--- | :--- |
| **Knowledge Record** | Document, Chunk, Article, Snippet, Entry | An atomic unit of WFM institutional truth extracted from source files (concept, formula, definition, policy, metric). Identified by `knowledge_version_id`. | Used in Knowledge Bank, Curation, Citations, and Ask WFM evidence. |
| **Source / Provenance** | Citation, File, Origin, Reference | The physical, verifiable location where knowledge originated (e.g. `wfm-reference-24.md` line 1084, or `Cap Booking TTT.xlsx` sheet 'Definitions' range A190:C190). | Surfaced in citation cards, question metadata, and calculation assumptions. |
| **Approved** | Published, Active, Verified, Live | The governance status certifying that a knowledge record or question has passed human SME review and meets enterprise standards. | Required for retrieval in Ask WFM, eligibility for Question generation, and inclusion in Quizzes. |
| **Draft** | Unapproved, Inactive, Staging, Pending | Knowledge or questions that have been ingested or authored but have NOT undergone SME sign-off. | Excluded from ordinary Learner and Practitioner views; visible only in Admin curation/review queues. |
| **Question** | Item, Prompt, Problem, Test Question | A single multiple-choice, calculation, or short-answer assessment prompt backed by at least one approved knowledge source. Identified by `question_id` and `question_version_id`. | Managed in the Question Bank (`/questions`). |
| **Quiz** | Exam, Test, Assessment, Practice Session | A randomized sequence of approved questions generated for a specific user, topic, and difficulty to test retention and competence. | Taken at `/quiz`. Scored securely server-side. |
| **Assessment** | Final Exam, Certification | A formal, comprehensive evaluation evaluating practitioner readiness across core competencies (planned future capability; quizzes serve as formative assessments today). | Do not use "Assessment" interchangeably with a 5-question informal quiz. |
| **Calculator** | Math Tool, Formula, Script, Solver | A deterministic Python module implementing an exact mathematical formula from the Global WFM Standards Procedure without LLM interference. | Accessible at `/calculators`. Available as verified execution steps in Ask WFM. |
| **Ask WFM** | Chatbot, AI Search, Assistant, WFM Bot | The natural-language intelligence interface grounded strictly in approved knowledge records and deterministic calculations. | The conversational entry point at `/`. |

---

## 2. User Roles & Personas

| Role Name | Enum Key | Definition & Capabilities |
| :--- | :--- | :--- |
| **Learner** | `LEARNER` | Entry-level or developing WFM analyst focusing on training, knowledge acquisition, taking quizzes, and tracking topic mastery. Does NOT have access to question authoring or administrative curation. |
| **Practitioner** | `PRACTITIONER` | Experienced WFM specialist executing capacity plans, scheduling, and staffing models. Can access Ask WFM, run Calculators, and author/submit questions to the Question Bank for review. |
| **Administrator** | `ADMIN` | CoE Governance Lead or System Admin with full permissions: Knowledge Curation (approve/reject/archive), Question Bank review & approval, User Management, and security audit logs. |

---

## 3. Metric & Calculation Terminology

| Concept | Canonical Formula / Expression | Notes & Constraints |
| :--- | :--- | :--- |
| **Shrinkage Rate** | `Shrinkage Hours / Base Hours` | The percentage of paid time agents are unavailable for productive work. |
| **Base FTE** | `Workload Minutes / Interval Minutes` | Un-inflated net full-time equivalents required to handle pure volume. |
| **FTE with Shrinkage** | `Base FTE / (1 - Shrinkage Rate)` | Gross required FTE inflated for unavailability. Never multiply by `(1 + S)`. |
| **Occupancy** | `Transaction Hours / Production Hours` | Percentage of logged-in productive time handling contacts. `Occupancy + Availability = 100%`. |
| **Utilization** | `Production Hours / Present Hours (excl. NHT)` | Ratio of productive time to total present scheduled time. Distinct from Occupancy. |
| **Schedule Adherence** | `(In-Adherence Time) / (Scheduled Time)` | Temporal match of agent activity to scheduled activity at specific timestamp intervals. |
| **Schedule Conformance** | `Total Delivered Hours / Total Scheduled Hours` | Aggregate volume of hours worked regardless of temporal placement. |
| **Erlang C** | Deterministic queuing formula | Probability of wait, Service Level (% answered in threshold $T$), and Average Speed of Answer (ASA). |
| **Erlang A** | *Intentionally Deferred* | Erlang C variant modeling caller abandonment. Excluded from calculation engine until source material is verified. |

---

## 4. UI Consistency Guidelines

1. **Buttons & Actions:**
   - Use `"Start Quiz"` (never `"Take Test"` or `"Begin Exam"`).
   - Use `"Ask WFM"` (never `"Ask AI"` or `"Query Assistant"`).
   - Use `"Approve"` / `"Reject"` / `"Archive"` consistently across Knowledge and Questions.
   - Use `"Run Calculator"` (never `"Calculate Now"` or `"Solve"`).
2. **Status Badges:**
   - Green: `APPROVED` / `SUBMITTED` / `Active`
   - Amber: `IN_REVIEW` / `In Progress`
   - Blue: `DRAFT` / `Mode: Deterministic Math`
   - Red: `REJECTED` / `Disabled`
   - Grey: `ARCHIVED` / `Muted`
3. **Empty & Error Messaging:**
   - Always follow the three-part format:
     1. **WHAT HAPPENED**
     2. **WHY**
     3. **WHAT YOU CAN DO NEXT**
