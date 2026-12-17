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
from wfm_calculations import REGISTRY


# Registry keys that are not part of the 21-model spec catalog.
EXTRA_CALCULATOR_INPUTS: dict[str, dict] = {
    "calculate_shrinkage_hours": {"net_hours": 100.0, "shrinkage_rate": 0.3},
    "calculate_scheduling_efficiency": {"intervals": [[10, 11], [10, 9]]},
    "calculate_hourly_waterfall_forward": {"offered_volume": 1000, "aht_seconds": 300.0},
    "calculate_hourly_waterfall_reverse": {"gross_fte": 10, "aht_seconds": 300.0},
}


def _spec_defaults() -> dict[str, dict]:
    defaults: dict[str, dict] = {}
    for spec in CALCULATOR_SPECS:
        defaults[spec["key"]] = {
            item["id"]: item["default"]
            for item in spec.get("inputs", [])
            if item.get("default") is not None
        }
    return defaults


class CalculatorContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        framework_root = Path(__file__).resolve().parent.parent
        sample_corpus = framework_root / "actual_ingestion_output" / "approved_records_sample.json"
        os.environ["WFM_ADMIN_INITIAL_PASSWORD"] = "ContractTest-Admin-Password-1!"
        os.environ["WFM_API_TOKEN"] = "contract-test-api-token"
        self.app = create_application(sample_corpus, Path(self.tempdir.name) / "contract.sqlite3")
        self.server = AskWfmHttpServer(("127.0.0.1", 0), self.app)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        os.environ.pop("WFM_ADMIN_INITIAL_PASSWORD", None)
        os.environ.pop("WFM_API_TOKEN", None)
        self.tempdir.cleanup()

    def _post_calculate(self, key: str, payload: dict) -> tuple[int, dict]:
        conn = HTTPConnection("127.0.0.1", self.port, timeout=5)
        headers = {"Content-Type": "application/json"}
        token = os.environ.get("WFM_API_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        conn.request(
            "POST",
            f"/api/calculators/{key}/calculate",
            body=json.dumps(payload).encode("utf-8"),
            headers=headers,
        )
        res = conn.getresponse()
        data = res.read()
        conn.close()
        return res.status, json.loads(data.decode("utf-8")) if data else {}

    def test_all_25_registry_keys_execute_over_http(self) -> None:
        defaults = _spec_defaults()
        keys = sorted(REGISTRY)
        self.assertEqual(len(keys), 25)
        failures = []
        for key in keys:
            payload = defaults.get(key) or EXTRA_CALCULATOR_INPUTS[key]
            status, body = self._post_calculate(key, payload)
            if status != 200:
                failures.append((key, status, body.get("message", "")))
        self.assertEqual(failures, [], f"Calculator contract failures: {failures}")


if __name__ == "__main__":
    unittest.main()
