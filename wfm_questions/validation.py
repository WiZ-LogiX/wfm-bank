"""
Question Quality and Duplicate Validation
=========================================
Ensures generated and authored questions adhere to high pedagogical quality,
strict source grounding, deterministic math verification, and non-duplication.
"""

from __future__ import annotations

import re
from typing import Any, Iterable, Mapping, Sequence

from wfm_calculations import CalculationError, execute_calculation
from wfm_ingestion.utils import canonical_text

from .models import COGNITIVE_LEVELS, QUESTION_TYPES, SCENARIO_TYPES, QuestionValidationError


def _tokenize(text: str) -> set[str]:
    """Extract normalized alphanumeric tokens, excluding common stop words."""
    tokens = re.findall(r"[a-z0-9]+", text.casefold())
    stop_words = {
        "the", "and", "for", "with", "that", "this", "from", "what", "which",
        "how", "are", "you", "when", "does", "about", "using", "approved",
    }
    return {t for t in tokens if len(t) >= 3 and t not in stop_words}


def jaccard_similarity(text1: str, text2: str) -> float:
    """Compute token Jaccard similarity between two texts."""
    set1 = _tokenize(text1)
    set2 = _tokenize(text2)
    if not set1 or not set2:
        return 0.0
    intersection = len(set1 & set2)
    union = len(set1 | set2)
    return intersection / union if union > 0 else 0.0


class QuestionDuplicateDetector:
    """Detects exact, normalized, and high-similarity duplicate questions."""

    def __init__(self, existing_questions: Iterable[Mapping[str, Any]] = ()):
        self.questions = list(existing_questions)

    def is_exact_duplicate(self, text: str, topic: str | None = None) -> bool:
        clean = text.strip()
        for q in self.questions:
            if topic and str(q.get("topic", "")).strip().casefold() != topic.strip().casefold():
                continue
            if str(q.get("question_text", "")).strip() == clean:
                return True
        return False

    def is_normalized_duplicate(self, text: str, topic: str | None = None) -> bool:
        norm = canonical_text(text)
        for q in self.questions:
            if topic and str(q.get("topic", "")).strip().casefold() != topic.strip().casefold():
                continue
            if canonical_text(str(q.get("question_text", ""))) == norm:
                return True
        return False

    def find_duplicates(
        self, text: str, topic: str | None = None, threshold: float = 0.85
    ) -> list[dict[str, Any]]:
        matches = []
        target_tokens = _tokenize(text)
        if not target_tokens:
            return []
        for q in self.questions:
            if topic and str(q.get("topic", "")).strip().casefold() != topic.strip().casefold():
                continue
            other_text = str(q.get("question_text", ""))
            if not other_text:
                continue
            if str(other_text).strip() == text.strip():
                matches.append({"match_type": "EXACT", "similarity": 1.0, "question": dict(q)})
                continue
            if canonical_text(other_text) == canonical_text(text):
                matches.append({"match_type": "NORMALIZED", "similarity": 1.0, "question": dict(q)})
                continue
            sim = jaccard_similarity(text, other_text)
            if sim >= threshold:
                matches.append({"match_type": "SIMILAR", "similarity": round(sim, 3), "question": dict(q)})
        return matches


class QuestionQualityValidator:
    """Validates structural completeness, diagnostic distractors, and calculation correctness."""

    @staticmethod
    def validate_quality(question: Mapping[str, Any]) -> list[str]:
        errors: list[str] = []
        qtype = str(question.get("question_type", "")).upper()
        if qtype not in QUESTION_TYPES:
            errors.append(f"invalid question_type: {qtype}")

        qtext = str(question.get("question_text", "")).strip()
        if len(qtext) < 15:
            errors.append("question_text must be at least 15 characters")

        ans = question.get("correct_answer")
        if ans is None or (isinstance(ans, str) and not ans.strip()):
            errors.append("correct_answer is required")

        distractors = question.get("distractors", [])
        if qtype in {"MULTIPLE_CHOICE", "SCENARIO"} and distractors:
            if len(distractors) < 2 and qtype == "MULTIPLE_CHOICE":
                errors.append("multiple-choice questions require at least 2 distractors")
            for i, d in enumerate(distractors, start=1):
                if not str(d).strip():
                    errors.append(f"distractor {i} cannot be empty")

        expl = str(question.get("explanation", "")).strip()
        if len(expl) < 20:
            errors.append("explanation must be at least 20 characters")

        sources = question.get("source_references", [])
        if not sources:
            errors.append("at least one source reference is required")

        # Validate math if calculation metadata is present
        gen_meta = question.get("generation_metadata", {}) or {}
        calc_info = gen_meta.get("calculation", {})
        if calc_info:
            calc_key = calc_info.get("calculation_key")
            calc_inputs = calc_info.get("inputs", {})
            expected_res = calc_info.get("expected_result")
            if calc_key:
                try:
                    res = execute_calculation(calc_key, **calc_inputs)
                    if expected_res is not None and str(res.result) != str(expected_res):
                        errors.append(
                            f"deterministic calculation mismatch: expected {expected_res}, got {res.result}"
                        )
                except Exception as exc:
                    errors.append(f"deterministic calculation execution error: {exc}")

        return errors
