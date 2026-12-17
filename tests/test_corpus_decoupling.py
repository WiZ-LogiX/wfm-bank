from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path

from wfm_ask.app import create_application
from wfm_ask.calculator_specs import CALCULATOR_SPECS
from wfm_ask.server import AskWfmHttpServer
from wfm_auth import UserRole


ADMIN_PASSWORD = "CorpusTest-Admin-Password-1!"


class CorpusDecouplingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        root = Path(self.tempdir.name)
        os.environ["WFM_ADMIN_INITIAL_PASSWORD"] = ADMIN_PASSWORD
        os.environ["WFM_API_TOKEN"] = "decoupling-test-api-token"
        os.environ.pop("WFM_CORPUS_PATH", None)
        os.environ.pop("WFM_KNOWLEDGE_JSON", None)
        os.environ["WFM_CORPUS_ROOT"] = str(root / "corpora")
        os.environ["WFM_CORPUS_VERSION"] = "v1"
        self.app = create_application(None, root / "decoupled.sqlite3")
        self.server = AskWfmHttpServer(("127.0.0.1", 0), self.app)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        os.environ.pop("WFM_ADMIN_INITIAL_PASSWORD", None)
        os.environ.pop("WFM_API_TOKEN", None)
        os.environ.pop("WFM_CORPUS_ROOT", None)
        os.environ.pop("WFM_CORPUS_VERSION", None)
        self.tempdir.cleanup()

    def _request(self, method: str, path: str, payload: dict | None = None, headers: dict | None = None) -> tuple[int, dict]:
        conn = HTTPConnection("127.0.0.1", self.port, timeout=5)
        req_headers = {"Content-Type": "application/json"}
        token = os.environ.get("WFM_API_TOKEN")
        if token:
            req_headers["Authorization"] = f"Bearer {token}"
        if headers:
            req_headers.update(headers)
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        conn.request(method, path, body=body, headers=req_headers)
        res = conn.getresponse()
        data = res.read()
        conn.close()
        return res.status, json.loads(data.decode("utf-8")) if data else {}

    def test_boots_without_corpus_and_reports_healthz(self) -> None:
        status, body = self._request("GET", "/v1/healthz")
        self.assertEqual(status, 200)
        self.assertFalse(body["corpus_loaded"])
        self.assertEqual(body["indexed_records"], 0)
        self.assertEqual(body["corpus_version"], "v1")

    def test_calculator_routes_work_without_corpus(self) -> None:
        spec = next(s for s in CALCULATOR_SPECS if s["key"] == "erlang_c_staffing")
        payload = {item["id"]: item["default"] for item in spec["inputs"] if item.get("default") is not None}
        status, body = self._request("POST", "/api/calculators/erlang_c_staffing/calculate", payload)
        self.assertEqual(status, 200, body)
        self.assertIn("result", body)

        status, body = self._request(
            "POST",
            "/api/calculators/calculate_workload/calculate",
            {"offered_volume": 1000, "aht_seconds": 300},
        )
        self.assertEqual(status, 200, body)

    def test_admin_refresh_is_admin_only(self) -> None:
        status, _ = self._request("POST", "/v1/admin/refresh", {})
        self.assertEqual(status, 401)

        created = self.app.auth.create_user("learner1", "LearnerPass-2026!", "Learner One", role=UserRole.LEARNER)
        status, login = self._request(
            "POST", "/api/auth/login", {"username": created.username, "password": "LearnerPass-2026!"}
        )
        self.assertEqual(status, 200)
        learner_headers = {
            "Cookie": f"wfm_session={login['session_id']}; wfm_csrf={login['csrf_token']}",
            "X-CSRF-Token": login["csrf_token"],
        }
        status, _ = self._request("POST", "/v1/admin/refresh", {}, headers=learner_headers)
        self.assertEqual(status, 403)

        status, login = self._request(
            "POST", "/api/auth/login", {"username": "admin", "password": ADMIN_PASSWORD}
        )
        self.assertEqual(status, 200)
        admin_headers = {
            "Cookie": f"wfm_session={login['session_id']}; wfm_csrf={login['csrf_token']}",
            "X-CSRF-Token": login["csrf_token"],
        }
        status, body = self._request("POST", "/v1/admin/refresh", {}, headers=admin_headers)
        self.assertEqual(status, 200, body)
        self.assertEqual(body, {"status": "ok", "indexed_records": 0})


if __name__ == "__main__":
    unittest.main()
