#!/usr/bin/env python3
"""Execute Sprint 1.5 Editorial Consolidation & Knowledge Integrity.

Resolves the 15 IN_REVIEW Tier 1 records:
- 10 APPROVED (source-grounded standalone standards passing all guardrails)
- 3 CONSOLIDATED & ARCHIVED (merged into master standards with preserved locators)
- 2 KEPT IN_REVIEW (ambiguous formula / introductory heading; source lacks closed information)

Corpus Accounting:
Total: 30,085
APPROVED: 1,028 (+10)
ARCHIVED: 3 (+3)
IN_REVIEW: 3 (-13)
REJECTED: 156 (unchanged)
DRAFT: 28,895 (unchanged)
"""

from __future__ import annotations

import json
import logging
import shutil
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from wfm_curation.cli import load_service
from wfm_curation.guardrails import check_approval_guardrails_or_raise, validate_approval_guardrails

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def run_consolidation() -> dict[str, Any]:
    knowledge_path = REPO_ROOT / "actual_ingestion_output" / "knowledge_records.json"
    db_path = REPO_ROOT / "ask_wfm.sqlite3"
    scratch_dir = REPO_ROOT / "scratch"
    scratch_dir.mkdir(parents=True, exist_ok=True)

    # 1. Back up files before execution
    logger.info("Creating pre-Sprint 1.5 backups...")
    shutil.copy2(knowledge_path, scratch_dir / "knowledge_records.json.bak_pre_sprint1_5")
    shutil.copy2(db_path, scratch_dir / "ask_wfm.sqlite3.bak_pre_sprint1_5")

    # 2. Load records and curation service
    logger.info("Loading knowledge records and curation service...")
    service = load_service(str(knowledge_path), str(db_path))
    baseline_stats = service.get_statistics()
    logger.info("Baseline stats: %s", baseline_stats["status_counts"])

    records_by_id = {r["knowledge_version_id"]: r for r in service.records}
    actor = "curator_human"

    plan = json.load(open(scratch_dir / "sprint1_5_consolidation_plan.json"))

    # 3. Process Category A Consolidations into Approved Records
    cat_a_plans = [p for p in plan if p["category"] == "A"]
    logger.info("Processing %d Category A consolidations...", len(cat_a_plans))
    for p in cat_a_plans:
        source_vid = p["vid"]
        target_vid = p["target_approved_id"]
        source_rec = records_by_id[source_vid]
        target_rec = records_by_id[target_vid]

        # Update target approved record content and title
        target_rec["title"] = p["target_new_title"]
        target_rec["normalized_content"] = p["target_new_content"]
        target_rec["original_content"] = p["target_new_content"]

        # Merge source references to preserve all locators
        existing_loc_keys = {
            (ref.get("source_file"), ref.get("locator", {}).get("line_start"), ref.get("locator", {}).get("line_end"))
            for ref in target_rec.get("source_references", [])
        }
        for ref in source_rec.get("source_references", []):
            loc_key = (ref.get("source_file"), ref.get("locator", {}).get("line_start"), ref.get("locator", {}).get("line_end"))
            if loc_key not in existing_loc_keys:
                target_rec.setdefault("source_references", []).append(ref)
                existing_loc_keys.add(loc_key)

        # Validate target guardrails
        check_approval_guardrails_or_raise(target_rec)

        # Transition source record to ARCHIVED
        reason = f"Consolidated into master approved standard {target_vid} ({p['target_new_title']}); all source locators merged."
        service.archive(source_vid, actor=actor, reason=reason)
        logger.info("Consolidated %s into %s and archived source record.", source_vid, target_vid)

    # 4. Process Category B Consolidation into another candidate record (Record 9 -> Record 14)
    cat_b_merges = [p for p in plan if p["decision"] == "CONSOLIDATE_INTO_RECORD"]
    logger.info("Processing %d Category B record-to-record merges...", len(cat_b_merges))
    for p in cat_b_merges:
        source_vid = p["vid"]
        target_vid = p["target_id"]
        source_rec = records_by_id[source_vid]
        target_rec = records_by_id[target_vid]

        # Merge source references
        existing_loc_keys = {
            (ref.get("source_file"), ref.get("locator", {}).get("line_start"), ref.get("locator", {}).get("line_end"))
            for ref in target_rec.get("source_references", [])
        }
        for ref in source_rec.get("source_references", []):
            loc_key = (ref.get("source_file"), ref.get("locator", {}).get("line_start"), ref.get("locator", {}).get("line_end"))
            if loc_key not in existing_loc_keys:
                target_rec.setdefault("source_references", []).append(ref)
                existing_loc_keys.add(loc_key)

        reason = f"Consolidated into canonical standard {target_vid}; all infraction taxonomy locators merged."
        service.archive(source_vid, actor=actor, reason=reason)
        logger.info("Consolidated %s into %s and archived source record.", source_vid, target_vid)

    # 5. Process Approvals (10 records from Categories B and C)
    to_approve = [p for p in plan if p["decision"] == "APPROVE"]
    logger.info("Processing %d approved records...", len(to_approve))
    for p in to_approve:
        vid = p["vid"]
        rec = records_by_id[vid]

        # Update record with source-grounded content, title, and topic
        rec["title"] = p["new_title"]
        rec["primary_topic"] = p["new_topic"]
        rec["normalized_content"] = p["new_content"]
        rec["original_content"] = p["new_content"]

        # Validate guardrails
        check_approval_guardrails_or_raise(rec)

        # Transition to APPROVED
        reason = f"Approved in Sprint 1.5 editorial consolidation: {p['evidence']}"
        service.approve(vid, actor=actor, reason=reason)
        logger.info("Approved %s: %s", vid, p["new_title"])

    # 6. Verify and preserve Category D records in IN_REVIEW
    cat_d_plans = [p for p in plan if p["decision"] == "KEEP_IN_REVIEW"]
    logger.info("%d records maintained in IN_REVIEW per rule 3D / rule 5: %s", len(cat_d_plans), [p["vid"] for p in cat_d_plans])

    # 7. Write updated knowledge_records.json
    logger.info("Writing updated records to %s...", knowledge_path)
    with open(knowledge_path, "w", encoding="utf-8") as f:
        json.dump(service.records, f, indent=2)

    # 8. Verification and Exhaustive Status Accounting
    post_stats = service.get_statistics()
    counts = post_stats["status_counts"]
    logger.info("Post-consolidation stats: %s", counts)

    assert counts["APPROVED"] == 1018 + 10, f"Expected 1028 APPROVED, got {counts['APPROVED']}"
    assert counts["ARCHIVED"] == 3, f"Expected 3 ARCHIVED, got {counts['ARCHIVED']}"
    assert counts["IN_REVIEW"] == 3, f"Expected 3 IN_REVIEW, got {counts['IN_REVIEW']}"
    assert counts["REJECTED"] == 156, f"Expected 156 REJECTED, got {counts['REJECTED']}"
    assert counts["DRAFT"] == 28895, f"Expected 28895 DRAFT, got {counts['DRAFT']}"

    total_accounted = sum(counts.values())
    assert total_accounted == 30085, f"Total accounted {total_accounted} != 30085"

    return {
        "approved": len(to_approve),
        "consolidated_archived": len(cat_a_plans) + len(cat_b_merges),
        "kept_in_review": len(cat_d_plans),
        "total_evaluated": len(plan),
        "status_distribution": counts,
    }


if __name__ == "__main__":
    res = run_consolidation()
    print("Sprint 1.5 Editorial Consolidation Execution Complete!")
    print(json.dumps(res, indent=2))
