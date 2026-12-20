#!/usr/bin/env python3
"""Apply KNOWLEDGE_CLEANUP_PLAN.md Steps 1-2 (content edits and rejects).

Run BEFORE scripts/build_phase5_knowledge_taxonomy.py.
Post-rebuild metadata fixes are re-applied by scripts/seed_wfm_database.py.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE_PATH = REPO_ROOT / "actual_ingestion_output" / "knowledge_records.json"
NOW = "2026-12-20T12:00:00+00:00"

# Step 1: content-only edits (no status change)
CONTENT_EDITS = {
    # 1.1 Leavers / Attrition (030)
    "knowledge_version_b96ad873a685ad7f81538cb4e7d447ef":
        "Leavers: all Customer Expert movements that reduce project FTE/headcount - voluntary or "
        "involuntary contract termination, end of contract (temporary/fixed-term), promotion to "
        "another position, and definitive or temporary transfer out of the project. Attrition: "
        "among leavers, only those who require replacement, divided by total Agent headcount at "
        "the start of the month; annualized attrition = monthly attrition x 12.",
    # 1.2 Excel monthly-to-interval template (079 -> aaffdf9a)
    "knowledge_version_aaffdf9a9e98a1b7510660e83294710e":
        "Excel monthly-to-interval volume breakdown template: the file supporting the breakdown "
        "of the monthly volume forecast into intervals. When a weekly (or monthly) forecast is "
        "broken into intervals, verify that the summed intervals equal the weekly (monthly) "
        "total before publishing.",
    # 1.3 Collateral: critical leavers periods (078)
    "knowledge_version_4c380d938d7b4a3432982363e043e82e":
        "Consider critical leavers periods in the forecast: understand contract end dates, legal "
        "notice minimums, and any rule that leavers always land on the last day of the week. "
        "Involuntary leavers are planned actions, not a trend to project; also watch for leaver "
        "spikes tied to high recruitment volume, student populations returning to school, or "
        "contract-end clustering.",
    # G2 Source canonical
    "knowledge_version_25528e5d4328f313980a713cd84a98d3":
        "Source: forecasting, capacity planning and scheduling tools, plus the source of actual data.",
    # G3 Stages canonical
    "knowledge_version_b2d7ef437a6ea312b74e51910e2a0d44":
        "Stages (used to compare assumptions and results): capacity planning requirement, "
        "capacity plan capacity, scheduling expectations, achieved outcomes, pricing assumptions "
        "(re-calculated based on achieved outcomes).",
    # G4 Scheduled hours gross canonical
    "knowledge_version_253332a83370a038fc3104802c346f6a":
        "Scheduled hours gross = scheduled hours net + planned out-of-office shrinkage hours = "
        "scheduled hours net / (1 - planned out-of-office shrinkage rate).",
    # G5 Scheduled hours net canonical
    "knowledge_version_6dfb7418ea709c1bf944e73aef9bbebf":
        "Scheduled hours net = present hours (excl. NHT) + unplanned out-of-office shrinkage "
        "hours = present hours (excl. NHT) / (1 - unplanned out-of-office shrinkage rate).",
    # Section 4 retag openings (content rewrite; topics handled post-rebuild)
    "knowledge_version_e49b5bc1672b226c61f363ef2228dd5c":
        "Worked example (one project): Client Locked Forecast Accuracy historically ran between "
        "64% and 90% - never assume 100%. Track FCA per forecast source and apply the documented "
        "bias correction (see Forecast Accuracy & Bias Correction).",
    "knowledge_version_b9a7731a5169367c00ca553bad680830":
        "VTO (voluntary time off) and OT (overtime) are the two flexible capacity levers used "
        "intraday. Example thresholds for an 80% service-level target (from the RTM action "
        "matrix): White > 85% for 2 intervals -> collect VTO; Red < 75% in one interval -> "
        "collect OT, cancel quality activities, redistribute breaks. Every action is tracked in "
        "the action tracker.",
    "knowledge_version_a2ac24d3a1da55d43d9d99ba1610495f":
        "Scheduling aligns Supervisor schedules to their Agents' schedules (recommended target "
        ">= 80% - a TP benchmark, validate against the project contract).",
    "knowledge_version_75e5088ebe0de344091641266487343b":
        "Recommended practice (validate per project): publish schedules at least through the "
        "locked-forecast horizon (typically 2-6 weeks) and lock at least one full week, avoiding "
        "significant changes in the week that follows.",
}

# Step 2: rejects (consolidation + retirement)
REJECT_SET = {
    "knowledge_version_6ce0dd5e084b92d7cdffea8c7e195fcf": "TOC placeholder; consolidated into BEST WFM document structure",
    "knowledge_version_f9794cbd238590f2d25897eb255f3e5d": "TOC placeholder; consolidated into BEST WFM document structure",
    "knowledge_version_28e506d944461c8f4ed1a3a37e8c2677": "TOC placeholder; consolidated into BEST WFM document structure",
    "knowledge_version_d0c1cb157f680d3640ca7e6d7b48cccf": "Source row; merged into canonical Source record",
    "knowledge_version_3ee18341952717fcec3cca7480e7b2c4": "Source row; merged into canonical Source record",
    "knowledge_version_40f6afeb2d1c501fa84a9a0cf8b6e801": "Source row; merged into canonical Source record",
    "knowledge_version_cce6741205645d4c6c06c891b5163f03": "Stages comparison fragment; merged into Stages record",
    "knowledge_version_fe7f7f0c0457ad4958702abbede1fd27": "Algebraic twin of scheduled hours gross; merged",
    "knowledge_version_1bf8971cecf416c94a3d2e114a121447": "Algebraic twin of scheduled hours net; merged",
    "knowledge_version_469357b8a04e0f2910edf6d2b2b70001": "Pointer record ('same definition as 257'), not a definition",
    "knowledge_version_f9bee2be72cddfdd4b7ab316d407bf0f": "Team-sizing table cell; consolidated into career ladder record",
    "knowledge_version_736b8869a2495951d3dcab5a897f0ae3": "Team-sizing header cell; consolidated into career ladder record",
    "knowledge_version_8ba25bb6b3afc42c62ad0dd9b71e85ab": "Team-sizing role-list cell; consolidated into career ladder record",
    "knowledge_version_05b2e5875379683141ae25bd2eaa8a28": "Team-sizing benchmark cell; consolidated into career ladder record",
    "knowledge_version_f987713c12f5c079ea4eec08d7bcabe3": "Team-sizing header cell; consolidated into career ladder record",
    "knowledge_version_39964bba27101296e89ed9c64effc82d": "Team-sizing cell; consolidated into career ladder record",
    "knowledge_version_b6462c9bfa573eb83542a63bccab8f32": "Worked-example ratio fragment; merged into career ladder record",
    "knowledge_version_5a7b85c98a4dd913f972dcdb65847fd0": "Truncated ring-time fragment; merged into ring-time record",
}


def main() -> None:
    records = json.load(open(KNOWLEDGE_PATH, encoding="utf-8"))
    by_id = {r.get("knowledge_version_id"): r for r in records}

    edited = 0
    for vid, text in CONTENT_EDITS.items():
        rec = by_id.get(vid)
        if rec is None:
            print(f"  Warning: edit target not found: {vid}")
            continue
        rec["normalized_content"] = text
        rec["original_content"] = text
        rec["summary"] = text[:220]
        claims = rec.get("claims") or []
        if claims and isinstance(claims, list) and isinstance(claims[0], dict):
            claims[0]["claim_text"] = text
        edited += 1

    rejected = 0
    for vid, reason in REJECT_SET.items():
        rec = by_id.get(vid)
        if rec is None:
            print(f"  Warning: reject target not found: {vid}")
            continue
        rec["lifecycle_status"] = "REJECTED"
        rec["approval_status"] = "REJECTED"
        rec["review_comment"] = f"Sprint consolidation: {reason}"
        rec["rejection_reason"] = reason
        rec["rejected_at"] = NOW
        rec["rejection_source"] = "knowledge_cleanup_plan"
        rejected += 1

    with open(KNOWLEDGE_PATH, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)

    approved = sum(
        1 for r in records
        if str(r.get("lifecycle_status", "")).upper() == "APPROVED"
        and str(r.get("approval_status", "")).upper() == "APPROVED"
    )
    print(f"Edited {edited} records, rejected {rejected}. Approved now: {approved} / {len(records)}")


if __name__ == "__main__":
    main()
