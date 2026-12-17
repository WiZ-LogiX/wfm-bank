from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path

from wfm_ask.app import create_application
from wfm_ask.server import AskWfmHttpServer


API_TOKEN = "auth-gate-test-token"


class ApiBearerAuthTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        root = Path(self.tempdir.name)
        os.environ["WFM_ADMIN_INITIAL_PASSWORD"] = "AuthGate-Admin-Password-1!"
        os.environ["WFM_API_TOKEN"] = API_TOKEN
        os.environ["WFM_API_RATE_LIMIT"] = "3"
        os.environ["WFM_API_RATE_WINDOW_SECONDS"] = "60"
        os.environ.pop("WFM_CORPUS_PATH", None)
        os.environ.pop("WFM_KNOWLEDGE_JSON", None)
        os.environ["WFM_CORPUS_ROOT"] = str(root / "corpora")
        self.app = create_application(None, root / "auth_gate.sqlite3")
        self.server = AskWfmHttpServer(("127.0.0.1", 0), self.app)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        for name in ("WFM_ADMIN_INITIAL_PASSWORD", "WFM_API_TOKEN", "WFM_API_RATE_LIMIT", "WFM_API_RATE_WINDOW_SECONDS", "WFM_CORPUS_ROOT"):
            os.environ.pop(name, None)
        self.tempdir.cleanup()

    def _request(self, method: str, path: str, payload: dict | None = None, token: str | None = None) -> tuple[int, dict, dict]:
        conn = HTTPConnection("127.0.0.1", self.port, timeout=5)
        headers = {"Content-Type": "application/json"}
        if token is not None:
            headers["Authorization"] = f"Bearer {token}"
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        conn.request(method, path, body=body, headers=headers)
        res = conn.getresponse()
        data = res.read()
        res_headers = dict(res.getheaders())
        conn.close()
        return res.status, json.loads(data.decode("utf-8")) if data else {}, res_headers

    CALC_PATH = "/api/calculators/calculate_base_fte/calculate"
    CALC_BODY = {"workload_minutes": 5000.0, "interval_minutes": 60.0}

    def test_post_routes_require_bearer_token(self) -> None:
        for path, body in (
            (self.CALC_PATH, self.CALC_BODY),
            ("/v1/admin/refresh", {}),
            ("/api/auth/login", {"username": "admin", "password": "whatever"}),
        ):
            status, payload, _ = self._request("POST", path, body)
            self.assertEqual(status, 401, (path, payload))
            self.assertEqual(payload["error"], "unauthorized")

        status, _, _ = self._request("POST", self.CALC_PATH, self.CALC_BODY, token="wrong-token")
        self.assertEqual(status, 401)

    def test_valid_token_authorizes_and_healthz_stays_public(self) -> None:
        status, body, _ = self._request("GET", "/v1/healthz")
        self.assertEqual(status, 200)
        self.assertFalse(body["corpus_loaded"])

        status, body, _ = self._request("POST", self.CALC_PATH, self.CALC_BODY, token=API_TOKEN)
        self.assertEqual(status, 200, body)
        self.assertIn("result", body)

    def test_per_token_rate_limit_returns_429(self) -> None:
        statuses = []
        last_headers = {}
        last_body = {}
        for _ in range(4):
            status, body, headers = self._request("POST", self.CALC_PATH, self.CALC_BODY, token=API_TOKEN)
            statuses.append(status)
            last_headers, last_body = headers, body
        self.assertEqual(statuses, [200, 200, 200, 429], statuses)
        self.assertEqual(last_body.get("error"), "rate_limited")
        self.assertIn("Retry-After", last_headers)


if __name__ == "__main__":
    unittest.main()
