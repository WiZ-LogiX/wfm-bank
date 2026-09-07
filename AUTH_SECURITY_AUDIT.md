# Authentication, Authorization, and RBAC Security Audit

> **Date:** 2026-09-06  
> **Auditor:** Antigravity (Senior Security Architect & WFM Consultant)  
> **Target:** WFM Knowledge Bank Platform (`wfm_ask`, `wfm_quiz`, `wfm_questions`, `wfm_curation`, `wfm_retrieval`)  
> **Status:** Completed Prior to Implementation  

---

## 1. Executive Summary

This security audit investigates identity, authorization, resource isolation, session handling, state-changing requests, and audit integrity across the WFM Knowledge Bank and Question Platform.

Currently, the application operates in an **open internal trust model** with **zero server-side authentication, session validation, or role-based access control (RBAC)**. Critical administrative capabilities (such as bulk knowledge approval, question approval, and AI question generation) and private learner data (such as quiz scores, attempt histories, and performance metrics) are exposed without access controls.

---

## 2. Current Identity Model

| Component | Current Implementation | Security Deficiency |
|:---|:---|:---|
| **User Identity Store** | No user table exists in SQLite (`ask_wfm.sqlite3`). | No user accounts, credentials, or server-persisted user records exist. |
| **Authentication Credential** | None. No passwords, tokens, or SSO. | Requests are accepted anonymously without identity verification. |
| **Quiz Identity** | Client provides `user_id` string in request payload or query parameter (`/api/quizzes`, `/api/users/<user_id>/...`). | Server trusts client-supplied string; any client can specify any arbitrary `user_id` (e.g. `employee-1`). |
| **Quiz Attempt Token** | Per-attempt `access_token` generated via `secrets.token_urlsafe(32)` and hashed (`token_hash` in `wfm_quiz/store.py`). | Protects attempt verification if attempt ID is guessed, but provides zero identity authentication for the user. |
| **Curation Identity** | Client supplies `actor` string in JSON body or CLI argument (e.g. `{"actor": "lead_curator"}`). | Server records whatever string the client supplies into the audit log; no verification of who the caller is. |
| **Question Author Identity** | Client supplies `created_by` or `actor` in request payload. | An author can claim to be any reviewer or admin. |

---

## 3. Current Authorization Model

The application enforces **zero server-side authorization**:
1. **No Session Checks**: The HTTP request handler (`AskWfmRequestHandler` in `wfm_ask/server.py`) does not inspect session cookies, Authorization headers, or user identity before dispatching requests.
2. **URL-Only Convention**: Routes are categorized under `/api/admin/*`, but this is solely a URL path convention. Any anonymous GET or POST request to `/api/admin/*` is executed immediately.
3. **No Role Verification**: There are no checks to distinguish between Learners, Practitioners, and Administrators.

---

## 4. Client-Controlled Identity Values

The following table catalogs every endpoint where identity parameters are accepted from the client:

| HTTP Method | Route | Parameter | Current Behavior | Threat / Vulnerability |
|:---|:---|:---|:---|:---|
| `POST` | `/api/quizzes` | `payload["user_id"]` | Persisted into `quiz_attempts.user_id`. | An attacker can launch quizzes under another user's name. |
| `POST` | `/api/quizzes/{id}/submit` | `payload["user_id"]` | Validated against attempt record. | Allows attacker who created attempt to manipulate victim's progress. |
| `GET` | `/api/quizzes/{id}` | `query["user_id"]` | Validated against attempt record. | Client-supplied identity. |
| `GET` | `/api/users/{user_id}/quiz-history` | URL path `{user_id}` | Returns all quiz attempts for `{user_id}`. | **Broken Object Level Authorization (BOLA)**: User A can view User B's entire test history. |
| `GET` | `/api/users/{user_id}/quiz-performance` | URL path `{user_id}` | Returns performance statistics for `{user_id}`. | **BOLA**: User A can view User B's competency scores and weakness areas across all topics. |
| `POST` | `/api/admin/questions` | `payload["created_by"]` | Stored in `question_versions.created_by`. | Attacker can spoof question author identity. |
| `POST` | `/api/admin/questions/generate` | `payload["created_by"]` | Stored in generated questions. | Attacker can attribute generated questions to any user. |
| `POST` | `/api/admin/questions/{id}/versions/{v}/submit` | `payload["actor"]` | Stored in `question_audit_log.actor`. | Attacker can spoof submitter identity in audit log. |
| `POST` | `/api/admin/questions/{id}/versions/{v}/review` | `payload["actor"]` | Stored in `question_versions.reviewed_by` and audit log. | Attacker can approve questions pretending to be a manager or senior examiner. |
| `POST` | `/api/admin/questions/{id}/versions/{v}/archive` | `payload["actor"]` | Stored in `question_audit_log.actor`. | Attacker can archive questions spoofing admin identity. |
| `POST` | `/api/admin/curation/records/{v}/approve` | `payload["actor"]` | Stored in `knowledge_curation.actor` & audit log. | Attacker can approve knowledge claiming to be any curator. |
| `POST` | `/api/admin/curation/records/{v}/reject` | `payload["actor"]` | Stored in `knowledge_curation.actor` & audit log. | Attacker can reject knowledge claiming to be QA lead. |
| `POST` | `/api/admin/curation/records/{v}/archive` | `payload["actor"]` | Stored in `knowledge_curation.actor` & audit log. | Attacker can archive records claiming to be admin. |
| `POST` | `/api/admin/curation/records/{v}/submit` | `payload["actor"]` | Stored in `knowledge_curation.actor` & audit log. | Attacker can submit records claiming to be author. |
| `POST` | `/api/admin/curation/bulk/approve` | `payload["actor"]` | Stored in audit log for hundreds/thousands of records. | Attacker can execute mass approval attributing actions to any actor. |
| `POST` | `/api/admin/curation/bootstrap` | `payload["actor"]` | Stored in audit log. | Attacker can bootstrap foundational records. |

---

## 5. Admin Endpoints Inventory

Every route listed below is currently completely unauthenticated:

```
GET  /api/admin/questions
GET  /api/admin/questions/{id}
GET  /api/admin/questions/{id}/audit
GET  /api/admin/knowledge-sources
GET  /api/admin/curation/stats
GET  /api/admin/curation/records
GET  /api/admin/curation/records/{id}
GET  /api/admin/curation/audit
POST /api/admin/questions/generate
POST /api/admin/questions
POST /api/admin/questions/{id}/versions
POST /api/admin/questions/{id}/versions/{id}/submit
POST /api/admin/questions/{id}/versions/{id}/review
POST /api/admin/questions/{id}/versions/{id}/archive
POST /api/admin/curation/bulk/preview
POST /api/admin/curation/bulk/approve
POST /api/admin/curation/bootstrap
POST /api/admin/curation/records/{id}/approve
POST /api/admin/curation/records/{id}/reject
POST /api/admin/curation/records/{id}/archive
POST /api/admin/curation/records/{id}/submit
```

---

## 6. User-Specific Resources & Data Isolation Vulnerabilities

1. **Quiz History Exposure (`/api/users/{user_id}/quiz-history`)**:
   - Issue: Accepts `{user_id}` directly from URL path without verifying caller identity.
   - Impact: Violation of confidentiality; any learner or unauthenticated client can scrape all employees' quiz histories, timestamps, scores, and answered questions.
2. **Quiz Performance Exposure (`/api/users/{user_id}/quiz-performance`)**:
   - Issue: Directly returns aggregated metrics for the requested `{user_id}`.
   - Impact: Unauthorized competitive surveillance between employees or exposure of employee training deficiencies.
3. **Quiz Progress Contamination**:
   - Issue: Since `/api/quizzes` allows passing any `user_id`, a malicious user can run multiple failing quiz attempts under a colleague's `user_id`, deliberately depressing their aggregate score in `quiz_progress`.

---

## 7. Audit Log Integrity & Non-Repudiation Failures

The system contains two audit logging systems:
- `knowledge_curation_audit_log` (`wfm_curation/store.py`)
- `question_audit_log` (`wfm_questions/store.py`)

**Vulnerabilities**:
1. **Audit Spoofing**: Because the `actor` field is populated from unverified client payloads, an attacker performing destructive actions (e.g. rejecting valid knowledge or archiving approved exam questions) can write `"actor": "security_admin"`.
2. **Lack of Non-Repudiation**: In an incident investigation, audit log entries cannot be proven because they do not link to an authenticated server-side user session or ID.

---

## 8. Potential Privilege Escalation & Exploit Paths

### Path 1: Knowledge Base Poisoning
1. An attacker sends a `POST` request to `/api/admin/curation/bulk/approve` with `filters={"source_file": "..."}` and `confirm=true`.
2. The server executes the approval immediately.
3. Unverified or inaccurate draft records become `APPROVED`, which causes `AskWfmService` to immediately index and serve them to all users as authoritative facts.

### Path 2: Exam Integrity Compromise
1. A learner navigates to `/questions` (or calls `/api/admin/questions` directly).
2. The learner can view all draft and unapproved questions, review comments, and answer keys.
3. The learner can approve their own questions by sending a review request with `action: "APPROVE"`.

### Path 3: Cross-Site Request Forgery (CSRF)
1. Currently, no anti-CSRF tokens or custom request validation exists.
2. Once browser session cookies are introduced, if an admin visits an external website while authenticated, a cross-origin form submission or fetch could trigger administrative actions (e.g. bulk approval or question deletion) unless CSRF protection and SameSite cookie attributes are enforced.

---

## 9. Security Requirements for Implementation

Based on this audit, the following security architecture must be implemented:

1. **User Store & Model**:
   - Persistent SQLite `users` table with `id`, `username`, `password_hash`, `display_name`, `role` (`LEARNER`, `PRACTITIONER`, `ADMIN`), `status` (`ACTIVE`, `DISABLED`), and timestamps.
2. **Cryptographic Password Security**:
   - Secure modern password hashing using `hashlib.scrypt` (or standard library PBKDF2-HMAC-SHA256 with $\ge 600,000$ iterations and 16-byte cryptographically secure salt). Plain SHA-256 is strictly prohibited.
3. **Server-Side Session Management**:
   - Persistent SQLite `sessions` table storing `session_id` (`secrets.token_urlsafe(32)`), `user_id`, `created_at`, `expires_at`, `last_activity_at`.
   - Cookies must have `HttpOnly`, `SameSite=Lax` (or `Strict`), and `Path=/`.
4. **Strict Server-Derived Identity**:
   - `user_id` and `actor` must be extracted from the authenticated session, **never** trusted from client request bodies or query parameters.
   - For `/api/users/me/quiz-history` or `/api/users/{user_id}/quiz-history`, non-admins can only access their own data.
5. **Role-Based Access Control (RBAC) Enforcement**:
   - `LEARNER`: Read-only access to approved knowledge, Ask WFM, own quizzes, calculators.
   - `PRACTITIONER`: Learner privileges + question authoring & editing their own draft questions.
   - `ADMIN`: Full administrative control, knowledge curation, question approval, user management.
   - Unauthenticated access returns `HTTP 401 Unauthorized`; insufficient role returns `HTTP 403 Forbidden`.
6. **CSRF & State-Changing Request Defense**:
   - CSRF protection for all state-changing endpoints (POST/PUT/DELETE) via double-submit CSRF cookie/header token and SameSite cookie enforcement.
7. **Rate Limiting & Abuse Defense**:
   - In-memory / SQLite tracking of failed login attempts to prevent brute-force attacks (lockout/cooldown after consecutive failures).
8. **Audit Log Hardening**:
   - All audit log entries must automatically record the authenticated session user's `username` / `user_id`.

---

## 10. Audit Sign-Off

The audit is complete. Implementation will proceed according to the prioritized architecture specified above.
