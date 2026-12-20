from __future__ import annotations

from typing import Any, Mapping

from wfm_ingestion.utils import safe_excerpt
from wfm_retrieval.engine import (
    INSUFFICIENT_APPROVED_KNOWLEDGE,
    AnswerGenerator,
    CitationBuilder,
    KnowledgeIndex,
)
from wfm_retrieval.models import EvidencePacket, RetrievalFilters, RetrievalResult

from .ai_evidence import AIEvidenceBuilder, EvidenceItem
from .ai_synthesizer import AIGroundedSynthesizer, SynthesisResult
from .calculations import CalculationEngine
from .models import AskRequest, AskResponse
from .store import ConversationStore


class AskWfmService:
    """Application service for grounded Ask WFM requests."""

    def __init__(
        self,
        index: KnowledgeIndex,
        store: ConversationStore | None = None,
        synthesizer: AIGroundedSynthesizer | None = None,
    ):
        self.index = index
        self.store = store
        self.answer_generator = AnswerGenerator()
        self.citation_builder = CitationBuilder()
        self.calculation_engine = CalculationEngine()
        self.synthesizer = synthesizer or AIGroundedSynthesizer()

    def ask(self, request: AskRequest | Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(request, AskRequest):
            request = AskRequest.from_payload(request)
        conversation_id = self.store.ensure_conversation(request.conversation_id) if self.store else request.conversation_id
        if self.store and conversation_id:
            self.store.append_message(conversation_id, "user", request.question)

        packet = self.index.retrieve(request.question, request.filters)
        citations = self._citations(packet.results)
        base_retrieval = {
            "query": packet.query.to_dict(),
            "reason": packet.reason,
            "approval_gate": "APPROVED_ONLY",
            "eligible_record_count": packet.eligible_record_count,
            "keyword_candidate_count": packet.keyword_candidate_count,
            "semantic_candidate_count": packet.semantic_candidate_count,
            "hybrid": True,
        }

        if not packet.sufficient:
            if packet.status == "CONFLICT_WARNING" and packet.conflict_ids:
                # Build conflict-aware answer showing the competing conventions
                conflict_parts: list[str] = []
                for conflict_id in packet.conflict_ids:
                    conflict = self.index.get_conflict_details(conflict_id)
                    if not conflict:
                        continue
                    version_ids = conflict.get("knowledge_version_ids", [])
                    # Find the records for these version IDs
                    conflict_records = []
                    for result in packet.results:
                        if result.knowledge_version_id in version_ids:
                            conflict_records.append(result)
                    # Deduplicate by version_id
                    seen_vids = set()
                    unique_records = []
                    for r in conflict_records:
                        if r.knowledge_version_id not in seen_vids:
                            seen_vids.add(r.knowledge_version_id)
                            unique_records.append(r)
                    # Build scope-aware alternatives
                    for rec in unique_records[:4]:
                        scope = rec.record.get("scope", {})
                        scope_display = str(scope.get("display_name", scope.get("scope_key", "unknown")))
                        authority = rec.record.get("authority_class", "unknown")
                        content = str(rec.record.get("normalized_content", ""))[:200]
                        conflict_parts.append(
                            f"• {authority} ({scope_display}): {content}"
                        )
                if conflict_parts:
                    answer = (
                        "There are competing approved conventions for this topic. "
                        "The platform cannot treat one as universal — select the applicable scope before using it.\n\n"
                        + "\n".join(conflict_parts)
                    )
                else:
                    answer = INSUFFICIENT_APPROVED_KNOWLEDGE
            else:
                answer = INSUFFICIENT_APPROVED_KNOWLEDGE

            response = AskResponse(
                status=packet.status,
                answer=answer,
                citations=citations if packet.status == "CONFLICT_WARNING" else [],
                ai_output_sources=self._build_ai_output_sources(packet.results, answer),
                conversation_id=conversation_id,
                grounded=False,
                retrieval=base_retrieval,
                mode="EXTRACTIVE",
                confidence=0.0,
                grounding_status="INSUFFICIENT_EVIDENCE",
            )
            return self._persist_response(response)

        if self.calculation_engine.is_calculation_question(request.question):
            formula_result = self._formula_result(packet.results)
            if formula_result is None:
                response = AskResponse(
                    status="INSUFFICIENT_APPROVED_KNOWLEDGE",
                    answer=INSUFFICIENT_APPROVED_KNOWLEDGE,
                    ai_output_sources=self._build_ai_output_sources(packet.results),
                    conversation_id=conversation_id,
                    grounded=False,
                    retrieval={**base_retrieval, "reason": "No approved deterministic formula evidence was selected."},
                    mode="EXTRACTIVE",
                    confidence=0.0,
                    grounding_status="INSUFFICIENT_EVIDENCE",
                )
                return self._persist_response(response)
            calculation = self.calculation_engine.calculate(formula_result.record, request.question, request.inputs)
            response = self._calculation_response(
                packet,
                request,
                conversation_id,
                citations,
                calculation,
                base_retrieval,
                formula_result,
            )
            return self._persist_response(response)

        evidence_items = AIEvidenceBuilder.build_items(packet.results)
        synth: SynthesisResult | None = None
        if self.synthesizer.is_enabled:
            synth = self.synthesizer.synthesize(request.question, evidence_items)

        if synth is not None:
            answer = synth.answer
            mode = "GROUNDED_LLM"
            key_points = synth.key_points
            confidence = synth.confidence
            grounding_status = synth.grounding_status
            related_topics = synth.related_topics
            explanation = self._explanation(request.question, packet.results)
            active_citations = synth.citations if synth.citations else citations
        else:
            answer = self.answer_generator.generate(packet)
            mode = "EXTRACTIVE"
            key_points = []
            confidence = 1.0
            grounding_status = "FULLY_GROUNDED"
            related_topics = []
            explanation = self._explanation(request.question, packet.results)
            active_citations = citations

        selected_ids = {result.knowledge_version_id for result in packet.results}
        related = self._related_knowledge(request.question, selected_ids, request.filters)
        response = AskResponse(
            status="ANSWERED",
            answer=answer,
            explanation=explanation,
            formula=self._formula_text(packet.results),
            citations=active_citations,
            ai_output_sources=self._build_ai_output_sources(packet.results, answer),
            related_knowledge=related,
            related_questions=self._related_questions(packet.results + related),
            conversation_id=conversation_id,
            grounded=True,
            retrieval=base_retrieval,
            mode=mode,
            key_points=key_points,
            confidence=confidence,
            grounding_status=grounding_status,
            related_topics=related_topics,
        )
        return self._persist_response(response)

    def _persist_response(self, response: AskResponse) -> dict[str, Any]:
        payload = response.to_dict()
        if self.store and response.conversation_id:
            message_id = self.store.append_message(
                response.conversation_id,
                "assistant",
                response.answer,
                response=payload,
            )
            payload["message_id"] = message_id
            payload["conversation_id"] = response.conversation_id
        return payload

    def _calculation_response(
        self,
        packet: EvidencePacket,
        request: AskRequest,
        conversation_id: str | None,
        citations: list[dict[str, Any]],
        calculation: dict[str, Any],
        retrieval: dict[str, Any],
        formula_result: RetrievalResult,
    ) -> AskResponse:
        formula = calculation.get("formula") or self._formula_text([formula_result])
        status = calculation.get("status", "INVALID_INPUTS")
        evidence_items = AIEvidenceBuilder.build_items(packet.results)

        mode = "DETERMINISTIC_CALCULATION"
        key_points: list[str] = []
        confidence = 1.0
        grounding_status = "FULLY_GROUNDED"

        if status == "CALCULATED":
            answer = f"{calculation['result']} {calculation['result_unit']}"
            explanation = "\n".join(calculation.get("steps", []))
            if self.synthesizer.is_enabled:
                synth = self.synthesizer.synthesize_calculation_explanation(
                    request.question, calculation, evidence_items
                )
                if synth is not None:
                    explanation = synth.answer
                    key_points = synth.key_points
                    confidence = synth.confidence
                    grounding_status = synth.grounding_status
                    if synth.citations:
                        citations = synth.citations
            grounded = True
        elif status == "INPUTS_REQUIRED":
            missing = ", ".join(calculation.get("missing_inputs", []))
            answer = f"I found the approved formula, but I need these inputs before calculating: {missing}."
            explanation = formula
            grounded = True
            key_points = [f"Missing inputs: {missing}"]
        else:
            answer = calculation.get("message", INSUFFICIENT_APPROVED_KNOWLEDGE)
            explanation = formula
            grounded = False
            confidence = 0.0
            grounding_status = "INSUFFICIENT_EVIDENCE"

        selected_ids = {result.knowledge_version_id for result in packet.results}
        related = self._related_knowledge(request.question, selected_ids, request.filters)
        return AskResponse(
            status=status,
            answer=answer,
            explanation=explanation,
            formula=formula,
            calculation=calculation,
            citations=citations,
            ai_output_sources=self._build_ai_output_sources(packet.results, answer),
            related_knowledge=related,
            related_questions=self._related_questions(packet.results + related),
            conversation_id=conversation_id,
            grounded=grounded,
            retrieval=retrieval,
            mode=mode,
            key_points=key_points,
            confidence=confidence,
            grounding_status=grounding_status,
            related_topics=calculation.get("related_topics", []),
        )

    def _formula_result(self, results: list[RetrievalResult]) -> RetrievalResult | None:
        for result in results:
            if result.record.get("knowledge_type") in {"FORMULA", "CALCULATION"} and self.calculation_engine.calculation_key(result.record):
                return result
        return None

    def _citations(self, results: list[RetrievalResult]) -> list[dict[str, Any]]:
        citations: list[dict[str, Any]] = []
        seen: set[str] = set()
        for result in results:
            for citation in self.citation_builder.build(result):
                if citation["citation_id"] not in seen:
                    citations.append(citation)
                    seen.add(citation["citation_id"])
        return citations

    def _build_ai_output_sources(
        self,
        results: list[RetrievalResult],
        answer_text: str | None = None,
    ) -> list[dict[str, Any]]:
        """Build AIOutputSource entries from evidence results.

        Each entry records the provenance chain:
        knowledge_version_id → source_revision_id → source_location_id → source file.
        This freezes the evidence used at generation time so later source changes
        do not rewrite historical answers (ARCHITECTURE.md §9.2, RAG_ARCHITECTURE.md §13.4).
        """
        sources: list[dict[str, Any]] = []
        seen: set[str] = set()
        for order, result in enumerate(results):
            record = result.record
            version_id = str(record.get("knowledge_version_id", ""))
            for source_ref in record.get("source_references", []):
                location_id = source_ref.get("source_location_id")
                dedupe_key = f"{version_id}:{location_id or source_ref.get('source_document_id', '')}"
                if dedupe_key in seen:
                    continue
                seen.add(dedupe_key)
                locator = source_ref.get("locator") or {}
                sources.append(
                    {
                        "knowledge_version_id": version_id,
                        "claim_id": None,
                        "source_location_id": location_id,
                        "source_document_id": source_ref.get("source_document_id"),
                        "source_revision_id": source_ref.get("source_revision_id"),
                        "citation_order": order,
                        "support_type": "DIRECT",
                        "approved_at_generation": True,
                        "source_file": source_ref.get("source_file"),
                        "locator": locator,
                        "relationship_type": source_ref.get("relationship_type", "DIRECT"),
                    }
                )
        return sources

    def _related_knowledge(
        self,
        question: str,
        selected_ids: set[str],
        filters: RetrievalFilters,
    ) -> list[dict[str, Any]]:
        related: list[dict[str, Any]] = []
        related_filters = RetrievalFilters(
            topics=filters.topics,
            categories=filters.categories,
            tags=filters.tags,
            knowledge_types=filters.knowledge_types,
            source_document_ids=filters.source_document_ids,
            source_files=filters.source_files,
            source_types=filters.source_types,
            sheet_names=filters.sheet_names,
            section_contains=filters.section_contains,
            scope_keys=filters.scope_keys,
            top_k=min(10, max(5, filters.top_k + 3)),
            min_score=filters.min_score,
        )
        for result in self.index.search(question, related_filters):
            if result.knowledge_version_id in selected_ids or result.conflict_ids:
                continue
            related.append(
                {
                    "result": result,
                    "knowledge_version_id": result.knowledge_version_id,
                    "title": result.record.get("title"),
                    "knowledge_type": result.record.get("knowledge_type"),
                    "primary_topic": result.record.get("primary_topic"),
                    "excerpt": safe_excerpt(result.record.get("normalized_content", ""), 320),
                    "score": round(result.hybrid_score, 6),
                    "citations": self.citation_builder.build(result),
                }
            )
            if len(related) >= 4:
                break
        for item in related:
            item.pop("result", None)
        return related

    @staticmethod
    def _related_questions(results: list[RetrievalResult | dict[str, Any]]) -> list[str]:
        questions: list[str] = []
        seen: set[str] = set()
        for item in results:
            if isinstance(item, RetrievalResult):
                title = str(item.record.get("title", "")).strip()
                kind = str(item.record.get("knowledge_type", "")).upper()
            else:
                title = str(item.get("title", "")).strip()
                kind = str(item.get("knowledge_type", "")).upper()
            if not title:
                continue
            if kind in {"FORMULA", "CALCULATION"}:
                question = f"How do I calculate {title}?"
            elif kind == "PROCEDURE":
                question = f"What are the steps for {title}?"
            else:
                question = f"What is {title}?"
            if question.casefold() not in seen:
                questions.append(question)
                seen.add(question.casefold())
            if len(questions) >= 5:
                break
        return questions

    @staticmethod
    def _formula_text(results: list[RetrievalResult]) -> str | None:
        for result in results:
            if result.record.get("knowledge_type") in {"FORMULA", "CALCULATION"}:
                return str(result.record.get("original_content") or result.record.get("normalized_content") or "").strip() or None
        return None

    @staticmethod
    def _explanation(question: str, results: list[RetrievalResult]) -> str:
        lowered = question.casefold()
        if "difference between" in lowered or "compare" in lowered:
            return "The comparison is shown from separate approved knowledge records so the definitions are not silently merged."
        if any(result.record.get("knowledge_type") in {"FORMULA", "CALCULATION"} for result in results):
            return "The formula shown above is copied from the selected approved knowledge record."
        return ""
