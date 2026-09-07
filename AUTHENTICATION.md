# WFM Knowledge Bank & Question Platform
# Authentication, Authorization & Role-Based Access Control (RBAC)

**Specification & Operating Guide**  
**Version:** 1.0.0  
**Status:** Implemented & Verified  
**Coverage:** 112 Tests Passing (28 Dedicated Security Tests)  

---

## 1. Executive Summary & Security Principles

The Authentication, Authorization, and RBAC subsystem (`wfm_auth`) provides enterprise-grade identity, access control, and user data isolation for the internal WFM Knowledge Bank platform. Grounded in zero-trust web security best practices, the subsystem adheres to the following foundational principles:

1. **Defense-in-Depth**: Every layer—database, domain service, HTTP request router, and frontend navigation—enforces strict authorization.
2. **Server-Authoritative Identity**: The server never trusts client-supplied identifiers (`user_id`, `actor`, `created_by`). All mutating actions and queries bind strictly to the server-verified session.
3. **Broken Object Level Authorization (BOLA) Prevention**: Personal assessment history, progress, and performance records are strictly isolated. User A cannot view or manipulate User B's records under any circumstance.
4. **Zero External Cryptographic Dependencies**: Employs Python 3.12 standard library `hashlib.scrypt` (N=16384, r=8, p=1) and `secrets.SystemRandom`, eliminating brittle native C extensions while exceeding OWASP password hashing standards.
5. **Session-Bound CSRF Defense**: State-changing requests made via ambient cookie authentication require matching `X-CSRF-Token` headers. API clients authenticating via explicit `Authorization: Bearer` headers are safely accommodated.
6. **Brute-Force & Rate-Limiting Protection**: Exponential sliding-window lockout halts credential-stuffing and automated password guessing against user accounts.
7. **Append-Only Security Audit Trail**: Every authentication event, role change, status update, and unauthorized access attempt is immutably logged with actor provenance and client IP metadata.

---

## 2. Architecture & Package Structure

The authentication subsystem is implemented as an independent, modular package (`wfm_auth`) fully integrated with `wfm_ask`, `wfm_questions`, `wfm_quiz`, and `wfm_curation`:

```
wfm_auth/
├── __init__.py         # Public exports (models, service, rbac, crypto, csrf)
├── models.py           # Dataclasses, Enums, and custom Exception hierarchy
├── crypto.py           # scrypt password hashing, verification, secure token generation
├── store.py            # SQLite schema (users, sessions, failed_logins, auth_audit_log)
├── providers.py        # Authentication provider abstraction (Local & Entra ID stub)
├── rbac.py             # Permission definitions, role mapping, and authorization guards
├── csrf.py             # CSRF token validation engine
└── service.py          # AuthService facade, user lifecycle, sessions, and lockout
```

### Database Schema

The subsystem initializes four dedicated tables in the platform SQLite database (`ask_wfm.sqlite3`), with foreign key constraints and automated indexing:

```sql
-- Authenticated user records
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    username TEXT UNIQUE NOT NULL COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    display_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('LEARNER', 'PRACTITIONER', 'ADMIN')),
    status TEXT NOT NULL CHECK(status IN ('ACTIVE', 'DISABLED')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    last_login_at TEXT
);

-- Active server-side sessions
CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    last_activity_at TEXT NOT NULL,
    csrf_token TEXT NOT NULL,
    ip_address TEXT,
    user_agent TEXT
);

-- Rate limiting and lockout tracker
CREATE TABLE IF NOT EXISTS failed_logins (
    key TEXT PRIMARY KEY,
    attempt_count INTEGER NOT NULL DEFAULT 0,
    last_attempt_at TEXT NOT NULL,
    locked_until TEXT
);

-- Append-only security audit log
CREATE TABLE IF NOT EXISTS auth_audit_log (
    audit_id TEXT PRIMARY KEY,
    action TEXT NOT NULL,
    user_id TEXT,
    username TEXT,
    actor TEXT NOT NULL,
    details TEXT NOT NULL,
    ip_address TEXT,
    created_at TEXT NOT NULL
);
```

---

## 3. User Roles & Permission Matrix

The platform implements three explicit user roles with strictly segregated privileges:

| Permission | Description | `LEARNER` | `PRACTITIONER` | `ADMIN` |
| :--- | :--- | :---: | :---: | :---: |
| `ASK_WFM` | Query Ask WFM against approved knowledge | **Yes** | **Yes** | **Yes** |
| `BROWSE_KNOWLEDGE` | Search and inspect approved knowledge records | **Yes** | **Yes** | **Yes** |
| `TAKE_QUIZ` | Start and submit quizzes; view personal score | **Yes** | **Yes** | **Yes** |
| `VIEW_OWN_HISTORY` | Access personal quiz history and performance | **Yes** | **Yes** | **Yes** |
| `USE_CALCULATORS` | Execute deterministic WFM mathematical calculators | **Yes** | **Yes** | **Yes** |
| `CREATE_QUESTIONS` | Author draft questions in Question Bank | No | **Yes** | **Yes** |
| `EDIT_OWN_QUESTIONS` | Modify authored draft questions | No | **Yes** | **Yes** |
| `SUBMIT_QUESTIONS` | Submit draft questions for review | No | **Yes** | **Yes** |
| `VIEW_MANAGEMENT_QUESTIONS` | View question management pipeline & audit log | No | **Yes** | **Yes** |
| `APPROVE_QUESTIONS` | Approve or reject submitted questions | No | No | **Yes** |
| `ARCHIVE_QUESTIONS` | Archive deprecated question versions | No | No | **Yes** |
| `GENERATE_QUESTIONS` | Trigger AI/deterministic question generation | No | No | **Yes** |
| `CURATE_KNOWLEDGE` | Access curation console; view records & audit | No | No | **Yes** |
| `APPROVE_KNOWLEDGE` | Approve, reject, or archive knowledge records | No | No | **Yes** |
| `BULK_APPROVE_KNOWLEDGE` | Execute bulk approval workflows | No | No | **Yes** |
| `BOOTSTRAP_KNOWLEDGE` | Trigger foundational seed bootstrap | No | No | **Yes** |
| `MANAGE_USERS` | Create users, toggle status, reset passwords | No | No | **Yes** |
| `MANAGE_ROLES` | Promote or demote user roles | No | No | **Yes** |
| `VIEW_ALL_USER_DATA` | Access any user's quiz records and progress | No | No | **Yes** |

---

## 4. Authentication Mechanisms

### Local Authentication Provider (`LocalAuthenticationProvider`)

- **Password Hashing Algorithm**: `scrypt` with standard parameters:
  - CPU/memory cost: $N = 16384$ ($2^{14}$)
  - Block size: $r = 8$
  - Parallelization: $p = 1$
  - Salt: 16 cryptographically random bytes via `secrets.token_bytes(16)`
  - Storage format: `scrypt$16384$8$1$<hex_salt>$<hex_hash>`
- **Constant-Time Verification**: Verification utilizes `hmac.compare_digest` to eliminate timing attacks.
- **Minimum Password Complexity**: Enforces an 8-character minimum length constraint.

### Microsoft Entra ID (OIDC / OAuth 2.0 PKCE Stub)

The platform provides a pluggable provider interface (`AuthenticationProvider`) and an enterprise-ready stub (`MicrosoftEntraAuthenticationProvider`). When configured with `ENTRA_CLIENT_ID`, `ENTRA_TENANT_ID`, and `ENTRA_CLIENT_SECRET`, it validates Microsoft Entra ID ID tokens, maps Azure AD security groups or App Roles to local roles (`LEARNER`, `PRACTITIONER`, `ADMIN`), and issues local session tokens.

---

## 5. Session Management & Cookie Security

When a user logs in via `POST /api/auth/login`:
1. The server generates a 32-byte URL-safe cryptographic session ID and a separate 32-byte CSRF token.
2. The session is stored in SQLite with timestamps and IP/User-Agent metadata.
3. The server sets two secure cookies in the HTTP response:
   - `wfm_session=<session_id>; Path=/; HttpOnly; SameSite=Lax`
   - `wfm_csrf=<csrf_token>; Path=/; SameSite=Lax`

### Cookie Properties
- `HttpOnly`: Prevents JavaScript on the page from reading the `wfm_session` cookie, completely neutralizing session theft via Cross-Site Scripting (XSS).
- `SameSite=Lax`: Instructs browsers not to send cookies on cross-origin mutating requests, stopping cross-site request forgery attacks at the browser level.
- `wfm_csrf`: Deliberately non-HttpOnly so that legitimate single-page application scripts can read the token and attach it to the `X-CSRF-Token` header.

### Session Invalidation & Expiration
- Sessions have a configurable TTL (default: 86,400 seconds / 24 hours).
- `POST /api/auth/logout` deletes the session from SQLite and issues expired `Max-Age=0` cookies.
- Changing a user's password immediately purges all active sessions for that user.
- Disabling a user account immediately purges all active sessions for that user.
- Expired sessions are pruned automatically upon startup and during periodic sweeps.

### API & CLI Bearer Token Support
Automated scripts, microservices, and CLI tools can supply session tokens via the standard header:
`Authorization: Bearer <session_id>`
Requests authenticated via explicit Bearer headers are exempt from CSRF token requirements.

---

## 6. CSRF Defense Architecture

State-changing requests (`POST`, `PUT`, `DELETE`, `PATCH`) are protected by a Double-Submit Cookie pattern:
1. When authenticated via cookies, the client must transmit the CSRF token in the `X-CSRF-Token` request header.
2. The server compares `request.headers["X-CSRF-Token"]` against `session.csrf_token` using constant-time `hmac.compare_digest`.
3. If the header is missing or does not match, the server immediately aborts the request with `HTTP 403 Forbidden` (`csrf_validation_failed`).
4. Exemptions:
   - Safe HTTP methods (`GET`, `HEAD`, `OPTIONS`, `TRACE`).
   - Pre-authentication endpoints (`/api/auth/login`, `/api/health`).
   - Direct API requests using `Authorization: Bearer <token>`.

---

## 7. Rate Limiting & Brute-Force Lockout

To protect accounts against automated credential attacks:
1. Failed login attempts are recorded in SQLite keyed by combined client IP and target username (`<ip>:<username>`).
2. If 5 consecutive failed attempts occur within a 15-minute window, the key is locked for 300 seconds (5 minutes).
3. Any login attempts during the lockout window are rejected immediately with `HTTP 429 Too Many Requests`:
   ```json
   {
     "error": "rate_limited",
     "message": "Too many failed login attempts. Account is locked for 298 seconds."
   }
   ```
4. A single successful login resets the failed counter to zero.

---

## 8. Server-Enforced User Data Isolation (BOLA Defense)

To prevent Broken Object Level Authorization:
- **Quiz Attempts (`POST /api/quizzes`)**: The server completely ignores any `user_id` passed in the client JSON body and overrides it with `payload["user_id"] = user.id`. A malicious user cannot launch attempts on behalf of another user.
- **Quiz Submissions (`POST /api/quizzes/<id>/submit`)**: The submission is bound strictly to `user.id`.
- **Quiz History & Performance (`GET /api/users/<id>/quiz-history`, `/api/users/<id>/quiz-performance`)**:
  - The server verifies `can_access_user_data(user, target_user_id)`.
  - If `target_user_id == "me"`, it resolves to `user.id`.
  - If `target_user_id != user.id` and `user.role != ADMIN`, access is denied with `HTTP 403 Forbidden`.
  - Only Administrators have global visibility into all users' assessments.
- **Audit Logs**: All audit trails (`auth_audit_log`, `knowledge_curation_audit_log`, `question_audit_log`) derive `actor` strictly from `user.username`, eliminating audit log spoofing.

---

## 9. Self-Lockout Prevention

The system enforces strict administrative resilience:
- `count_active_admins()` verifies the number of active users possessing the `ADMIN` role.
- An Administrator cannot disable their own account if they are the sole remaining active Administrator.
- An Administrator cannot demote their own role to `PRACTITIONER` or `LEARNER` if they are the sole remaining active Administrator.
- Attempts to do so raise `AuthorizationError` and return `HTTP 400 Bad Request`.

---

## 10. Default Administrator Bootstrap & Credential Rotation

On the initial application startup, if no active Administrator exists in the database:
- An initial Administrator is automatically provisioned.
- **Username**: `admin`
- **Initial Password**: Supplied securely via the `WFM_ADMIN_INITIAL_PASSWORD` environment variable (if not supplied, a secure random one-time token is generated; never hardcoded).
- **Compromised Password Blacklist**: Previously exposed credentials (e.g. initial demo keys) are permanently revoked and cannot be set or reused.
- A `USER_CREATED` audit log entry is recorded with actor `system_bootstrap`.

---

## 11. REST API Reference

### Authentication Endpoints

#### `POST /api/auth/login`
Authenticates user credentials and returns session tokens and cookies.
- **Request Body**:
  ```json
  { "username": "admin", "password": "<configured_admin_password>" }
  ```
- **Response (200 OK)**:
  ```json
  {
    "status": "authenticated",
    "user": {
      "id": "usr_704b...",
      "username": "admin",
      "display_name": "System Administrator",
      "role": "ADMIN",
      "status": "ACTIVE",
      "created_at": "2026-09-06T...",
      "updated_at": "2026-09-06T...",
      "last_login_at": "2026-09-06T..."
    },
    "csrf_token": "j8fL2...",
    "session_id": "X9pQ1..."
  }
  ```
- **Cookies Set**:
  - `wfm_session=<session_id>; Path=/; HttpOnly; SameSite=Lax`
  - `wfm_csrf=<csrf_token>; Path=/; SameSite=Lax`

#### `GET /api/auth/me`
Returns details of the currently authenticated user.
- **Response (200 OK)**:
  ```json
  {
    "authenticated": true,
    "user": { ... },
    "role": "ADMIN",
    "csrf_token": "j8fL2..."
  }
  ```
- **Response (401 Unauthorized)** if unauthenticated.

#### `POST /api/auth/logout`
Terminates the active session and clears authentication cookies.
- **Headers**: `X-CSRF-Token: <token>`
- **Response (200 OK)**:
  ```json
  { "status": "logged_out" }
  ```

---

### User Administration Endpoints (`ADMIN` Role Required)

#### `GET /api/admin/users`
Lists all user accounts with pagination.
- **Query Params**: `limit` (default: 100), `offset` (default: 0)
- **Response (200 OK)**:
  ```json
  {
    "total": 4,
    "users": [ ... ]
  }
  ```

#### `POST /api/admin/users`
Creates a new user account.
- **Headers**: `X-CSRF-Token: <token>`
- **Request Body**:
  ```json
  {
    "username": "sarah.connor",
    "password": "InitialPassword2026!",
    "display_name": "Sarah Connor",
    "role": "PRACTITIONER",
    "status": "ACTIVE"
  }
  ```
- **Response (201 Created)**: User record object.

#### `PATCH /api/admin/users/<id>/status`
Updates account status (`ACTIVE` or `DISABLED`).
- **Headers**: `X-CSRF-Token: <token>`
- **Request Body**:
  ```json
  { "status": "DISABLED" }
  ```
- **Response (200 OK)**: Updated user record.

#### `PATCH /api/admin/users/<id>/role`
Promotes or demotes user role (`LEARNER`, `PRACTITIONER`, `ADMIN`).
- **Headers**: `X-CSRF-Token: <token>`
- **Request Body**:
  ```json
  { "role": "ADMIN" }
  ```
- **Response (200 OK)**: Updated user record.

#### `GET /api/admin/auth/audit`
Queries the authentication and security audit trail.
- **Query Params**: `user_id` (optional), `limit` (default: 50)
- **Response (200 OK)**:
  ```json
  {
    "limit": 50,
    "items": [
      {
        "audit_id": "auth_aud_...",
        "action": "LOGIN_SUCCESS",
        "user_id": "usr_...",
        "username": "admin",
        "actor": "admin",
        "details": {},
        "ip_address": "127.0.0.1",
        "created_at": "2026-09-06T..."
      }
    ]
  }
  ```

---

## 12. Frontend Integration & Navigation Controller

### `auth_nav.js` Controller
All platform pages (`/`, `/quiz`, `/questions`, `/curation`, `/admin`) include `auth_nav.js`. It performs three automated functions:
1. **Dynamic Topbar State**: Checks `/api/auth/me` and injects user greeting, role badge, and Sign Out button. Unauthenticated visitors see a "Sign In" link.
2. **Role-Based Navigation Filtering**: Automatically hides management links (`/curation`, `/admin`) from `LEARNER` and `PRACTITIONER` users.
3. **Transparent CSRF Interception**: Wraps `window.fetch` to automatically append `X-CSRF-Token` headers to all mutating requests (`POST`, `PUT`, `DELETE`, `PATCH`), ensuring zero friction for all platform UI components.

### UI Screens
- **Login Interface (`/login`)**: Clean, responsive sign-in interface supporting redirect targets via `?next=/curation`.
- **User Administration Console (`/admin`)**: Dedicated dashboard for administrators to create users, filter by role, activate/deactivate accounts, promote/demote roles, and view real-time security audit trails.

---

## 13. Verification & Test Suite

The authentication system is verified by 28 automated tests in `tests/test_auth.py`, contributing to the total test suite of **112 tests passing with 0 errors**:

```bash
$ python3 -m unittest discover -s tests -v
...
test_password_hashing_and_verification (test_auth.TestCryptoAndTokens) ... ok
test_different_hashes_for_same_password_due_to_salt (test_auth.TestCryptoAndTokens) ... ok
test_token_generation_formats (test_auth.TestCryptoAndTokens) ... ok
test_user_crud_and_lookup (test_auth.TestAuthStoreAndModels) ... ok
test_session_lifecycle (test_auth.TestAuthStoreAndModels) ... ok
test_failed_logins_and_lockout (test_auth.TestAuthStoreAndModels) ... ok
test_active_admins_count (test_auth.TestAuthStoreAndModels) ... ok
test_learner_permissions (test_auth.TestRBACPermissions) ... ok
test_practitioner_permissions (test_auth.TestRBACPermissions) ... ok
test_admin_permissions (test_auth.TestRBACPermissions) ... ok
test_user_data_isolation (test_auth.TestRBACPermissions) ... ok
test_bootstrap_admin_created (test_auth.TestAuthService) ... ok
test_login_wrong_password_and_rate_limiting (test_auth.TestAuthService) ... ok
test_successful_login_resets_failed_count (test_auth.TestAuthService) ... ok
test_disabled_user_cannot_login (test_auth.TestAuthService) ... ok
test_logout_and_session_invalidation (test_auth.TestAuthService) ... ok
test_self_lockout_prevention (test_auth.TestAuthService) ... ok
test_change_password (test_auth.TestAuthService) ... ok
test_safe_methods_and_pre_auth_exempt (test_auth.TestCSRFValidation) ... ok
test_bearer_token_exempt_from_csrf (test_auth.TestCSRFValidation) ... ok
test_browser_session_enforces_csrf (test_auth.TestCSRFValidation) ... ok
test_unauthenticated_requests_fail (test_auth.TestAuthHttpIntegration) ... ok
test_admin_login_me_and_logout (test_auth.TestAuthHttpIntegration) ... ok
test_rate_limiting_over_http (test_auth.TestAuthHttpIntegration) ... ok
test_csrf_defense_over_http (test_auth.TestAuthHttpIntegration) ... ok
test_rbac_learner_restrictions_and_user_creation (test_auth.TestAuthHttpIntegration) ... ok
test_user_data_isolation_bola_defense (test_auth.TestAuthHttpIntegration) ... ok
test_bearer_token_authorization (test_auth.TestAuthHttpIntegration) ... ok
----------------------------------------------------------------------
Ran 112 tests in 7.565s

OK
```
