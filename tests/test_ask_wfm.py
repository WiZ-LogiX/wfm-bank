from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from wfm_ingestion.utils import stable_id
from wfm_retrieval import KnowledgeIndex

from wfm_ask.app import AskWfmApplication
from wfm_ask.service import AskWfmService
from wfm_ask.store import ConversationStore


def _record(version: str, kind: str, title: str, content: str, *, source_file: str = "WFM Reference.md", topic: str = "wfm-foundations", record_content: dict | None = None, lifecycle: str = "APPROVED", approval: str = "APPROVED") -> dict:
    document_id = stable_id("source_document", source_file)
    revision_id = stable_id("source_revision", document_id, "test")
    location_id = stable_id("source_location", revision_id, version)
    return {
        "knowledge_item_id": stable_id("knowledge_item", title),
        "knowledge_version_id": version,
        "canonical_key": f"{kind.lower()}.{title.lower().replace(' ', '_')}",
        "knowledge_type": kind,
        "title": title,
        "lifecycle_status": lifecycle,
        "approval_status": approval,
        "authority_class": "GLOBAL_STANDARD",
        "sensitivity": "NORMAL_USER",
        "scope": {"scope_key": "GLOBAL", "scope_type": "GLOBAL"},
        "primary_topic": topic,
        "category": kind.lower(),
        "tags": [kind.lower(), "wfm"],
        "original_content": content,
        "normalized_content": content,
        "content_hash": stable_id("content", content),
        "content": record_content or {},
        "source_references": [
            {
                "source_document_id": document_id,
                "source_revision_id": revision_id,
                "source_location_id": location_id,
                "relationship_type": "DIRECT",
                "source_file": source_file,
                "source_type": "MARKDOWN",
                "locator": {"section_path": title, "line_start": 12, "line_end": 15},
            }
        ],
    }


class AskWfmServiceTests(unittest.TestCase):
    def test_answer_is_grounded_and_citation_is_traceable(self) -> None:
        record = _record(
            "shrinkage-approved",
            "DEFINITION",
            "Shrinkage",
            "Shrinkage represents the proportion of paid time that is unavailable for productive workload.",
        )
        service = AskWfmService(KnowledgeIndex([record]))
        response = service.ask({"question": "What is shrinkage?"})
        self.assertEqual(response["status"], "ANSWERED")
        self.assertTrue(response["grounded"])
        self.assertIn("paid time", response["answer"])
        self.assertEqual(response["citations"][0]["source_file"], "WFM Reference.md")
        self.assertEqual(response["citations"][0]["source_location_id"], record["source_references"][0]["source_location_id"])

    def test_unsupported_question_refuses_without_citations(self) -> None:
        record = _record("aht", "DEFINITION", "AHT", "AHT is average handling time.")
        response = AskWfmService(KnowledgeIndex([record])).ask({"question": "What is Erlang C?"})
        self.assertEqual(response["status"], "INSUFFICIENT_APPROVED_KNOWLEDGE")
        self.assertEqual(response["answer"], "I couldn't find enough approved knowledge to answer this reliably.")
        self.assertFalse(response["grounded"])
        self.assertEqual(response["citations"], [])

    def test_draft_content_never_reaches_normal_ask_response(self) -> None:
        draft = _record("draft", "DEFINITION", "Shrinkage", "Draft answer", lifecycle="DRAFT", approval="NOT_STARTED")
        response = AskWfmService(KnowledgeIndex([draft])).ask({"question": "What is shrinkage?"})
        self.assertEqual(response["status"], "INSUFFICIENT_APPROVED_KNOWLEDGE")
        self.assertNotIn("Draft answer", response["answer"])

    def test_supported_calculation_is_deterministic_and_shows_steps(self) -> None:
        formula = _record(
            "fte-formula",
            "FORMULA",
            "FTE requirement formula",
            "FTE = workload × AHT / interval / (1 − shrinkage)",
            topic="capacity-planning",
            record_content={
                "calculation_key": "fte_with_shrinkage",
                "required_inputs": ["workload", "aht_minutes", "interval_minutes", "shrinkage_rate"],
                "formula_expression": "FTE = workload × AHT / interval / (1 − shrinkage)",
            },
        )
        service = AskWfmService(KnowledgeIndex([formula]))
        response = service.ask({"question": "How many FTE do I need if workload is 1000, AHT is 300 seconds, interval is 60 minutes, and shrinkage is 30%?"})
        self.assertEqual(response["status"], "CALCULATED")
        self.assertEqual(response["calculation"]["result"], "119.0476")
        self.assertEqual(len(response["calculation"]["steps"]), 3)
        self.assertTrue(response["grounded"])
        self.assertTrue(response["formula"])
        self.assertTrue(response["citations"])

    def test_calculation_validates_inputs_and_does_not_guess_missing_values(self) -> None:
        formula = _record(
            "fte-formula",
            "FORMULA",
            "FTE requirement formula",
            "FTE = workload × AHT / interval / (1 − shrinkage)",
            record_content={"calculation_key": "fte_with_shrinkage"},
        )
        service = AskWfmService(KnowledgeIndex([formula]))
        missing = service.ask({"question": "How many FTE do I need if workload is 1000 and shrinkage is 30%?"})
        self.assertEqual(missing["status"], "INPUTS_REQUIRED")
        self.assertIn("aht_minutes", missing["calculation"]["missing_inputs"])
        invalid = service.ask({"question": "How many FTE do I need?", "inputs": {"workload": 100, "aht_minutes": 5, "interval_minutes": 60, "shrinkage_rate": 1}})
        self.assertEqual(invalid["status"], "INVALID_INPUTS")
        self.assertIn("less than 1", invalid["calculation"]["errors"][0])
        unsupported = service.ask({"question": "How many FTE do I need?", "inputs": {"unknown_value": 10}})
        # Unknown inputs are accepted and passed through; irrelevant inputs are ignored by the calculator.
        # Missing required inputs (aht_minutes, interval_minutes, workload, shrinkage_rate) -> INPUTS_REQUIRED.
        self.assertEqual(unsupported["status"], "INPUTS_REQUIRED")

    def test_conversation_state_is_persisted(self) -> None:
        record = _record("fte", "DEFINITION", "FTE", "FTE means full-time equivalent.")
        with tempfile.TemporaryDirectory() as directory:
            store = ConversationStore(Path(directory) / "conversation.sqlite3")
            service = AskWfmService(KnowledgeIndex([record]), store)
            response = service.ask({"question": "What is FTE?"})
            conversation = store.get_conversation(response["conversation_id"])
        self.assertIsNotNone(conversation)
        self.assertEqual(len(conversation["messages"]), 2)
        self.assertEqual(conversation["messages"][0]["role"], "user")
        self.assertEqual(conversation["messages"][1]["role"], "assistant")


class AskWfmApiContractTests(unittest.TestCase):
    def test_api_application_contract_and_static_ui(self) -> None:
        record = _record("fte", "DEFINITION", "FTE", "FTE means full-time equivalent.")
        with tempfile.TemporaryDirectory() as directory:
            application = AskWfmApplication(AskWfmService(KnowledgeIndex([record]), ConversationStore(Path(directory) / "db.sqlite3")), Path("knowledge.json"))
            health = application.health()
            self.assertEqual(health["status"], "ok")
            self.assertEqual(health["question_bank"], "ready")
            self.assertEqual(health["question_generation"], "ready")
            self.assertEqual(health["quiz"], "ready")
            response = application.ask({"question": "What is FTE?"})
            self.assertEqual(response["status"], "ANSWERED")
            html = Path("wfm_ask/static/index.html").read_text(encoding="utf-8")
            self.assertIn("Ask WFM", html)
            question_html = Path("wfm_ask/static/questions.html").read_text(encoding="utf-8")
            self.assertIn("Question Bank", question_html)
            quiz_html = Path("wfm_ask/static/quiz.html").read_text(encoding="utf-8")
            self.assertIn("Start a quiz", quiz_html)


if __name__ == "__main__":
    unittest.main()
