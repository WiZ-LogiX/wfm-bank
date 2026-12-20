#!/usr/bin/env python3
"""Apply the remaining items from KNOWLEDGE_GAP_REGISTER_V2.md.

Run BEFORE scripts/build_phase5_knowledge_taxonomy.py.

- Rewrites the still-incomplete records that were not retired by the cleanup plan.
- Retitles complete records whose titles are truncated heading fragments.
- Rejects one pure fragment (KP) and strips an inline curation note.

Counts change only where a record is rejected (see REJECT_SET).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE_PATH = REPO_ROOT / "actual_ingestion_output" / "knowledge_records.json"
NOW = "2026-12-20T13:00:00+00:00"

CONTENT_EDITS = {
    # 009 single AHT / concurrency
    "knowledge_version_e90e7840854b9f12ce2dbbdf0c22b21b":
        "AHT = single AHT / concurrency rate: the effective average handling time per transaction "
        "after dividing the single-transaction AHT by the average number of transactions handled "
        "concurrently (chat/messaging). For voice, concurrency = 1. Unit: seconds or minutes.",
    # 010 production hours reverse
    "knowledge_version_ddff0b95ef1d7317d7f51ba20540e3e1":
        "Production hours = transaction hours / (1 - availability rate) = transaction hours / "
        "occupancy: the reverse of the hours chain, used to derive the production time needed for "
        "a given transaction workload at a target availability or occupancy.",
    # 012 unplanned out-of-office shrinkage rate
    "knowledge_version_2ec943d3cb1c5083cc706048e301dd74":
        "Unplanned out-of-office shrinkage rate = unplanned out-of-office shrinkage hours / "
        "scheduled hours net. It measures the share of the net schedule lost to absences that were "
        "not known before schedules were published (sickness, no call no show, lateness, unplanned "
        "vacation).",
    # 013 planned out-of-office shrinkage rate
    "knowledge_version_b76e4627116b20d30b53e8e4ee3ef24f":
        "Planned out-of-office shrinkage rate = planned out-of-office shrinkage hours / scheduled "
        "hours gross. It measures the share of the gross schedule lost to absences known before "
        "schedules were published (planned vacation, other planned time off).",
    # 019 definitive transfer (movement F)
    "knowledge_version_f6161a4c64c4a342e61c070973497e2f":
        "Definitive transfer (gross-FTE movement code F): the Customer Expert is transferred from "
        "or to the project on a lasting basis - the FTE moves in or out of the project's gross FTE "
        "from the effective date.",
    # 020 weekly transfer (movement G)
    "knowledge_version_aeda2f7d8e76ea9017716e97d207f6c1":
        "Weekly transfer (gross-FTE movement code G): the Customer Expert is transferred from or to "
        "the project for one week only - the FTE moves in or out for that week and returns.",
    # 017 over/under scheduling
    "knowledge_version_7efb733fa818cdd2d462055d414f9ece":
        "Over/under scheduling: the comparison of scheduled hours (or headcount) against the interval requirement. Scheduling efficiency counts the intervals inside the tolerance band (e.g. 85%-115%); over/under percentages sum the excess and deficit hours per interval for the day/week/month, each relative to total required hours.",
    # 018 shift consistency
    "knowledge_version_dc79725cfd64f211809f0e54187db687":
        "Shift consistency on consecutive days: schedules should keep similar start times from one day to the next. Measured by average shift variance on consecutive days = sum of |start-time deltas| between consecutive shifts / number of gaps; lower is better.",
    # 021 simulation / historical data analysis
    "knowledge_version_7def944552f8b77d39345c456c1326a7":
        "Simulation / historical data analysis: a method to forecast the required availability rate by simulating or analyzing historical data against service-level objectives. Pros: realism, flexibility for multi-queue/multi-skill environments, adaptability over time, scenario testing. Cons: complexity (data collection, model building, validation) and time-consuming runs. Preferred when Erlang C's single-queue/zero-abandonment assumptions do not fit.",
    # 030 available / occupancy hours (two-column merge)
    "knowledge_version_7d2d49ba8788ad66448a0e2d6531b47d":
        "Available hours (line H): the time between transactions when the Customer Expert is ready to accept the next transaction. Occupancy hours = production hours - available hours (approximately transaction hours). Available hours / production hours is the availability rate.",
    # 025 pricing stage label
    "knowledge_version_6923d4800e7fc282a9db15782b9bb4c7":
        "Pricing stage: the initial, contractual plan - the WFM assumptions used to build the price. It is the baseline against which later stages (commitment, re-forecast, capacity planning, scheduling, actuals) are compared to track gaps.",
    # 026 dimensions
    "knowledge_version_b37103e3224d268910858fc74d83dd3f":
        "Report dimensions: the breakdown axes a report is cut by - by Customer Expert, by LOB, by project - used to compare the same metric across teams and scopes.",
    # 027 capacity-file dimension
    "knowledge_version_ddbdfed818cfae6a27c1af6dfa0ce3e8":
        "Capacity planning must be dimensioned per skill, LOB, language, channel and site: the same requirement/capacity math is computed for each combination, never as one aggregate number.",
    # 028 scheduling fairness
    "knowledge_version_ba2c18e7f526b6e29fe032d34cfd81b9":
        "Scheduling fairness analysis: measures how evenly shifts are distributed across the team - equal amounts of morning, evening, night and weekend shifts - so no group systematically bears the undesirable patterns.",
    # 031 WFM POCs
    "knowledge_version_cfbfb81ebfde9de0d662c9ce1b4fabd4":
        "WFM POCs per country and Client: each country and multi-country Client has named WFM points of contact. The POC list is maintained in the organization's shared BEST WFM POCs resource; the local POC is the entry point for WFM questions in that scope.",
    # 033 leavers record title/content (content already restored by cleanup; retitle)
    "knowledge_version_b96ad873a685ad7f81538cb4e7d447ef":
        "Leavers: all Customer Expert movements that reduce project FTE/headcount - voluntary or "
        "involuntary contract termination, end of contract (temporary/fixed-term), promotion to "
        "another position, and definitive or temporary transfer out of the project. Attrition: "
        "among leavers, only those who require replacement, divided by total Agent headcount at "
        "the start of the month; annualized attrition = monthly attrition x 12.",
    # 036 contaminated record: strip curation note
    "knowledge_version_1df818ec124249fbabd16928d6b2d467":
        "Refers to the amount of work you can complete in a certain amount of time. Productivity is "
        "an efficiency metric, typically calculated as handled volume / a chosen hours base "
        "(present hours, production hours, etc.).",
    # 038 WFM Software Expert role stub
    "knowledge_version_fda28aaba044dac565a381548b257f5c":
        "WFM Software Administrator: the WFM software expert and admin for the scheduling tool, "
        "time-tracking tool and related systems; maintains configuration, user access and data "
        "integrity. Classified into expertise levels I and II.",
    # 039 responsibilities list stub
    "knowledge_version_beece1c49779cccedba885788ae6d7ca":
        "The WFM team is responsible for seven deliverables: forecasting, capacity planning, "
        "scheduling, real-time management (RTM), routing (queues & skills), vacation planning, and "
        "estimating the optimized gross margin (GM). All apply to every Client, though complexity "
        "varies with the Client's configuration.",
}

# Title fragment -> retitle from content (id fragments from register §4.2)
RETITLE = {
    "knowledge_version_c6616e5c": "Work-at-Home (Cloud Campus) peak-season allocation",
    "knowledge_version_f0af5a8d": "Non-billable hours reduction (GM increase)",
    "knowledge_version_13068c78": "Project geographical distribution assessment",
    "knowledge_version_3c9077c3": "Premium salary interval avoidance",
    "knowledge_version_ed6ef39d": "Non-billable to billable hours conversion (GM increase)",
    "knowledge_version_9b2bea73": "RTM intraday objective consistency",
    "knowledge_version_747d0f1d": "Shift fairness distribution",
    "knowledge_version_ebfed9c4": "Forecast horizon & schedule locking",
    "knowledge_version_d1867056": "Response time",
    "knowledge_version_1bbe164b": "Customer satisfaction",
    "knowledge_version_00c47ae6": "Call quality",
    "knowledge_version_5aa434be": "Schedule flexibility",
    "knowledge_version_6b09fb45": "Training effectiveness",
    "knowledge_version_cbe2e437": "Agent wellbeing",
    "knowledge_version_96052558": "Scheduled hours (1)",
    "knowledge_version_45540fcc": "Scheduled hours (2)",
    "knowledge_version_bdd577e2": "Project breakdown (scheduling)",
    "knowledge_version_a61ea397": "Project breakdown (capacity planning)",
    "knowledge_version_b2d7ef43": "Stages to compare assumptions and results",
    "knowledge_version_3c1a15af": "Stages (capacity plan review)",
    "knowledge_version_e1c7a905": "Analyze over/under view (1)",
    "knowledge_version_4c46f176": "Analyze over/under view (2)",
    "knowledge_version_6a73be4f": "Objective (1)",
    "knowledge_version_268c99a4": "Objective (2)",
    "knowledge_version_10640d0f": "Handled volume (1)",
    "knowledge_version_f34093e1": "Handled volume (2)",
    "knowledge_version_0b9d725f": "Report specification (1)",
    "knowledge_version_5e18c669": "Report specification (2)",
    "knowledge_version_f2339335": "Metrics list",
    "knowledge_version_25528e5d": "Source (forecasting, capacity planning & scheduling tools)",
    "knowledge_version_d9e5728f": "Short-term plan & intraday interval analysis",
    "knowledge_version_7e1470b9": "Below-the-line detail",
}

REJECT_SET = {
    "knowledge_version_83950d57": "Title fragment 'KP' + KPI subtopic list; no standalone definition",
}


def resolve(by_id: dict, prefix: str) -> str | None:
    if prefix in by_id:
        return prefix
    matches = [vid for vid in by_id if vid and vid.startswith(prefix)]
    return matches[0] if len(matches) == 1 else None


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

    retitled = 0
    for prefix, title in RETITLE.items():
        vid = resolve(by_id, prefix)
        if vid is None:
            print(f"  Warning: retitle target not resolved: {prefix}")
            continue
        rec = by_id[vid]
        if rec.get("display_title") != title:
            rec["display_title"] = title
            retitled += 1

    rejected = 0
    for prefix, reason in REJECT_SET.items():
        vid = resolve(by_id, prefix)
        if vid is None:
            print(f"  Warning: reject target not resolved: {prefix}")
            continue
        rec = by_id[vid]
        rec["lifecycle_status"] = "REJECTED"
        rec["approval_status"] = "REJECTED"
        rec["rejection_reason"] = reason
        rec["review_comment"] = f"Sprint consolidation: {reason}"
        rec["rejected_at"] = NOW
        rec["rejection_source"] = "knowledge_gap_register_v2"
        rejected += 1

    with open(KNOWLEDGE_PATH, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)

    approved = sum(
        1 for r in records
        if str(r.get("lifecycle_status", "")).upper() == "APPROVED"
        and str(r.get("approval_status", "")).upper() == "APPROVED"
    )
    print(f"Edited {edited}, retitled {retitled}, rejected {rejected}. Approved: {approved} / {len(records)}")


if __name__ == "__main__":
    main()
