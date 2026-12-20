from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from wfm_retrieval.models import RetrievalFilters


@dataclass(frozen=True)
class AskRequest:
    question: str
    conversation_id: str | None = None
    inputs: Mapping[str, Any] = field(default_factory=dict)
    filters: RetrievalFilters = field(default_factory=RetrievalFilters)

    @classmethod
    def from_payload(cls, payload: Mapping[str, Any]) -> "AskRequest":
        if not isinstance(payload, Mapping):
            raise ValueError("request body must be a JSON object")
        question = payload.get("question")
        if not isinstance(question, str) or not question.strip():
            raise ValueError("question must be a non-empty string")
        if len(question) > 4000:
            raise ValueError("question must be 4,000 characters or fewer")
        raw_inputs = payload.get("inputs", {})
        if raw_inputs is None:
            raw_inputs = {}
        if not isinstance(raw_inputs, Mapping):
            raise ValueError("inputs must be a JSON object")
        filters = RetrievalFilters.from_value(payload.get("filters"))
        conversation_id = payload.get("conversation_id")
        if conversation_id is not None and (not isinstance(conversation_id, str) or len(conversation_id) > 200):
            raise ValueError("conversation_id must be a short string")
        return cls(
            question=question.strip(),
            conversation_id=conversation_id,
            inputs=dict(raw_inputs),
            filters=filters,
        )


@dataclass(frozen=True)
class AskResponse:
    status: str
    answer: str
    explanation: str = ""
    formula: str | None = None
    calculation: dict[str, Any] | None = None
    citations: list[dict[str, Any]] = field(default_factory=list)
    related_knowledge: list[dict[str, Any]] = field(default_factory=list)
    related_questions: list[str] = field(default_factory=list)
    conversation_id: str | None = None
    message_id: str | None = None
    ai_output_sources: list[dict[str, Any]] = field(default_factory=list)
    grounded: bool = False
    retrieval: dict[str, Any] = field(default_factory=dict)
    mode: str = "EXTRACTIVE"
    key_points: list[str] = field(default_factory=list)
    confidence: float = 1.0
    grounding_status: str = "FULLY_GROUNDED"
    related_topics: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "answer": self.answer,
            "explanation": self.explanation,
            "formula": self.formula,
            "calculation": self.calculation,
            "citations": self.citations,
            "related_knowledge": self.related_knowledge,
            "related_questions": self.related_questions,
            "conversation_id": self.conversation_id,
            "message_id": self.message_id,
            "ai_output_sources": self.ai_output_sources,
            "grounded": self.grounded,
            "retrieval": self.retrieval,
            "mode": self.mode,
            "key_points": self.key_points,
            "confidence": round(self.confidence, 4),
            "grounding_status": self.grounding_status,
            "related_topics": self.related_topics,
        }

