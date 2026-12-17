from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
from decimal import Decimal, ROUND_HALF_UP
from http.client import HTTPConnection
from pathlib import Path

from wfm_ask.app import create_application
from wfm_ask.server import AskWfmHttpServer


API_TOKEN = "capacity-test-api-token"
PLAN_BODY = {
    "volume": 1000,
    "aht_seconds": 300,
    "interval_seconds": 3600,
    "target_seconds": 20,
    "target_service_level": 0.80,
    "shrinkage": {
        "in_office_rate": 0.10,
        "unplanned_out_rate": 0.10,
        "planned_out_rate": 0.10,
    },
    "weekly_fte_hours": 40,
    "total_direct_costs": 100000,
}
STEP_KEYS = [
    "calculate_workload",
    "calculate_base_fte",
    "calculate_multi_tier_shrinkage",
    "erlang_c_staffing",
    "fte_with_shrinkage",
    "calculate_erlang_c_metrics",
    "calculate_occupancy",
    "calculate_direct_cost_pph",
]


class CapacityEndpointTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        root = Path(self.tempdir.name)
        os.environ["WFM_ADMIN_INITIAL_PASSWORD"] = "Capacity-Admin-Password-1!"
        os.environ["WFM_API_TOKEN"] = API_TOKEN
        os.environ["WFM_API_RATE_LIMIT"] = "1000"
        os.environ["WFM_API_RATE_WINDOW_SECONDS"] = "60"
        os.environ.pop("WFM_CORPUS_PATH", None)
        os.environ.pop("WFM_KNOWLEDGE_JSON", None)
        os.environ["WFM_CORPUS_ROOT"] = str(root / "corpora")
        self.app = create_application(None, root / "capacity.sqlite3")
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

    def _post(self, path: str, payload: dict, token: str | None = API_TOKEN) -> tuple[int, dict]:
        conn = HTTPConnection("127.0.0.1", self.port, timeout=10)
        headers = {"Content-Type": "application/json"}
        if token is not None:
            headers["Authorization"] = f"Bearer {token}"
        conn.request("POST", path, body=json.dumps(payload).encode("utf-8"), headers=headers)
        res = conn.getresponse()
        data = res.read()
        conn.close()
        return res.status, json.loads(data.decode("utf-8")) if data else {}

    def test_plan_returns_eight_model_chain(self) -> None:
        status, body = self._post("/v1/capacity/plan", PLAN_BODY)
        self.assertEqual(status, 200, body)
        for field in (
            "workload", "base_fte", "gross_fte", "agents_required",
            "achieved_service_level", "occupancy", "cost_per_pph", "steps",
        ):
            self.assertIn(field, body)
        self.assertEqual([step["key"] for step in body["steps"]], STEP_KEYS)
        self.assertTrue(all(step.get("status", "CALCULATED") == "CALCULATED" for step in body["steps"]))
        self.assertGreater(body["agents_required"], 0)
        self.assertEqual(body["agents_required"], int(body["agents_required"]))
        self.assertGreater(body["achieved_service_level"], 0)
        self.assertGreater(body["cost_per_pph"], 0)

    def test_plan_golden_numbers_for_every_step(self) -> None:
        status, body = self._post("/v1/capacity/plan", PLAN_BODY)
        self.assertEqual(status, 200, body)
        precision = Decimal("0.000001")

        def assert_decimal(actual: object, expected: object, label: str) -> None:
            if isinstance(actual, str):
                self.assertEqual(actual, expected, label)
                return
            self.assertIsInstance(actual, (int, float), label)
            actual_decimal = Decimal(str(actual)).quantize(precision, rounding=ROUND_HALF_UP)
            expected_decimal = Decimal(str(expected)).quantize(precision, rounding=ROUND_HALF_UP)
            self.assertEqual(actual_decimal, expected_decimal, label)

        expected_top = {
            "workload": "83.333333",
            "workload_hours": "83.333333",
            "base_fte": "83.333333",
            "gross_fte": "114.311843",
            "agents_required": "91",
            "achieved_service_level": "0.814382",
            "occupancy": "0.915751",
            "cost_per_pph": "21.870000",
            "currency": "USD",
            "weekly_fte_hours": "40",
        }
        for field, expected in expected_top.items():
            assert_decimal(body[field], expected, f"top.{field}")

        expected_steps = {
            "calculate_workload": {
                "result": "83.333333",
                "unit": "hours",
                "outputs": {
                    "handled_volume": "1000",
                    "abandoned_volume": "0",
                    "effective_aht_seconds": "300",
                    "workload_seconds": "300000",
                    "workload_minutes": "5000",
                    "workload_hours": "83.333333",
                    "traffic_intensity_erlangs": "83.333333",
                },
            },
            "calculate_base_fte": {
                "result": "83.333333",
                "unit": "FTE",
                "outputs": {
                    "base_fte": "83.333333",
                    "workload_minutes": "5000",
                    "interval_minutes": "60",
                },
            },
            "calculate_multi_tier_shrinkage": {
                "result": "114.311843",
                "unit": "FTE",
                "outputs": {
                    "production_net": "83.333333",
                    "in_office_amount": "9.259259",
                    "present": "92.592593",
                    "unplanned_out_amount": "10.288066",
                    "scheduled_net": "102.880658",
                    "planned_out_amount": "11.431184",
                    "scheduled_gross": "114.311843",
                    "total_shrinkage_amount": "30.978509",
                    "effective_shrinkage_rate": "0.271000",
                    "effective_shrinkage_percentage": "27.1%",
                    "combined_retention_factor": "0.729000",
                },
            },
            "erlang_c_staffing": {
                "result": "91",
                "unit": "agents",
                "outputs": {
                    "required_agents": "91",
                    "achieved_service_level": "0.814382",
                    "achieved_service_level_percentage": "81.44%",
                    "probability_of_wait": "0.309451",
                    "probability_of_wait_percentage": "30.95%",
                    "asa_seconds": "12.110000",
                    "achieved_occupancy": "0.915751",
                    "achieved_occupancy_percentage": "91.58%",
                    "traffic_intensity_erlangs": "83.333333",
                },
            },
            "fte_with_shrinkage": {
                "result": "114.311843",
                "unit": "FTE",
                "outputs": {
                    "workload_minutes": "5000",
                    "base_fte": "83.333333",
                    "adjusted_fte": "114.311843",
                    "shrinkage_fte": "30.978509",
                    "shrinkage_rate": "0.271000",
                },
            },
            "calculate_erlang_c_metrics": {
                "result": "0.814382",
                "unit": "ratio",
                "outputs": {
                    "service_level": "0.814382",
                    "service_level_percentage": "81.44%",
                    "probability_of_wait": "0.309451",
                    "probability_of_wait_percentage": "30.95%",
                    "asa_seconds": "12.110000",
                    "occupancy_rate": "0.915751",
                    "occupancy_percentage": "91.58%",
                    "agents": "91",
                    "traffic_intensity_erlangs": "83.333333",
                },
            },
            "calculate_occupancy": {
                "result": "0.915751",
                "unit": "ratio",
                "outputs": {
                    "occupancy_rate": "0.915751",
                    "occupancy_percentage": "91.5751%",
                    "availability_rate": "0.084249",
                    "availability_percentage": "8.4249%",
                    "available_hours": "7.666667",
                    "production_hours": "91",
                    "transaction_hours": "83.333333",
                },
            },
            "calculate_direct_cost_pph": {
                "result": "21.870000",
                "unit": "USD/hour",
                "outputs": {
                    "direct_cost_per_pph": "21.870000",
                    "total_direct_costs": "100000",
                    "paid_present_hours": "4572.473708",
                    "currency": "USD",
                },
            },
        }

        self.assertEqual([step["key"] for step in body["steps"]], list(expected_steps))
        for step in body["steps"]:
            expected = expected_steps[step["key"]]
            label = step["key"]
            self.assertEqual(step["status"], "CALCULATED", label)
            self.assertEqual(step["result_unit"], expected["unit"], label)
            assert_decimal(step["result"], expected["result"], f"{label}.result")
            self.assertEqual(set(step["outputs"]), set(expected["outputs"]), f"{label}.outputs")
            for field, value in expected["outputs"].items():
                assert_decimal(step["outputs"][field], value, f"{label}.outputs.{field}")

    def test_plan_without_cost_input_returns_skipped_cost_step(self) -> None:
        payload = {k: v for k, v in PLAN_BODY.items() if k != "total_direct_costs"}
        status, body = self._post("/v1/capacity/plan", payload)
        self.assertEqual(status, 200, body)
        self.assertEqual([step["key"] for step in body["steps"]], STEP_KEYS)
        self.assertEqual(body["steps"][-1]["status"], "SKIPPED")
        self.assertIsNone(body["cost_per_pph"])

    def test_plan_validates_input_and_auth(self) -> None:
        status, body = self._post("/v1/capacity/plan", PLAN_BODY, token=None)
        self.assertEqual(status, 401)
        self.assertEqual(body["error"], "unauthorized")

        status, body = self._post("/v1/capacity/plan", {"aht_seconds": 300, "interval_seconds": 3600})
        self.assertEqual(status, 422)
        self.assertIn("volume", body["message"])

        bad = dict(PLAN_BODY, shrinkage={"in_office_rate": 1.5})
        status, body = self._post("/v1/capacity/plan", bad)
        self.assertEqual(status, 422)

        bad = dict(PLAN_BODY, unexpected_field=1)
        status, body = self._post("/v1/capacity/plan", bad)
        self.assertEqual(status, 422)

    def test_batch_returns_per_item_results(self) -> None:
        payload = {
            "requests": [
                {"id": "a", "key": "calculate_base_fte", "inputs": {"workload_minutes": 5000, "interval_minutes": 60}},
                {"id": "b", "key": "calculate_erlang_c_metrics", "inputs": {"agents": 100, "traffic_intensity": 83.3, "aht_seconds": 300}},
                {"id": "c", "key": "not_a_model", "inputs": {}},
                {"id": "d", "key": "calculate_occupancy", "inputs": {"transaction_hours": 10, "production_hours": 12}},
            ]
        }
        status, body = self._post("/v1/capacity/batch", payload)
        self.assertEqual(status, 200, body)
        self.assertEqual(body["total"], 4)
        by_id = {item["id"]: item for item in body["results"]}
        self.assertTrue(by_id["a"]["ok"])
        self.assertTrue(by_id["b"]["ok"])
        self.assertFalse(by_id["c"]["ok"])
        self.assertEqual(by_id["c"]["error"]["code"], "calculator_not_found")
        self.assertTrue(by_id["d"]["ok"])

    def test_batch_validation_and_limits(self) -> None:
        status, body = self._post("/v1/capacity/batch", {"requests": []})
        self.assertEqual(status, 422)
        too_many = {"requests": [{"id": str(i), "key": "calculate_base_fte", "inputs": {"workload_minutes": 1, "interval_minutes": 60}} for i in range(51)]}
        status, body = self._post("/v1/capacity/batch", too_many)
        self.assertEqual(status, 422)
        status, body = self._post("/v1/capacity/batch", {"requests": [{"id": "a", "key": "calculate_base_fte", "inputs": {}}]}, token=None)
        self.assertEqual(status, 401)


if __name__ == "__main__":
    unittest.main()
