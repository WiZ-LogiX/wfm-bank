from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path

from wfm_ask.app import create_application
from wfm_ask.model_status import (
    INTERNALLY_CONSISTENT,
    NOT_APPLICABLE,
    PROVISIONAL,
    VERIFIED,
    annotate_ask_response,
    load_model_statuses,
    resolve_model_status,
)
from wfm_ask.server import AskWfmHttpServer
from wfm_calculations import REGISTRY
from wfm_ingestion.utils import stable_id

TESTS_DIR = Path(__file__).resolve().parent
GOLDEN_QUESTIONS = TESTS_DIR / "golden_ask_questions.json"
GOLDEN_FIXTURE = TESTS_DIR / "fixtures" / "golden_approved_records.json"


def _formula_record(version: str, title: str, content: str, record_content: dict, source_file: str = "test-formulas.md") -> dict:
    document_id = stable_id("source_document", source_file)
    revision_id = stable_id("source_revision", document_id, "golden")
    location_id = stable_id("source_location", revision_id, version)
    return {
        "knowledge_item_id": stable_id("knowledge_item", title),
        "knowledge_version_id": version,
        "canonical_key": f"formula.{version}",
        "knowledge_type": "FORMULA",
        "title": title,
        "lifecycle_status": "APPROVED",
        "approval_status": "APPROVED",
        "authority_class": "GLOBAL_STANDARD",
        "sensitivity": "NORMAL_USER",
        "scope": {"scope_key": "GLOBAL", "scope_type": "GLOBAL"},
        "primary_topic": "workload-and-contact-metrics",
        "category": "formula",
        "tags": ["formula", "wfm"],
        "original_content": content,
        "normalized_content": content,
        "content_hash": stable_id("content", content),
        "content": record_content,
        "source_references": [
            {
                "source_document_id": document_id,
                "source_revision_id": revision_id,
                "source_location_id": location_id,
                "relationship_type": "DIRECT",
                "source_file": source_file,
                "source_type": "MARKDOWN",
                "locator": {"section_path": title, "line_start": 1, "line_end": 3},
            }
        ],
    }


class _ServerCase(unittest.TestCase):
    corpus_path: Path = GOLDEN_FIXTURE

    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        os.environ["WFM_ADMIN_INITIAL_PASSWORD"] = "GoldenTest-Admin-Password-1!"
        os.environ["WFM_API_TOKEN"] = "golden-test-api-token"
        self.app = create_application(self.corpus_path, Path(self.tempdir.name) / "golden.sqlite3")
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

    def _post(self, path: str, payload: dict, token: str | None = "golden-test-api-token") -> tuple[int, dict]:
        conn = HTTPConnection("127.0.0.1", self.port, timeout=5)
        headers = {"Content-Type": "application/json"}
        if token is not None:
            headers["Authorization"] = f"Bearer {token}"
        conn.request("POST", path, body=json.dumps(payload).encode("utf-8"), headers=headers)
        res = conn.getresponse()
        data = res.read()
        conn.close()
        return res.status, json.loads(data.decode("utf-8")) if data else {}


class GoldenAskTests(_ServerCase):
    def test_ask_requires_bearer_token(self) -> None:
        status, body = self._post("/v1/ask", {"question": "What is Erlang C used for?"}, token=None)
        self.assertEqual(status, 401)
        self.assertIn("error", body)

    def test_golden_question_set(self) -> None:
        questions = json.loads(GOLDEN_QUESTIONS.read_text(encoding="utf-8"))
        self.assertEqual(len(questions), 20)
        failures: list[dict] = []
        for item in questions:
            status, body = self._post("/v1/ask", {"question": item["question"]})
            reason = None
            if status != 200:
                reason = f"HTTP {status}: {body.get('message') or body}"
            elif body.get("status") != "ANSWERED":
                reason = f"status={body.get('status')} answer={body.get('answer')!r}"
            elif not body.get("citations"):
                reason = "no citations returned"
            else:
                citations = body["citations"]
                ids = [c.get("knowledge_version_id") for c in citations]
                expected_ids = item["expected_record_ids"]
                expected = item["expected_citation"]
                if not any(eid in ids for eid in expected_ids):
                    reason = f"expected records {expected_ids} not in citations {ids}"
                else:
                    matched = any(
                        c.get("knowledge_version_id") == expected["knowledge_version_id"]
                        and c.get("source_file") == expected["source_file"]
                        and c.get("source_location_id") == expected["source_location_id"]
                        for c in citations
                    )
                    if not matched:
                        reason = f"expected citation {expected} not returned"
                if reason is None:
                    if body.get("model_status") != NOT_APPLICABLE:
                        reason = f"unexpected model_status {body.get('model_status')!r} for extractive answer"
                    if not str(body.get("answer") or "").strip():
                        reason = "empty answer"
            if reason:
                failures.append({"id": item["id"], "question": item["question"], "reason": reason})

        passed = len(questions) - len(failures)
        print(f"\nGOLDEN ASK PASS RATE: {passed}/{len(questions)} ({passed / len(questions):.0%})")
        print(f"GOLDEN ASK FAILURES: {failures if failures else 'none'}")
        self.assertEqual(failures, [], f"Golden ask failures: {failures}")


class ModelStatusTests(unittest.TestCase):
    def test_every_registry_key_has_a_models_md_status(self) -> None:
        statuses = load_model_statuses()
        for key in sorted(REGISTRY):
            self.assertIn(key, statuses, f"{key} missing from MODELS.md")
            self.assertIn(statuses[key]["status"], (VERIFIED, INTERNALLY_CONSISTENT, PROVISIONAL))

    def test_resolve_model_status_reads_each_class(self) -> None:
        self.assertEqual(resolve_model_status("erlang_c_staffing")["status"], VERIFIED)
        self.assertEqual(resolve_model_status("fte_with_shrinkage")["status"], INTERNALLY_CONSISTENT)
        self.assertEqual(resolve_model_status("calculate_scheduling_efficiency")["status"], PROVISIONAL)
        self.assertEqual(resolve_model_status("shrinkage_adjustment")["key"], "apply_shrinkage")
        unknown = resolve_model_status("does_not_exist")
        self.assertEqual(unknown["status"], PROVISIONAL)

    def test_provisional_annotation_reaches_answer_text(self) -> None:
        response = {
            "status": "CALCULATED",
            "answer": "0.9 value",
            "explanation": "Computed from the approved formula.",
            "key_points": ["0.9 value"],
            "calculation": {"calculation_key": "calculate_scheduling_efficiency", "status": "CALCULATED"},
            "citations": [{"knowledge_version_id": "x"}],
        }
        annotated = annotate_ask_response(response)
        self.assertEqual(annotated["model_status"], PROVISIONAL)
        self.assertTrue(annotated["provisional"])
        self.assertIn("Provisional model", annotated["answer"])
        self.assertIn("must not be repeated as fact", annotated["answer"])
        self.assertIn("Provisional model", annotated["explanation"])
        self.assertIn("Provisional model", annotated["key_points"][0])
        self.assertIn("Provisional model", annotated["warning"])

    def test_non_model_answer_carries_not_applicable_status(self) -> None:
        annotated = annotate_ask_response({"status": "ANSWERED", "answer": "text", "citations": [{"knowledge_version_id": "x"}]})
        self.assertEqual(annotated["model_status"], NOT_APPLICABLE)
        self.assertIsNone(annotated["model"])
        self.assertFalse(annotated["provisional"])


class ModelBackedAskTests(_ServerCase):
    def setUp(self) -> None:
        self._corpus_dir = tempfile.TemporaryDirectory()
        self.corpus_path = Path(self._corpus_dir.name) / "formula_records.json"
        records = [
            _formula_record(
                "formula-erlang-c",
                "Erlang C staffing",
                "Erlang C staffing formula calculates required agents from volume, AHT, interval and service level target.",
                {
                    "calculation_key": "erlang_c_staffing",
                    "required_inputs": ["volume", "aht_seconds", "interval_seconds"],
                },
            ),
            _formula_record(
                "formula-scheduling-efficiency",
                "Scheduling efficiency",
                "Scheduling efficiency formula measures how closely scheduled staffing matches requirements across intervals.",
                {
                    "calculation_key": "calculate_scheduling_efficiency",
                    "required_inputs": ["intervals"],
                },
            ),
            _formula_record(
                "formula-fte-shrinkage",
                "FTE with shrinkage",
                "FTE with shrinkage formula converts workload and AHT into base FTE and adjusts for shrinkage rate.",
                {
                    "calculation_key": "fte_with_shrinkage",
                    "required_inputs": [
                        "workload",
                        "aht_minutes",
                        "interval_minutes",
                        "shrinkage_rate",
                    ],
                },
            ),
        ]
        self.corpus_path.write_text(json.dumps(records), encoding="utf-8")
        super().setUp()

    def tearDown(self) -> None:
        super().tearDown()
        self._corpus_dir.cleanup()

    def test_verified_model_answer_carries_verified_status(self) -> None:
        status, body = self._post(
            "/v1/ask",
            {
                "question": "Calculate Erlang C staffing for volume 500, aht 180 seconds, interval 1800 seconds",
                "inputs": {
                    "volume": 500,
                    "aht_seconds": 180,
                    "interval_seconds": 1800,
                    "target_seconds": 20,
                    "target_service_level": 0.8,
                },
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "CALCULATED")
        self.assertEqual(body["model_status"], VERIFIED)
        self.assertEqual(body["model"]["key"], "erlang_c_staffing")
        self.assertEqual(body["calculation"]["result"], "56")
        self.assertIn("verified", body["answer"])
        self.assertTrue(body["citations"])

    def test_internally_consistent_model_answer_carries_that_status(self) -> None:
        status, body = self._post(
            "/v1/ask",
            {
                "question": "Calculate FTE with shrinkage for workload 500 and aht 3 minutes",
                "inputs": {
                    "workload": 500,
                    "aht_minutes": 3,
                    "interval_minutes": 30,
                    "shrinkage_rate": 0.3,
                },
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "CALCULATED")
        self.assertEqual(body["model_status"], INTERNALLY_CONSISTENT)
        self.assertIn("internally consistent only", body["answer"])
        self.assertFalse(body["provisional"])

    def test_provisional_model_answer_says_so_in_response_and_text(self) -> None:
        status, body = self._post(
            "/v1/ask",
            {
                "question": "Calculate scheduling efficiency for these intervals",
                "inputs": {"intervals": [[10, 11], [10, 9]]},
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "CALCULATED")
        self.assertEqual(body["model_status"], PROVISIONAL)
        self.assertTrue(body["provisional"])
        self.assertEqual(body["model"]["key"], "calculate_scheduling_efficiency")
        self.assertIn("Provisional model", body["warning"])
        self.assertIn("must not be repeated as fact", body["answer"])
        self.assertIn("Provisional model", body["answer"])
        self.assertIn("Provisional model", body["explanation"])
        self.assertTrue(body["citations"])


if __name__ == "__main__":
    unittest.main()
