from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping


QUIZ_STATUSES = frozenset({"IN_PROGRESS", "SUBMITTED", "ABANDONED"})

# Canonical WFM taxonomy topics used when the live topic list cannot be loaded.
CANONICAL_TOPICS = (
    "capacity-planning",
    "financial-and-commercial-wfm",
    "forecasting",
    "governance-reporting-and-audit",
    "operational-data-and-tools",
    "real-time-management",
    "routing-and-multiskill",
    "scheduling-and-employee-convenience",
    "staffing-and-training",
    "vacation-and-timeoff",
    "wfm-foundations",
    "workload-and-contact-metrics",
)

# Legacy topic labels still accepted from old links, bookmarks, and stored attempts.
TOPIC_ALIASES = {
    "staffing": "staffing-and-training",
    "scheduling": "scheduling-and-employee-convenience",
    "intraday-management": "real-time-management",
    "adherence": "real-time-management",
    "service-level": "workload-and-contact-metrics",
    "occupancy": "workload-and-contact-metrics",
}


def canonical_topic(value: str) -> str:
    """Normalize a topic label to its canonical taxonomy value."""
    topic = str(value or "").strip().lower()
    return TOPIC_ALIASES.get(topic, topic)


def topic_equivalents(value: str) -> tuple[str, ...]:
    """Every stored topic value that should match ``value`` (canonical plus its aliases)."""
    canonical = canonical_topic(value)
    if not canonical:
        return ()
    return tuple(sorted({canonical} | {alias for alias, target in TOPIC_ALIASES.items() if target == canonical}))


class QuizValidationError(ValueError):
    def __init__(self, message: str, errors: list[str] | None = None):
        super().__init__(message)
        self.errors = errors or [message]


class QuizAccessError(ValueError):
    """Raised without revealing whether an attempt ID or credential was invalid."""


@dataclass(frozen=True)
class QuizRequest:
    user_id: str
    topic: str
    difficulty: str
    number: int
    cognitive_level: str = ""
    anti_repetition: bool = True

    @classmethod
    def from_payload(cls, payload: Mapping[str, Any]) -> "QuizRequest":
        if not isinstance(payload, Mapping):
            raise QuizValidationError("quiz request must be a JSON object")
        user_id = str(payload.get("user_id", "")).strip()
        topic = canonical_topic(str(payload.get("topic", "")).strip())
        difficulty = str(payload.get("difficulty", "")).strip().upper()
        cognitive_level = str(payload.get("cognitive_level", "")).strip().upper()
        anti_repetition = bool(payload.get("anti_repetition", True))
        try:
            number = int(payload.get("number", 0))
        except (TypeError, ValueError) as exc:
            raise QuizValidationError("number must be an integer") from exc
        errors: list[str] = []
        if not user_id or len(user_id) > 200:
            errors.append("user_id is required and must be 200 characters or fewer")
        if len(topic) > 160:
            errors.append("topic must be 160 characters or fewer")
        if difficulty and difficulty not in {"BEGINNER", "INTERMEDIATE", "ADVANCED", "EXPERT"}:
            errors.append("difficulty must be BEGINNER, INTERMEDIATE, ADVANCED, or EXPERT")
        if cognitive_level and cognitive_level not in {"RECALL", "UNDERSTAND", "APPLY", "ANALYZE", "DECIDE"}:
            errors.append("cognitive_level must be RECALL, UNDERSTAND, APPLY, ANALYZE, or DECIDE")
        if number < 1 or number > 50:
            errors.append("number must be between 1 and 50")
        if errors:
            raise QuizValidationError("quiz request validation failed", errors)
        return cls(
            user_id=user_id,
            topic=topic,
            difficulty=difficulty,
            number=number,
            cognitive_level=cognitive_level,
            anti_repetition=anti_repetition,
        )


def validate_credentials(payload: Mapping[str, Any]) -> tuple[str, str]:
    user_id = str(payload.get("user_id", "")).strip()
    access_token = str(payload.get("access_token", "")).strip()
    if not user_id or not access_token:
        raise QuizValidationError("user_id and access_token are required")
    if len(user_id) > 200 or len(access_token) > 200:
        raise QuizValidationError("invalid quiz credentials")
    return user_id, access_token
