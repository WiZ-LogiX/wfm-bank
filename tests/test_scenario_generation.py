from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.test_ask_wfm import _record
from wfm_calculations import execute_calculation
from wfm_questions.catalog import KnowledgeSourceCatalog
from wfm_questions.generation import QuestionGenerationService
from wfm_questions.models import COGNITIVE_LEVELS, SCENARIO_TYPES
from wfm_questions.scenario_engine import (
    SCENARIO_BUILDERS,
    generate_scenario_question,
)
from wfm_questions.service import QuestionBankService
from wfm_questions.store import QuestionBankStore


class ScenarioGenerationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.store = QuestionBankStore(Path(self.tempdir.name) / "test_scenarios.sqlite3")

        self.cap_record = _record(
            "kb-cap-001",
            "CONCEPT",
            "Shrinkage and Gross FTE",
            "Gross FTE equals Net FTE divided by the productive complement (1 - Shrinkage).",
            topic="capacity-planning",
        )
        self.metric_record = _record(
            "kb-met-001",
            "FORMULA",
            "Workload Calculation",
            "Workload in call-seconds equals Offered Volume multiplied by Average Handle Time in seconds.",
            topic="workload-and-contact-metrics",
        )
        self.rtm_record = _record(
            "kb-rtm-001",
            "PROCEDURE",
            "Real-Time Schedule Adherence",
            "Schedule adherence measures the percentage of scheduled time spent in assigned state.",
            topic="real-time-management",
        )
        self.catalog = KnowledgeSourceCatalog([
            self.cap_record,
            self.metric_record,
            self.rtm_record,
        ])
        self.bank = QuestionBankService(self.store, self.catalog)
        self.generator = QuestionGenerationService(self.bank, self.catalog)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_scenario_builders_count(self) -> None:
        self.assertGreaterEqual(len(SCENARIO_BUILDERS), 12)

    def test_direct_scenario_generation(self) -> None:
        scenario = generate_scenario_question(self.cap_record, difficulty="INTERMEDIATE", scenario_type="SHRINKAGE_IMPACT")
        self.assertIsNotNone(scenario)
        self.assertEqual(scenario["question_type"], "SCENARIO")
        self.assertIn(scenario["cognitive_level"], COGNITIVE_LEVELS)
        self.assertIn(scenario["scenario_type"], SCENARIO_TYPES)
        self.assertGreater(len(scenario["distractors"]), 0)
        self.assertIsInstance(scenario.get("distractor_explanations"), dict)
        for distractor in scenario["distractors"]:
            self.assertIn(distractor, scenario["distractor_explanations"])

    def test_deterministic_calculation_in_scenario(self) -> None:
        scenario = generate_scenario_question(self.cap_record, difficulty="INTERMEDIATE", scenario_type="SHRINKAGE_IMPACT")
        self.assertIsNotNone(scenario)
        op_data = scenario.get("operational_data", {})
        net_fte = op_data.get("net_fte")
        shrinkage_rate = op_data.get("shrinkage_rate")
        if net_fte is not None and shrinkage_rate is not None:
            calc_res = execute_calculation("apply_shrinkage", net_value=net_fte, shrinkage_rate=shrinkage_rate)
            expected_gross = float(calc_res.result)
            self.assertAlmostEqual(op_data["gross_fte"], expected_gross, places=2)
            self.assertIn(f"{expected_gross:.1f}", scenario["correct_answer"])

    def test_generation_service_creates_draft_scenario(self) -> None:
        response = self.generator.generate({
            "topic": "capacity-planning",
            "difficulty": "INTERMEDIATE",
            "question_type": "SCENARIO",
            "cognitive_level": "APPLY",
            "scenario_type": "SHRINKAGE_IMPACT",
            "number": 1,
            "created_by": "scenario-tester",
        })
        self.assertEqual(response["status"], "GENERATED_DRAFTS")
        self.assertEqual(response["generated"], 1)
        question = response["questions"][0]
        self.assertEqual(question["status"], "DRAFT")
        self.assertEqual(question["question_type"], "SCENARIO")
        self.assertTrue(question["generation_metadata"]["generated"])

    def test_scenario_builders_produce_valid_outputs(self) -> None:
        for idx, builder in enumerate(SCENARIO_BUILDERS):
            res = builder(self.cap_record, difficulty="INTERMEDIATE", seed=idx)
            self.assertEqual(res["question_type"], "SCENARIO")
            self.assertIn(res["cognitive_level"], COGNITIVE_LEVELS)
            self.assertIn(res["scenario_type"], SCENARIO_TYPES)
            self.assertTrue(res["correct_answer"])
            self.assertGreaterEqual(len(res["distractors"]), 2)


if __name__ == "__main__":
    unittest.main()
