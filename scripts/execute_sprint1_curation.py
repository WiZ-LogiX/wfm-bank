#!/usr/bin/env python3
"""Execute controlled curation of 185 Tier 1 candidates for Sprint 1.

Applies human-in-the-loop decisions:
- 14 APPROVED (substantive operational standards passing all guardrails)
- 15 IN_REVIEW (substantive partial definitions held for editorial consolidation)
- 156 REJECTED (isolated fragments, repeated headers, dev tickets)
Total: 185 candidates (100% accounted for)
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from wfm_curation.cli import load_service
from wfm_curation.guardrails import check_approval_guardrails_or_raise, validate_approval_guardrails

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

# 14 Substantive, verified operational standards passing all guardrails
APPROVED_CANDIDATES = [
    {
        "version_id": "knowledge_version_fe1871c31d4527a7ae6ead2a222dc0b3",
        "title": "Paid Production Hours (PPH) Definition & Financial Controlling Terminology",
        "topic": "financial-and-commercial-wfm",
        "notes": "Approved in Sprint 1: Clarifies PPH as paid portion of present hours (excl. NHT) and documents alignment with Financial Controlling Team.",
    },
    {
        "version_id": "knowledge_version_ebfed9c46b6e9b11a1e724f773c868de",
        "title": "Forecast Horizon (6-Month Minimum) and Schedule Locking Procedure",
        "topic": "scheduling-and-employee-convenience",
        "notes": "Approved in Sprint 1: Mandatory 6-month forecast horizon standard, WFM team simulation fallbacks, and schedule lock baselining.",
    },
    {
        "version_id": "knowledge_version_ad42c28e9f3bcbb53a28890e7b8c150e",
        "title": "Global WFM Deliverables Governance & Regional Harmonization Standard",
        "topic": "wfm-foundations",
        "notes": "Approved in Sprint 1: Client deliverable scoping and mandatory regional harmonization governance for global client accounts.",
    },
    {
        "version_id": "knowledge_version_b0fbd28f960d81fe99875b6a9b5e3b5f",
        "title": "Billable Non-Handled Transactions & Multi-Transaction Case Definition",
        "topic": "workload-and-contact-metrics",
        "notes": "Approved in Sprint 1: Defines minimum guarantee billing rules for non-handled transactions and multi-transaction case aggregation.",
    },
    {
        "version_id": "knowledge_version_75cbc4cb6fd844a09396d99eb866cba2",
        "title": "Billable Sales and Promise-to-Pay Collections Billing Rules",
        "topic": "workload-and-contact-metrics",
        "notes": "Approved in Sprint 1: Commercial standard governing billable sales transactions and collections remuneration per promise-to-pay.",
    },
    {
        "version_id": "knowledge_version_f0af5a8db7c55a58eeb5d602bd1b7859",
        "title": "Non-Billable Hours Reduction Mechanism for Gross Margin Expansion",
        "topic": "financial-and-commercial-wfm",
        "notes": "Approved in Sprint 1: Core financial lever for GM expansion through non-billable hour reduction while preserving baseline revenue.",
    },
    {
        "version_id": "knowledge_version_747d0f1dba881bb7e82c386a1cf4b65c",
        "title": "Conversion of Non-Billable to Billable Hours for GM Growth",
        "topic": "financial-and-commercial-wfm",
        "notes": "Approved in Sprint 1: Revenue and gross margin growth mechanism via conversion of idle/non-billable hours to billable delivery.",
    },
    {
        "version_id": "knowledge_version_9b2bea73555ef6852d0f997b1fcffb82",
        "title": "Real-Time Management Mission: Intraday Objective Consistency",
        "topic": "real-time-management",
        "notes": "Approved in Sprint 1: Primary mission of RTM to safeguard SLA/KPI consistency against intraday demand and availability variance.",
    },
    {
        "version_id": "knowledge_version_d9e5728fbaf3dbf45dc7f133d7fc5547",
        "title": "Short-Term Plan Critical Moments Daily Analysis Procedure",
        "topic": "real-time-management",
        "notes": "Approved in Sprint 1: Daily operational standard requiring interval-level short-term plan analysis to flag critical operational risks.",
    },
    {
        "version_id": "knowledge_version_13068c78b9baf779614d65d8ce6f776c",
        "title": "Multi-Site and Cross-Country Geographic Project Footprint Assessment",
        "topic": "wfm-foundations",
        "notes": "Approved in Sprint 1: Baseline WFM assessment procedure evaluating site dispersion, multi-site, and cross-border project architectures.",
    },
    {
        "version_id": "knowledge_version_934abf4213d272c61044530380bad804",
        "title": "Unpaid vs. Paid Present Hours Accounting Distinction",
        "topic": "wfm-foundations",
        "notes": "Approved in Sprint 1: Foundational distinction between paid present time and unpaid present intervals (unpaid breaks/personal time).",
    },
    {
        "version_id": "knowledge_version_3c9077c3a17924b9345bca32aed3def5",
        "title": "Avoiding Scheduling During Premium Salary Rate Intervals",
        "topic": "scheduling-and-employee-convenience",
        "notes": "Approved in Sprint 1: Cost-efficiency scheduling principle minimizing agent roster placement on premium rate intervals unless required.",
    },
    {
        "version_id": "knowledge_version_ed6ef39d1741772e708bd82b7da77f43",
        "title": "Fair Shift Distribution Standard Across Agent Rosters",
        "topic": "scheduling-and-employee-convenience",
        "notes": "Approved in Sprint 1: Employee fairness standard mandating equitable distribution of morning, evening, night, and weekend shifts.",
    },
    {
        "version_id": "knowledge_version_c6616e5cc3e067c6272eb2d9b01bb3aa",
        "title": "Peak Season Work-at-Home Allowance Expansion for Facility Constraints",
        "topic": "capacity-planning",
        "notes": "Approved in Sprint 1: Capacity planning strategy utilizing Cloud Campus / WAH elasticity to absorb peak volume during seat shortages.",
    },
]

# 15 Substantive partial definitions held in IN_REVIEW for editorial consolidation
IN_REVIEW_CANDIDATES = [
    {
        "version_id": "knowledge_version_aa96171225176e9f0558e519891eb2d5",
        "title": "Customer Experts Satisfaction and Shift Preference Optimization",
        "reason": "Held in IN_REVIEW: Substantive scheduling objective regarding agent preferences and consecutive days; needs consolidation with scheduling policy section.",
    },
    {
        "version_id": "knowledge_version_1c388b889adbd998f7044de58b72a432",
        "title": "Sum of Handling and Available Time Definition",
        "reason": "Held in IN_REVIEW: Core component of occupancy/workload definition; needs consolidation with complete occupancy formula record.",
    },
    {
        "version_id": "knowledge_version_893e4e05c5360c844052e04cc0085f01",
        "title": "Remaining Present Time Difference Calculation",
        "reason": "Held in IN_REVIEW: Operational calculation clause for hourly status derivation; needs consolidation with full hourly breakdown model.",
    },
    {
        "version_id": "knowledge_version_3783f9ebd25ff0014873d878a6e67a54",
        "title": "Emergency Temporary Work-at-Home Definition",
        "reason": "Held in IN_REVIEW: Business continuity clause for incident-triggered WAH; needs consolidation with BCP standards.",
    },
    {
        "version_id": "knowledge_version_fdbccd691a4c97de409d015eefcdf57a",
        "title": "Hourly Breakdown Model Section Overview",
        "reason": "Held in IN_REVIEW: Introductory section heading referencing detailed table; needs consolidation with full table data.",
    },
    {
        "version_id": "knowledge_version_4351e8bb54e2ae5de78d3095a07417ef",
        "title": "OEI Toolkit and Jedox Web Application Overview",
        "reason": "Held in IN_REVIEW: Partial tooling overview; needs consolidation with enterprise OEI governance manual.",
    },
    {
        "version_id": "knowledge_version_c60cc9c14eb88503983fb86a139baf6b",
        "title": "Multi-Channel Concurrency Handling Rate Definition",
        "reason": "Held in IN_REVIEW: Chat/messaging concurrency rate definition clause; needs consolidation with multi-skill routing section.",
    },
    {
        "version_id": "knowledge_version_3be851ade5c05ea0bdc988c047ddb45e",
        "title": "Intraday Plan Re-Forecasting and Re-Updating Cadence",
        "reason": "Held in IN_REVIEW: Procedural cadence note; needs consolidation with standard RTM intra-day playbook.",
    },
    {
        "version_id": "knowledge_version_300e8c19d0fea961b3883d05b18ddef2",
        "title": "Schedule Adherence Infraction Taxonomy and Adjustments",
        "reason": "Held in IN_REVIEW: Adherence infraction categorization list; needs consolidation with master adherence governance record.",
    },
    {
        "version_id": "knowledge_version_845509c0b573c5d3d9586629922a4fc2",
        "title": "Personal Leave Reasons and Exceptions Taxonomy",
        "reason": "Held in IN_REVIEW: Partial leave taxonomy item; needs consolidation with planned vs unplanned shrinkage standards.",
    },
    {
        "version_id": "knowledge_version_79e6744370ab36ec025be76fb3351342",
        "title": "Training Class Batch Sizing Constraints Alignment",
        "reason": "Held in IN_REVIEW: Trainer batch constraint rule; needs consolidation with hiring and onboarding capacity waterfall.",
    },
    {
        "version_id": "knowledge_version_7939ecea2eae95ebce9c43257c2fdfe7",
        "title": "Customer Expert Role Terminology & Synonyms",
        "reason": "Held in IN_REVIEW: Definition of Customer Expert (agent/CSR synonym); needs consolidation with global terminology lexicon.",
    },
    {
        "version_id": "knowledge_version_67d8a6f01e9663b81a1edf7d4e6d917b",
        "title": "Subject Matter Expert (SME) Role Definition Clause",
        "reason": "Held in IN_REVIEW: Definition of domain expert lacking headword in body; needs editorial title/headword prepending.",
    },
    {
        "version_id": "knowledge_version_977ee34b9d8399db0f5f6e3fbf65f272",
        "title": "Adherence Measurement Thresholds & Units",
        "reason": "Held in IN_REVIEW: Measurement units clause (hours, %, events, 5-min grace); needs consolidation with full adherence policy.",
    },
    {
        "version_id": "knowledge_version_1e86eece80e8b563dad6a9a6c344bfbe",
        "title": "Planned Unpaid Time Off and Medical Leave Category",
        "reason": "Held in IN_REVIEW: Unpaid time off category fragment; needs consolidation with master shrinkage category catalog.",
    },
]


def run_curation() -> dict[str, Any]:
    knowledge_path = "actual_ingestion_output/knowledge_records.json"
    db_path = "ask_wfm.sqlite3"

    logger.info("Initializing KnowledgeCurationService...")
    service = load_service(knowledge_path, db_path)

    baseline_stats = service.get_statistics()
    logger.info("Baseline stats: %s", baseline_stats["status_counts"])

    audit_data = json.load(open("scratch/tier1_candidates_audit.json"))
    all_tier1_ids = {r["version_id"] for r in audit_data}
    assert len(all_tier1_ids) == 185, f"Expected 185 Tier 1 candidates, got {len(all_tier1_ids)}"

    approved_map = {item["version_id"]: item for item in APPROVED_CANDIDATES}
    in_review_map = {item["version_id"]: item for item in IN_REVIEW_CANDIDATES}

    assert len(approved_map) == 14
    assert len(in_review_map) == 15
    rejected_ids = [vid for vid in all_tier1_ids if vid not in approved_map and vid not in in_review_map]
    assert len(rejected_ids) == 156

    actor = "curator_human"

    # Step 1: Process Approvals (14)
    logger.info("Applying 14 approvals...")
    for vid, meta in approved_map.items():
        rec = service.get_record(vid)
        if not rec:
            raise ValueError(f"Record {vid} not found in service")
        check_approval_guardrails_or_raise(rec)
        service.approve(vid, actor=actor, reason=meta["notes"])

    # Step 2: Process In-Review Holds (15)
    logger.info("Applying 15 in-review transitions...")
    for vid, meta in in_review_map.items():
        rec = service.get_record(vid)
        if not rec:
            raise ValueError(f"Record {vid} not found in service")
        current_status = service._get_record_status(rec)
        if current_status != "IN_REVIEW":
            service.submit_review(vid, actor=actor, reason=meta["reason"])

    # Step 3: Process Rejections (156)
    logger.info("Applying 156 rejections...")
    for vid in rejected_ids:
        rec = service.get_record(vid)
        if not rec:
            raise ValueError(f"Record {vid} not found in service")
        current_status = service._get_record_status(rec)
        if current_status == "DRAFT":
            service.submit_review(vid, actor=actor, reason="Evaluated in Sprint 1 Tier 1 curation review")
            service.reject(
                vid,
                actor=actor,
                reason="Rejected in Sprint 1 Tier 1 review: isolated bullet fragment/table header/incomplete clause without standalone operational context",
            )
        elif current_status == "IN_REVIEW":
            service.reject(
                vid,
                actor=actor,
                reason="Rejected in Sprint 1 Tier 1 review: isolated bullet fragment/table header/incomplete clause without standalone operational context",
            )

    post_stats = service.get_statistics()
    counts = post_stats["status_counts"]
    logger.info("Post-curation stats: %s", counts)

    # Verification of exhaustive accounting
    assert counts["APPROVED"] == 1004 + 14, f"Expected 1018 APPROVED, got {counts['APPROVED']}"
    assert counts["IN_REVIEW"] == 1 + 15, f"Expected 16 IN_REVIEW, got {counts['IN_REVIEW']}"
    assert counts["REJECTED"] == 156, f"Expected 156 REJECTED, got {counts['REJECTED']}"
    assert counts["DRAFT"] == 29080 - 185, f"Expected 28895 DRAFT, got {counts['DRAFT']}"
    assert counts["ARCHIVED"] == 0, f"Expected 0 ARCHIVED, got {counts['ARCHIVED']}"

    total_accounted = sum(counts.values())
    assert total_accounted == 30085, f"Total accounted {total_accounted} != 30085"

    return {
        "approved": len(approved_map),
        "in_review": len(in_review_map),
        "rejected": len(rejected_ids),
        "total_processed": len(all_tier1_ids),
        "stats": counts,
    }


if __name__ == "__main__":
    result = run_curation()
    print("Sprint 1 Controlled Curation Execution Complete!")
    print(json.dumps(result, indent=2))
