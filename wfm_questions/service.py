from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Mapping

from .catalog import KnowledgeSourceCatalog
from .models import QUESTION_STATUSES, QuestionValidationError, validate_question_payload
from .store import QuestionBankStore


STATUS_TRANSITIONS: dict[str, frozenset[str]] = {
    "DRAFT": frozenset({"IN_REVIEW", "ARCHIVED"}),
    "IN_REVIEW": frozenset({"APPROVED", "REJECTED", "DRAFT", "ARCHIVED"}),
    "APPROVED": frozenset({"ARCHIVED"}),
    "REJECTED": frozenset({"DRAFT", "ARCHIVED"}),
    "ARCHIVED": frozenset(),
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class QuestionBankService:
    """Authoring and publication boundary for the WFM question bank."""

    def __init__(self, store: QuestionBankStore, source_catalog: KnowledgeSourceCatalog):
        self.store = store
        self.source_catalog = source_catalog

    @staticmethod
    def _validate_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
        # Status is controlled by the workflow, never by a client create/update payload.
        return validate_question_payload(payload, allow_status=False)

    def _canonical_sources(self, data: Mapping[str, Any], *, require_approved: bool) -> list[dict[str, Any]]:
        raw = data.get("source_references", [])
        if not raw:
            if require_approved:
                raise QuestionValidationError("approval requires at least one valid source reference")
            return []
        return self.source_catalog.validate(raw, require_approved=require_approved)

    def create(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        data = self._validate_payload(payload)
        sources = self._canonical_sources(data, require_approved=False)
        return self.store.create_question(data, sources)

    def create_version(self, question_id: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        data = self._validate_payload(payload)
        sources = self._canonical_sources(data, require_approved=False)
        return self.store.create_version(question_id, data, sources)

    @staticmethod
    def _approved(version: Mapping[str, Any]) -> bool:
        return str(version.get("status", "")).upper() == "APPROVED"

    def list_questions(
        self,
        filters: Mapping[str, Any] | None = None,
        *,
        management: bool = False,
        page: int | None = None,
        page_size: int | None = None,
    ) -> dict[str, Any]:
        filters = dict(filters or {})
        status = str(filters.get("status", "")).upper()
        if not management:
            status = "APPROVED"
        req_page = page if page is not None else int(filters.get("page", 1))
        req_page_size = page_size if page_size is not None else int(filters.get("page_size", 50))
        result = self.store.list_questions(
            query=str(filters.get("q", filters.get("query", "")) or ""),
            topic=str(filters.get("topic", "") or ""),
            subtopic=str(filters.get("subtopic", "") or ""),
            difficulty=str(filters.get("difficulty", "") or ""),
            question_type=str(filters.get("question_type", "") or ""),
            cognitive_level=str(filters.get("cognitive_level", "") or ""),
            scenario_type=str(filters.get("scenario_type", "") or ""),
            status=status,
            page=req_page,
            page_size=req_page_size,
        )
        if not management:
            result["items"] = [item for item in result["items"] if self._approved(item)]
        result["visibility"] = "MANAGEMENT" if management else "APPROVED_ONLY"
        return result

    def get_question(self, question_id: str, *, management: bool = False) -> dict[str, Any] | None:
        question = self.store.get_question(question_id)
        if question is None:
            return None
        if management:
            return question
        approved_versions = [version for version in question["versions"] if self._approved(version)]
        if not approved_versions:
            return None
        question["versions"] = approved_versions
        question["current_version_id"] = approved_versions[0]["question_version_id"]
        return question

    def get_version(self, question_version_id: str, *, management: bool = False) -> dict[str, Any] | None:
        version = self.store.get_version(question_version_id)
        if version is None or (not management and not self._approved(version)):
            return None
        return version

    def submit_for_review(self, question_version_id: str, actor: str) -> dict[str, Any]:
        return self._transition(question_version_id, "IN_REVIEW", actor, None)

    def review(self, question_version_id: str, action: str, actor: str, reason: str | None = None) -> dict[str, Any]:
        action = str(action or "").strip().upper()
        if action not in {"APPROVE", "REJECT", "DRAFT"}:
            raise QuestionValidationError("review action must be APPROVE, REJECT, or DRAFT")
        version = self.store.get_version(question_version_id)
        if version is None:
            raise QuestionValidationError(f"question version not found: {question_version_id}")
        if action == "APPROVE":
            self._canonical_sources(version, require_approved=True)
            return self._transition(question_version_id, "APPROVED", actor, reason, reviewed_by=actor)
        target = {"REJECT": "REJECTED", "DRAFT": "DRAFT"}[action]
        if action == "REJECT" and not str(reason or "").strip():
            raise QuestionValidationError("a rejection reason is required")
        return self._transition(question_version_id, target, actor, reason, reviewed_by=actor if action == "REJECT" else None)

    def archive(self, question_version_id: str, actor: str, reason: str | None = None) -> dict[str, Any]:
        return self._transition(question_version_id, "ARCHIVED", actor, reason)

    def _transition(
        self,
        question_version_id: str,
        to_status: str,
        actor: str,
        reason: str | None,
        *,
        reviewed_by: str | None = None,
    ) -> dict[str, Any]:
        actor = str(actor or "").strip()
        if not actor:
            raise QuestionValidationError("actor is required")
        version = self.store.get_version(question_version_id)
        if version is None:
            raise QuestionValidationError(f"question version not found: {question_version_id}")
        from_status = str(version["status"]).upper()
        if to_status not in QUESTION_STATUSES:
            raise QuestionValidationError(f"unknown target status: {to_status}")
        if to_status not in STATUS_TRANSITIONS.get(from_status, frozenset()):
            raise QuestionValidationError(f"invalid status transition: {from_status} -> {to_status}")
        return self.store.change_status(
            question_version_id,
            to_status,
            actor,
            reason,
            reviewed_by=reviewed_by,
            review_timestamp=_utc_now() if to_status in {"APPROVED", "REJECTED"} else None,
        )

    def source_search(self, query: str = "", *, management: bool = False, limit: int = 50) -> list[dict[str, Any]]:
        return self.source_catalog.search(query, approved_only=not management, limit=limit)

    def audit(self, question_id: str) -> list[dict[str, Any]]:
        return self.store.audit(question_id)

    def get_questions_by_knowledge(self, knowledge_version_id: str, *, management: bool = False) -> list[dict[str, Any]]:
        questions = self.store.get_questions_by_knowledge(knowledge_version_id)
        if not management:
            questions = [q for q in questions if self._approved(q)]
        return questions

    def get_coverage_analytics(self) -> dict[str, Any]:
        approved_topics: dict[str, int] = {}
        for record in self.source_catalog.records:
            if self.source_catalog._approved(record):
                topic = str(record.get("primary_topic") or "unknown").strip()
                approved_topics[topic] = approved_topics.get(topic, 0) + 1

        all_questions = self.store.get_all_questions_for_analytics()

        # Deduplicate to latest version per question_id for accurate reporting
        questions_by_id: dict[str, dict[str, Any]] = {}
        for q in all_questions:
            qid = q["question_id"]
            if qid not in questions_by_id or q["version_number"] > questions_by_id[qid]["version_number"]:
                questions_by_id[qid] = q

        topic_stats: dict[str, dict[str, Any]] = {}
        for topic, kb_count in approved_topics.items():
            topic_stats[topic] = {
                "topic": topic,
                "approved_knowledge_count": kb_count,
                "total_questions": 0,
                "approved_questions": 0,
                "draft_questions": 0,
                "cognitive_distribution": {"RECALL": 0, "UNDERSTAND": 0, "APPLY": 0, "ANALYZE": 0, "DECIDE": 0},
                "scenario_distribution": {},
                "question_types": {},
                "difficulties": {},
                "coverage_status": "GAP",
            }

        total_questions = len(questions_by_id)
        total_approved = 0
        total_draft = 0
        overall_cognitive = {"RECALL": 0, "UNDERSTAND": 0, "APPLY": 0, "ANALYZE": 0, "DECIDE": 0}
        overall_scenarios: dict[str, int] = {}

        for q in questions_by_id.values():
            t = q.get("topic") or "unknown"
            if t not in topic_stats:
                topic_stats[t] = {
                    "topic": t,
                    "approved_knowledge_count": 0,
                    "total_questions": 0,
                    "approved_questions": 0,
                    "draft_questions": 0,
                    "cognitive_distribution": {"RECALL": 0, "UNDERSTAND": 0, "APPLY": 0, "ANALYZE": 0, "DECIDE": 0},
                    "scenario_distribution": {},
                    "question_types": {},
                    "difficulties": {},
                    "coverage_status": "GAP",
                }
            ts = topic_stats[t]
            ts["total_questions"] += 1
            is_app = str(q.get("status", "")).upper() == "APPROVED"
            if is_app:
                ts["approved_questions"] += 1
                total_approved += 1
                cog = str(q.get("cognitive_level") or "RECALL").upper()
                if cog in ts["cognitive_distribution"]:
                    ts["cognitive_distribution"][cog] += 1
                if cog in overall_cognitive:
                    overall_cognitive[cog] += 1

                scen = q.get("scenario_type")
                if scen:
                    scen = str(scen).upper()
                    ts["scenario_distribution"][scen] = ts["scenario_distribution"].get(scen, 0) + 1
                    overall_scenarios[scen] = overall_scenarios.get(scen, 0) + 1
            else:
                ts["draft_questions"] += 1
                total_draft += 1

            qtype = str(q.get("question_type") or "UNKNOWN").upper()
            ts["question_types"][qtype] = ts["question_types"].get(qtype, 0) + 1

            diff = str(q.get("difficulty") or "INTERMEDIATE").upper()
            ts["difficulties"][diff] = ts["difficulties"].get(diff, 0) + 1

        covered_topics = 0
        gap_topics = 0
        for ts in topic_stats.values():
            if ts["approved_questions"] >= 5 and len([v for v in ts["cognitive_distribution"].values() if v > 0]) >= 3:
                ts["coverage_status"] = "COMPLETE"
                covered_topics += 1
            elif ts["approved_questions"] > 0:
                ts["coverage_status"] = "PARTIAL"
                covered_topics += 1
            else:
                ts["coverage_status"] = "GAP"
                gap_topics += 1

        total_topics = len(topic_stats)
        coverage_pct = round(covered_topics * 100.0 / total_topics, 1) if total_topics else 0.0
        uncovered_topics = [ts["topic"] for ts in topic_stats.values() if ts["approved_questions"] == 0]

        total_cells = total_topics * 5
        filled_cells = 0
        for ts in topic_stats.values():
            filled_cells += sum(1 for cnt in ts["cognitive_distribution"].values() if cnt > 0)
        cognitive_matrix_coverage_pct = round(filled_cells * 100.0 / total_cells, 1) if total_cells else 0.0

        return {
            "total_questions": total_questions,
            "total_approved": total_approved,
            "total_drafts": total_draft,
            "coverage_percentage": coverage_pct,
            "topic_coverage_percentage": coverage_pct,
            "cognitive_matrix_coverage_percentage": cognitive_matrix_coverage_pct,
            "cognitive_cells_filled": filled_cells,
            "total_cognitive_cells": total_cells,
            "covered_topics_count": covered_topics,
            "total_topics_count": total_topics,
            "uncovered_topics": uncovered_topics,
            "cognitive_distribution": overall_cognitive,
            "scenario_distribution": overall_scenarios,
            "summary": {
                "total_topics": total_topics,
                "covered_topics": covered_topics,
                "gap_topics": gap_topics,
                "coverage_percent": coverage_pct,
                "topic_coverage_percent": coverage_pct,
                "cognitive_coverage_percent": cognitive_matrix_coverage_pct,
                "cognitive_cells_filled": filled_cells,
                "total_cognitive_cells": total_cells,
                "total_questions": total_questions,
                "total_approved_questions": total_approved,
                "total_draft_questions": total_draft,
                "cognitive_totals": overall_cognitive,
                "scenario_totals": overall_scenarios,
            },
            "topics": sorted(
                topic_stats.values(),
                key=lambda x: (-x["approved_questions"], -x["approved_knowledge_count"], x["topic"]),
            ),
        }

