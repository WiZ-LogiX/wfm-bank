from __future__ import annotations

import json
import os
import socket
import tempfile
import threading
import unittest
from datetime import datetime, timezone, timedelta
from http import HTTPStatus
from http.client import HTTPConnection
from pathlib import Path
from urllib.parse import urlencode

TEST_ADMIN_PASSWORD = "SecuredAdmin@2026#NewPw"
REVOKED_COMPROMISED_PASSWORD = "Admin@WFM2026!"

from tests.test_ask_wfm import _record
from wfm_ingestion.utils import stable_id
from wfm_retrieval import KnowledgeIndex
from wfm_ask.app import AskWfmApplication
from wfm_ask.server import AskWfmHttpServer
from wfm_ask.service import AskWfmService
from wfm_ask.store import ConversationStore
from wfm_questions import KnowledgeSourceCatalog, QuestionBankService, QuestionBankStore
from wfm_quiz import QuizService, QuizStore
from wfm_curation.service import KnowledgeCurationService
from wfm_curation.store import KnowledgeCurationStore
from wfm_auth import (
    AuthAuditAction,
    AuthError,
    AuthenticationFailedError,
    AuthorizationError,
    AuthService,
    AuthStore,
    CsrfValidationError,
    LocalAuthenticationProvider,
    MicrosoftEntraAuthenticationProvider,
    Permission,
    RateLimitExceededError,
    Session,
    User,
    UserDisabledError,
    UserNotFoundError,
    UserRole,
    UserStatus,
    can_access_user_data,
    generate_audit_id,
    generate_csrf_token,
    generate_session_id,
    generate_user_id,
    has_permission,
    hash_password,
    require_permission,
    require_role,
    require_user_access,
    validate_csrf,
    verify_password,
)


class TestCryptoAndTokens(unittest.TestCase):
    def test_password_hashing_and_verification(self) -> None:
        raw_pw = "SecurePassword2026!"
        hashed = hash_password(raw_pw)
        self.assertTrue(hashed.startswith("scrypt$"))
        self.assertTrue(verify_password(raw_pw, hashed))
        self.assertFalse(verify_password("WrongPassword!", hashed))
        self.assertFalse(verify_password("", hashed))

    def test_different_hashes_for_same_password_due_to_salt(self) -> None:
        raw_pw = "SamePassword"
        h1 = hash_password(raw_pw)
        h2 = hash_password(raw_pw)
        self.assertNotEqual(h1, h2)
        self.assertTrue(verify_password(raw_pw, h1))
        self.assertTrue(verify_password(raw_pw, h2))

    def test_token_generation_formats(self) -> None:
        session_id = generate_session_id()
        self.assertGreaterEqual(len(session_id), 32)

        csrf = generate_csrf_token()
        self.assertGreaterEqual(len(csrf), 32)

        user_id = generate_user_id()
        self.assertTrue(user_id.startswith("usr_"))

        audit_id = generate_audit_id()
        self.assertTrue(audit_id.startswith("auth_aud_"))


class TestAuthStoreAndModels(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tempdir.name) / "test_auth.sqlite3"
        self.store = AuthStore(self.db_path)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_user_crud_and_lookup(self) -> None:
        user = User(
            id="usr_001",
            username="testuser",
            password_hash=hash_password("Password123!"),
            display_name="Test User",
            role=UserRole.PRACTITIONER,
            status=UserStatus.ACTIVE,
        )
        self.store.create_user(user)

        by_id = self.store.get_user_by_id("usr_001")
        self.assertIsNotNone(by_id)
        assert by_id is not None
        self.assertEqual(by_id.username, "testuser")
        self.assertEqual(by_id.role, UserRole.PRACTITIONER)
        self.assertEqual(by_id.status, UserStatus.ACTIVE)

        by_username = self.store.get_user_by_username("testuser")
        self.assertIsNotNone(by_username)
        assert by_username is not None
        self.assertEqual(by_username.id, "usr_001")

        # Non-existent user
        self.assertIsNone(self.store.get_user_by_id("usr_nonexistent"))
        self.assertIsNone(self.store.get_user_by_username("nobody"))

        # Update role and status
        user.role = UserRole.ADMIN
        user.status = UserStatus.DISABLED
        self.store.update_user(user)
        updated = self.store.get_user_by_id("usr_001")
        assert updated is not None
        self.assertEqual(updated.role, UserRole.ADMIN)
        self.assertEqual(updated.status, UserStatus.DISABLED)

    def test_session_lifecycle(self) -> None:
        user = User(
            id="usr_sess",
            username="sessuser",
            password_hash=hash_password("Pass123!"),
            display_name="Sess User",
            role=UserRole.LEARNER,
        )
        self.store.create_user(user)

        now = datetime.now(timezone.utc)
        session = Session(
            session_id="sess_abc123",
            user_id="usr_sess",
            created_at=now.isoformat(),
            expires_at=(now + timedelta(hours=8)).isoformat(),
            last_activity_at=now.isoformat(),
            csrf_token="csrf_xyz789",
        )
        self.store.create_session(session)

        retrieved = self.store.get_session("sess_abc123")
        self.assertIsNotNone(retrieved)
        assert retrieved is not None
        self.assertEqual(retrieved.user_id, "usr_sess")
        self.assertEqual(retrieved.csrf_token, "csrf_xyz789")

        # Delete single session
        self.store.delete_session("sess_abc123")
        self.assertIsNone(self.store.get_session("sess_abc123"))

    def test_failed_logins_and_lockout(self) -> None:
        self.assertEqual(self.store.get_recent_failed_attempts("badguy", 15), 0)
        self.store.record_failed_attempt("badguy")
        self.store.record_failed_attempt("badguy")
        self.store.record_failed_attempt("badguy")
        self.assertEqual(self.store.get_recent_failed_attempts("badguy", 15), 3)

        self.store.reset_failed_attempts("badguy")
        self.assertEqual(self.store.get_recent_failed_attempts("badguy", 15), 0)

    def test_active_admins_count(self) -> None:
        self.assertEqual(self.store.count_active_admins(), 0)

        admin1 = User(id="usr_adm1", username="admin1", password_hash=hash_password("adminpass1"), display_name="Admin 1", role=UserRole.ADMIN, status=UserStatus.ACTIVE)
        admin2 = User(id="usr_adm2", username="admin2", password_hash=hash_password("adminpass2"), display_name="Admin 2", role=UserRole.ADMIN, status=UserStatus.ACTIVE)
        learner = User(id="usr_lrn", username="learner1", password_hash=hash_password("learnerpass1"), display_name="Learner", role=UserRole.LEARNER, status=UserStatus.ACTIVE)

        self.store.create_user(admin1)
        self.store.create_user(admin2)
        self.store.create_user(learner)

        self.assertEqual(self.store.count_active_admins(), 2)

        admin1.status = UserStatus.DISABLED
        self.store.update_user(admin1)
        self.assertEqual(self.store.count_active_admins(), 1)


class TestRBACPermissions(unittest.TestCase):
    def setUp(self) -> None:
        self.learner = User(id="u1", username="learner", display_name="L", role=UserRole.LEARNER)
        self.practitioner = User(id="u2", username="practitioner", display_name="P", role=UserRole.PRACTITIONER)
        self.admin = User(id="u3", username="admin", display_name="A", role=UserRole.ADMIN)

    def test_learner_permissions(self) -> None:
        self.assertTrue(has_permission(self.learner, Permission.ASK_WFM))
        self.assertTrue(has_permission(self.learner, Permission.TAKE_QUIZ))
        self.assertTrue(has_permission(self.learner, Permission.USE_CALCULATORS))
        self.assertFalse(has_permission(self.learner, Permission.SUBMIT_QUESTIONS))
        self.assertFalse(has_permission(self.learner, Permission.APPROVE_QUESTIONS))
        self.assertFalse(has_permission(self.learner, Permission.APPROVE_KNOWLEDGE))
        self.assertFalse(has_permission(self.learner, Permission.MANAGE_USERS))

        with self.assertRaises(AuthorizationError):
            require_permission(self.learner, Permission.APPROVE_KNOWLEDGE)

    def test_practitioner_permissions(self) -> None:
        self.assertTrue(has_permission(self.practitioner, Permission.ASK_WFM))
        self.assertTrue(has_permission(self.practitioner, Permission.CREATE_QUESTIONS))
        self.assertTrue(has_permission(self.practitioner, Permission.SUBMIT_QUESTIONS))
        self.assertTrue(has_permission(self.practitioner, Permission.VIEW_MANAGEMENT_QUESTIONS))
        # Practitioner CANNOT curate knowledge or manage users
        self.assertFalse(has_permission(self.practitioner, Permission.CURATE_KNOWLEDGE))
        self.assertFalse(has_permission(self.practitioner, Permission.APPROVE_KNOWLEDGE))
        self.assertFalse(has_permission(self.practitioner, Permission.MANAGE_USERS))

    def test_admin_permissions(self) -> None:
        for perm in Permission:
            self.assertTrue(has_permission(self.admin, perm))

        # require_permission succeeds without error
        require_permission(self.admin, Permission.APPROVE_KNOWLEDGE)
        require_permission(self.admin, Permission.MANAGE_USERS)

    def test_user_data_isolation(self) -> None:
        # User accessing own data
        self.assertTrue(can_access_user_data(self.learner, "u1"))
        self.assertTrue(can_access_user_data(self.learner, "learner"))

        # User accessing another user's data
        self.assertFalse(can_access_user_data(self.learner, "u2"))
        self.assertFalse(can_access_user_data(self.practitioner, "u1"))

        # Admin accessing any user's data
        self.assertTrue(can_access_user_data(self.admin, "u1"))
        self.assertTrue(can_access_user_data(self.admin, "u2"))

        # require_user_access raises on violation
        with self.assertRaises(AuthorizationError):
            require_user_access(self.learner, "u2")
        require_user_access(self.learner, "u1")
        require_user_access(self.admin, "u1")


class TestAuthService(unittest.TestCase):
    def setUp(self) -> None:
        os.environ["WFM_ADMIN_INITIAL_PASSWORD"] = TEST_ADMIN_PASSWORD
        self.tempdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tempdir.name) / "auth_service.sqlite3"
        self.store = AuthStore(self.db_path)
        self.auth = AuthService(self.store)

    def tearDown(self) -> None:
        os.environ.pop("WFM_ADMIN_INITIAL_PASSWORD", None)
        self.tempdir.cleanup()

    def test_bootstrap_admin_created(self) -> None:
        admin = self.store.get_user_by_username("admin")
        self.assertIsNotNone(admin)
        assert admin is not None
        self.assertEqual(admin.role, UserRole.ADMIN)
        self.assertEqual(admin.status, UserStatus.ACTIVE)

        # Login with default admin password
        user, session = self.auth.login("admin", TEST_ADMIN_PASSWORD)
        self.assertEqual(user.username, "admin")
        self.assertEqual(session.user_id, user.id)

    def test_login_wrong_password_and_rate_limiting(self) -> None:
        # 4 failed attempts do not lock out
        for _ in range(4):
            with self.assertRaises(AuthenticationFailedError):
                self.auth.login("admin", "WrongPass123!")

        # 5th failed attempt triggers rate limit
        with self.assertRaises(RateLimitExceededError):
            self.auth.login("admin", "WrongPass123!")

        # Even correct password is now blocked until lockout window expires
        with self.assertRaises(RateLimitExceededError):
            self.auth.login("admin", TEST_ADMIN_PASSWORD)

    def test_successful_login_resets_failed_count(self) -> None:
        for _ in range(3):
            with self.assertRaises(AuthenticationFailedError):
                self.auth.login("admin", "WrongPass!")

        # Correct password succeeds and resets count
        user, session = self.auth.login("admin", TEST_ADMIN_PASSWORD)
        self.assertIsNotNone(session)
        self.assertEqual(self.store.get_recent_failed_attempts("admin", 15), 0)

    def test_disabled_user_cannot_login(self) -> None:
        actor = self.store.get_user_by_username("admin")
        assert actor is not None
        new_user = self.auth.create_user(
            username="temp_user",
            password="Password123!",
            display_name="Temp",
            role=UserRole.LEARNER,
            actor=actor,
        )
        self.auth.update_user_status(new_user.id, UserStatus.DISABLED, actor=actor)

        with self.assertRaises(UserDisabledError):
            self.auth.login("temp_user", "Password123!")

    def test_logout_and_session_invalidation(self) -> None:
        user, session = self.auth.login("admin", TEST_ADMIN_PASSWORD)
        valid_user, valid_sess = self.auth.validate_session(session.session_id)
        self.assertIsNotNone(valid_user)

        self.auth.logout(session.session_id)
        result = self.auth.validate_session(session.session_id)
        self.assertIsNone(result)

    def test_self_lockout_prevention(self) -> None:
        admin = self.store.get_user_by_username("admin")
        assert admin is not None
        self.assertEqual(self.store.count_active_admins(), 1)

        # Attempting to disable the sole active admin must fail
        with self.assertRaises(AuthorizationError) as ctx:
            self.auth.update_user_status(admin.id, UserStatus.DISABLED, actor=admin)
        self.assertIn("remaining active Administrator", str(ctx.exception))

        # Attempting to demote the sole active admin must fail
        with self.assertRaises(AuthorizationError) as ctx:
            self.auth.update_user_role(admin.id, UserRole.PRACTITIONER, actor=admin)
        self.assertIn("remaining active Administrator", str(ctx.exception))

        # Creating a second admin allows modifying the first
        admin2 = self.auth.create_user(
            username="admin2",
            password="Password123!",
            display_name="Admin 2",
            role=UserRole.ADMIN,
            actor=admin,
        )
        self.assertEqual(self.store.count_active_admins(), 2)
        # Now disabling admin1 succeeds
        self.auth.update_user_status(admin.id, UserStatus.DISABLED, actor=admin2)
        self.assertEqual(self.store.count_active_admins(), 1)

    def test_change_password(self) -> None:
        admin = self.store.get_user_by_username("admin")
        assert admin is not None

        # Wrong current password fails
        with self.assertRaises(AuthenticationFailedError):
            self.auth.change_password(
                user_id=admin.id,
                new_password="BrandNewPass123!",
                actor="admin",
                current_password="WrongOldPass",
            )

        # Correct current password succeeds
        self.auth.change_password(
            user_id=admin.id,
            new_password="BrandNewPass123!",
            actor="admin",
            current_password=TEST_ADMIN_PASSWORD,
        )

        # Old password no longer works
        with self.assertRaises(AuthenticationFailedError):
            self.auth.login("admin", TEST_ADMIN_PASSWORD)

        # New password works
        user, session = self.auth.login("admin", "BrandNewPass123!")
        self.assertIsNotNone(user)

    def test_revoked_compromised_password_rejected_in_env(self) -> None:
        os.environ["WFM_ADMIN_INITIAL_PASSWORD"] = REVOKED_COMPROMISED_PASSWORD
        try:
            with self.assertRaises(AuthError) as ctx:
                AuthService(AuthStore(Path(self.tempdir.name) / "revoked.sqlite3"))
            self.assertIn("revoked due to compromise", str(ctx.exception))
        finally:
            os.environ["WFM_ADMIN_INITIAL_PASSWORD"] = TEST_ADMIN_PASSWORD

    def test_revoked_compromised_password_rejected_in_create_and_change(self) -> None:
        admin = self.store.get_user_by_username("admin")
        assert admin is not None

        # Cannot create user with revoked password
        with self.assertRaises(AuthError) as ctx:
            self.auth.create_user(
                username="test_bad_pw",
                password=REVOKED_COMPROMISED_PASSWORD,
                display_name="Bad User",
                role=UserRole.LEARNER,
                actor=admin,
            )
        self.assertIn("revoked due to security compromise", str(ctx.exception))

        # Cannot change password to revoked password
        with self.assertRaises(AuthError) as ctx:
            self.auth.change_password(
                user_id=admin.id,
                new_password=REVOKED_COMPROMISED_PASSWORD,
                actor="admin",
                current_password=TEST_ADMIN_PASSWORD,
            )
        self.assertIn("revoked due to security compromise", str(ctx.exception))

    def test_revoked_compromised_password_cannot_login(self) -> None:
        with self.assertRaises(AuthenticationFailedError):
            self.auth.login("admin", REVOKED_COMPROMISED_PASSWORD)

    def test_auto_rotation_of_compromised_admin_password(self) -> None:
        # Pre-seed a DB where admin user has the hash of REVOKED_COMPROMISED_PASSWORD
        db_p = Path(self.tempdir.name) / "compromised_seed.sqlite3"
        seed_store = AuthStore(db_p)
        now = datetime.now(timezone.utc).isoformat()
        compromised_user = User(
            id=generate_user_id(),
            username="admin",
            password_hash=hash_password(REVOKED_COMPROMISED_PASSWORD),
            display_name="Compromised Admin",
            role=UserRole.ADMIN,
            status=UserStatus.ACTIVE,
            created_at=now,
            updated_at=now,
        )
        seed_store.create_user(compromised_user)

        # When AuthService boots up with a new secure password
        os.environ["WFM_ADMIN_INITIAL_PASSWORD"] = "BrandNewSecureAdminPass2026!"
        try:
            svc = AuthService(seed_store)
            # The revoked password must NOT work
            with self.assertRaises(AuthenticationFailedError):
                svc.login("admin", REVOKED_COMPROMISED_PASSWORD)
            # The newly rotated password MUST work
            user, sess = svc.login("admin", "BrandNewSecureAdminPass2026!")
            self.assertEqual(user.username, "admin")
            self.assertIsNotNone(sess)
        finally:
            os.environ["WFM_ADMIN_INITIAL_PASSWORD"] = TEST_ADMIN_PASSWORD


class TestCSRFValidation(unittest.TestCase):
    def test_safe_methods_and_pre_auth_exempt(self) -> None:
        # Safe methods pass without session or token
        validate_csrf("GET", {}, None, "/api/quizzes")
        validate_csrf("HEAD", {}, None, "/api/quizzes")
        validate_csrf("OPTIONS", {}, None, "/api/quizzes")

        # Login endpoint exempt
        validate_csrf("POST", {}, None, "/api/auth/login")

    def test_bearer_token_exempt_from_csrf(self) -> None:
        headers = {"Authorization": "Bearer session_token_123"}
        now_iso = datetime.now(timezone.utc).isoformat()
        session = Session(
            session_id="sess",
            user_id="u1",
            created_at=now_iso,
            expires_at=now_iso,
            last_activity_at=now_iso,
            csrf_token="csrf_expected",
        )
        validate_csrf("POST", headers, session, "/api/quizzes")

    def test_browser_session_enforces_csrf(self) -> None:
        now_iso = datetime.now(timezone.utc).isoformat()
        session = Session(
            session_id="sess",
            user_id="u1",
            created_at=now_iso,
            expires_at=now_iso,
            last_activity_at=now_iso,
            csrf_token="csrf_valid_token",
        )

        # Missing header
        with self.assertRaises(CsrfValidationError):
            validate_csrf("POST", {}, session, "/api/quizzes")

        # Mismatched token
        with self.assertRaises(CsrfValidationError):
            validate_csrf("POST", {"X-CSRF-Token": "wrong_token"}, session, "/api/quizzes")

        # Matching token succeeds
        validate_csrf("POST", {"X-CSRF-Token": "csrf_valid_token"}, session, "/api/quizzes")


class TestAuthHttpIntegration(unittest.TestCase):
    def setUp(self) -> None:
        os.environ["WFM_ADMIN_INITIAL_PASSWORD"] = TEST_ADMIN_PASSWORD
        os.environ["WFM_API_TOKEN"] = "auth-test-api-token"
        self.tempdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tempdir.name) / "http_auth.sqlite3"
        self.sources = [
            _record("src_1", "DEFINITION", "Shrinkage", "Shrinkage is paid time unavailable for productive workload.", topic="capacity-planning"),
            _record("src_2", "DEFINITION", "Occupancy", "Occupancy is contact handling time divided by logged in time.", topic="capacity-planning"),
        ]
        self.knowledge_json = Path(self.tempdir.name) / "knowledge.json"
        self.knowledge_json.write_text(json.dumps(self.sources), encoding="utf-8")

        # Services
        index = KnowledgeIndex(self.sources)
        ask_service = AskWfmService(index, ConversationStore(self.db_path))
        catalog = KnowledgeSourceCatalog(self.sources)
        q_store = QuestionBankStore(self.db_path)
        q_service = QuestionBankService(q_store, catalog)
        quiz_store = QuizStore(self.db_path)
        quiz_service = QuizService(quiz_store, q_service)
        curation_store = KnowledgeCurationStore(self.db_path)
        curation_service = KnowledgeCurationService(self.sources, curation_store)
        auth_store = AuthStore(self.db_path)
        auth_service = AuthService(auth_store)

        # Prepopulate one approved question for quizzes
        draft = q_service.create({
            "question_type": "SHORT_ANSWER",
            "topic": "capacity-planning",
            "subtopic": "fundamentals",
            "difficulty": "BEGINNER",
            "question_text": "What is shrinkage?",
            "correct_answer": "Unavailable paid time",
            "distractors": [],
            "explanation": "Definition of shrinkage",
            "created_by": "admin",
            "source_references": [{"knowledge_version_id": "src_1", "source_location_id": self.sources[0]["source_references"][0]["source_location_id"]}],
        })
        q_service.submit_for_review(draft["question_version_id"], "admin")
        q_service.review(draft["question_version_id"], "APPROVE", "admin")

        self.app = AskWfmApplication(
            service=ask_service,
            knowledge_path=self.knowledge_json,
            question_bank=q_service,
            quiz=quiz_service,
            curation=curation_service,
            auth=auth_service,
        )

        self.server = AskWfmHttpServer(("127.0.0.1", 0), self.app)
        self.port = self.server.server_address[1]
        self.server_thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.server_thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        os.environ.pop("WFM_ADMIN_INITIAL_PASSWORD", None)
        os.environ.pop("WFM_API_TOKEN", None)
        self.tempdir.cleanup()

    def _request(
        self,
        method: str,
        path: str,
        payload: dict | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, dict, dict[str, Any]]:
        conn = HTTPConnection("127.0.0.1", self.port, timeout=5)
        req_headers = {"Content-Type": "application/json"}
        api_token = os.environ.get("WFM_API_TOKEN")
        if api_token:
            req_headers["Authorization"] = f"Bearer {api_token}"
        if headers:
            req_headers.update(headers)
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        conn.request(method, path, body=body, headers=req_headers)
        res = conn.getresponse()
        data = res.read()
        set_cookies = res.headers.get_all("Set-Cookie") or []
        conn.close()

        res_headers: dict[str, Any] = dict(res.getheaders())
        res_headers["Set-Cookies"] = set_cookies
        parsed_json = {}
        if data:
            try:
                parsed_json = json.loads(data.decode("utf-8"))
            except Exception:
                pass
        return res.status, parsed_json, res_headers

    def _login(self, username: str = "admin", password: str = TEST_ADMIN_PASSWORD) -> tuple[str, str, dict]:
        status, body, headers = self._request("POST", "/api/auth/login", {"username": username, "password": password})
        self.assertEqual(status, HTTPStatus.OK)
        session_id = body.get("session_id")
        csrf_token = body.get("csrf_token")
        cookie_header = f"wfm_session={session_id}; wfm_csrf={csrf_token}"
        return cookie_header, csrf_token, body["user"]

    def test_unauthenticated_requests_fail(self) -> None:
        status, body, _ = self._request("GET", "/api/auth/me")
        self.assertEqual(status, HTTPStatus.UNAUTHORIZED)

        status, body, _ = self._request("GET", "/api/admin/users")
        self.assertEqual(status, HTTPStatus.UNAUTHORIZED)

        status, body, _ = self._request("GET", "/api/admin/curation/stats")
        self.assertEqual(status, HTTPStatus.UNAUTHORIZED)

        status, body, _ = self._request("GET", "/api/admin/curation/queue")
        self.assertEqual(status, HTTPStatus.UNAUTHORIZED)

        status, body, _ = self._request("POST", "/api/quizzes", {"topic": "capacity-planning"})
        self.assertEqual(status, HTTPStatus.UNAUTHORIZED)

    def test_admin_login_me_and_logout(self) -> None:
        cookie, csrf, user = self._login("admin", TEST_ADMIN_PASSWORD)
        self.assertEqual(user["username"], "admin")
        self.assertEqual(user["role"], "ADMIN")

        # GET /api/auth/me with cookie
        status, me, _ = self._request("GET", "/api/auth/me", headers={"Cookie": cookie})
        self.assertEqual(status, HTTPStatus.OK)
        self.assertTrue(me["authenticated"])
        self.assertEqual(me["user"]["username"], "admin")
        self.assertEqual(me["role"], "ADMIN")

        # Logout with CSRF token
        status, logout_res, logout_headers = self._request(
            "POST",
            "/api/auth/logout",
            {},
            headers={"Cookie": cookie, "X-CSRF-Token": csrf},
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(logout_res["status"], "logged_out")

        # Subsequent check fails
        status, me_after, _ = self._request("GET", "/api/auth/me", headers={"Cookie": cookie})
        self.assertEqual(status, HTTPStatus.UNAUTHORIZED)

    def test_rate_limiting_over_http(self) -> None:
        for _ in range(4):
            status, _, _ = self._request("POST", "/api/auth/login", {"username": "admin", "password": "WrongPassword"})
            self.assertEqual(status, HTTPStatus.UNAUTHORIZED)

        # 5th attempt returns 429
        status, body, _ = self._request("POST", "/api/auth/login", {"username": "admin", "password": "WrongPassword"})
        self.assertEqual(status, HTTPStatus.TOO_MANY_REQUESTS)
        self.assertEqual(body.get("error"), "rate_limited")

    def test_csrf_defense_over_http(self) -> None:
        cookie, csrf, _ = self._login("admin", TEST_ADMIN_PASSWORD)

        # POST without X-CSRF-Token header returns 403 Forbidden
        status, body, _ = self._request(
            "POST",
            "/api/quizzes",
            {"topic": "capacity-planning", "difficulty": "BEGINNER", "number": 1},
            headers={"Cookie": cookie},
        )
        self.assertEqual(status, HTTPStatus.FORBIDDEN)
        self.assertEqual(body.get("error"), "csrf_validation_failed")

        # POST with wrong X-CSRF-Token header returns 403 Forbidden
        status, body, _ = self._request(
            "POST",
            "/api/quizzes",
            {"topic": "capacity-planning", "difficulty": "BEGINNER", "number": 1},
            headers={"Cookie": cookie, "X-CSRF-Token": "invalid_fake_csrf_token"},
        )
        self.assertEqual(status, HTTPStatus.FORBIDDEN)
        self.assertEqual(body.get("error"), "csrf_validation_failed")

        # POST with correct X-CSRF-Token header succeeds
        status, body, _ = self._request(
            "POST",
            "/api/quizzes",
            {"topic": "capacity-planning", "difficulty": "BEGINNER", "number": 1},
            headers={"Cookie": cookie, "X-CSRF-Token": csrf},
        )
        self.assertEqual(status, HTTPStatus.CREATED)
        self.assertIn("attempt_id", body)

    def test_rbac_learner_restrictions_and_user_creation(self) -> None:
        admin_cookie, admin_csrf, _ = self._login("admin", TEST_ADMIN_PASSWORD)

        # Create learner and practitioner users via admin API
        status, lrn_user, _ = self._request(
            "POST",
            "/api/admin/users",
            {
                "username": "alice",
                "password": "AlicePassword2026!",
                "display_name": "Alice Learner",
                "role": "LEARNER",
            },
            headers={"Cookie": admin_cookie, "X-CSRF-Token": admin_csrf},
        )
        self.assertEqual(status, HTTPStatus.CREATED)
        alice_id = lrn_user["id"]

        status, prac_user, _ = self._request(
            "POST",
            "/api/admin/users",
            {
                "username": "bob",
                "password": "BobPassword2026!",
                "display_name": "Bob Practitioner",
                "role": "PRACTITIONER",
            },
            headers={"Cookie": admin_cookie, "X-CSRF-Token": admin_csrf},
        )
        self.assertEqual(status, HTTPStatus.CREATED)
        bob_id = prac_user["id"]

        # Log in as Alice (LEARNER)
        alice_cookie, alice_csrf, _ = self._login("alice", "AlicePassword2026!")

        # Alice cannot access Admin user management -> 403
        status, _, _ = self._request("GET", "/api/admin/users", headers={"Cookie": alice_cookie})
        self.assertEqual(status, HTTPStatus.FORBIDDEN)

        # Alice cannot approve curation records -> 403
        status, _, _ = self._request(
            "POST",
            "/api/admin/curation/records/src_1/approve",
            {"notes": "Malicious approval attempt"},
            headers={"Cookie": alice_cookie, "X-CSRF-Token": alice_csrf},
        )
        self.assertEqual(status, HTTPStatus.FORBIDDEN)

        # Alice cannot view curation queue -> 403
        status, _, _ = self._request(
            "GET",
            "/api/admin/curation/queue",
            headers={"Cookie": alice_cookie},
        )
        self.assertEqual(status, HTTPStatus.FORBIDDEN)

        # Admin CAN view curation queue -> 200
        status, queue_res, _ = self._request(
            "GET",
            "/api/admin/curation/queue?tier=TIER_1",
            headers={"Cookie": admin_cookie},
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertIn("items", queue_res)
        self.assertIn("tier_counts", queue_res)

        # Alice CAN ask questions
        status, ask_res, _ = self._request(
            "POST",
            "/api/ask",
            {"question": "What is shrinkage?"},
            headers={"Cookie": alice_cookie, "X-CSRF-Token": alice_csrf},
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(ask_res["status"], "ANSWERED")

    def test_user_data_isolation_bola_defense(self) -> None:
        admin_cookie, admin_csrf, _ = self._login("admin", TEST_ADMIN_PASSWORD)

        # Create two learners: Charlie and Dave
        self._request(
            "POST",
            "/api/admin/users",
            {"username": "charlie", "password": "Password123!", "display_name": "Charlie", "role": "LEARNER"},
            headers={"Cookie": admin_cookie, "X-CSRF-Token": admin_csrf},
        )
        self._request(
            "POST",
            "/api/admin/users",
            {"username": "dave", "password": "Password123!", "display_name": "Dave", "role": "LEARNER"},
            headers={"Cookie": admin_cookie, "X-CSRF-Token": admin_csrf},
        )

        charlie_cookie, charlie_csrf, charlie_user = self._login("charlie", "Password123!")
        dave_cookie, dave_csrf, dave_user = self._login("dave", "Password123!")

        # Charlie starts a quiz attempt
        status, quiz_attempt, _ = self._request(
            "POST",
            "/api/quizzes",
            {"topic": "capacity-planning", "difficulty": "BEGINNER", "number": 1},
            headers={"Cookie": charlie_cookie, "X-CSRF-Token": charlie_csrf},
        )
        self.assertEqual(status, HTTPStatus.CREATED)
        self.assertIn("attempt_id", quiz_attempt)

        # Charlie views own history -> 200 OK
        status, history, _ = self._request(
            "GET",
            f"/api/users/{charlie_user['id']}/quiz-history",
            headers={"Cookie": charlie_cookie},
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(len(history["attempts"]), 1)

        # Charlie views own performance via 'me' alias -> 200 OK
        status, perf, _ = self._request(
            "GET",
            "/api/users/me/quiz-performance",
            headers={"Cookie": charlie_cookie},
        )
        self.assertEqual(status, HTTPStatus.OK)

        # Dave attempts to access Charlie's quiz history -> 403 FORBIDDEN
        status, error_body, _ = self._request(
            "GET",
            f"/api/users/{charlie_user['id']}/quiz-history",
            headers={"Cookie": dave_cookie},
        )
        self.assertEqual(status, HTTPStatus.FORBIDDEN)
        self.assertEqual(error_body.get("error"), "forbidden")

        # Admin can access Charlie's quiz history -> 200 OK
        status, admin_view, _ = self._request(
            "GET",
            f"/api/users/{charlie_user['id']}/quiz-history",
            headers={"Cookie": admin_cookie},
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(len(admin_view["attempts"]), 1)

        # Dave attempts to start a quiz with Charlie's user_id in payload:
        # Server must override and enforce Dave's user_id
        status, forged_attempt, _ = self._request(
            "POST",
            "/api/quizzes",
            {"topic": "capacity-planning", "difficulty": "BEGINNER", "number": 1, "user_id": charlie_user["id"]},
            headers={"Cookie": dave_cookie, "X-CSRF-Token": dave_csrf},
        )
        self.assertEqual(status, HTTPStatus.CREATED)

        # Charlie's history must NOT contain Dave's quiz (still only 1 attempt)
        status, charlie_history, _ = self._request(
            "GET",
            f"/api/users/{charlie_user['id']}/quiz-history",
            headers={"Cookie": charlie_cookie},
        )
        self.assertEqual(len(charlie_history["attempts"]), 1)

        # Dave's history DOES contain Dave's quiz (1 attempt)
        status, dave_history, _ = self._request(
            "GET",
            f"/api/users/{dave_user['id']}/quiz-history",
            headers={"Cookie": dave_cookie},
        )
        self.assertEqual(len(dave_history["attempts"]), 1)

    def test_bearer_token_authorization(self) -> None:
        admin_cookie, admin_csrf, user = self._login("admin", TEST_ADMIN_PASSWORD)
        session_token = admin_cookie.split("wfm_session=")[1].split(";")[0]

        # Call with Authorization: Bearer <session_token> (no cookie, no X-CSRF-Token header)
        status, me, _ = self._request(
            "GET",
            "/api/auth/me",
            headers={"Authorization": f"Bearer {session_token}"},
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(me["user"]["username"], "admin")

        # Mutating request with the API Bearer token and an active session requires CSRF
        status, q_res, _ = self._request(
            "POST",
            "/api/ask",
            {"question": "What is shrinkage?"},
            headers={"Cookie": admin_cookie, "X-CSRF-Token": admin_csrf},
        )
        self.assertEqual(status, HTTPStatus.OK)


if __name__ == "__main__":
    unittest.main()
