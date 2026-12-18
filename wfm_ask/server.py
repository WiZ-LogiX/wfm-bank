from __future__ import annotations

import argparse
import hmac
import json
import math
import mimetypes
import os
import threading
import time
from collections import deque
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Mapping
from urllib.parse import parse_qs, unquote, urlparse
from uuid import uuid4

from .app import AskWfmApplication, create_application
from wfm_quiz import QuizAccessError
from wfm_curation import CurationError
from wfm_calculations import CalculationError, CalculationValidationError
from wfm_auth import (
    AuthError,
    AuthenticationFailedError,
    AuthorizationError,
    CsrfValidationError,
    Permission,
    RateLimitExceededError,
    Session,
    User,
    UserDisabledError,
    UserNotFoundError,
    UserRole,
    can_access_user_data,
    has_permission,
    validate_csrf,
)


STATIC_ROOT = Path(__file__).with_name("static").resolve()
MAX_BODY_BYTES = 1_000_000


class TokenRateLimiter:
    def __init__(self, limit: int, window_seconds: float):
        self.limit = max(1, int(limit))
        self.window_seconds = max(0.001, float(window_seconds))
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = {}

    def check(self, token: str) -> tuple[bool, int]:
        now = time.monotonic()
        with self._lock:
            hits = self._hits.setdefault(token, deque())
            cutoff = now - self.window_seconds
            while hits and hits[0] <= cutoff:
                hits.popleft()
            if len(hits) >= self.limit:
                retry_after = max(1, int(math.ceil(hits[0] + self.window_seconds - now)))
                return False, retry_after
            hits.append(now)
            return True, 0


class AskWfmHttpServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, address: tuple[str, int], application: AskWfmApplication):
        self.application = application
        self.api_token = (os.environ.get("WFM_API_TOKEN") or "").strip()
        rate_limit = int(os.environ.get("WFM_API_RATE_LIMIT", "120"))
        rate_window = float(os.environ.get("WFM_API_RATE_WINDOW_SECONDS", "60"))
        self.rate_limiter = TokenRateLimiter(rate_limit, rate_window)
        super().__init__(address, AskWfmRequestHandler)


class AskWfmRequestHandler(BaseHTTPRequestHandler):
    server: AskWfmHttpServer

    # --- Authentication & Session Extraction ---

    def _get_cookies(self) -> dict[str, str]:
        cookie_header = self.headers.get("Cookie") or ""
        cookies: dict[str, str] = {}
        for part in cookie_header.split(";"):
            part = part.strip()
            if "=" in part:
                k, v = part.split("=", 1)
                cookies[k.strip()] = v.strip()
        return cookies

    def _get_authenticated_user(self) -> tuple[User | None, Session | None]:
        cookies = self._get_cookies()
        session_token = cookies.get("wfm_session")
        if not session_token:
            auth_header = self.headers.get("Authorization") or ""
            if auth_header.startswith("Bearer "):
                session_token = auth_header[7:].strip()
        if not session_token:
            return None, None
        return self.server.application.auth.validate_session(session_token) or (None, None)

    def _require_api_token(self) -> str | None:
        expected = self.server.api_token
        header = self.headers.get("Authorization") or ""
        presented = header[7:].strip() if header.startswith("Bearer ") else ""
        if not expected or not presented or not hmac.compare_digest(presented, expected):
            self._send_json(
                HTTPStatus.UNAUTHORIZED,
                {"error": "unauthorized", "message": "A valid Bearer API token is required."},
            )
            return None
        return presented

    def _enforce_api_rate_limit(self, token: str) -> bool:
        allowed, retry_after = self.server.rate_limiter.check(token)
        if not allowed:
            self._send_json(
                HTTPStatus.TOO_MANY_REQUESTS,
                {"error": "rate_limited", "message": "API rate limit exceeded for this token."},
                extra_headers=[("Retry-After", str(retry_after))],
            )
            return False
        return True

    def _require_auth(self) -> tuple[User, Session] | None:
        user, session = self._get_authenticated_user()
        if user is None or session is None:
            self._send_json(
                HTTPStatus.UNAUTHORIZED,
                {"error": "unauthorized", "message": "Authentication required. Please log in."},
            )
            return None
        return user, session

    def _require_role(self, allowed_roles: set[UserRole]) -> tuple[User, Session] | None:
        auth_res = self._require_auth()
        if auth_res is None:
            return None
        user, session = auth_res
        if user.role not in allowed_roles:
            self._send_json(
                HTTPStatus.FORBIDDEN,
                {"error": "forbidden", "message": f"Access denied: role '{user.role.value}' lacks required permissions."},
            )
            return None
        return user, session

    def _require_permission(self, permission: Permission) -> tuple[User, Session] | None:
        auth_res = self._require_auth()
        if auth_res is None:
            return None
        user, session = auth_res
        if not has_permission(user.role, permission):
            self._send_json(
                HTTPStatus.FORBIDDEN,
                {"error": "forbidden", "message": f"Permission denied: operation requires '{permission.value}'."},
            )
            return None
        return user, session

    def _verify_csrf(self, session: Session | None, path: str) -> bool:
        headers: Mapping[str, str] = self.headers
        auth_header = self.headers.get("Authorization") or ""
        presented = auth_header[7:].strip() if auth_header.startswith("Bearer ") else ""
        expected = self.server.api_token
        if session is not None and presented and expected and hmac.compare_digest(presented, expected):
            # The API bearer token gates POST routes but must not disable the
            # CSRF defense for an accompanying browser session cookie.
            headers = {k: v for k, v in self.headers.items() if k.lower() != "authorization"}
        try:
            validate_csrf(self.command, headers, session, path)
            return True
        except CsrfValidationError as exc:
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "csrf_validation_failed", "message": str(exc)})
            return False

    def _client_ip(self) -> str:
        forwarded = self.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return self.client_address[0] if self.client_address else "127.0.0.1"

    # --- HTTP Request Handlers ---

    def do_GET(self) -> None:  # noqa: N802 - stdlib handler API
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/health":
            self._send_json(HTTPStatus.OK, self.server.application.health())
            return

        if path == "/v1/healthz":
            self._send_json(HTTPStatus.OK, self.server.application.healthz())
            return

        if path == "/api/auth/me":
            user, session = self._get_authenticated_user()
            if user is None or session is None:
                self._send_json(HTTPStatus.UNAUTHORIZED, {"authenticated": False, "user": None})
                return
            self._send_json(HTTPStatus.OK, {
                "authenticated": True,
                "user": user.to_dict(),
                "role": user.role.value,
                "csrf_token": session.csrf_token,
            })
            return

        if path == "/api/dashboard":
            auth_res = self._require_auth()
            if auth_res is None:
                return
            user, _ = auth_res
            self._send_json(HTTPStatus.OK, self.server.application.dashboard_summary(user.id, user.role))
            return

        if path == "/api/calculators":
            query = self._query_params(parsed.query)
            items = self.server.application.list_calculators(query.get("domain"))
            self._send_json(HTTPStatus.OK, {"items": items, "total": len(items)})
            return

        if path == "/api/knowledge":
            auth_res = self._require_auth()
            if auth_res is None:
                return
            self._send_json(HTTPStatus.OK, self.server.application.list_approved_knowledge(self._query_params(parsed.query)))
            return

        if path.startswith("/api/knowledge/"):
            auth_res = self._require_auth()
            if auth_res is None:
                return
            parts = self._parts(path)
            if len(parts) == 3:
                version_id = unquote(parts[2])
                record = self.server.application.get_approved_knowledge_record(version_id)
                if record is None:
                    self._send_json(HTTPStatus.NOT_FOUND, {
                        "error": "knowledge_record_not_found",
                        "message": "Knowledge record not found or has not yet been approved for publication."
                    })
                else:
                    self._send_json(HTTPStatus.OK, record)
                return
            if len(parts) == 4 and parts[3] == "questions":
                version_id = unquote(parts[2])
                management = auth_res[0].role in {UserRole.PRACTITIONER, UserRole.ADMIN}
                questions = self.server.application.knowledge_questions(version_id, management=management)
                self._send_json(HTTPStatus.OK, {
                    "knowledge_version_id": version_id,
                    "questions": questions,
                    "total": len(questions),
                })
                return

        if path.startswith("/api/conversations/"):
            auth_res = self._require_auth()
            if auth_res is None:
                return
            conversation_id = unquote(path.rsplit("/", 1)[-1])
            conversation = self.server.application.conversation(conversation_id)
            if conversation is None:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "conversation_not_found"})
            else:
                self._send_json(HTTPStatus.OK, conversation)
            return

        if path == "/api/questions":
            auth_res = self._require_auth()
            if auth_res is None:
                return
            self._send_json(HTTPStatus.OK, self.server.application.list_questions(self._query_params(parsed.query)))
            return

        if path.startswith("/api/questions/"):
            auth_res = self._require_auth()
            if auth_res is None:
                return
            question_id = unquote(path.rsplit("/", 1)[-1])
            question = self.server.application.get_question(question_id)
            if question is None:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "question_not_found"})
            else:
                self._send_json(HTTPStatus.OK, question)
            return

        if path.startswith("/api/quizzes/"):
            auth_res = self._require_auth()
            if auth_res is None:
                return
            user, _ = auth_res
            parts = self._parts(path)
            if len(parts) == 3:
                query = self._query_params(parsed.query)
                try:
                    attempt = self.server.application.get_quiz(
                        unquote(parts[2]),
                        {
                            "user_id": user.id,
                            "access_token": self.headers.get("X-Quiz-Token") or query.get("access_token", ""),
                        },
                    )
                except QuizAccessError as exc:
                    self._send_json(HTTPStatus.FORBIDDEN, {"error": "quiz_access_denied", "message": str(exc)})
                    return
                except ValueError as exc:
                    self._send_json(HTTPStatus.UNPROCESSABLE_ENTITY, {"error": "invalid_request", "message": str(exc)})
                    return
                self._send_json(HTTPStatus.OK, attempt)
                return

        if path.startswith("/api/users/"):
            auth_res = self._require_auth()
            if auth_res is None:
                return
            user, _ = auth_res
            parts = self._parts(path)
            if len(parts) == 4 and parts[3] in {"quiz-history", "quiz-performance"}:
                target_user_id = unquote(parts[2])
                # User data isolation check: non-admins can only access their own data
                if target_user_id == "me":
                    resolved_user_id = user.id
                elif not can_access_user_data(user, target_user_id):
                    self._send_json(
                        HTTPStatus.FORBIDDEN,
                        {"error": "forbidden", "message": "You cannot access other users' personal quiz data."},
                    )
                    return
                else:
                    resolved_user_id = user.id if (target_user_id in {user.id, user.username}) else target_user_id

                query = self._query_params(parsed.query)
                try:
                    if parts[3] == "quiz-history":
                        response = self.server.application.quiz_history(resolved_user_id, int(query.get("limit", "50")))
                    else:
                        response = self.server.application.quiz_performance(resolved_user_id)
                except ValueError as exc:
                    self._send_json(HTTPStatus.UNPROCESSABLE_ENTITY, {"error": "invalid_request", "message": str(exc)})
                    return
                self._send_json(HTTPStatus.OK, response)
                return

        # Practitioner & Admin Question Routes
        if path == "/api/admin/questions":
            auth_res = self._require_role({UserRole.PRACTITIONER, UserRole.ADMIN})
            if auth_res is None:
                return
            self._send_json(HTTPStatus.OK, self.server.application.list_questions(self._query_params(parsed.query), management=True))
            return

        if path == "/api/admin/questions/coverage":
            auth_res = self._require_role({UserRole.PRACTITIONER, UserRole.ADMIN})
            if auth_res is None:
                return
            self._send_json(HTTPStatus.OK, self.server.application.question_coverage())
            return

        if path.startswith("/api/admin/questions/"):
            auth_res = self._require_role({UserRole.PRACTITIONER, UserRole.ADMIN})
            if auth_res is None:
                return
            parts = self._parts(path)
            if len(parts) == 4:
                question = self.server.application.get_question(unquote(parts[3]), management=True)
                if question is None:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "question_not_found"})
                else:
                    self._send_json(HTTPStatus.OK, question)
                return
            if len(parts) == 5 and parts[4] == "audit":
                self._send_json(HTTPStatus.OK, {"items": self.server.application.question_audit(unquote(parts[3]))})
                return

        if path == "/api/admin/knowledge-sources":
            auth_res = self._require_role({UserRole.PRACTITIONER, UserRole.ADMIN})
            if auth_res is None:
                return
            query = self._query_params(parsed.query)
            self._send_json(HTTPStatus.OK, {"items": self.server.application.question_sources(query.get("q", ""), management=True)})
            return

        # Admin Curation Routes
        if path == "/api/admin/curation/stats":
            auth_res = self._require_role({UserRole.ADMIN})
            if auth_res is None:
                return
            self._send_json(HTTPStatus.OK, self.server.application.curation_stats())
            return

        if path == "/api/admin/curation/records":
            auth_res = self._require_role({UserRole.ADMIN})
            if auth_res is None:
                return
            try:
                self._send_json(HTTPStatus.OK, self.server.application.list_curation_records(self._query_params(parsed.query)))
            except (ValueError, CurationError) as exc:
                self._send_json(HTTPStatus.UNPROCESSABLE_ENTITY, {"error": "invalid_request", "message": str(exc)})
            return

        if path == "/api/admin/curation/queue":
            auth_res = self._require_role({UserRole.ADMIN})
            if auth_res is None:
                return
            try:
                self._send_json(HTTPStatus.OK, self.server.application.curation_queue(self._query_params(parsed.query)))
            except (ValueError, CurationError) as exc:
                self._send_json(HTTPStatus.UNPROCESSABLE_ENTITY, {"error": "invalid_request", "message": str(exc)})
            return

        if path.startswith("/api/admin/curation/records/"):
            auth_res = self._require_role({UserRole.ADMIN})
            if auth_res is None:
                return
            parts = self._parts(path)
            if len(parts) == 5:
                record = self.server.application.get_curation_record(unquote(parts[4]))
                if record is None:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "curation_record_not_found"})
                else:
                    self._send_json(HTTPStatus.OK, record)
                return

        if path == "/api/admin/curation/audit":
            auth_res = self._require_role({UserRole.ADMIN})
            if auth_res is None:
                return
            query = self._query_params(parsed.query)
            try:
                limit = int(query.get("limit", "50"))
                items = self.server.application.curation_audit(query.get("knowledge_version_id") or query.get("version_id"), limit)
                self._send_json(HTTPStatus.OK, {"items": items})
            except (ValueError, CurationError) as exc:
                self._send_json(HTTPStatus.UNPROCESSABLE_ENTITY, {"error": "invalid_request", "message": str(exc)})
            return

        # Admin User Management Routes
        if path == "/api/admin/users":
            auth_res = self._require_role({UserRole.ADMIN})
            if auth_res is None:
                return
            query = self._query_params(parsed.query)
            limit = int(query.get("limit", "100"))
            offset = int(query.get("offset", "0"))
            self._send_json(HTTPStatus.OK, {"items": self.server.application.list_users(limit=limit, offset=offset)})
            return

        if path.startswith("/api/admin/users/"):
            auth_res = self._require_role({UserRole.ADMIN})
            if auth_res is None:
                return
            parts = self._parts(path)
            if len(parts) == 4:
                user_obj = self.server.application.get_user(unquote(parts[3]))
                if user_obj is None:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "user_not_found"})
                else:
                    self._send_json(HTTPStatus.OK, user_obj)
                return

        if path == "/api/admin/auth/audit":
            auth_res = self._require_role({UserRole.ADMIN})
            if auth_res is None:
                return
            query = self._query_params(parsed.query)
            user_filter = query.get("user_id")
            limit = int(query.get("limit", "50"))
            self._send_json(HTTPStatus.OK, {"items": self.server.application.auth_audit(user_id=user_filter, limit=limit)})
            return

        self._serve_static(path)

    def do_POST(self) -> None:  # noqa: N802 - stdlib handler API
        path = urlparse(self.path).path
        api_token = self._require_api_token()
        if api_token is None:
            return
        if not self._enforce_api_rate_limit(api_token):
            return
        try:
            payload = self._read_json()

            # --- Authentication Endpoints ---

            if path == "/api/auth/login":
                username = payload.get("username", "")
                password = payload.get("password", "")
                ip = self._client_ip()
                ua = self.headers.get("User-Agent")
                try:
                    user, session = self.server.application.auth.login(username, password, ip_address=ip, user_agent=ua)
                except RateLimitExceededError as exc:
                    self._send_json(HTTPStatus.TOO_MANY_REQUESTS, {"error": "rate_limited", "message": str(exc)})
                    return
                except (AuthenticationFailedError, UserDisabledError) as exc:
                    self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "unauthorized", "message": str(exc)})
                    return

                cookies = [
                    f"wfm_session={session.session_id}; Path=/; HttpOnly; SameSite=Lax",
                    f"wfm_csrf={session.csrf_token}; Path=/; SameSite=Lax",
                ]
                extra_headers = [("Set-Cookie", c) for c in cookies]
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "status": "authenticated",
                        "user": user.to_dict(),
                        "csrf_token": session.csrf_token,
                        "session_id": session.session_id,
                    },
                    extra_headers=extra_headers,
                )
                return

            if path == "/api/auth/logout":
                user_session = self._get_authenticated_user()
                if user_session[1] is not None:
                    self.server.application.auth.logout(user_session[1].session_id, ip_address=self._client_ip())
                cookies = [
                    "wfm_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax",
                    "wfm_csrf=; Path=/; Max-Age=0; SameSite=Lax",
                ]
                extra_headers = [("Set-Cookie", c) for c in cookies]
                self._send_json(HTTPStatus.OK, {"status": "logged_out"}, extra_headers=extra_headers)
                return

            # --- Protected State-Changing Endpoints (CSRF Enforced) ---

            user_session = self._get_authenticated_user()
            if not self._verify_csrf(user_session[1], path):
                return

            if path == "/v1/admin/refresh":
                auth_res = self._require_role({UserRole.ADMIN})
                if auth_res is None:
                    return
                self.server.application.refresh_index()
                self._send_json(HTTPStatus.OK, {
                    "status": "ok",
                    "indexed_records": len(self.server.application.service.index.records),
                })
                return

            if path == "/api/ask":
                auth_res = self._require_auth()
                if auth_res is None:
                    return
                response = self.server.application.ask(payload)
                self._send_json(HTTPStatus.OK, response)
                return

            if path == "/api/quizzes":
                auth_res = self._require_auth()
                if auth_res is None:
                    return
                user, _ = auth_res
                # Enforce User Isolation: Server-derived user_id, ignore client payload user_id
                payload["user_id"] = user.id
                response = self.server.application.start_quiz(payload)
                self._send_json(HTTPStatus.CREATED, response)
                return

            parts = self._parts(path)
            if len(parts) == 4 and parts[0:2] == ["api", "quizzes"] and parts[3] == "submit":
                auth_res = self._require_auth()
                if auth_res is None:
                    return
                user, _ = auth_res
                payload["user_id"] = user.id
                response = self.server.application.submit_quiz(unquote(parts[2]), payload)
                self._send_json(HTTPStatus.OK, response)
                return

            if len(parts) == 4 and parts[0:2] == ["api", "calculators"] and parts[3] == "calculate":
                calculator_key = unquote(parts[2]).strip().casefold()
                from wfm_calculations import REGISTRY
                if calculator_key not in REGISTRY:
                    self._send_json(HTTPStatus.NOT_FOUND, {
                        "error": "calculator_not_found",
                        "message": f"Unknown or unsupported calculator: {calculator_key}",
                    })
                    return
                try:
                    result = self.server.application.run_calculator(calculator_key, payload)
                    self._send_json(HTTPStatus.OK, result)
                except (CalculationValidationError, CalculationError, TypeError) as exc:
                    self._send_json(HTTPStatus.UNPROCESSABLE_ENTITY, {
                        "error": "calculation_validation_failed",
                        "message": str(exc),
                    })
                return

            if path == "/v1/ask":
                try:
                    response = self.server.application.ask_v1(payload)
                except (ValueError, TypeError) as exc:
                    self._send_json(HTTPStatus.UNPROCESSABLE_ENTITY, {
                        "error": "invalid_request",
                        "message": str(exc),
                    })
                    return
                self._send_json(HTTPStatus.OK, response)
                return

            if path == "/v1/capacity/plan":
                try:
                    response = self.server.application.plan_capacity(payload)
                except (ValueError, CalculationValidationError, CalculationError, TypeError) as exc:
                    self._send_json(HTTPStatus.UNPROCESSABLE_ENTITY, {
                        "error": "invalid_request",
                        "message": str(exc),
                    })
                    return
                self._send_json(HTTPStatus.OK, response)
                return

            if path == "/v1/capacity/batch":
                try:
                    response = self.server.application.batch_calculations(payload)
                except (ValueError, CalculationValidationError, CalculationError, TypeError) as exc:
                    self._send_json(HTTPStatus.UNPROCESSABLE_ENTITY, {
                        "error": "invalid_request",
                        "message": str(exc),
                    })
                    return
                self._send_json(HTTPStatus.OK, response)
                return

            # Practitioner & Admin Question Creation
            if path == "/api/admin/questions":
                auth_res = self._require_role({UserRole.PRACTITIONER, UserRole.ADMIN})
                if auth_res is None:
                    return
                user, _ = auth_res
                payload["created_by"] = user.username
                response = self.server.application.create_question(payload)
                self._send_json(HTTPStatus.CREATED, response)
                return

            if len(parts) == 5 and parts[0:3] == ["api", "admin", "questions"] and parts[4] == "versions":
                auth_res = self._require_role({UserRole.PRACTITIONER, UserRole.ADMIN})
                if auth_res is None:
                    return
                user, _ = auth_res
                payload["created_by"] = user.username
                response = self.server.application.create_question_version(unquote(parts[3]), payload)
                self._send_json(HTTPStatus.CREATED, response)
                return

            if len(parts) == 7 and parts[0:3] == ["api", "admin", "questions"] and parts[4] == "versions":
                question_version_id = unquote(parts[5])
                action = parts[6]
                if action == "submit":
                    auth_res = self._require_role({UserRole.PRACTITIONER, UserRole.ADMIN})
                    if auth_res is None:
                        return
                    user, _ = auth_res
                    response = self.server.application.submit_question(question_version_id, user.username)
                elif action == "review":
                    auth_res = self._require_role({UserRole.ADMIN})
                    if auth_res is None:
                        return
                    user, _ = auth_res
                    payload["actor"] = user.username
                    response = self.server.application.review_question(question_version_id, payload)
                elif action == "archive":
                    auth_res = self._require_role({UserRole.ADMIN})
                    if auth_res is None:
                        return
                    user, _ = auth_res
                    response = self.server.application.archive_question(question_version_id, user.username, payload.get("reason"))
                else:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
                    return
                self._send_json(HTTPStatus.OK, response)
                return

            if path == "/api/admin/questions/generate":
                auth_res = self._require_role({UserRole.ADMIN})
                if auth_res is None:
                    return
                user, _ = auth_res
                payload["created_by"] = user.username
                response = self.server.application.generate_questions(payload)
                self._send_json(HTTPStatus.CREATED, response)
                return

            # Admin Knowledge Curation Routes
            if path == "/api/admin/curation/bulk/preview":
                auth_res = self._require_role({UserRole.ADMIN})
                if auth_res is None:
                    return
                response = self.server.application.preview_bulk_approve_records(payload)
                self._send_json(HTTPStatus.OK, response)
                return

            if path == "/api/admin/curation/bulk/approve":
                auth_res = self._require_role({UserRole.ADMIN})
                if auth_res is None:
                    return
                user, _ = auth_res
                payload["actor"] = user.username
                response = self.server.application.bulk_approve_records(payload)
                self._send_json(HTTPStatus.OK, response)
                return

            if path == "/api/admin/curation/bootstrap":
                auth_res = self._require_role({UserRole.ADMIN})
                if auth_res is None:
                    return
                user, _ = auth_res
                payload["actor"] = user.username
                response = self.server.application.bootstrap_curation_records(payload)
                self._send_json(HTTPStatus.OK, response)
                return

            if len(parts) == 6 and parts[0:4] == ["api", "admin", "curation", "records"]:
                auth_res = self._require_role({UserRole.ADMIN})
                if auth_res is None:
                    return
                user, _ = auth_res
                version_id = unquote(parts[4])
                action = parts[5]
                payload["actor"] = user.username
                if action == "approve":
                    response = self.server.application.approve_curation_record(version_id, payload)
                elif action == "reject":
                    response = self.server.application.reject_curation_record(version_id, payload)
                elif action == "archive":
                    response = self.server.application.archive_curation_record(version_id, payload)
                elif action == "submit":
                    response = self.server.application.submit_curation_record(version_id, payload)
                else:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
                    return
                self._send_json(HTTPStatus.OK, response)
                return

            # Admin User Management Routes (POST)
            if path == "/api/admin/users":
                auth_res = self._require_role({UserRole.ADMIN})
                if auth_res is None:
                    return
                user, _ = auth_res
                created_user = self.server.application.create_user(payload, actor=user.username)
                self._send_json(HTTPStatus.CREATED, created_user)
                return

            if len(parts) == 5 and parts[0:3] == ["api", "admin", "users"]:
                auth_res = self._require_role({UserRole.ADMIN})
                if auth_res is None:
                    return
                user, _ = auth_res
                target_id = unquote(parts[3])
                user_action = parts[4]
                if user_action == "status":
                    res = self.server.application.update_user_status(target_id, payload.get("status", "ACTIVE"), actor=user.username)
                    self._send_json(HTTPStatus.OK, res)
                    return
                elif user_action == "role":
                    res = self.server.application.update_user_role(target_id, payload.get("role", "LEARNER"), actor=user.username)
                    self._send_json(HTTPStatus.OK, res)
                    return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
            return

        except QuizAccessError as exc:
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "quiz_access_denied", "message": str(exc)})
            return
        except AuthorizationError as exc:
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "forbidden", "message": str(exc)})
            return
        except AuthenticationFailedError as exc:
            self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "unauthorized", "message": str(exc)})
            return
        except UserDisabledError as exc:
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "user_disabled", "message": str(exc)})
            return
        except RateLimitExceededError as exc:
            self._send_json(HTTPStatus.TOO_MANY_REQUESTS, {"error": "rate_limited", "message": str(exc)})
            return
        except CurationError as exc:
            payload = {"error": "curation_error", "message": str(exc), "errors": exc.errors}
            self._send_json(HTTPStatus.UNPROCESSABLE_ENTITY, payload)
            return
        except (AuthError, ValueError) as exc:
            payload = {"error": "validation_failed", "message": str(exc)}
            errors = getattr(exc, "errors", None)
            if errors:
                payload["errors"] = errors
            self._send_json(HTTPStatus.UNPROCESSABLE_ENTITY, payload)
            return
        except KeyError as exc:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found", "message": str(exc)})
            return
        except Exception:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "internal_error", "message": "The request could not be completed."})
            return

    def do_PUT(self) -> None:  # noqa: N802 - stdlib handler API
        # Route PUT directly through do_POST logic
        self.do_POST()

    @staticmethod
    def _parts(path: str) -> list[str]:
        return [part for part in path.split("/") if part]

    @staticmethod
    def _query_params(query: str) -> dict[str, str]:
        return {key: values[-1] for key, values in parse_qs(query, keep_blank_values=True).items() if values}

    def _read_json(self) -> dict:
        raw_length = self.headers.get("Content-Length")
        try:
            length = int(raw_length or "0")
        except ValueError as exc:
            raise ValueError("invalid Content-Length") from exc
        if length <= 0:
            raise ValueError("request body is required")
        if length > MAX_BODY_BYTES:
            raise ValueError("request body is too large")
        body = self.rfile.read(length)
        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("request body must be valid UTF-8 JSON") from exc
        if not isinstance(payload, dict):
            raise ValueError("request body must be a JSON object")
        return payload

    def _serve_static(self, path: str) -> None:
        if path.startswith("/static/"):
            relative = path[len("/static/"):]
        elif path in {"", "/"}:
            relative = "index.html"
        elif path == "/login":
            relative = "login.html"
        elif path == "/dashboard":
            relative = "dashboard.html"
        elif path == "/knowledge":
            relative = "knowledge.html"
        elif path == "/calculators":
            relative = "calculators.html"
        elif path == "/progress":
            relative = "progress.html"
        elif path == "/questions":
            relative = "questions.html"
        elif path == "/quiz":
            relative = "quiz.html"
        elif path == "/curation":
            relative = "curation.html"
        elif path == "/admin":
            relative = "admin.html"
        else:
            relative = path.lstrip("/")

        candidate = (STATIC_ROOT / relative).resolve()
        try:
            candidate.relative_to(STATIC_ROOT)
        except ValueError:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
            return
        if not candidate.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
            return
        content = candidate.read_bytes()
        content_type = mimetypes.guess_type(str(candidate))[0] or "application/octet-stream"
        self._send_bytes(
            HTTPStatus.OK,
            content_type,
            content,
            cache_static=candidate.name not in {
                "index.html", "login.html", "dashboard.html", "knowledge.html",
                "calculators.html", "progress.html", "questions.html", "quiz.html",
                "curation.html", "admin.html"
            },
        )

    def _send_json(
        self,
        status: HTTPStatus,
        payload: dict,
        extra_headers: list[tuple[str, str]] | None = None,
    ) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send_bytes(status, "application/json; charset=utf-8", body, extra_headers=extra_headers)

    def _send_bytes(
        self,
        status: HTTPStatus,
        content_type: str,
        body: bytes,
        cache_static: bool = False,
        extra_headers: list[tuple[str, str]] | None = None,
    ) -> None:
        request_id = self.headers.get("X-Request-ID") or f"req_{uuid4().hex}"
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Request-ID", request_id)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'")
        if extra_headers:
            for k, v in extra_headers:
                self.send_header(k, v)
        if cache_static:
            self.send_header("Cache-Control", "public, max-age=3600")
        else:
            self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        # Keep default access logs concise and free of credentials or secrets.
        print(f"[ask-wfm] {self.address_string()} {format % args}")


def create_server(application: AskWfmApplication, host: str = "127.0.0.1", port: int = 8080) -> AskWfmHttpServer:
    return AskWfmHttpServer((host, port), application)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the Ask WFM API and web interface")
    parser.add_argument("--knowledge-json", default=None, help="Normalized knowledge JSON or ingestion report")
    parser.add_argument("--database", default=None, help="SQLite conversation database path")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    application = create_application(args.knowledge_json, args.database)
    server = create_server(application, args.host, args.port)
    print(f"Ask WFM listening on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        return 0
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
