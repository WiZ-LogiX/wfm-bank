from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
from decimal import Decimal
from http import HTTPStatus
from http.client import HTTPConnection
from pathlib import Path
from typing import Any

from tests.test_ask_wfm import _record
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
    AuthService,
    AuthStore,
    UserRole,
    UserStatus,
    User,
    hash_password,
)

TEST_ADMIN_PASSWORD = "SecuredAdmin@2026#NewPw"
TEST_LEARNER_PASSWORD = "LearnerPass@2026!"


class TestProductIntegration(unittest.TestCase):
    def setUp(self) -> None:
        os.environ["WFM_ADMIN_INITIAL_PASSWORD"] = TEST_ADMIN_PASSWORD
        os.environ["WFM_API_TOKEN"] = "product-test-api-token"
        self.tempdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tempdir.name) / "product_integration.sqlite3"

        # 3 test knowledge records: 2 approved, 1 unapproved/draft
        self.sources = [
            _record(
                "kb_app_1",
                "DEFINITION",
                "Shrinkage Definition",
                "Shrinkage is paid time during which staff are not available to handle customer contacts.",
                topic="capacity-planning",
            ),
            _record(
                "kb_app_2",
                "FORMULA",
                "Erlang C Formula",
                "Erlang C models inbound queue waiting times and SLA using M/M/c assumptions.",
                topic="queuing-models",
            ),
            _record(
                "kb_draft_3",
                "PROCEDURE",
                "Unapproved Draft Procedure",
                "This draft procedure must remain private and never be exposed in the Knowledge Bank.",
                topic="internal-procedures",
                lifecycle="DRAFT",
                approval="DRAFT",
            ),
        ]
        self.knowledge_json = Path(self.tempdir.name) / "knowledge.json"
        self.knowledge_json.write_text(json.dumps(self.sources), encoding="utf-8")

        # Curation store & service: approve kb_app_1 and kb_app_2, leave kb_draft_3 as DRAFT
        curation_store = KnowledgeCurationStore(self.db_path)
        curation_service = KnowledgeCurationService(self.sources, curation_store)
        curation_service.approve("kb_app_1", "admin", "Approved standard")
        curation_service.approve("kb_app_2", "admin", "Approved standard")

        # Ingestion & retrieval index with approved sources only
        approved_sources = [self.sources[0], self.sources[1]]
        index = KnowledgeIndex(approved_sources)
        ask_service = AskWfmService(index, ConversationStore(self.db_path))

        # Question Bank & Quiz Services
        catalog = KnowledgeSourceCatalog(approved_sources)
        q_store = QuestionBankStore(self.db_path)
        q_service = QuestionBankService(q_store, catalog)
        quiz_store = QuizStore(self.db_path)
        quiz_service = QuizService(quiz_store, q_service)

        # Auth service
        auth_store = AuthStore(self.db_path)
        auth_service = AuthService(auth_store)

        # Create a learner user
        self.learner_id = "usr_learner_1"
        learner_user = User(
            id=self.learner_id,
            username="learner1",
            password_hash=hash_password(TEST_LEARNER_PASSWORD),
            display_name="Learner One",
            role=UserRole.LEARNER,
            status=UserStatus.ACTIVE,
        )
        auth_store.create_user(learner_user)

        # Prepopulate one approved question for quiz attempts
        draft_q = q_service.create({
            "question_type": "MULTIPLE_CHOICE",
            "topic": "capacity-planning",
            "subtopic": "shrinkage",
            "difficulty": "INTERMEDIATE",
            "question_text": "What is shrinkage?",
            "correct_answer": "Paid time unavailable for contacts",
            "distractors": ["Agent lunch breaks only", "Average handle time"],
            "explanation": "Standard definition of shrinkage.",
            "created_by": "admin",
            "source_references": [{
                "knowledge_version_id": "kb_app_1",
                "source_location_id": self.sources[0]["source_references"][0]["source_location_id"]
            }],
        })
        q_service.submit_for_review(draft_q["question_version_id"], "admin")
        q_service.review(draft_q["question_version_id"], "APPROVE", "admin")

        # Create a completed quiz attempt for the learner
        quiz = quiz_service.start({
            "user_id": self.learner_id,
            "topic": "capacity-planning",
            "number": 1,
        })
        attempt_id = quiz["attempt_id"]
        access_token = quiz["access_token"]
        quiz_service.submit(
            attempt_id=attempt_id,
            payload={
                "user_id": self.learner_id,
                "access_token": access_token,
                "answers": [{
                    "position": 1,
                    "answer": "Paid time unavailable for contacts",
                }],
            },
        )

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
    ) -> tuple[int, dict | str, dict[str, Any]]:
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
        res_headers: dict[str, Any] = {k.lower(): v for k, v in res.getheaders()}
        conn.close()

        content_type = res_headers.get("content-type", "").lower()
        if "application/json" in content_type:
            try:
                parsed = json.loads(data.decode("utf-8"))
            except Exception:
                parsed = {}
        else:
            parsed = data.decode("utf-8", errors="replace")

        return res.status, parsed, res_headers

    def _login(self, username: str, password: str) -> tuple[str, str, dict]:
        status, body, _ = self._request("POST", "/api/auth/login", {"username": username, "password": password})
        self.assertEqual(status, HTTPStatus.OK)
        session_id = body.get("session_id")
        csrf_token = body.get("csrf_token")
        cookie_header = f"wfm_session={session_id}; wfm_csrf={csrf_token}"
        return cookie_header, csrf_token, body["user"]

    # =========================================================================
    # 1. Dashboard API Tests
    # =========================================================================

    def test_dashboard_unauthenticated_returns_401(self) -> None:
        status, body, _ = self._request("GET", "/api/dashboard")
        self.assertEqual(status, HTTPStatus.UNAUTHORIZED)

    def test_dashboard_learner_summary(self) -> None:
        cookie, csrf, user = self._login("learner1", TEST_LEARNER_PASSWORD)
        status, body, _ = self._request("GET", "/api/dashboard", headers={"Cookie": cookie})
        self.assertEqual(status, HTTPStatus.OK)
        self.assertIsInstance(body, dict)

        self.assertEqual(body.get("role"), "LEARNER")
        learning = body.get("learning", {})
        self.assertEqual(learning.get("quizzes_completed"), 1)
        self.assertEqual(learning.get("average_score"), 100.0)
        self.assertIn("next_action", learning)
        # Learner should NOT receive admin queue payloads
        self.assertIsNone(body.get("admin_queues"))

    def test_dashboard_admin_summary(self) -> None:
        cookie, csrf, user = self._login("admin", TEST_ADMIN_PASSWORD)
        status, body, _ = self._request("GET", "/api/dashboard", headers={"Cookie": cookie})
        self.assertEqual(status, HTTPStatus.OK)
        self.assertIsInstance(body, dict)

        self.assertEqual(body.get("role"), "ADMIN")
        queues = body.get("admin_queues")
        self.assertIsNotNone(queues)
        self.assertIn("pending_curation", queues)
        self.assertIn("pending_questions", queues)
        # 1 draft record pending curation
        self.assertEqual(queues["pending_curation"], 1)

    # =========================================================================
    # 2. Knowledge Bank Browser API Tests (Approved Only)
    # =========================================================================

    def test_knowledge_list_unauthenticated_returns_401(self) -> None:
        status, body, _ = self._request("GET", "/api/knowledge")
        self.assertEqual(status, HTTPStatus.UNAUTHORIZED)

    def test_knowledge_list_strictly_excludes_draft_records(self) -> None:
        cookie, _, _ = self._login("learner1", TEST_LEARNER_PASSWORD)
        status, body, _ = self._request("GET", "/api/knowledge", headers={"Cookie": cookie})
        self.assertEqual(status, HTTPStatus.OK)
        self.assertIsInstance(body, dict)

        items = body.get("items", [])
        # Exactly 2 approved records must be present
        self.assertEqual(len(items), 2)
        version_ids = [item["knowledge_version_id"] for item in items]
        self.assertIn("kb_app_1", version_ids)
        self.assertIn("kb_app_2", version_ids)
        # CRITICAL INTEGRITY CHECK: Draft record kb_draft_3 MUST NEVER be returned
        self.assertNotIn("kb_draft_3", version_ids)
        for item in items:
            self.assertEqual(item.get("status"), "APPROVED")

    def test_knowledge_list_filtering_and_search(self) -> None:
        cookie, _, _ = self._login("learner1", TEST_LEARNER_PASSWORD)

        # Filter by topic
        status, body, _ = self._request("GET", "/api/knowledge?topic=capacity-planning", headers={"Cookie": cookie})
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(len(body["items"]), 1)
        self.assertEqual(body["items"][0]["knowledge_version_id"], "kb_app_1")

        # Search query
        status, body, _ = self._request("GET", "/api/knowledge?q=erlang", headers={"Cookie": cookie})
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(len(body["items"]), 1)
        self.assertEqual(body["items"][0]["knowledge_version_id"], "kb_app_2")

    def test_knowledge_get_record_approved_returns_200(self) -> None:
        cookie, _, _ = self._login("learner1", TEST_LEARNER_PASSWORD)
        status, body, _ = self._request("GET", "/api/knowledge/kb_app_1", headers={"Cookie": cookie})
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(body.get("knowledge_version_id"), "kb_app_1")
        self.assertIn("provenance", body)
        self.assertIn("related_records", body)

    def test_knowledge_get_draft_record_returns_404(self) -> None:
        cookie, _, _ = self._login("learner1", TEST_LEARNER_PASSWORD)
        # Draft record exists in DB, but the Knowledge Bank gate must strictly return 404
        status, body, _ = self._request("GET", "/api/knowledge/kb_draft_3", headers={"Cookie": cookie})
        self.assertEqual(status, HTTPStatus.NOT_FOUND)

    def test_knowledge_get_nonexistent_record_returns_404(self) -> None:
        cookie, _, _ = self._login("learner1", TEST_LEARNER_PASSWORD)
        status, body, _ = self._request("GET", "/api/knowledge/nonexistent_id_999", headers={"Cookie": cookie})
        self.assertEqual(status, HTTPStatus.NOT_FOUND)

    # =========================================================================
    # 3. Deterministic Calculators API Tests
    # =========================================================================

    def test_calculators_catalog_listing(self) -> None:
        status, body, _ = self._request("GET", "/api/calculators")
        self.assertEqual(status, HTTPStatus.OK)
        self.assertIsInstance(body, dict)
        items = body.get("items", [])
        self.assertGreaterEqual(len(items), 10)
        keys = [c["key"] for c in items]
        self.assertIn("fte_with_shrinkage", keys)
        self.assertIn("erlang_c_staffing", keys)
        self.assertIn("calculate_occupancy", keys)
        self.assertIn("calculate_direct_cost_pph", keys)

    def test_calculators_catalog_domain_filter(self) -> None:
        status, body, _ = self._request("GET", "/api/calculators?domain=finance")
        self.assertEqual(status, HTTPStatus.OK)
        items = body.get("items", [])
        self.assertGreaterEqual(len(items), 3)
        for c in items:
            self.assertEqual(c.get("domain"), "FINANCE")

    def test_calculator_execute_fte_with_shrinkage_valid(self) -> None:
        payload = {
            "workload": 1000,
            "aht_minutes": 5.0,
            "interval_minutes": 60.0,
            "shrinkage_rate": 0.30,
        }
        status, body, _ = self._request("POST", "/api/calculators/fte_with_shrinkage/calculate", payload)
        self.assertEqual(status, HTTPStatus.OK)
        self.assertIsInstance(body, dict)
        self.assertEqual(body.get("status"), "CALCULATED")
        # 1000 * 5 / 60 = 83.3333; 83.3333 / 0.7 = 119.0476
        self.assertAlmostEqual(float(body.get("result")), 119.0476, places=2)
        self.assertGreater(len(body.get("calculation_steps", [])), 0)
        self.assertGreater(len(body.get("assumptions", [])), 0)

    def test_calculator_execute_erlang_c_staffing_valid(self) -> None:
        payload = {
            "offered_volume": 200,
            "aht_seconds": 180.0,
            "interval_seconds": 1800.0,
            "target_service_level": 0.80,
            "target_seconds": 20.0,
        }
        status, body, _ = self._request("POST", "/api/calculators/erlang_c_staffing/calculate", payload)
        self.assertEqual(status, HTTPStatus.OK)
        self.assertIsInstance(body, dict)
        self.assertEqual(body.get("status"), "CALCULATED")
        self.assertGreaterEqual(int(body.get("result")), 20)
        self.assertIn("achieved_service_level", body.get("outputs", {}))

    def test_calculator_execute_with_spec_aliases(self) -> None:
        # Test input aliases: net_fte_or_hours -> net_value for apply_shrinkage
        payload = {
            "net_fte_or_hours": 50.0,
            "shrinkage_rate": 0.20,
        }
        status, body, _ = self._request("POST", "/api/calculators/apply_shrinkage/calculate", payload)
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(body.get("status"), "CALCULATED")
        # 50 / 0.80 = 62.5
        self.assertEqual(float(body.get("result")), 62.5)

    def test_calculator_execute_validation_error_returns_422(self) -> None:
        payload = {
            "workload": 1000,
            "aht_minutes": 5.0,
            "interval_minutes": 60.0,
            "shrinkage_rate": -0.20,  # Negative shrinkage is invalid and rejected
        }
        status, body, _ = self._request("POST", "/api/calculators/fte_with_shrinkage/calculate", payload)
        self.assertEqual(status, HTTPStatus.UNPROCESSABLE_ENTITY)
        self.assertIsInstance(body, dict)
        self.assertIn("error", body)

    def test_calculator_execute_unknown_calculator_returns_404(self) -> None:
        status, body, _ = self._request("POST", "/api/calculators/non_existent_calc/calculate", {"a": 1})
        self.assertEqual(status, HTTPStatus.NOT_FOUND)

    # =========================================================================
    # 4. Static Routes & Browser Caching Policy Tests
    # =========================================================================

    def test_static_routes_served_with_no_store_cache_control(self) -> None:
        routes = ["/dashboard", "/knowledge", "/calculators", "/progress"]
        for route in routes:
            status, body, headers = self._request("GET", route)
            self.assertEqual(status, HTTPStatus.OK, f"Route {route} failed with status {status}")
            self.assertIn("text/html", headers.get("content-type", ""))
            cache_control = headers.get("cache-control", "")
            self.assertIn("no-store", cache_control, f"Route {route} missing no-store header")
            self.assertIsInstance(body, str)
            self.assertIn("<!doctype html>", body.lower())

    # =========================================================================
    # 5. Application Facade Direct Contract Tests
    # =========================================================================

    def test_app_dashboard_summary_deterministic_behavior(self) -> None:
        summary = self.app.dashboard_summary(self.learner_id, UserRole.LEARNER)
        self.assertEqual(summary["role"], "LEARNER")
        self.assertEqual(summary["learning"]["quizzes_completed"], 1)
        self.assertIn("next_action", summary["learning"])
        self.assertIsNone(summary["admin_queues"])

    def test_app_approved_knowledge_facade(self) -> None:
        res = self.app.list_approved_knowledge()
        self.assertEqual(res["total"], 2)
        rec = self.app.get_approved_knowledge_record("kb_app_1")
        self.assertIsNotNone(rec)
        assert rec is not None
        self.assertEqual(rec["knowledge_version_id"], "kb_app_1")

        # Draft record must return None
        draft_rec = self.app.get_approved_knowledge_record("kb_draft_3")
        self.assertIsNone(draft_rec)


if __name__ == "__main__":
    unittest.main()
