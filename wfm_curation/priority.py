from __future__ import annotations

import re
from typing import Any, Mapping, Sequence

from .guardrails import CRITICAL_ERROR_FLAGS, BROKEN_TOKEN_PATTERNS
from .models import CurationError

# Topic need weights based on knowledge-to-question deficit analysis
TOPIC_NEED_BONUSES: dict[str, float] = {
    "financial-and-commercial-wfm": 20.0,
    "forecasting": 20.0,
    "routing-and-multiskill": 15.0,
    "vacation-and-timeoff": 15.0,
    "real-time-management": 15.0,
    "scheduling-and-employee-convenience": 10.0,
    "staffing-and-training": 10.0,
    "governance-reporting-and-audit": 10.0,
    "operational-data-and-tools": 10.0,
    "workload-and-contact-metrics": 0.0,
    "capacity-planning": 0.0,
    "wfm-foundations": 0.0,
}

AUTHORITY_BONUSES: dict[str, float] = {
    "GLOBAL_STANDARD": 25.0,
    "STATUTORY": 20.0,
    "OPERATIONAL_SPEC": 15.0,
    "SECONDARY": 0.0,
}

NON_KNOWLEDGE_PATTERNS = [
    re.compile(r"next\.js", re.IGNORECASE),
    re.compile(r"tailwind", re.IGNORECASE),
    re.compile(r"gumroad", re.IGNORECASE),
    re.compile(r"in my (next\.js|react|typescript) app", re.IGNORECASE),
    re.compile(r"stripe checkout", re.IGNORECASE),
]


class CurationPriorityEngine:
    """Deterministic, explainable prioritization engine for knowledge curation."""

    @classmethod
    def score_record(cls, record: Mapping[str, Any]) -> dict[str, Any]:
        """Compute explainable priority score, tier, and queue state for a record.

        Formula:
            Score = Base (50)
                  + Authority Bonus (+0 to +25)
                  + Topic Need Bonus (+0 to +20)
                  + Completeness & Length Bonus (-25 to +15)
                  - Quality Flags Penalty (-15 to -70)
                  - Fragment / Junk Penalty (-50 to -60)
                  Clamped to [-100.0, 100.0]
        """
        score = 50.0
        reasons: list[str] = []

        # 1. Authority Bonus
        auth = str(record.get("authority_class") or "").upper()
        auth_bonus = AUTHORITY_BONUSES.get(auth, -10.0 if auth else 0.0)
        score += auth_bonus
        if auth_bonus > 0:
            reasons.append(f"+{auth_bonus:.0f} Authority ({auth})")
        elif auth_bonus < 0:
            reasons.append(f"{auth_bonus:.0f} Unverified Authority ({auth or 'None'})")

        # 2. Topic Need Bonus
        topic = str(record.get("primary_topic") or "").lower().strip()
        topic_bonus = TOPIC_NEED_BONUSES.get(topic, 0.0)
        score += topic_bonus
        if topic_bonus > 0:
            reasons.append(f"+{topic_bonus:.0f} Topic Need ({topic})")

        # 3. Content Completeness & Length Bonus
        raw_content = (
            str(record.get("normalized_content") or "")
            or str(record.get("original_content") or "")
            or str(record.get("statement") or "")
        ).strip()
        content_len = len(raw_content)

        completeness_bonus = 0.0
        if content_len >= 150:
            completeness_bonus += 10.0
        elif content_len >= 50:
            completeness_bonus += 5.0
        elif content_len < 25:
            completeness_bonus -= 25.0

        # Check for locator detail completeness
        refs = record.get("source_references") or []
        has_locator = any(
            (ref.get("locator") or {}).get("line_start") is not None
            or (ref.get("locator") or {}).get("section_path") is not None
            for ref in refs
        )
        if has_locator:
            completeness_bonus += 5.0

        score += completeness_bonus
        if completeness_bonus != 0.0:
            sign = "+" if completeness_bonus > 0 else ""
            reasons.append(f"{sign}{completeness_bonus:.0f} Length/Completeness ({content_len} chars)")

        # 4. Source Quality Flags Penalty
        flags = list(record.get("source_quality_flags") or []) + list(record.get("flags") or [])
        flags_penalty = 0.0
        has_critical_flag = False

        for flag in flags:
            flag_str = str(flag).upper()
            if any(crit in flag_str for crit in CRITICAL_ERROR_FLAGS):
                flags_penalty -= 70.0
                has_critical_flag = True
                reasons.append(f"-70 Critical Flag ({flag})")
            elif "EXTERNAL_REFERENCE" in flag_str:
                flags_penalty -= 35.0
                reasons.append(f"-35 External Ref Flag ({flag})")
            else:
                flags_penalty -= 15.0
                reasons.append(f"-15 Quality Flag ({flag})")

        score += flags_penalty

        # 5. Fragment & Broken Token Penalty
        fragment_penalty = 0.0
        is_math = "=" in raw_content and any(op in raw_content for op in "+-*/^()")
        if content_len < 15 and not is_math:
            fragment_penalty -= 60.0
            reasons.append(f"-60 Fragment/TOC Numbering ({content_len} chars)")

        has_broken_token = False
        for pattern, desc in BROKEN_TOKEN_PATTERNS:
            if pattern.search(raw_content):
                fragment_penalty -= 60.0
                has_broken_token = True
                reasons.append(f"-60 Broken Formula Token: {desc}")
                break

        # Check for SaaS developer prompts / marketing spam
        is_dev_prompt = any(pat.search(raw_content) for pat in NON_KNOWLEDGE_PATTERNS)
        if is_dev_prompt:
            fragment_penalty -= 50.0
            reasons.append("-50 Non-Knowledge / Dev Prompt / Marketing Text")

        score += fragment_penalty

        # Clamp score to [-100.0, 100.0]
        final_score = max(-100.0, min(100.0, round(score, 1)))

        # Determine Priority Tier
        if final_score >= 75.0:
            tier = "TIER_1"
        elif final_score >= 50.0:
            tier = "TIER_2"
        elif final_score >= 25.0:
            tier = "TIER_3"
        elif final_score >= 0.0:
            tier = "TIER_4"
        else:
            tier = "TIER_5"

        # Determine Queue State
        if (
            final_score >= 50.0
            and not has_critical_flag
            and not has_broken_token
            and not is_dev_prompt
            and content_len >= 25
        ):
            queue_state = "READY_FOR_REVIEW"
        elif (
            final_score < 10.0
            or has_critical_flag
            or has_broken_token
            or is_dev_prompt
            or (content_len < 15 and not is_math)
        ):
            queue_state = "CANDIDATE_FOR_REJECTION"
        else:
            queue_state = "BLOCKED_NEEDS_CLEANUP"

        return {
            "score": final_score,
            "tier": tier,
            "queue_state": queue_state,
            "signals": {
                "authority_class": auth,
                "authority_bonus": auth_bonus,
                "topic_need_bonus": topic_bonus,
                "completeness_bonus": completeness_bonus,
                "flags_penalty": flags_penalty,
                "fragment_penalty": fragment_penalty,
                "reasons": reasons,
            },
        }

    @classmethod
    def get_queue(
        cls,
        records: Sequence[dict[str, Any]],
        filters: Mapping[str, Any] | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict[str, Any]:
        """Rank records into a prioritized curation queue with optional filtering."""
        filters = filters or {}
        target_tier = str(filters.get("tier") or "").strip().upper() or None
        target_state = str(filters.get("state") or filters.get("queue_state") or "").strip().upper() or None
        target_topic = str(filters.get("topic") or "").strip().lower() or None
        target_source = str(filters.get("source") or filters.get("source_file") or "").strip().lower() or None
        target_status = str(filters.get("status") or "DRAFT").strip().upper()
        if target_status == "ALL":
            target_status = None

        tier_counts: dict[str, int] = {f"TIER_{i}": 0 for i in range(1, 6)}
        state_counts: dict[str, int] = {
            "READY_FOR_REVIEW": 0,
            "BLOCKED_NEEDS_CLEANUP": 0,
            "CANDIDATE_FOR_REJECTION": 0,
        }

        scored_items: list[tuple[float, dict[str, Any], dict[str, Any]]] = []

        for record in records:
            status = str(record.get("approval_status") or record.get("lifecycle_status") or "DRAFT").upper()
            if status in {"NOT_STARTED", "EXTRACTED", "INGESTED"}:
                status = "DRAFT"
            if target_status and status != target_status:
                continue

            score_info = cls.score_record(record)
            tier = score_info["tier"]
            state = score_info["queue_state"]

            tier_counts[tier] = tier_counts.get(tier, 0) + 1
            state_counts[state] = state_counts.get(state, 0) + 1

            if target_tier and tier != target_tier:
                continue
            if target_state and state != target_state:
                continue
            if target_topic and str(record.get("primary_topic") or "").lower() != target_topic:
                continue
            if target_source:
                record_sources = [
                    str(ref.get("source_file", "")).lower()
                    for ref in record.get("source_references", [])
                ]
                if not any(target_source in src for src in record_sources):
                    continue

            scored_items.append((score_info["score"], record, score_info))

        # Sort descending by priority score
        scored_items.sort(key=lambda item: item[0], reverse=True)

        total_matched = len(scored_items)
        paged_items = scored_items[offset : offset + limit]

        formatted_items: list[dict[str, Any]] = []
        for score, rec, score_info in paged_items:
            content = str(rec.get("normalized_content") or rec.get("original_content") or "")
            preview = content[:200] + "..." if len(content) > 200 else content
            formatted_items.append({
                "knowledge_version_id": rec.get("knowledge_version_id"),
                "canonical_key": rec.get("canonical_key"),
                "title": rec.get("title"),
                "primary_topic": rec.get("primary_topic"),
                "knowledge_type": rec.get("knowledge_type"),
                "authority_class": rec.get("authority_class"),
                "score": score_info["score"],
                "tier": score_info["tier"],
                "queue_state": score_info["queue_state"],
                "content_preview": preview,
                "signals": score_info["signals"],
                "source_references": rec.get("source_references", []),
            })

        return {
            "total": total_matched,
            "limit": limit,
            "offset": offset,
            "tier_counts": tier_counts,
            "queue_state_counts": state_counts,
            "items": formatted_items,
        }
