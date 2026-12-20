from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from wfm_ingestion.utils import canonical_text

from .guardrails import check_approval_guardrails_or_raise, validate_approval_guardrails
from .priority import CurationPriorityEngine
from .duplicates import DuplicateDetectionEngine
from .models import (
    KNOWLEDGE_STATUSES,
    CurationAuditEntry,
    CurationError,
    CurationFilter,
    validate_status,
    validate_transition,
)
from .store import KnowledgeCurationStore


class KnowledgeCurationService:
    """Service boundary for managing knowledge approval, review lifecycle, and audit history."""

    def __init__(
        self,
        records: list[dict[str, Any]],
        store: KnowledgeCurationStore,
    ):
        self.records = records
        self.store = store
        self.by_version: dict[str, dict[str, Any]] = {}
        # Apply any previously stored curation decisions upon initialization
        self.records = self.store.apply_to_records(self.records)
        # Rebuild lookup from the curated records
        self._rebuild_lookup()

    def _rebuild_lookup(self) -> None:
        self.by_version = {
            str(record.get("knowledge_version_id", "")): record
            for record in self.records
            if record.get("knowledge_version_id")
        }
        self.dup_engine = DuplicateDetectionEngine(self.records)

    def _get_record_status(self, record: Mapping[str, Any]) -> str:
        status = str(record.get("approval_status") or record.get("lifecycle_status") or "DRAFT").upper()
        if status in {"NOT_STARTED", "EXTRACTED", "INGESTED"}:
            return "DRAFT"
        if status in {"APPROVED_WITH_SCOPE"}:
            return "APPROVED"
        return status if status in KNOWLEDGE_STATUSES else "DRAFT"

    def list_records(self, filters: CurationFilter | Mapping[str, Any] | None = None) -> dict[str, Any]:
        """Search and filter knowledge records for curation."""
        if not isinstance(filters, CurationFilter):
            filter_obj = CurationFilter.from_dict(filters or {})
        else:
            filter_obj = filters

        q_terms = [t for t in (filter_obj.query or "").casefold().split() if t]
        matched: list[dict[str, Any]] = []

        for record in self.records:
            status = self._get_record_status(record)

            if filter_obj.status and status != filter_obj.status:
                continue

            if filter_obj.domain and str(record.get("domain", "")).upper() != filter_obj.domain:
                continue

            if filter_obj.topic:
                rec_topic = canonical_text(str(record.get("topic") or record.get("primary_topic", "")))
                if rec_topic != canonical_text(filter_obj.topic):
                    continue

            if filter_obj.knowledge_type and str(record.get("knowledge_type", "")).upper() != filter_obj.knowledge_type:
                continue

            if filter_obj.authority_class and str(record.get("authority_class", "")).upper() != filter_obj.authority_class:
                continue

            record_sources = [
                str(ref.get("source_file", ""))
                for ref in record.get("source_references", [])
                if ref.get("source_file")
            ]

            if filter_obj.source_file and not any(
                canonical_text(filter_obj.source_file) in canonical_text(src)
                for src in record_sources
            ):
                continue

            flags = record.get("source_quality_flags", [])
            if filter_obj.exclude_quality_flags and flags:
                continue

            if q_terms:
                searchable = canonical_text(
                    " ".join(
                        (
                            str(record.get("display_title", "")),
                            str(record.get("title", "")),
                            str(record.get("summary", "")),
                            str(record.get("domain_name", "")),
                            str(record.get("domain", "")),
                            str(record.get("topic_name", "")),
                            str(record.get("topic", "")),
                            str(record.get("primary_topic", "")),
                            str(record.get("canonical_key", "")),
                            str(record.get("normalized_content", ""))[:1000],
                            " ".join(record_sources),
                        )
                    )
                )
                if not all(term in searchable for term in q_terms):
                    continue

            matched.append(record)

        total = len(matched)
        start = (filter_obj.page - 1) * filter_obj.page_size
        end = start + filter_obj.page_size
        paged_records = matched[start:end]

        formatted_items = [self._format_summary(r) for r in paged_records]
        total_pages = (total + filter_obj.page_size - 1) // filter_obj.page_size if total > 0 else 1

        return {
            "total": total,
            "page": filter_obj.page,
            "page_size": filter_obj.page_size,
            "total_pages": total_pages,
            "items": formatted_items,
        }

    def _format_summary(self, record: Mapping[str, Any]) -> dict[str, Any]:
        provenance = []
        for ref in record.get("source_references", []):
            locator = ref.get("locator") or {}
            provenance.append({
                "source_file": ref.get("source_file", "Unknown"),
                "source_type": ref.get("source_type", "UNKNOWN"),
                "sheet_name": locator.get("sheet_name"),
                "range_reference": locator.get("range_reference"),
                "cell_reference": locator.get("cell_reference"),
                "row_number": locator.get("row_number"),
                "section_path": locator.get("section_path"),
                "line_start": locator.get("line_start"),
                "line_end": locator.get("line_end"),
            })

        content_preview = str(record.get("normalized_content") or record.get("original_content") or "")
        if len(content_preview) > 300:
            content_preview = content_preview[:297] + "..."

        status = self._get_record_status(record)
        display_title = record.get("display_title") or record.get("title") or "Institutional Standard"
        summary = record.get("summary") or (content_preview[:200] if content_preview else "Institutional WFM standard.")
        domain = record.get("domain") or "DOM_FOUNDATIONS"
        domain_name = record.get("domain_name") or "WFM Foundations & Strategy"
        topic = record.get("topic") or record.get("primary_topic") or "core-terminology-and-metrics"
        topic_name = record.get("topic_name") or topic.replace("-", " ").title()
        ktype = record.get("knowledge_type") or "CONCEPT"

        return {
            "knowledge_version_id": record.get("knowledge_version_id"),
            "knowledge_item_id": record.get("knowledge_item_id"),
            "canonical_key": record.get("canonical_key"),
            "knowledge_type": ktype,
            "title": display_title,
            "display_title": display_title,
            "original_title": record.get("title"),
            "summary": summary,
            "domain": domain,
            "domain_name": domain_name,
            "topic": topic,
            "topic_name": topic_name,
            "subtopic": record.get("subtopic"),
            "primary_topic": topic,
            "authority_class": record.get("authority_class"),
            "sensitivity": record.get("sensitivity"),
            "status": status,
            "lifecycle_status": status,
            "approval_status": status,
            "content_preview": summary,
            "quality_flags": record.get("source_quality_flags", []),
            "provenance": provenance,
            "tags": record.get("display_tags") or record.get("tags", []),
            "related_calculators": record.get("related_calculators", []),
            "reviewed_by": record.get("reviewed_by"),
            "review_timestamp": record.get("review_timestamp"),
            "review_comment": record.get("review_comment"),
        }

    def get_record(self, knowledge_version_id: str) -> dict[str, Any] | None:
        """Inspect a single knowledge record with full provenance, claims, and audit trail."""
        record = self.by_version.get(knowledge_version_id)
        if record is None:
            return None

        curation = self.store.get_curation(knowledge_version_id)
        audit_trail = self.store.get_audit_log(knowledge_version_id)

        provenance = []
        for ref in record.get("source_references", []):
            locator = ref.get("locator") or {}
            provenance.append({
                "source_document_id": ref.get("source_document_id"),
                "source_revision_id": ref.get("source_revision_id"),
                "source_location_id": ref.get("source_location_id"),
                "source_file": ref.get("source_file", "Unknown"),
                "source_type": ref.get("source_type", "UNKNOWN"),
                "sheet_name": locator.get("sheet_name"),
                "range_reference": locator.get("range_reference"),
                "cell_reference": locator.get("cell_reference"),
                "row_number": locator.get("row_number"),
                "section_path": locator.get("section_path"),
                "line_start": locator.get("line_start"),
                "line_end": locator.get("line_end"),
            })

        priority_info = CurationPriorityEngine.score_record(record)
        duplicates = self.dup_engine.find_duplicates(record)
        is_valid_for_approval, guardrail_violations = validate_approval_guardrails(record)

        display_title = record.get("display_title") or record.get("title") or "Institutional Standard"
        summary = record.get("summary") or (str(record.get("normalized_content") or "")[:200])
        domain = record.get("domain") or "DOM_FOUNDATIONS"
        domain_name = record.get("domain_name") or "WFM Foundations & Strategy"
        topic = record.get("topic") or record.get("primary_topic") or "core-terminology-and-metrics"
        topic_name = record.get("topic_name") or topic.replace("-", " ").title()
        ktype = record.get("knowledge_type") or "CONCEPT"

        # Look up semantic relationships if available
        related_records = []
        try:
            db_path = getattr(self.store, "path", Path("ask_wfm.sqlite3"))
            import sqlite3
            with sqlite3.connect(db_path) as conn:
                cur = conn.cursor()
                cur.execute("""
                    SELECT r.target_version_id, r.relationship_type, c.display_title, c.knowledge_type, c.topic_name, c.domain_name, c.summary
                    FROM knowledge_relationships r
                    JOIN knowledge_taxonomy_classifications c ON r.target_version_id = c.knowledge_version_id
                    WHERE r.source_version_id = ?
                    LIMIT 8
                """, (knowledge_version_id,))
                for row in cur.fetchall():
                    related_records.append({
                        "knowledge_version_id": row[0],
                        "relationship_type": row[1],
                        "title": row[2],
                        "knowledge_type": row[3],
                        "topic_name": row[4],
                        "domain_name": row[5],
                        "excerpt": row[6] or "",
                    })
        except Exception:
            pass

        return {
            "knowledge_version_id": record.get("knowledge_version_id"),
            "knowledge_item_id": record.get("knowledge_item_id"),
            "canonical_key": record.get("canonical_key"),
            "knowledge_type": ktype,
            "title": display_title,
            "display_title": display_title,
            "original_title": record.get("title"),
            "summary": summary,
            "domain": domain,
            "domain_name": domain_name,
            "topic": topic,
            "topic_name": topic_name,
            "subtopic": record.get("subtopic"),
            "version_label": record.get("version_label"),
            "primary_topic": topic,
            "category": record.get("category"),
            "tags": record.get("display_tags") or record.get("tags", []),
            "display_tags": record.get("display_tags") or record.get("tags", []),
            "related_calculators": record.get("related_calculators", []),
            "related_records": related_records,
            "classification_confidence": record.get("classification_confidence", 1.0),
            "classification_rationale": record.get("classification_rationale"),
            "authority_class": record.get("authority_class"),
            "sensitivity": record.get("sensitivity"),
            "scope": record.get("scope"),
            "status": self._get_record_status(record),
            "lifecycle_status": self._get_record_status(record),
            "approval_status": self._get_record_status(record),
            "original_content": record.get("original_content"),
            "normalized_content": record.get("normalized_content"),
            "content_metadata": record.get("content"),
            "claims": record.get("claims", []),
            "source_quality_flags": record.get("source_quality_flags", []),
            "provenance": provenance,
            "source_references": record.get("source_references", []),
            "curation_record": curation,
            "audit_trail": audit_trail,
            "curation_priority": priority_info,
            "duplicate_suggestions": duplicates,
            "guardrail_status": {
                "eligible_for_approval": is_valid_for_approval,
                "violations": guardrail_violations,
            },
        }

    def get_approved_taxonomy_tree(self) -> dict[str, Any]:
        """Construct hierarchical taxonomy navigation tree for approved records."""
        from collections import defaultdict, Counter
        domain_topics = defaultdict(lambda: defaultdict(int))
        ktype_counts = Counter()
        total_approved = 0

        for r in self.records:
            if self._get_record_status(r) != "APPROVED":
                continue
            total_approved += 1
            domain_key = r.get("domain") or "DOM_FOUNDATIONS"
            domain_name = r.get("domain_name") or "WFM Foundations & Strategy"
            topic_key = r.get("topic") or r.get("primary_topic") or "core-terminology-and-metrics"
            topic_name = r.get("topic_name") or topic_key.replace("-", " ").title()
            ktype = r.get("knowledge_type") or "CONCEPT"

            domain_topics[(domain_key, domain_name)][(topic_key, topic_name)] += 1
            ktype_counts[ktype] += 1

        domains_tree = []
        for (d_key, d_name), t_dict in sorted(domain_topics.items(), key=lambda x: -sum(x[1].values())):
            topics_list = []
            for (t_key, t_name), count in sorted(t_dict.items(), key=lambda x: -x[1]):
                topics_list.append({
                    "topic_key": t_key,
                    "topic_name": t_name,
                    "record_count": count,
                })
            domains_tree.append({
                "domain_key": d_key,
                "domain_name": d_name,
                "record_count": sum(t_dict.values()),
                "topics": topics_list,
            })

        return {
            "domains": domains_tree,
            "knowledge_types": [{"type": k, "count": v} for k, v in ktype_counts.most_common()],
            "total_approved": total_approved,
        }

    def _transition_record(
        self,
        knowledge_version_id: str,
        to_status: str,
        action: str,
        actor: str,
        reason: str | None = None,
    ) -> dict[str, Any]:
        actor = str(actor or "").strip()
        if not actor:
            raise CurationError("Actor is required for curation actions.")

        target_status = validate_status(to_status)
        record = self.by_version.get(knowledge_version_id)
        if record is None:
            raise CurationError(f"Knowledge record not found: {knowledge_version_id}")

        current_status = self._get_record_status(record)
        if current_status == target_status:
            return self._format_summary(record)

        validate_transition(current_status, target_status)

        if target_status == "APPROVED":
            check_approval_guardrails_or_raise(record)

        entry = self.store.record_decision(
            knowledge_version_id=knowledge_version_id,
            from_status=current_status,
            to_status=target_status,
            action=action,
            actor=actor,
            reason=reason,
        )

        # Update in-memory record immediately
        record["lifecycle_status"] = target_status
        record["approval_status"] = target_status
        record["reviewed_by"] = actor
        record["review_timestamp"] = entry.created_at
        record["review_comment"] = reason

        return self._format_summary(record)

    def approve(self, knowledge_version_id: str, actor: str, reason: str | None = None, notes: str | None = None) -> dict[str, Any]:
        return self._transition_record(knowledge_version_id, "APPROVED", "APPROVE", actor, notes or reason)

    def reject(self, knowledge_version_id: str, actor: str, reason: str | None = None, notes: str | None = None) -> dict[str, Any]:
        return self._transition_record(knowledge_version_id, "REJECTED", "REJECT", actor, notes or reason)

    def archive(self, knowledge_version_id: str, actor: str, reason: str | None = None, notes: str | None = None) -> dict[str, Any]:
        return self._transition_record(knowledge_version_id, "ARCHIVED", "ARCHIVE", actor, notes or reason)

    def submit_review(self, knowledge_version_id: str, actor: str, reason: str | None = None, notes: str | None = None) -> dict[str, Any]:
        return self._transition_record(knowledge_version_id, "IN_REVIEW", "SUBMIT_REVIEW", actor, notes or reason)

    def reset_draft(self, knowledge_version_id: str, actor: str, reason: str | None = None, notes: str | None = None) -> dict[str, Any]:
        return self._transition_record(knowledge_version_id, "DRAFT", "RESET_DRAFT", actor, notes or reason)

    def preview_bulk_approve(self, filters: CurationFilter | Mapping[str, Any]) -> dict[str, Any]:
        """Preview records that match the given criteria for bulk approval without changing them."""
        filter_obj = filters if isinstance(filters, CurationFilter) else CurationFilter.from_dict(filters)

        # Safety: Do not permit blind unbounded mass approval without at least one criterion
        has_criteria = bool(
            filter_obj.source_file
            or filter_obj.topic
            or filter_obj.knowledge_type
            or filter_obj.authority_class
            or filter_obj.query
        )
        if not has_criteria:
            raise CurationError(
                "Bulk approval requires at least one explicit filter criterion (source_file, topic, knowledge_type, authority, or query)."
            )

        matching = []
        status_counts: Counter[str] = Counter()
        quality_flags_count = 0

        for record in self.records:
            current_status = self._get_record_status(record)
            if current_status == "APPROVED":
                continue  # Already approved

            if filter_obj.topic and canonical_text(str(record.get("primary_topic", ""))) != canonical_text(filter_obj.topic):
                continue

            if filter_obj.knowledge_type and str(record.get("knowledge_type", "")).upper() != filter_obj.knowledge_type:
                continue

            if filter_obj.authority_class and str(record.get("authority_class", "")).upper() != filter_obj.authority_class:
                continue

            record_sources = [
                str(ref.get("source_file", ""))
                for ref in record.get("source_references", [])
                if ref.get("source_file")
            ]

            if filter_obj.source_file and not any(
                canonical_text(filter_obj.source_file) in canonical_text(src)
                for src in record_sources
            ):
                continue

            flags = record.get("source_quality_flags", [])
            if flags:
                quality_flags_count += 1
                if filter_obj.exclude_quality_flags:
                    continue

            status_counts[current_status] += 1
            matching.append(record)

        sample = [self._format_summary(r) for r in matching[:10]]
        return {
            "eligible_count": len(matching),
            "match_count": len(matching),
            "status_distribution": dict(status_counts),
            "records_with_quality_flags": quality_flags_count,
            "sample_records": sample,
            "sample": sample,
            "filters_applied": {
                "source_file": filter_obj.source_file,
                "topic": filter_obj.topic,
                "knowledge_type": filter_obj.knowledge_type,
                "authority_class": filter_obj.authority_class,
                "exclude_quality_flags": filter_obj.exclude_quality_flags,
            },
        }

    def bulk_approve(
        self,
        filters: CurationFilter | Mapping[str, Any],
        actor: str = "",
        reason: str | None = None,
        confirmed: bool = False,
        confirm: bool | None = None,
        notes: str | None = None,
    ) -> dict[str, Any]:
        """Safely bulk approve records matching explicit criteria with mandatory confirmation."""
        if isinstance(filters, Mapping):
            actor = actor or filters.get("actor", "")
            reason = reason or notes or filters.get("notes") or filters.get("reason")
            if confirm is None and "confirm" in filters:
                confirm = bool(filters.get("confirm"))
            elif confirm is None and "confirmed" in filters:
                confirm = bool(filters.get("confirmed"))

        if confirm is not None:
            confirmed = confirm

        actor = str(actor or "").strip()
        if not actor:
            raise CurationError("Actor is required for bulk approval.")
        if not confirmed:
            raise CurationError("Bulk approval requires explicit confirmation (confirm=True / confirmed=True).")

        filter_obj = filters if isinstance(filters, CurationFilter) else CurationFilter.from_dict(filters)
        preview = self.preview_bulk_approve(filter_obj)
        eligible_count = preview["eligible_count"]

        if eligible_count == 0:
            return {"approved_count": 0, "message": "No unapproved records matched the criteria."}

        transitions: list[tuple[str, str | None, str]] = []
        matching_records: list[dict[str, Any]] = []

        for record in self.records:
            current_status = self._get_record_status(record)
            if current_status == "APPROVED":
                continue

            if filter_obj.topic and canonical_text(str(record.get("primary_topic", ""))) != canonical_text(filter_obj.topic):
                continue

            if filter_obj.knowledge_type and str(record.get("knowledge_type", "")).upper() != filter_obj.knowledge_type:
                continue

            if filter_obj.authority_class and str(record.get("authority_class", "")).upper() != filter_obj.authority_class:
                continue

            record_sources = [
                str(ref.get("source_file", ""))
                for ref in record.get("source_references", [])
                if ref.get("source_file")
            ]

            if filter_obj.source_file and not any(
                canonical_text(filter_obj.source_file) in canonical_text(src)
                for src in record_sources
            ):
                continue

            flags = record.get("source_quality_flags", [])
            if filter_obj.exclude_quality_flags and flags:
                continue

            v_id = str(record.get("knowledge_version_id"))
            is_valid, _ = validate_approval_guardrails(record)
            if not is_valid:
                continue
            transitions.append((v_id, current_status, "APPROVED"))
            matching_records.append(record)

        # Record in SQLite store
        entries = self.store.record_bulk_decisions(
            transitions=transitions,
            action="BULK_APPROVE",
            actor=actor,
            reason=reason or f"Bulk approved via filters: source={filter_obj.source_file}, topic={filter_obj.topic}",
        )

        now = entries[0].created_at if entries else ""
        for record in matching_records:
            record["lifecycle_status"] = "APPROVED"
            record["approval_status"] = "APPROVED"
            record["reviewed_by"] = actor
            record["review_timestamp"] = now
            record["review_comment"] = reason

        return {
            "approved_count": len(matching_records),
            "actor": actor,
            "reason": reason,
            "filters": preview["filters_applied"],
        }

    def seed_foundational_wfm(
        self,
        actor: str = "system_bootstrap",
        confirmed: bool = False,
        confirm: bool | None = None,
        notes: str | None = None,
        reason: str | None = None,
    ) -> dict[str, Any]:
        """Deterministically approve the verified foundational WFM global standard subset.

        Safety criteria:
        - Source: wfm-reference-24.md (the released 108-page WFM procedure document)
        - Authority: GLOBAL_STANDARD
        - Sensitivity: NORMAL_USER
        - Source quality flags: empty (0 cached formula errors, 0 external references, 0 parser warnings)
        - Knowledge types: DEFINITION, FORMULA, PROCEDURE, CONCEPT, WORKED_EXAMPLE
        """
        if confirm is not None:
            confirmed = confirm

        if not confirmed:
            raise CurationError("Bootstrap seeding requires explicit confirmation (confirmed=True).")

        audit_reason = notes or reason or "Foundational WFM Global Standards bootstrap seeding (v24.0.0 reference)"
        transitions = []
        matching = []
        skipped_flags = 0

        for record in self.records:
            current_status = self._get_record_status(record)
            if current_status == "APPROVED":
                continue

            if record.get("source_quality_flags"):
                skipped_flags += 1
                continue

            sources = [str(r.get("source_file", "")) for r in record.get("source_references", [])]
            if not any("wfm-reference" in s for s in sources):
                continue

            if str(record.get("authority_class", "")).upper() != "GLOBAL_STANDARD":
                continue

            if str(record.get("sensitivity", "")).upper() != "NORMAL_USER":
                continue

            ktype = str(record.get("knowledge_type", "")).upper()
            if ktype not in {"DEFINITION", "FORMULA", "PROCEDURE", "CONCEPT", "WORKED_EXAMPLE"}:
                continue

            v_id = str(record.get("knowledge_version_id"))
            transitions.append((v_id, current_status, "APPROVED"))
            matching.append(record)

        if not transitions:
            return {"approved_count": 0, "skipped_due_to_flags": skipped_flags, "message": "All foundational records are already approved."}

        entries = self.store.record_bulk_decisions(
            transitions=transitions,
            action="SEED_BOOTSTRAP",
            actor=actor,
            reason=audit_reason,
        )

        now = entries[0].created_at if entries else ""
        for record in matching:
            record["lifecycle_status"] = "APPROVED"
            record["approval_status"] = "APPROVED"
            record["reviewed_by"] = actor
            record["review_timestamp"] = now
            record["review_comment"] = audit_reason

        return {
            "approved_count": len(matching),
            "skipped_due_to_flags": skipped_flags,
            "actor": actor,
            "source": "wfm-reference-24.md",
            "message": f"Successfully approved {len(matching)} foundational WFM global standards records.",
        }

    approve_record = approve
    reject_record = reject
    archive_record = archive
    submit_for_review = submit_review
    bootstrap_foundational_seed = seed_foundational_wfm

    def get_statistics(self) -> dict[str, Any]:
        """Aggregate knowledge-curation statistics across all loaded records."""
        total = len(self.records)
        status_counts: Counter[str] = Counter()
        topic_counts: Counter[str] = Counter()
        source_counts: Counter[str] = Counter()
        type_counts: Counter[str] = Counter()
        authority_counts: Counter[str] = Counter()

        for record in self.records:
            status = self._get_record_status(record)
            status_counts[status] += 1
            topic_counts[str(record.get("primary_topic", "unknown"))] += 1
            type_counts[str(record.get("knowledge_type", "unknown"))] += 1
            authority_counts[str(record.get("authority_class", "unknown"))] += 1

            for ref in record.get("source_references", []):
                src = ref.get("source_file")
                if src:
                    source_counts[src] += 1

        approved_count = status_counts["APPROVED"]
        approval_pct = round((approved_count * 100.0) / total, 2) if total > 0 else 0.0

        return {
            "total": total,
            "total_records": total,
            "status_counts": {
                "DRAFT": status_counts["DRAFT"],
                "IN_REVIEW": status_counts["IN_REVIEW"],
                "APPROVED": status_counts["APPROVED"],
                "REJECTED": status_counts["REJECTED"],
                "ARCHIVED": status_counts["ARCHIVED"],
            },
            "by_status": {
                "DRAFT": status_counts["DRAFT"],
                "IN_REVIEW": status_counts["IN_REVIEW"],
                "APPROVED": status_counts["APPROVED"],
                "REJECTED": status_counts["REJECTED"],
                "ARCHIVED": status_counts["ARCHIVED"],
            },
            "approval_percentage": approval_pct,
            "records_by_topic": dict(topic_counts.most_common(50)),
            "records_by_source": dict(source_counts.most_common(50)),
            "records_by_type": dict(type_counts.most_common(20)),
            "records_by_authority": dict(authority_counts.most_common(20)),
        }

    def get_audit_trail(self, knowledge_version_id: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        return self.store.get_audit_log(knowledge_version_id, limit)

    def get_curation_queue(
        self,
        filters: Mapping[str, Any] | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict[str, Any]:
        """Retrieve a prioritized work queue ranked by the CurationPriorityEngine."""
        filters = dict(filters or {})
        try:
            limit = max(1, min(int(filters.get("limit", limit)), 500))
        except (ValueError, TypeError):
            limit = 50
        try:
            offset = max(0, int(filters.get("offset", offset)))
        except (ValueError, TypeError):
            offset = 0

        return CurationPriorityEngine.get_queue(
            records=self.records,
            filters=filters,
            limit=limit,
            offset=offset,
        )
