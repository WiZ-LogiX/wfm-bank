from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Mapping


QUESTION_TYPES = frozenset({"MULTIPLE_CHOICE", "TRUE_FALSE", "SCENARIO", "CALCULATION", "SHORT_ANSWER"})
DIFFICULTIES = frozenset({"BEGINNER", "INTERMEDIATE", "ADVANCED", "EXPERT"})
QUESTION_STATUSES = frozenset({"DRAFT", "IN_REVIEW", "APPROVED", "REJECTED", "ARCHIVED"})
COGNITIVE_LEVELS = frozenset({"RECALL", "UNDERSTAND", "APPLY", "ANALYZE", "DECIDE"})
SCENARIO_TYPES = frozenset({
    "STAFFING_SHORTAGE",
    "OVERSTAFFING",
    "SHRINKAGE_IMPACT",
    "OCCUPANCY_BURNOUT",
    "SERVICE_LEVEL_DROP",
    "FORECAST_ERROR",
    "ADHERENCE_DEFICIT",
    "CONFORMANCE_DEFICIT",
    "AHT_SPIKE",
    "VOLUME_SURGE",
    "INTERVAL_COVERAGE_MISMATCH",
    "WORKLOAD_CAPACITY_MISMATCH",
})


class QuestionValidationError(ValueError):
    def __init__(self, message: str, errors: list[str] | None = None):
        super().__init__(message)
        self.errors = errors or [message]


@dataclass(frozen=True)
class SourceReference:
    knowledge_version_id: str
    source_location_id: str
    source_document_id: str | None = None
    source_revision_id: str | None = None
    relationship_type: str = "DIRECT"

    @classmethod
    def from_value(cls, value: Mapping[str, Any]) -> "SourceReference":
        if not isinstance(value, Mapping):
            raise QuestionValidationError("each source reference must be an object")
        def optional_text(name: str) -> str | None:
            raw = value.get(name)
            if raw is None:
                return None
            text = str(raw).strip()
            return text or None
        return cls(
            knowledge_version_id=str(value.get("knowledge_version_id", "")).strip(),
            source_location_id=str(value.get("source_location_id", "")).strip(),
            source_document_id=optional_text("source_document_id"),
            source_revision_id=optional_text("source_revision_id"),
            relationship_type=str(value.get("relationship_type", "DIRECT")).strip() or "DIRECT",
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "knowledge_version_id": self.knowledge_version_id,
            "source_location_id": self.source_location_id,
            "source_document_id": self.source_document_id,
            "source_revision_id": self.source_revision_id,
            "relationship_type": self.relationship_type,
        }


def _unique_strings(values: Any) -> list[str]:
    if values is None:
        return []
    if isinstance(values, str):
        values = [values]
    if not isinstance(values, (list, tuple)):
        raise QuestionValidationError("tags and distractors must be arrays")
    output: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = str(value).strip()
        if text and text.casefold() not in seen:
            output.append(text)
            seen.add(text.casefold())
    return output


def validate_question_payload(payload: Mapping[str, Any], *, allow_status: bool = False) -> dict[str, Any]:
    if not isinstance(payload, Mapping):
        raise QuestionValidationError("question must be a JSON object")
    errors: list[str] = []

    def required_text(name: str, maximum: int) -> str:
        value = payload.get(name)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{name} is required")
            return ""
        text = value.strip()
        if len(text) > maximum:
            errors.append(f"{name} must be {maximum} characters or fewer")
        return text

    question_type = str(payload.get("question_type", "")).strip().upper()
    if question_type not in QUESTION_TYPES:
        errors.append(f"question_type must be one of: {', '.join(sorted(QUESTION_TYPES))}")
    topic = required_text("topic", 160)
    subtopic = required_text("subtopic", 160)
    question_text = required_text("question_text", 4000)
    difficulty = str(payload.get("difficulty", "")).strip().upper()
    if difficulty not in DIFFICULTIES:
        errors.append(f"difficulty must be one of: {', '.join(sorted(DIFFICULTIES))}")
    created_by = required_text("created_by", 200)
    explanation = required_text("explanation", 5000)
    try:
        tags = _unique_strings(payload.get("tags", []))
        distractors = _unique_strings(payload.get("distractors", []))
    except QuestionValidationError as exc:
        errors.extend(exc.errors)
        tags, distractors = [], []
    if len(tags) > 30:
        errors.append("tags cannot contain more than 30 values")
    if len(distractors) > 20:
        errors.append("distractors cannot contain more than 20 values")

    correct_answer = payload.get("correct_answer")
    if correct_answer is None or (isinstance(correct_answer, str) and not correct_answer.strip()):
        errors.append("correct_answer is required")
    if question_type == "MULTIPLE_CHOICE":
        if len(distractors) < 2:
            errors.append("multiple-choice questions require at least two distractors")
        if isinstance(correct_answer, str) and any(correct_answer.casefold() == item.casefold() for item in distractors):
            errors.append("correct_answer must not duplicate a distractor")
    elif question_type == "TRUE_FALSE":
        if not isinstance(correct_answer, bool) and str(correct_answer).strip().casefold() not in {"true", "false"}:
            errors.append("true/false correct_answer must be true or false")
        if distractors:
            errors.append("true/false questions cannot have distractors")

    raw_sources = payload.get("source_references", [])
    if not isinstance(raw_sources, list):
        errors.append("source_references must be an array")
        sources: list[SourceReference] = []
    else:
        sources = []
        for value in raw_sources:
            try:
                sources.append(SourceReference.from_value(value))
            except QuestionValidationError as exc:
                errors.extend(exc.errors)
    if allow_status:
        status = str(payload.get("status", "DRAFT")).strip().upper()
        if status not in QUESTION_STATUSES:
            errors.append(f"status must be one of: {', '.join(sorted(QUESTION_STATUSES))}")
    else:
        status = "DRAFT"
    generation_metadata = payload.get("generation_metadata", {})
    if generation_metadata is None:
        generation_metadata = {}
    if not isinstance(generation_metadata, Mapping):
        errors.append("generation_metadata must be an object")
    elif len(json.dumps(generation_metadata, ensure_ascii=False)) > 20_000:
        errors.append("generation_metadata must be 20,000 characters or fewer")

    cognitive_level = str(
        payload.get("cognitive_level")
        or (generation_metadata.get("cognitive_level") if isinstance(generation_metadata, Mapping) else None)
        or "RECALL"
    ).strip().upper()
    if cognitive_level not in COGNITIVE_LEVELS:
        errors.append(f"cognitive_level must be one of: {', '.join(sorted(COGNITIVE_LEVELS))}")

    raw_scenario_type = payload.get("scenario_type") or (
        generation_metadata.get("scenario_type") if isinstance(generation_metadata, Mapping) else None
    )
    if raw_scenario_type:
        scenario_type = str(raw_scenario_type).strip().upper()
        if scenario_type not in SCENARIO_TYPES:
            errors.append(f"scenario_type must be one of: {', '.join(sorted(SCENARIO_TYPES))}")
    else:
        scenario_type = None

    raw_skills = payload.get("skills_tested") or (
        generation_metadata.get("skills_tested") if isinstance(generation_metadata, Mapping) else None
    )
    if raw_skills is not None:
        if isinstance(raw_skills, str):
            raw_skills = [raw_skills]
        if not isinstance(raw_skills, (list, tuple)):
            errors.append("skills_tested must be an array")
            skills_tested = []
        else:
            skills_tested = [str(s).strip() for s in raw_skills if str(s).strip()]
            if len(skills_tested) > 30:
                errors.append("skills_tested cannot contain more than 30 values")
    else:
        skills_tested = []

    raw_calc_deps = payload.get("calculation_dependencies") or (
        generation_metadata.get("calculation_dependencies") if isinstance(generation_metadata, Mapping) else None
    )
    if raw_calc_deps is not None:
        if isinstance(raw_calc_deps, str):
            raw_calc_deps = [raw_calc_deps]
        if not isinstance(raw_calc_deps, (list, tuple)):
            errors.append("calculation_dependencies must be an array")
            calculation_dependencies = []
        else:
            calculation_dependencies = [str(c).strip() for c in raw_calc_deps if str(c).strip()]
            if len(calculation_dependencies) > 20:
                errors.append("calculation_dependencies cannot contain more than 20 values")
    else:
        calculation_dependencies = []

    raw_distractor_explanations = payload.get("distractor_explanations") or (
        generation_metadata.get("distractor_explanations") if isinstance(generation_metadata, Mapping) else None
    )
    if raw_distractor_explanations is not None:
        if not isinstance(raw_distractor_explanations, Mapping):
            errors.append("distractor_explanations must be an object")
            distractor_explanations = {}
        else:
            distractor_explanations = {
                str(k).strip(): str(v).strip()
                for k, v in raw_distractor_explanations.items()
                if str(k).strip()
            }
    else:
        distractor_explanations = {}

    raw_op_data = payload.get("operational_data") or (
        generation_metadata.get("operational_data") if isinstance(generation_metadata, Mapping) else None
    )
    if raw_op_data is not None:
        if not isinstance(raw_op_data, Mapping):
            errors.append("operational_data must be an object")
            operational_data = {}
        else:
            operational_data = dict(raw_op_data)
    else:
        operational_data = {}

    if errors:
        raise QuestionValidationError("question validation failed", errors)
    if not sources:
        # Drafts may be created for authoring, but approval always requires sources.
        sources = []

    gen_meta = dict(generation_metadata) if isinstance(generation_metadata, Mapping) else {}
    gen_meta["cognitive_level"] = cognitive_level
    if scenario_type:
        gen_meta["scenario_type"] = scenario_type
    if skills_tested:
        gen_meta["skills_tested"] = skills_tested
    if calculation_dependencies:
        gen_meta["calculation_dependencies"] = calculation_dependencies
    if distractor_explanations:
        gen_meta["distractor_explanations"] = distractor_explanations
    if operational_data:
        gen_meta["operational_data"] = operational_data

    return {
        "question_type": question_type,
        "question_text": question_text,
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "correct_answer": correct_answer,
        "distractors": distractors,
        "explanation": explanation,
        "tags": tags,
        "source_references": [source.to_dict() for source in sources],
        "status": status,
        "created_by": created_by,
        "reviewed_by": str(payload.get("reviewed_by", "")).strip() or None,
        "review_timestamp": payload.get("review_timestamp"),
        "review_comment": str(payload.get("review_comment", "")).strip() or None,
        "cognitive_level": cognitive_level,
        "scenario_type": scenario_type,
        "skills_tested": skills_tested,
        "calculation_dependencies": calculation_dependencies,
        "distractor_explanations": distractor_explanations,
        "operational_data": operational_data,
        "generation_metadata": gen_meta,
    }
