from __future__ import annotations

import json
import logging
import math
import os
import threading
from pathlib import Path
from typing import Any, Mapping

from wfm_retrieval.engine import KnowledgeIndex
from wfm_calculations import CalculationError, CalculationValidationError
from wfm_retrieval.models import BLOCKED_SOURCE_FLAGS
from wfm_questions import KnowledgeSourceCatalog, OpenAICompatibleProvider, QuestionBankService, QuestionBankStore, QuestionGenerationService
from wfm_quiz import QuizService, QuizStore
from wfm_curation import KnowledgeCurationService, KnowledgeCurationStore
from wfm_auth import AuthService, AuthStore, UserRole, UserStatus

from .model_status import annotate_ask_response
from .service import AskWfmService
from .store import ConversationStore

APP_VERSION = "0.1.0"
DEFAULT_CORPUS_ROOT = "actual_ingestion_output"
DEFAULT_CORPUS_VERSION = "v1"


class AskWfmApplication:
    def __init__(
        self,
        service: AskWfmService,
        knowledge_path: Path,
        question_bank: QuestionBankService | None = None,
        question_generation: QuestionGenerationService | None = None,
        quiz: QuizService | None = None,
        curation: KnowledgeCurationService | None = None,
        auth: AuthService | None = None,
        conflicts: list[dict[str, Any]] | None = None,
        blocked_source_document_ids: set[str] | None = None,
        corpus_loaded: bool | None = None,
        corpus_version: str | None = None,
        corpus_error: str | None = None,
    ):
        self._refresh_lock = threading.RLock()
        self._conflicts = list(conflicts or ())
        self._blocked_source_document_ids = set(blocked_source_document_ids or ())
        self.service = service
        self.knowledge_path = Path(knowledge_path) if knowledge_path is not None else None
        self.corpus_loaded = bool(corpus_loaded) if corpus_loaded is not None else bool(
            self.knowledge_path is not None and self.knowledge_path.exists()
        )
        self.corpus_version = corpus_version
        self.corpus_error = corpus_error
        database_path = getattr(service.store, "path", Path("ask_wfm.sqlite3"))
        if question_bank is None:
            question_bank = QuestionBankService(QuestionBankStore(database_path), KnowledgeSourceCatalog.from_index(service.index))
        self.question_bank = question_bank
        self.question_generation = question_generation or QuestionGenerationService(
            self.question_bank,
            self.question_bank.source_catalog,
        )
        if quiz is None:
            quiz = QuizService(QuizStore(database_path), self.question_bank)
        self.quiz = quiz
        if curation is None:
            curation = KnowledgeCurationService(service.index.records, KnowledgeCurationStore(database_path))
        self.curation = curation
        if auth is None:
            auth = AuthService(AuthStore(database_path))
        self.auth = auth

    def refresh_index(self) -> None:
        """Atomically rebuild the approved knowledge index from the curation service.

        Thread-safe and fail-closed: if rebuilding fails, the existing active index is preserved.
        """
        with self._refresh_lock:
            approved_records = [
                record for record in self.curation.records
                if KnowledgeIndex._record_is_approved(record)
            ]
            new_index = KnowledgeIndex(
                approved_records,
                conflicts=self._conflicts,
                blocked_source_document_ids=self._blocked_source_document_ids,
                approved_only=True,
            )
            self.service.index = new_index
            new_catalog = KnowledgeSourceCatalog.from_index(new_index)
            if hasattr(self, "question_bank") and self.question_bank is not None:
                self.question_bank.source_catalog = new_catalog
            if hasattr(self, "question_generation") and self.question_generation is not None:
                self.question_generation.source_catalog = new_catalog
                from wfm_questions.generation import GeneratedQuestionValidator
                self.question_generation.validator = GeneratedQuestionValidator(new_catalog)

    def health(self) -> dict[str, object]:
        return {
            "status": "ok",
            "service": "ask-wfm",
            "approval_mode": "APPROVED_ONLY",
            "indexed_records": len(self.service.index.records),
            "question_bank": "ready",
            "question_generation": "ready",
            "quiz": "ready",
            "curation": "ready",
            "auth": "ready",
            "corpus_loaded": self.corpus_loaded,
        }

    def healthz(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "status": "ok",
            "corpus_loaded": self.corpus_loaded,
            "indexed_records": len(self.service.index.records),
            "corpus_version": self.corpus_version,
            "version": APP_VERSION,
        }
        if self.corpus_error:
            payload["corpus_error"] = self.corpus_error
        return payload

    def ask(self, payload: dict) -> dict:
        return self.service.ask(payload)

    def ask_v1(self, payload: dict) -> dict:
        return annotate_ask_response(self.service.ask(payload))

    def conversation(self, conversation_id: str) -> dict | None:
        if self.service.store is None:
            return None
        return self.service.store.get_conversation(conversation_id)

    def list_questions(self, filters: dict | None = None, *, management: bool = False) -> dict:
        return self.question_bank.list_questions(filters, management=management)

    def get_question(self, question_id: str, *, management: bool = False) -> dict | None:
        return self.question_bank.get_question(question_id, management=management)

    def create_question(self, payload: dict) -> dict:
        return self.question_bank.create(payload)

    def create_question_version(self, question_id: str, payload: dict) -> dict:
        return self.question_bank.create_version(question_id, payload)

    def submit_question(self, question_version_id: str, actor: str) -> dict:
        return self.question_bank.submit_for_review(question_version_id, actor)

    def review_question(self, question_version_id: str, payload: dict) -> dict:
        return self.question_bank.review(
            question_version_id,
            payload.get("action", ""),
            payload.get("actor", ""),
            payload.get("reason"),
        )

    def archive_question(self, question_version_id: str, actor: str, reason: str | None = None) -> dict:
        return self.question_bank.archive(question_version_id, actor, reason)

    def question_sources(self, query: str = "", *, management: bool = False, limit: int = 50) -> list[dict]:
        return self.question_bank.source_search(query, management=management, limit=limit)

    def question_audit(self, question_id: str) -> list[dict]:
        return self.question_bank.audit(question_id)

    def question_coverage(self) -> dict:
        return self.question_bank.get_coverage_analytics()

    def knowledge_questions(self, knowledge_version_id: str, *, management: bool = False) -> list[dict]:
        return self.question_bank.get_questions_by_knowledge(knowledge_version_id, management=management)

    def generate_questions(self, payload: dict) -> dict:
        return self.question_generation.generate(payload)

    def start_quiz(self, payload: dict) -> dict:
        return self.quiz.start(payload)

    def get_quiz(self, attempt_id: str, payload: dict) -> dict:
        return self.quiz.get_attempt(attempt_id, payload)

    def submit_quiz(self, attempt_id: str, payload: dict) -> dict:
        return self.quiz.submit(attempt_id, payload)

    def quiz_history(self, user_id: str, limit: int = 50) -> dict:
        return self.quiz.history(user_id, limit)

    def quiz_performance(self, user_id: str) -> dict:
        return self.quiz.performance(user_id)

    # --- Knowledge Curation API Facades ---

    def curation_stats(self) -> dict:
        return self.curation.get_statistics()

    def list_curation_records(self, filters: dict | None = None) -> dict:
        return self.curation.list_records(filters)

    def curation_queue(self, filters: dict | None = None) -> dict:
        return self.curation.get_curation_queue(filters)

    def get_curation_record(self, version_id: str) -> dict | None:
        return self.curation.get_record(version_id)

    def approve_curation_record(self, version_id: str, actor: str | dict, reason: str | None = None) -> dict:
        if isinstance(actor, dict):
            reason = reason or actor.get("notes") or actor.get("reason")
            actor = actor.get("actor", "curator")
        result = self.curation.approve(version_id, actor, reason)
        self.refresh_index()
        return result

    def reject_curation_record(self, version_id: str, actor: str | dict, reason: str | None = None) -> dict:
        if isinstance(actor, dict):
            reason = reason or actor.get("notes") or actor.get("reason")
            actor = actor.get("actor", "curator")
        result = self.curation.reject(version_id, actor, reason)
        self.refresh_index()
        return result

    def archive_curation_record(self, version_id: str, actor: str | dict, reason: str | None = None) -> dict:
        if isinstance(actor, dict):
            reason = reason or actor.get("notes") or actor.get("reason")
            actor = actor.get("actor", "curator")
        result = self.curation.archive(version_id, actor, reason)
        self.refresh_index()
        return result

    def submit_curation_record(self, version_id: str, actor: str | dict, reason: str | None = None) -> dict:
        if isinstance(actor, dict):
            reason = reason or actor.get("notes") or actor.get("reason")
            actor = actor.get("actor", "curator")
        result = self.curation.submit_review(version_id, actor, reason)
        self.refresh_index()
        return result

    def preview_bulk_approve_records(self, payload: dict) -> dict:
        return self.curation.preview_bulk_approve(payload)

    def bulk_approve_records(self, payload: dict) -> dict:
        filters = payload.get("filters", payload)
        confirmed = bool(payload.get("confirmed", False) or payload.get("confirm", False))
        result = self.curation.bulk_approve(
            filters=filters,
            actor=payload.get("actor", ""),
            reason=payload.get("notes") or payload.get("reason"),
            confirmed=confirmed,
        )
        if confirmed and (result.get("status") == "SUCCESS" or result.get("approved_count", 0) > 0):
            self.refresh_index()
        return result

    def bootstrap_curation_records(self, payload: dict) -> dict:
        confirmed = bool(payload.get("confirmed", False) or payload.get("confirm", False))
        result = self.curation.seed_foundational_wfm(
            actor=payload.get("actor", "system_bootstrap"),
            confirmed=confirmed,
            notes=payload.get("notes") or payload.get("reason"),
        )
        if confirmed and (result.get("status") == "SUCCESS" or result.get("approved_count", 0) > 0):
            self.refresh_index()
        return result

    def curation_audit(self, version_id: str | None = None, limit: int = 50) -> list[dict]:
        return self.curation.get_audit_trail(version_id, limit)

    # --- User Administration & Auth API Facades ---

    def list_users(self, limit: int = 100, offset: int = 0) -> list[dict]:
        return [user.to_dict() for user in self.auth.list_users(limit=limit, offset=offset)]

    def get_user(self, user_id: str) -> dict | None:
        user = self.auth.get_user(user_id)
        return user.to_dict() if user else None

    def create_user(self, payload: dict, actor: str) -> dict:
        user = self.auth.create_user(
            username=payload.get("username", ""),
            password=payload.get("password", ""),
            display_name=payload.get("display_name", ""),
            role=payload.get("role", "LEARNER"),
            status=payload.get("status", "ACTIVE"),
            actor=actor,
        )
        return user.to_dict()

    def update_user_status(self, user_id: str, status: str, actor: str) -> dict:
        user = self.auth.update_user_status(user_id, status=status, actor=actor)
        return user.to_dict()

    def update_user_role(self, user_id: str, role: str, actor: str) -> dict:
        user = self.auth.update_user_role(user_id, role=role, actor=actor)
        return user.to_dict()

    def auth_audit(self, user_id: str | None = None, limit: int = 50) -> list[dict]:
        return self.auth.get_audit_trail(user_id=user_id, limit=limit)

    # --- Approved Knowledge Bank Browsing Facades (Learners & Practitioners) ---

    def list_approved_knowledge(self, filters: dict | None = None) -> dict:
        f = dict(filters or {})
        # STRICT SECURITY & INTEGRITY GUARDRAIL:
        # Knowledge Bank browser exclusively serves APPROVED institutional knowledge.
        f["status"] = "APPROVED"
        res = self.curation.list_records(f)
        topics = sorted(list({
            str(r.get("primary_topic", "")).strip()
            for r in self.curation.records
            if self.curation._get_record_status(r) == "APPROVED" and r.get("primary_topic")
        }))
        items = res.get("items", [])
        return {
            "items": items,
            "records": items,
            "total": res.get("total", 0),
            "page": res.get("page", 1),
            "page_size": res.get("page_size", 50),
            "total_pages": res.get("total_pages", 1),
            "available_topics": topics,
            "taxonomy": self.curation.get_approved_taxonomy_tree(),
        }

    def get_approved_knowledge_record(self, version_id: str) -> dict | None:
        rec = self.curation.get_record(version_id)
        if rec is None:
            return None
        if rec.get("status") != "APPROVED":
            return None
        rec_copy = dict(rec)
        raw_related = rec.get("related_records") or []
        # STRICT INTEGRITY GUARDRAIL: Filter related_records to APPROVED only
        approved_related = []
        for r in raw_related:
            target_id = r.get("knowledge_version_id")
            target_rec = self.curation.by_version.get(target_id)
            if target_rec and self.curation._get_record_status(target_rec) == "APPROVED":
                approved_related.append(r)

        if not approved_related:
            topic = rec.get("primary_topic") or rec.get("topic")
            fallback_related = []
            if topic:
                topic_res = self.curation.list_records({"topic": topic, "status": "APPROVED", "page_size": 6})
                for r in topic_res.get("items", []):
                    if r.get("knowledge_version_id") != version_id:
                        fallback_related.append({
                            "knowledge_version_id": r.get("knowledge_version_id"),
                            "relationship_type": "RELATED_TOPIC",
                            "title": r.get("title") or "Related standard",
                            "knowledge_type": r.get("knowledge_type"),
                            "topic_name": r.get("topic_name") or r.get("primary_topic"),
                            "domain_name": r.get("domain_name") or "",
                            "excerpt": r.get("content_preview", ""),
                        })
                    if len(fallback_related) >= 4:
                        break
            approved_related = fallback_related

        rec_copy["related_records"] = approved_related
        return rec_copy

    # --- Deterministic WFM Calculator Facades ---

    def list_calculators(self, domain: str | None = None) -> list[dict]:
        from .calculator_specs import CALCULATOR_SPECS
        if domain:
            d_norm = domain.strip().upper()
            return [c for c in CALCULATOR_SPECS if c.get("domain", "").upper() == d_norm]
        return list(CALCULATOR_SPECS)

    @classmethod
    def _normalize_calculator_inputs(cls, key: str, inputs: dict) -> dict:
        import inspect
        from wfm_calculations import REGISTRY
        key_norm = key.strip().casefold()
        if key_norm not in REGISTRY:
            return inputs

        calc_func = REGISTRY[key_norm]["function"]
        sig = inspect.signature(calc_func)
        param_names = set(sig.parameters.keys())
        has_varkw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values())

        normalized = dict(inputs)

        # Aliases mapping (spec/caller id -> canonical parameter name).
        # Renaming is parameter-name-aware: when the calculator function directly
        # accepts the incoming name as a parameter, the value is left untouched.
        alias_map = {
            "offered_volume": "volume",
            "offered_calls": "volume",
            "interval_duration_minutes": "interval_minutes",
            "weekly_paid_hours": "contract_hours_per_week",
            "standard_weekly_fte_hours": "standard_fte_weekly_hours",
            "supplied_hours": "capacity",
            "required_hours": "requirement",
            "net_fte_or_hours": "net_value",
            "net_workload": "net_value",
            "unplanned_out_office_rate": "unplanned_out_rate",
            "planned_out_office_rate": "planned_out_rate",
            "talk_time_seconds": "talk_time",
            "hold_time_seconds": "hold_time",
            "wrap_up_seconds": "acw_time",
            "num_agents": "agents",
            "paid_present_hours_excl_nht": "paid_present_hours",
            "present_hours_excl_nht": "present_hours",
            "in_adherence_minutes": "adherent_minutes",
            "total_delivered_minutes": "actual_work_minutes",
            "scheduled_minutes": "scheduled_work_minutes",
            "billable_revenue": "net_revenue",
            "base_revenue": "baseline_revenue",
        }

        for alias, target in alias_map.items():
            if alias in normalized and alias not in param_names:
                val = normalized.pop(alias)
                if target not in normalized:
                    normalized[target] = val

        # Special domain conversions
        if "interval_minutes" in normalized and "interval_seconds" not in normalized:
            if key_norm in ("calculate_workload", "calculate_traffic_intensity"):
                try:
                    normalized["interval_seconds"] = float(normalized.pop("interval_minutes")) * 60.0
                except (ValueError, TypeError):
                    pass

        if key_norm == "calculate_erlang_c_metrics" and "traffic_intensity" not in normalized:
            vol = normalized.get("volume")
            aht = normalized.get("aht_seconds")
            int_sec = normalized.get("interval_seconds", 1800.0)
            if vol is not None and aht is not None:
                try:
                    normalized["traffic_intensity"] = (float(vol) * float(aht)) / float(int_sec)
                except (ValueError, TypeError):
                    pass

        if key_norm == "calculate_direct_cost_pph" and "direct_labor_cost" in normalized:
            if "total_direct_costs" not in normalized:
                normalized["total_direct_costs"] = normalized.pop("direct_labor_cost")

        if key_norm == "calculate_estimated_gross_margin" and "direct_labor_cost" in normalized:
            other = float(normalized.pop("other_direct_costs", 0) or 0)
            labor = float(normalized.pop("direct_labor_cost", 0) or 0)
            if "direct_costs" not in normalized:
                normalized["direct_costs"] = labor + other

        if key_norm == "calculate_gross_margin_sensitivity" and "base_direct_cost" in normalized:
            base_cost = normalized.pop("base_direct_cost")
            if "baseline_present_hours" not in normalized:
                normalized["baseline_present_hours"] = 1000.0
            if "direct_cost_per_pph" not in normalized:
                try:
                    normalized["direct_cost_per_pph"] = float(base_cost) / float(normalized["baseline_present_hours"])
                except (ValueError, TypeError, ZeroDivisionError):
                    normalized["direct_cost_per_pph"] = 25.0

        # If the function does not accept **kwargs, filter out unknown keys
        if not has_varkw:
            normalized = {k: v for k, v in normalized.items() if k in param_names}

        return normalized

    def run_calculator(self, key: str, inputs: dict) -> dict:
        from wfm_calculations import execute_calculation
        norm_inputs = self._normalize_calculator_inputs(key, inputs)
        result = execute_calculation(key, **norm_inputs)
        return result.to_dict()

    @staticmethod
    def _plan_number(
        payload: Mapping[str, Any],
        name: str,
        default: float | None = None,
        *,
        required: bool = False,
        minimum: float | None = None,
        maximum: float | None = None,
        label: str | None = None,
    ) -> float | None:
        field = label or name
        if name not in payload or payload[name] is None:
            if required:
                raise ValueError(f"{field} is required")
            return default
        raw = payload[name]
        if isinstance(raw, bool) or not isinstance(raw, (int, float, str)):
            raise ValueError(f"{field} must be a finite number")
        try:
            value = float(raw)
        except (ValueError, TypeError) as exc:
            raise ValueError(f"{field} must be a finite number") from exc
        if not math.isfinite(value):
            raise ValueError(f"{field} must be a finite number")
        if minimum is not None and value < minimum:
            raise ValueError(f"{field} must be at least {minimum}")
        if maximum is not None and value > maximum:
            raise ValueError(f"{field} must be at most {maximum}")
        return value

    def plan_capacity(self, payload: Mapping[str, Any]) -> dict:
        if not isinstance(payload, Mapping):
            raise ValueError("request body must be a JSON object")
        allowed = {
            "volume", "offered_volume", "aht_seconds", "interval_seconds",
            "target_seconds", "target_service_level", "max_occupancy",
            "abandonment_rate", "concurrency", "shrinkage", "weekly_fte_hours",
            "total_direct_costs", "direct_labor_cost", "currency",
        }
        unknown = sorted(set(payload) - allowed)
        if unknown:
            raise ValueError(f"Unknown request field(s): {', '.join(unknown)}")

        volume_raw = payload.get("volume", payload.get("offered_volume"))
        volume = self._plan_number({"volume": volume_raw}, "volume", required=True)
        assert volume is not None
        if volume <= 0:
            raise ValueError("volume must be greater than 0")
        aht_seconds = self._plan_number(payload, "aht_seconds", required=True, minimum=0.000001)
        interval_seconds = self._plan_number(payload, "interval_seconds", required=True, minimum=0.000001)
        target_seconds = self._plan_number(payload, "target_seconds", 20.0, minimum=0.0)
        target_service_level = self._plan_number(payload, "target_service_level", 0.80, minimum=0.000001, maximum=1.0)
        max_occupancy = self._plan_number(payload, "max_occupancy", None, minimum=0.000001, maximum=1.0)
        abandonment_rate = self._plan_number(payload, "abandonment_rate", 0.0, minimum=0.0, maximum=1.0)
        concurrency = self._plan_number(payload, "concurrency", 1.0, minimum=0.000001)
        weekly_fte_hours = self._plan_number(payload, "weekly_fte_hours", 40.0, minimum=0.000001)
        total_direct_costs = self._plan_number(
            payload,
            "total_direct_costs",
            None,
            minimum=0.0,
            label="total_direct_costs",
        )
        if total_direct_costs is None and payload.get("direct_labor_cost") is not None:
            total_direct_costs = self._plan_number(payload, "direct_labor_cost", None, minimum=0.0)

        shrinkage_raw = payload.get("shrinkage") or {}
        if not isinstance(shrinkage_raw, Mapping):
            raise ValueError("shrinkage must be a JSON object")
        shrinkage_unknown = sorted(set(shrinkage_raw) - {
            "in_office_rate", "unplanned_out_rate", "planned_out_rate",
            "in_office", "unplanned_out", "planned_out",
        })
        if shrinkage_unknown:
            raise ValueError(f"Unknown shrinkage field(s): {', '.join(shrinkage_unknown)}")
        in_office_rate = self._plan_number(
            {"v": shrinkage_raw.get("in_office_rate", shrinkage_raw.get("in_office", 0.0))},
            "v", 0.0, minimum=0.0, maximum=1.0, label="shrinkage.in_office_rate",
        )
        unplanned_out_rate = self._plan_number(
            {"v": shrinkage_raw.get("unplanned_out_rate", shrinkage_raw.get("unplanned_out", 0.0))},
            "v", 0.0, minimum=0.0, maximum=1.0, label="shrinkage.unplanned_out_rate",
        )
        planned_out_rate = self._plan_number(
            {"v": shrinkage_raw.get("planned_out_rate", shrinkage_raw.get("planned_out", 0.0))},
            "v", 0.0, minimum=0.0, maximum=1.0, label="shrinkage.planned_out_rate",
        )
        currency = str(payload.get("currency") or "USD").strip().upper()
        if not currency or len(currency) > 8:
            raise ValueError("currency must be a short currency code")

        steps: list[dict[str, Any]] = []
        workload_res = self.run_calculator("calculate_workload", {
            "offered_volume": volume,
            "aht_seconds": aht_seconds,
            "abandonment_rate": abandonment_rate,
            "concurrency": concurrency,
            "interval_seconds": interval_seconds,
        })
        steps.append({"key": "calculate_workload", **workload_res})
        wo = workload_res["outputs"]
        workload_minutes = wo["workload_minutes"]
        workload_hours = wo["workload_hours"]
        traffic_intensity = wo["traffic_intensity_erlangs"]
        effective_aht_seconds = wo["effective_aht_seconds"]
        handled_volume = wo["handled_volume"]

        base_res = self.run_calculator("calculate_base_fte", {
            "workload_minutes": workload_minutes,
            "interval_minutes": interval_seconds / 60.0,
        })
        steps.append({"key": "calculate_base_fte", **base_res})
        base_fte = base_res["result"]

        multi_res = self.run_calculator("calculate_multi_tier_shrinkage", {
            "net_value": base_fte,
            "in_office_rate": in_office_rate,
            "unplanned_out_rate": unplanned_out_rate,
            "planned_out_rate": planned_out_rate,
            "unit": "FTE",
        })
        steps.append({"key": "calculate_multi_tier_shrinkage", **multi_res})
        gross_fte = multi_res["result"]
        effective_shrinkage_rate = multi_res["outputs"]["effective_shrinkage_rate"]

        staffing_inputs: dict[str, Any] = {
            "traffic_intensity": traffic_intensity,
            "aht_seconds": effective_aht_seconds,
            "target_seconds": target_seconds,
            "target_service_level": target_service_level,
            "interval_seconds": interval_seconds,
        }
        if max_occupancy is not None:
            staffing_inputs["max_occupancy"] = max_occupancy
        staffing_res = self.run_calculator("erlang_c_staffing", staffing_inputs)
        steps.append({"key": "erlang_c_staffing", **staffing_res})
        agents_required = staffing_res["outputs"]["required_agents"]

        fte_shrink_res = self.run_calculator("fte_with_shrinkage", {
            "workload": handled_volume,
            "aht_minutes": effective_aht_seconds / 60.0,
            "interval_minutes": interval_seconds / 60.0,
            "shrinkage_rate": effective_shrinkage_rate,
        })
        steps.append({"key": "fte_with_shrinkage", **fte_shrink_res})

        metrics_res = self.run_calculator("calculate_erlang_c_metrics", {
            "agents": agents_required,
            "traffic_intensity": traffic_intensity,
            "aht_seconds": effective_aht_seconds,
            "target_seconds": target_seconds,
        })
        steps.append({"key": "calculate_erlang_c_metrics", **metrics_res})
        achieved_service_level = metrics_res["outputs"]["service_level"]

        production_hours = agents_required * (interval_seconds / 3600.0)
        occupancy_res = self.run_calculator("calculate_occupancy", {
            "transaction_hours": workload_hours,
            "production_hours": production_hours,
        })
        steps.append({"key": "calculate_occupancy", **occupancy_res})
        occupancy = occupancy_res["result"]

        paid_present_hours = gross_fte * weekly_fte_hours
        cost_per_pph = None
        if total_direct_costs is not None:
            cost_res = self.run_calculator("calculate_direct_cost_pph", {
                "total_direct_costs": total_direct_costs,
                "paid_present_hours": paid_present_hours,
                "currency": currency,
            })
            steps.append({"key": "calculate_direct_cost_pph", **cost_res})
            cost_per_pph = cost_res["result"]
        else:
            steps.append({
                "key": "calculate_direct_cost_pph",
                "status": "SKIPPED",
                "result": None,
                "result_unit": f"{currency}/hour",
                "inputs": {
                    "total_direct_costs": None,
                    "paid_present_hours": paid_present_hours,
                    "currency": currency,
                },
                "reason": "total_direct_costs was not provided",
            })

        return {
            "workload": workload_res["result"],
            "workload_hours": workload_hours,
            "base_fte": base_fte,
            "gross_fte": gross_fte,
            "agents_required": agents_required,
            "achieved_service_level": achieved_service_level,
            "occupancy": occupancy,
            "cost_per_pph": cost_per_pph,
            "currency": currency,
            "weekly_fte_hours": weekly_fte_hours,
            "steps": steps,
        }

    def batch_calculations(self, payload: Mapping[str, Any]) -> dict:
        from wfm_calculations import REGISTRY
        if not isinstance(payload, Mapping):
            raise ValueError("request body must be a JSON object")
        unknown = sorted(set(payload) - {"requests"})
        if unknown:
            raise ValueError(f"Unknown request field(s): {', '.join(unknown)}")
        requests = payload.get("requests")
        if not isinstance(requests, list) or not requests:
            raise ValueError("requests must be a non-empty list")
        if len(requests) > 50:
            raise ValueError("requests must contain at most 50 items")
        results = []
        for index, item in enumerate(requests):
            if not isinstance(item, Mapping):
                results.append({
                    "id": index,
                    "ok": False,
                    "error": {"code": "invalid_request", "message": "each request item must be a JSON object"},
                })
                continue
            item_id = item.get("id", index)
            key = item.get("key")
            inputs = item.get("inputs", {})
            if not isinstance(key, str) or key not in REGISTRY:
                results.append({
                    "id": item_id,
                    "ok": False,
                    "error": {"code": "calculator_not_found", "message": f"Unknown or unsupported calculator: {key}"},
                })
                continue
            if not isinstance(inputs, Mapping):
                results.append({
                    "id": item_id,
                    "key": key,
                    "ok": False,
                    "error": {"code": "invalid_request", "message": "inputs must be a JSON object"},
                })
                continue
            try:
                result = self.run_calculator(key, dict(inputs))
                results.append({"id": item_id, "key": key, "ok": True, "result": result})
            except (CalculationError, CalculationValidationError, TypeError, ValueError) as exc:
                results.append({
                    "id": item_id,
                    "key": key,
                    "ok": False,
                    "error": {"code": "calculation_validation_failed", "message": str(exc)},
                })
        return {"results": results, "total": len(results)}

    # --- Authenticated Dashboard Facade ---

    def dashboard_summary(self, user_id: str, role: UserRole) -> dict:
        perf = self.quiz_performance(user_id)
        hist = self.quiz_history(user_id, limit=5)
        topics = perf.get("topics", [])

        strongest_topic = None
        weakest_topic = None
        total_questions = 0
        total_correct = 0

        if topics:
            sorted_by_acc = sorted(topics, key=lambda t: t.get("accuracy_percent", 0.0))
            weakest_topic = sorted_by_acc[0].get("topic")
            strongest_topic = sorted_by_acc[-1].get("topic")
            total_questions = sum(t.get("questions_answered", 0) for t in topics)
            total_correct = sum(t.get("correct_answers", 0) for t in topics)
            avg_score = round((total_correct / total_questions * 100.0), 1) if total_questions > 0 else 0.0
        else:
            avg_score = 0.0

        attempts = hist.get("attempts", [])
        completed_quizzes = len([a for a in attempts if a.get("status") == "SUBMITTED"])

        if weakest_topic and avg_score < 80.0:
            next_action = f"Improve your competence in {weakest_topic} with a targeted practice quiz."
            recommended_topic = weakest_topic
        else:
            recommended_topic = "workload-and-contact-metrics"
            next_action = "Take a practice quiz in Workload & Contact Metrics to establish your baseline."

        learning_data = {
            "quizzes_completed": completed_quizzes,
            "average_score": avg_score,
            "total_questions_answered": total_questions,
            "strongest_topic": strongest_topic,
            "weakest_topic": weakest_topic,
            "topic_performance": topics,
            "recent_quizzes": attempts,
            "recommended_topic": recommended_topic,
            "next_action": next_action,
        }

        admin_data = None
        if role == UserRole.ADMIN:
            c_stats = self.curation.get_statistics()
            status_map = c_stats.get("status_counts") or c_stats.get("statuses") or {}
            pending_q = self.question_bank.list_questions({"status": "IN_REVIEW"}, management=True).get("total", 0)
            approved_q = self.question_bank.list_questions({"status": "APPROVED"}, management=True).get("total", 0)
            total_users = len(self.auth.list_users(limit=1000))
            pending_curation = status_map.get("IN_REVIEW", 0) + status_map.get("DRAFT", 0)
            admin_data = {
                "pending_knowledge_reviews": pending_curation,
                "pending_curation": pending_curation,
                "pending_question_reviews": pending_q,
                "pending_questions": pending_q,
                "approved_knowledge_records": status_map.get("APPROVED", 0),
                "approved_questions": approved_q,
                "total_users": total_users,
            }

        return {
            "user_id": user_id,
            "role": role.value if isinstance(role, UserRole) else str(role),
            "learning": learning_data,
            "admin": admin_data,
            "admin_queues": admin_data,
        }


def resolve_corpus_path(
    explicit: str | Path | None = None,
    version: str | None = None,
) -> tuple[Path, str]:
    """Resolve the corpus location from an explicit, versioned path.

    Priority: explicit argument > WFM_CORPUS_PATH > WFM_KNOWLEDGE_JSON >
    <WFM_CORPUS_ROOT>/<WFM_CORPUS_VERSION>/knowledge_records.json.
    """
    configured_version = (version or os.environ.get("WFM_CORPUS_VERSION") or "").strip()
    if explicit is not None:
        resolved = Path(explicit).expanduser().resolve()
    else:
        configured = os.environ.get("WFM_CORPUS_PATH") or os.environ.get("WFM_KNOWLEDGE_JSON")
        if configured:
            resolved = Path(configured).expanduser().resolve()
        else:
            corpus_version = configured_version or DEFAULT_CORPUS_VERSION
            root = os.environ.get("WFM_CORPUS_ROOT") or DEFAULT_CORPUS_ROOT
            resolved = (Path(root).expanduser().resolve() / corpus_version / "knowledge_records.json")
    if configured_version:
        resolved_version = configured_version
    else:
        parent_name = resolved.parent.name
        resolved_version = parent_name if parent_name[:1] == "v" and parent_name[1:].isdigit() else "unversioned"
    return resolved, resolved_version


def create_application(
    knowledge_path: str | Path | None = None,
    database_path: str | Path | None = None,
) -> AskWfmApplication:
    resolved_knowledge_path, corpus_version = resolve_corpus_path(knowledge_path)
    resolved_database_path = Path(database_path or os.environ.get("WFM_ASK_DB") or "ask_wfm.sqlite3").expanduser().resolve()

    logger = logging.getLogger(__name__)
    all_records: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    blocked_ids: set[str] = set()
    corpus_loaded = False
    corpus_error: str | None = None

    if resolved_knowledge_path.exists():
        try:
            payload = json.loads(resolved_knowledge_path.read_text(encoding="utf-8"))
            all_records = payload if isinstance(payload, list) else payload.get("knowledge_records", [])
            conflicts = payload.get("conflicts", []) if isinstance(payload, Mapping) else []
            if isinstance(payload, Mapping) and payload.get("corpus_version"):
                corpus_version = str(payload["corpus_version"])
            if isinstance(payload, Mapping):
                for source in payload.get("sources", []):
                    flags = {flag.get("code") for flag in source.get("quality_flags", [])}
                    if flags & BLOCKED_SOURCE_FLAGS:
                        document_id = source.get("source_document", {}).get("source_document_id")
                        if document_id:
                            blocked_ids.add(document_id)
            corpus_loaded = True
        except (OSError, ValueError, TypeError) as exc:
            corpus_error = f"{type(exc).__name__}: {exc}"
            logger.warning("Corpus could not be loaded from %s: %s", resolved_knowledge_path, corpus_error)
    else:
        logger.info("No corpus found at %s; starting without a knowledge index.", resolved_knowledge_path)

    curation_store = KnowledgeCurationStore(resolved_database_path)
    curation = KnowledgeCurationService(all_records, curation_store)

    approved_records = [
        record for record in curation.records
        if KnowledgeIndex._record_is_approved(record)
    ]
    index = KnowledgeIndex(
        approved_records,
        conflicts=conflicts,
        blocked_source_document_ids=blocked_ids,
        approved_only=True,
    )

    store = ConversationStore(resolved_database_path)
    service = AskWfmService(index, store)
    question_store = QuestionBankStore(resolved_database_path)
    question_bank = QuestionBankService(question_store, KnowledgeSourceCatalog.from_index(index))
    generation_provider = None
    if os.environ.get("WFM_QUESTION_GENERATION_PROVIDER", "").strip().casefold() in {"api", "openai_compatible"}:
        generation_provider = OpenAICompatibleProvider.from_environment()
    question_generation = QuestionGenerationService(question_bank, question_bank.source_catalog, generation_provider)
    quiz = QuizService(QuizStore(resolved_database_path), question_bank)
    auth = AuthService(AuthStore(resolved_database_path))
    return AskWfmApplication(
        service,
        resolved_knowledge_path,
        question_bank=question_bank,
        question_generation=question_generation,
        quiz=quiz,
        curation=curation,
        auth=auth,
        conflicts=conflicts,
        blocked_source_document_ids=blocked_ids,
        corpus_loaded=corpus_loaded,
        corpus_version=corpus_version,
        corpus_error=corpus_error,
    )
