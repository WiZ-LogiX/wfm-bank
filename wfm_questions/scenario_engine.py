"""
WFM Operational Scenario Generation Engine
==========================================
Generates realistic, grounded workforce management operational scenarios
across 12 core operational categories with diagnostic distractors and
deterministic mathematical calculations via wfm_calculations.
"""

from __future__ import annotations

import random
from typing import Any, Callable, Mapping, Sequence

from wfm_calculations import execute_calculation
from wfm_ingestion.utils import canonical_text

from .models import COGNITIVE_LEVELS, SCENARIO_TYPES


def _source_refs(record: Mapping[str, Any]) -> list[dict[str, Any]]:
    refs = [
        {
            "knowledge_version_id": record.get("knowledge_version_id") or record.get("id"),
            "source_document_id": ref.get("source_document_id"),
            "source_revision_id": ref.get("source_revision_id"),
            "source_location_id": ref.get("source_location_id"),
            "relationship_type": ref.get("relationship_type", "DIRECT"),
        }
        for ref in record.get("source_references", [])
        if ref.get("source_location_id")
    ]
    if refs:
        return refs

    kv_id = record.get("knowledge_version_id") or record.get("id") or "kn-v1"
    doc_id = record.get("source_document_id") or "doc-standard"
    rev_id = record.get("source_revision_id") or "rev-standard"
    loc_id = record.get("source_location_id") or "loc-standard"
    return [
        {
            "knowledge_version_id": kv_id,
            "source_document_id": doc_id,
            "source_revision_id": rev_id,
            "source_location_id": loc_id,
            "relationship_type": "PRIMARY",
        }
    ]


# -------------------------------------------------------------------------
# Scenario Builders
# -------------------------------------------------------------------------

def build_shrinkage_scenario(
    source: Mapping[str, Any],
    difficulty: str = "INTERMEDIATE",
    seed: int = 0,
) -> dict[str, Any]:
    """SCENARIO_TYPE: SHRINKAGE_IMPACT - Cognitive Level: APPLY / ANALYZE"""
    rng = random.Random(seed + 101)
    net_fte = rng.choice([60, 75, 80, 90, 100, 120])
    shrinkage_pct = rng.choice([20, 25, 28, 30, 32])
    shrinkage_rate = shrinkage_pct / 100.0

    calc_res = execute_calculation("apply_shrinkage", net_value=net_fte, shrinkage_rate=shrinkage_rate)
    gross_fte = float(calc_res.result)

    # Diagnostic distractors
    # Error 1: Multiplication inflation Net * (1 + S)
    mult_fte = round(net_fte * (1.0 + shrinkage_rate), 2)
    # Error 2: Neglecting shrinkage entirely (using Net FTE)
    no_shrink_fte = round(float(net_fte), 2)
    # Error 3: Inverted subtraction Net * (1 - S)
    sub_fte = round(net_fte * (1.0 - shrinkage_rate), 2)

    topic = str(source.get("primary_topic") or "shrinkage-management")
    subtopic = "Net-to-Gross Shrinkage Inflation"

    question_text = (
        f"Operational Scenario: An omnichannel contact center queue has an Erlang-derived net requirement "
        f"of {net_fte} productive agents during peak midday intervals. Detailed shrinkage analysis indicates "
        f"that total off-queue shrinkage (including breaks, 1-on-1 coaching, PTO, training, and unplanned absenteeism) "
        f"is {shrinkage_pct}%. Based on the approved Global WFM Standard formula, what is the required Gross Scheduled FTE "
        f"that the scheduling team must roster to maintain queue service levels?"
    )

    correct = f"{gross_fte:.2f} FTE"
    d1 = f"{mult_fte:.2f} FTE"
    d2 = f"{no_shrink_fte:.2f} FTE"
    d3 = f"{sub_fte:.2f} FTE"

    distractor_explanations = {
        d1: (
            f"Misconception: Multiplied Net FTE by (1 + Shrinkage) instead of dividing by (1 - Shrinkage). "
            f"Multiplying {net_fte} by {1 + shrinkage_rate:.2f} yields {mult_fte:.2f} FTE. When {shrinkage_pct}% "
            f"shrinkage occurs on {mult_fte:.2f} rostered FTE, only {mult_fte * (1 - shrinkage_rate):.2f} net productive "
            f"FTE remain, leaving the queue understaffed by {net_fte - (mult_fte * (1 - shrinkage_rate)):.2f} FTE."
        ),
        d2: (
            f"Misconception: Neglected shrinkage entirely. Rostering {net_fte} FTE without shrinkage inflation assumes "
            f"zero off-queue activities, resulting in immediate catastrophic understaffing during breaks and training."
        ),
        d3: (
            f"Misconception: Applied shrinkage subtraction (Net * (1 - S)). This reduces staffing to {sub_fte:.2f} FTE, "
            f"which incorrectly treats shrinkage as a capacity reduction rather than an inflation requirement."
        ),
    }

    return {
        "question_type": "SCENARIO",
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "cognitive_level": "APPLY",
        "scenario_type": "SHRINKAGE_IMPACT",
        "skills_tested": ["shrinkage_inflation", "net_to_gross_conversion", "capacity_sizing"],
        "calculation_dependencies": ["apply_shrinkage"],
        "question_text": question_text,
        "correct_answer": correct,
        "distractors": [d1, d2, d3],
        "distractor_explanations": distractor_explanations,
        "explanation": (
            f"Approved WFM Formula: Gross Scheduled FTE = Net FTE / (1 - Shrinkage Rate)\n"
            f"Calculation: {net_fte} / (1 - {shrinkage_rate:.2f}) = {net_fte} / {1 - shrinkage_rate:.2f} = {gross_fte:.2f} FTE.\n"
            f"Applying shrinkage as a divisor guarantees that after subtracting {shrinkage_pct}% shrinkage from "
            f"{gross_fte:.2f} rostered agents, exactly {net_fte} productive agents remain on queue."
        ),
        "tags": ["shrinkage", "capacity-planning", "fte-sizing", "scenario"],
        "source_references": _source_refs(source),
        "operational_data": {
            "net_fte": net_fte,
            "shrinkage_percent": shrinkage_pct,
            "gross_fte": gross_fte,
        },
        "generation_metadata": {
            "generated": True,
            "scenario_engine": "v2",
            "calculation": {
                "verification_status": "VERIFIED",
                "calculation_key": "apply_shrinkage",
                "inputs": {"net_value": net_fte, "shrinkage_rate": shrinkage_rate},
                "expected_result": str(calc_res.result),
                "result_unit": "FTE",
                "formula": calc_res.formula,
                "steps": calc_res.calculation_steps,
            },
        },
    }


def build_occupancy_burnout_scenario(
    source: Mapping[str, Any],
    difficulty: str = "INTERMEDIATE",
    seed: int = 0,
) -> dict[str, Any]:
    """SCENARIO_TYPE: OCCUPANCY_BURNOUT - Cognitive Level: ANALYZE / DECIDE"""
    rng = random.Random(seed + 202)
    logged_in_minutes = rng.choice([420, 450, 480])
    occupancy_pct = rng.choice([91, 92, 94, 95])
    workload_minutes = round(logged_in_minutes * (occupancy_pct / 100.0), 1)

    tx_hours = round(workload_minutes / 60.0, 4)
    prod_hours = round(logged_in_minutes / 60.0, 4)
    calc_res = execute_calculation(
        "calculate_occupancy",
        transaction_hours=tx_hours,
        production_hours=prod_hours,
    )
    actual_occ = round(float(calc_res.result) * 100.0, 1)

    correct = (
        f"{actual_occ:.1f}% occupancy; this exceeds the safe operating ceiling of 85-88% and creates severe risks "
        f"of agent cognitive fatigue, call quality degradation, and elevated turnover"
    )
    d1 = (
        f"{actual_occ - 12.0:.1f}% occupancy; calculated by including paid breaks and offline meetings in the denominator"
    )
    d2 = (
        f"{100.0 * (logged_in_minutes / workload_minutes):.1f}% occupancy; calculated as available time divided by workload"
    )
    d3 = (
        f"{actual_occ:.1f}% occupancy; this is optimal and indicates high workforce efficiency with no operational concern"
    )

    distractor_explanations = {
        d1: (
            "Misconception: Confuses Occupancy with Utilization. Occupancy measures handled workload strictly against "
            "logged-in available time. Including paid non-handling time (breaks, coaching) in the denominator calculates "
            "utilization, not occupancy."
        ),
        d2: (
            "Misconception: Inverted occupancy formula (Available / Workload). In single-channel queues, occupancy "
            "cannot exceed 100%."
        ),
        d3: (
            "Misconception: Misinterprets operational threshold. While high occupancy looks productive on paper, sustaining "
            ">90% occupancy in voice queues causes rapid burnout, longer handle times, higher attrition, and sick leave spikes."
        ),
    }

    topic = str(source.get("primary_topic") or "occupancy-and-utilization")
    subtopic = "Occupancy vs Utilization & Burnout Thresholds"

    question_text = (
        f"Operational Scenario: During a high-volume shift, a customer care agent logged exactly {logged_in_minutes} "
        f"minutes of productive logged-in time (handling calls and standing by available for incoming contacts). Total "
        f"time spent actively handling customer contacts (talk time, hold time, and wrap-up) totaled {workload_minutes} minutes. "
        f"Based on Global WFM Standards, what was the agent's occupancy rate, and what operational assessment applies?"
    )

    return {
        "question_type": "SCENARIO",
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "cognitive_level": "ANALYZE",
        "scenario_type": "OCCUPANCY_BURNOUT",
        "skills_tested": ["occupancy_calculation", "burnout_risk_analysis", "occupancy_vs_utilization"],
        "calculation_dependencies": ["calculate_occupancy"],
        "question_text": question_text,
        "correct_answer": correct,
        "distractors": [d1, d2, d3],
        "distractor_explanations": distractor_explanations,
        "explanation": (
            f"Approved Formula: Occupancy = Workload Time / Logged-in Available Time\n"
            f"Calculation: {workload_minutes} / {logged_in_minutes} = {actual_occ:.1f}%\n"
            f"Operational Standard: Occupancy above 85-88% in voice operations leads to agent cognitive exhaustion, "
            f"longer hold and wrap-up times, and increased attrition. Target occupancy for voice queues is typically 80-85%."
        ),
        "tags": ["occupancy", "utilization", "burnout", "scenario", "workload"],
        "source_references": _source_refs(source),
        "operational_data": {
            "workload_minutes": workload_minutes,
            "logged_in_minutes": logged_in_minutes,
            "occupancy_percent": actual_occ,
        },
        "generation_metadata": {
            "generated": True,
            "scenario_engine": "v2",
            "calculation": {
                "verification_status": "VERIFIED",
                "calculation_key": "calculate_occupancy",
                "inputs": {"transaction_hours": tx_hours, "production_hours": prod_hours},
                "expected_result": str(calc_res.result),
                "result_unit": "ratio",
                "formula": calc_res.formula,
                "steps": calc_res.calculation_steps,
            },
        },
    }


def build_adherence_vs_conformance_scenario(
    source: Mapping[str, Any],
    difficulty: str = "INTERMEDIATE",
    seed: int = 0,
) -> dict[str, Any]:
    """SCENARIO_TYPE: ADHERENCE_DEFICIT / CONFORMANCE_DEFICIT - Cognitive Level: ANALYZE"""
    rng = random.Random(seed + 303)
    scheduled_minutes = 480
    late_minutes = rng.choice([20, 30, 40])
    actual_minutes = scheduled_minutes  # Worked late to make up time
    adherent_minutes = scheduled_minutes - late_minutes

    conf_res = execute_calculation("calculate_conformance", actual_work_minutes=actual_minutes, scheduled_work_minutes=scheduled_minutes)
    adh_res = execute_calculation("calculate_adherence", adherent_minutes=adherent_minutes, scheduled_minutes=scheduled_minutes)

    conf_pct = float(conf_res.result)
    adh_pct = float(adh_res.result)

    correct = (
        f"Schedule Conformance is {conf_pct:.1f}% (total duration matched), but Schedule Adherence is {adh_pct:.1f}% "
        f"(temporal timeline mismatched by {late_minutes} minutes)"
    )
    d1 = (
        f"Both Schedule Conformance and Schedule Adherence are 100.0% because total delivered minutes equal scheduled minutes"
    )
    d2 = (
        f"Schedule Adherence is {conf_pct:.1f}% and Schedule Conformance is {adh_pct:.1f}%"
    )
    d3 = (
        f"Both Schedule Conformance and Schedule Adherence are {adh_pct:.1f}%"
    )

    distractor_explanations = {
        d1: (
            "Misconception: Confuses Conformance with Adherence. Conformance measures total delivered volume/duration. "
            "Adherence measures whether the agent was in the scheduled state at each specific minute. Making up missed "
            "minutes at the end of the shift satisfies conformance but does NOT recover adherence."
        ),
        d2: (
            "Misconception: Inverts the definitions of Schedule Adherence and Schedule Conformance."
        ),
        d3: (
            "Misconception: Fails to recognize that conformance measures total hours delivered regardless of interval timing, "
            "so delivering 480 scheduled minutes yields 100% conformance."
        ),
    }

    topic = str(source.get("primary_topic") or "adherence-and-conformance")
    subtopic = "Adherence vs Conformance Dynamics"

    question_text = (
        f"Operational Scenario: Agent Michael was scheduled for Queue Inbound from 08:00 to 16:30 (480 productive minutes). "
        f"Michael arrived {late_minutes} minutes late at 08:{late_minutes:02d} due to transit delays, but stayed an extra "
        f"{late_minutes} minutes after his shift from 16:30 to 16:{late_minutes+30:02d} handling calls to ensure his shift total "
        f"equaled exactly {scheduled_minutes} productive minutes. All other intervals were followed accurately. "
        f"What are Michael's Schedule Conformance and Schedule Adherence rates for this day?"
    )

    return {
        "question_type": "SCENARIO",
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "cognitive_level": "ANALYZE",
        "scenario_type": "ADHERENCE_DEFICIT",
        "skills_tested": ["adherence_calculation", "conformance_calculation", "rtm_evaluation"],
        "calculation_dependencies": ["calculate_adherence", "calculate_conformance"],
        "question_text": question_text,
        "correct_answer": correct,
        "distractors": [d1, d2, d3],
        "distractor_explanations": distractor_explanations,
        "explanation": (
            f"Approved Definitions & Calculations:\n"
            f"1. Schedule Conformance = Total Actual Delivered Time / Scheduled Time = {actual_minutes} / {scheduled_minutes} = {conf_pct:.1f}%\n"
            f"2. Schedule Adherence = In-Adherence Time / Scheduled Time = {adherent_minutes} / {scheduled_minutes} = {adh_pct:.1f}%\n"
            f"Working extra minutes at shift end restores delivered volume (conformance) but leaves the morning peak queue "
            f"uncovered, which directly impacts morning service level."
        ),
        "tags": ["adherence", "conformance", "real-time-management", "scenario"],
        "source_references": _source_refs(source),
        "operational_data": {
            "scheduled_minutes": scheduled_minutes,
            "actual_minutes": actual_minutes,
            "late_minutes": late_minutes,
            "adherence_percent": adh_pct,
            "conformance_percent": conf_pct,
        },
        "generation_metadata": {
            "generated": True,
            "scenario_engine": "v2",
            "calculation": {
                "verification_status": "VERIFIED",
                "calculation_key": "calculate_adherence",
                "inputs": {"adherent_minutes": adherent_minutes, "scheduled_minutes": scheduled_minutes},
                "expected_result": str(adh_res.result),
                "result_unit": "%",
                "formula": adh_res.formula,
                "steps": adh_res.calculation_steps,
            },
        },
    }


def build_staffing_shortage_action_scenario(
    source: Mapping[str, Any],
    difficulty: str = "INTERMEDIATE",
    seed: int = 0,
) -> dict[str, Any]:
    """SCENARIO_TYPE: STAFFING_SHORTAGE / SERVICE_LEVEL_DROP - Cognitive Level: DECIDE"""
    rng = random.Random(seed + 404)
    req_agents = rng.choice([28, 30, 35, 40])
    unplanned_absent = rng.choice([4, 6, 8])
    offline_training = rng.choice([2, 3, 4])
    active_agents = req_agents - unplanned_absent - offline_training

    correct = (
        "Execute RTM Action Matrix Level 1: immediately suspend non-critical offline activities (coaching, training, "
        "internal meetings) and redeploy offline agents back to active queue; activate secondary multiskill blended queues"
    )
    d1 = (
        "Instruct team leaders to mandate that agents immediately cut After-Call Work (ACW) by 60% without root-cause review"
    )
    d2 = (
        "Do not intervene during the interval; allow customer queue abandonments to increase until the daily SLA averages out"
    )
    d3 = (
        "Immediately broadcast an urgent emergency message forcing all off-shift agents into unbudgeted overtime"
    )

    distractor_explanations = {
        d1: (
            "Misconception: Artificially truncating ACW/wrap-up damages data capture, leads to incomplete ticket logging, "
            "and generates downstream repeat contacts, worsening future call volumes."
        ),
        d2: (
            "Misconception: Passive queue management violates RTM governance. Intraday deficits cascade into caller abandon "
            "surges, repeat redials, and catastrophic queue collapse."
        ),
        d3: (
            "Misconception: Bypasses standard operational escalation matrices. Level 1 actions utilize available rostered "
            "resources (suspending offline activities, multiskill shifts) before incurring costly emergency overtime."
        ),
    }

    topic = str(source.get("primary_topic") or "real-time-management")
    subtopic = "RTM Escalation Matrix & Intraday Incident Control"

    question_text = (
        f"Operational Scenario: In interval 14:00-14:30, an inbound customer service queue has an Erlang-calculated "
        f"requirement of {req_agents} productive agents to meet the 80/20 Service Level target. Due to {unplanned_absent} "
        f"unplanned sick leaves and {offline_training} agents scheduled in offline classroom training, only {active_agents} "
        f"agents are logged in. Wait times are escalating and interval SLA has dropped from 82% to 54%. "
        f"According to standard WFM RTM governance, what is the primary recommended immediate tactical response?"
    )

    return {
        "question_type": "SCENARIO",
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "cognitive_level": "DECIDE",
        "scenario_type": "STAFFING_SHORTAGE",
        "skills_tested": ["rtm_action_matrix", "incident_control", "service_level_recovery"],
        "calculation_dependencies": [],
        "question_text": question_text,
        "correct_answer": correct,
        "distractors": [d1, d2, d3],
        "distractor_explanations": distractor_explanations,
        "explanation": (
            "Under Global WFM RTM Operating Rhythms, Level 1 tactical escalation requires reclaiming productive "
            "capacity already in the building: canceling non-critical offline activities (training, team meetings, 1-on-1s) "
            "and activating multiskill overflow agents before taking drastic or unbudgeted measures."
        ),
        "tags": ["real-time-management", "action-matrix", "incident-control", "sla-recovery", "scenario"],
        "source_references": _source_refs(source),
        "operational_data": {
            "required_agents": req_agents,
            "active_agents": active_agents,
            "deficit_agents": req_agents - active_agents,
        },
        "generation_metadata": {
            "generated": True,
            "scenario_engine": "v2",
        },
    }


def build_aht_spike_scenario(
    source: Mapping[str, Any],
    difficulty: str = "INTERMEDIATE",
    seed: int = 0,
) -> dict[str, Any]:
    """SCENARIO_TYPE: AHT_SPIKE / WORKLOAD_CAPACITY_MISMATCH - Cognitive Level: APPLY"""
    rng = random.Random(seed + 505)
    interval_minutes = 30
    interval_seconds = interval_minutes * 60
    volume = rng.choice([400, 500, 600, 800])
    base_aht = rng.choice([180, 240, 300])
    spike_aht = base_aht + rng.choice([60, 90, 120])

    calc_pre = execute_calculation("calculate_workload", offered_volume=volume, aht_seconds=base_aht, interval_seconds=interval_seconds)
    calc_post = execute_calculation("calculate_workload", offered_volume=volume, aht_seconds=spike_aht, interval_seconds=interval_seconds)

    pre_wl_hrs = float(calc_pre.outputs["workload_hours"])
    post_wl_hrs = float(calc_post.outputs["workload_hours"])
    delta_hrs = post_wl_hrs - pre_wl_hrs

    pre_erlangs = float(calc_pre.result)
    post_erlangs = float(calc_post.result)

    correct = (
        f"Pre-spike workload: {pre_wl_hrs:.1f} hours ({pre_erlangs:.1f} Erlangs); post-spike workload: "
        f"{post_wl_hrs:.1f} hours ({post_erlangs:.1f} Erlangs), generating a {delta_hrs:.1f} hour workload surge"
    )
    d1 = (
        f"Pre-spike workload: {pre_wl_hrs / 10:.1f} hours; post-spike workload: {post_wl_hrs / 10:.1f} hours "
        f"(unit conversion error dividing seconds by 36,000)"
    )
    d2 = (
        f"Workload remains unchanged at {volume} contacts because offered call arrival volume was constant"
    )
    d3 = (
        f"Post-spike workload is {post_wl_hrs * 2:.1f} hours (confusing 30-minute interval with 60-minute base)"
    )

    distractor_explanations = {
        d1: "Misconception: Mathematical unit conversion error converting seconds to hours.",
        d2: (
            "Misconception: Fails to realize that workload equals volume multiplied by AHT. Volume alone is not workload; "
            "a handle time increase expands workload directly even when call volume is completely flat."
        ),
        d3: "Misconception: Interval duration mismatch, incorrectly doubling the interval workload hours.",
    }

    topic = str(source.get("primary_topic") or "workload-and-contact-metrics")
    subtopic = "Workload & Erlang Impact of Handle Time Spikes"

    question_text = (
        f"Operational Scenario: In a technical support queue during a 30-minute interval, contact volume is steady at "
        f"{volume} contacts. Following a CRM system update, average handle time (AHT) jumps from {base_aht} seconds "
        f"to {spike_aht} seconds. What are the workload hours and traffic intensity in Erlangs before and after the AHT spike?"
    )

    return {
        "question_type": "SCENARIO",
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "cognitive_level": "APPLY",
        "scenario_type": "AHT_SPIKE",
        "skills_tested": ["workload_calculation", "erlang_conversion", "aht_impact_analysis"],
        "calculation_dependencies": ["calculate_workload"],
        "question_text": question_text,
        "correct_answer": correct,
        "distractors": [d1, d2, d3],
        "distractor_explanations": distractor_explanations,
        "explanation": (
            f"Approved Formulas:\n"
            f"Workload Hours = (Volume * AHT in seconds) / 3600\n"
            f"Traffic Intensity (Erlangs) = Workload Seconds / Interval Seconds\n"
            f"1. Pre-spike: ({volume} * {base_aht}) / 3600 = {pre_wl_hrs:.1f} hours; Erlangs = {pre_erlangs:.1f}\n"
            f"2. Post-spike: ({volume} * {spike_aht}) / 3600 = {post_wl_hrs:.1f} hours; Erlangs = {post_erlangs:.1f}\n"
            f"Workload expanded by {delta_hrs:.1f} hours ({post_erlangs - pre_erlangs:.1f} Erlangs) without any change in volume."
        ),
        "tags": ["workload", "aht", "erlangs", "capacity", "scenario"],
        "source_references": _source_refs(source),
        "operational_data": {
            "volume": volume,
            "base_aht": base_aht,
            "spike_aht": spike_aht,
            "pre_workload_hours": pre_wl_hrs,
            "post_workload_hours": post_wl_hrs,
        },
        "generation_metadata": {
            "generated": True,
            "scenario_engine": "v2",
            "calculation": {
                "verification_status": "VERIFIED",
                "calculation_key": "calculate_workload",
                "inputs": {"offered_volume": volume, "aht_seconds": spike_aht, "interval_seconds": interval_seconds},
                "expected_result": str(calc_post.result),
                "result_unit": "Erlang",
                "formula": calc_post.formula,
                "steps": calc_post.calculation_steps,
            },
        },
    }


def build_volume_surge_forecast_scenario(
    source: Mapping[str, Any],
    difficulty: str = "INTERMEDIATE",
    seed: int = 0,
) -> dict[str, Any]:
    """SCENARIO_TYPE: VOLUME_SURGE / FORECAST_ERROR - Cognitive Level: DECIDE"""
    rng = random.Random(seed + 606)
    forecast_vol = rng.choice([1000, 1200, 1500])
    actual_vol = int(forecast_vol * rng.choice([1.35, 1.40, 1.45]))
    pct_error = round((actual_vol - forecast_vol) * 100.0 / forecast_vol, 1)

    correct = (
        "Cleanse the anomaly: investigate the operational root cause (e.g., billing outage, platform glitch), "
        "normalize the surge spike in cleansed modeling tables, and document the event tag so future seasonal forecasts "
        "do not overfit or chronically overstaff"
    )
    d1 = (
        f"Permanently increase the baseline volume forecast by {pct_error}% across all future weeks"
    )
    d2 = (
        "Purge and delete the entire day's ACD call detail records from the database to prevent distorted averages"
    )
    d3 = (
        "Attribute the entire variance to agent inefficiency and reduce allocated team coaching hours"
    )

    distractor_explanations = {
        d1: (
            "Misconception: Overfitting to a one-off operational anomaly corrupts the seasonal time-series baseline "
            "and creates permanent chronic overstaffing and wasted budget."
        ),
        d2: (
            "Misconception: Deleting historical raw call records violates data governance and audit trails. Data cleansing "
            "must occur in analytical models via outlier flags, never by deleting source logs."
        ),
        d3: (
            "Misconception: Confuses demand variance with frontline agent execution. Volume surges are external demand factors, "
            "not agent performance issues."
        ),
    }

    topic = str(source.get("primary_topic") or "forecasting")
    subtopic = "Outlier Cleansing & Anomaly Treatment in Demand Forecasting"

    question_text = (
        f"Operational Scenario: An e-commerce customer support desk forecast {forecast_vol} contacts for a Monday, "
        f"but received {actual_vol} contacts (+{pct_error}% surge) due to an unannounced website promotional glitch. "
        f"When the WFM forecasting team prepares the baseline historical data for next month's forecast model, "
        f"what is the required standard operating procedure for handling this data point?"
    )

    return {
        "question_type": "SCENARIO",
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "cognitive_level": "DECIDE",
        "scenario_type": "VOLUME_SURGE",
        "skills_tested": ["data_cleansing", "outlier_treatment", "baseline_forecasting"],
        "calculation_dependencies": [],
        "question_text": question_text,
        "correct_answer": correct,
        "distractors": [d1, d2, d3],
        "distractor_explanations": distractor_explanations,
        "explanation": (
            "Standard WFM Forecasting Governance dictates that uncharacteristic one-off spikes caused by technical or "
            "operational glitches must be tagged, documented, and normalized in modeling datasets. Failing to cleanse "
            "anomalies introduces permanent upward bias into statistical forecasting models."
        ),
        "tags": ["forecasting", "outliers", "data-cleansing", "governance", "scenario"],
        "source_references": _source_refs(source),
        "operational_data": {
            "forecast_volume": forecast_vol,
            "actual_volume": actual_vol,
            "percent_error": pct_error,
        },
        "generation_metadata": {
            "generated": True,
            "scenario_engine": "v2",
        },
    }


def build_overstaffing_tactical_scenario(
    source: Mapping[str, Any],
    difficulty: str = "INTERMEDIATE",
    seed: int = 0,
) -> dict[str, Any]:
    """SCENARIO_TYPE: OVERSTAFFING - Cognitive Level: DECIDE"""
    rng = random.Random(seed + 707)
    scheduled_agents = rng.choice([45, 50, 60])
    occupancy_pct = rng.choice([52, 54, 56])
    service_level_pct = rng.choice([99.2, 99.5, 99.8])

    correct = (
        "Take proactive intraday advantage: offer voluntary time off (VTO) to reduce operating expenditure, "
        "and schedule backlog offline training, compliance certifications, or team knowledge calibration"
    )
    d1 = (
        "Instruct agents to artificially prolong call hold and wrap-up times to make occupancy statistics look higher"
    )
    d2 = (
        "Immediately terminate third-party temporary contractor shifts on the spot without notice"
    )
    d3 = (
        "Do nothing, because 99%+ service level proves the center is performing at peak excellence"
    )

    distractor_explanations = {
        d1: (
            "Misconception: Artificially padding handle times damages customer experience and permanently corrupts future "
            "AHT forecasting baselines."
        ),
        d2: (
            "Misconception: Abrupt contract cancellations breach BPO vendor agreements and destroy workforce trust; "
            "voluntary time off (VTO) and training catch-up must be utilized first."
        ),
        d3: (
            "Misconception: 99%+ service level at ~50% occupancy is a symptom of severe overstaffing and labor inefficiency, "
            "representing substantial wasted payroll."
        ),
    }

    topic = str(source.get("primary_topic") or "real-time-management")
    subtopic = "Intraday Overstaffing & Idle Time Management"

    question_text = (
        f"Operational Scenario: On a Tuesday afternoon, contact arrival volume unexpectedly drops by 40% due to a national "
        f"network downtime. {scheduled_agents} agents remain rostered and available. Agent occupancy plummets to {occupancy_pct}%, "
        f"and interval service level reaches {service_level_pct}%. What is the most effective operational decision "
        f"for the intraday WFM manager?"
    )

    return {
        "question_type": "SCENARIO",
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "cognitive_level": "DECIDE",
        "scenario_type": "OVERSTAFFING",
        "skills_tested": ["idle_time_management", "vto_administration", "rtm_optimization"],
        "calculation_dependencies": [],
        "question_text": question_text,
        "correct_answer": correct,
        "distractors": [d1, d2, d3],
        "distractor_explanations": distractor_explanations,
        "explanation": (
            "Overstaffing with low occupancy (<65%) represents an operational window to release planned costs via "
            "voluntary time off (VTO) or invest in high-value offline development (compliance training, 1-on-1s) that was "
            "previously deferred during high-volume periods."
        ),
        "tags": ["overstaffing", "vto", "rtm", "occupancy", "scenario"],
        "source_references": _source_refs(source),
        "operational_data": {
            "scheduled_agents": scheduled_agents,
            "occupancy_percent": occupancy_pct,
            "service_level_percent": service_level_pct,
        },
        "generation_metadata": {
            "generated": True,
            "scenario_engine": "v2",
        },
    }


def build_interval_coverage_mismatch_scenario(
    source: Mapping[str, Any],
    difficulty: str = "INTERMEDIATE",
    seed: int = 0,
) -> dict[str, Any]:
    """SCENARIO_TYPE: INTERVAL_COVERAGE_MISMATCH - Cognitive Level: ANALYZE"""
    rng = random.Random(seed + 808)
    morning_req = rng.choice([15, 20])
    afternoon_peak_req = rng.choice([40, 50])
    evening_req = rng.choice([10, 15])

    correct = (
        "Intraday mismatch: excessive overstaffing during morning hours, severe capacity deficit during peak afternoon "
        "demand, and an unstaffed cliff drop-off in the evening"
    )
    d1 = (
        "The schedule is fully balanced because total daily scheduled hours match total required daily hours"
    )
    d2 = (
        "Labor laws prohibit any shift design other than uniform 8-hour fixed shifts"
    )
    d3 = (
        "The only possible remedy is doubling full-time headcount across all hours"
    )

    distractor_explanations = {
        d1: (
            "Misconception: Daily aggregate equivalence fallacy. Matching total daily hours does not ensure interval coverage. "
            "Workforce management requires matching capacity to demand at the 15- or 30-minute interval level."
        ),
        d2: (
            "Misconception: Staggered start times, split shifts, part-time shifts, and flexible shift lengths are standard WFM "
            "scheduling tools permitted in virtually all labor frameworks."
        ),
        d3: (
            "Misconception: Sizing solely through full-time headcount without shift optimization exacerbates morning overstaffing "
            "and inflates operating costs."
        ),
    }

    topic = str(source.get("primary_topic") or "scheduling-and-employee-convenience")
    subtopic = "Shift Design Conformance & Intraday Demand Alignment"

    question_text = (
        f"Operational Scenario: A contact center operating 08:00 to 20:00 has net FTE requirements of {morning_req} FTE "
        f"from 08:00-12:00, {afternoon_peak_req} FTE from 12:00-17:00 (peak surge), and {evening_req} FTE from 17:00-20:00. "
        f"A novice scheduler schedules all 35 agents on identical 08:00-16:30 shifts with simultaneous 12:00 lunch breaks. "
        f"What structural failure does this schedule create?"
    )

    return {
        "question_type": "SCENARIO",
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "cognitive_level": "ANALYZE",
        "scenario_type": "INTERVAL_COVERAGE_MISMATCH",
        "skills_tested": ["shift_scheduling", "interval_conformance", "intraday_demand_matching"],
        "calculation_dependencies": [],
        "question_text": question_text,
        "correct_answer": correct,
        "distractors": [d1, d2, d3],
        "distractor_explanations": distractor_explanations,
        "explanation": (
            "Scheduling must mirror the intraday arrival curve. Uniform shifts create 'under/over' profiles: massive morning "
            "overstaffing, severe peak deficits during lunch breaks, and completely uncovered evening intervals. Shift "
            "staggering and flexible shift lengths are mandatory."
        ),
        "tags": ["scheduling", "shift-design", "interval-coverage", "scenario"],
        "source_references": _source_refs(source),
        "operational_data": {
            "morning_requirement": morning_req,
            "peak_requirement": afternoon_peak_req,
            "evening_requirement": evening_req,
        },
        "generation_metadata": {
            "generated": True,
            "scenario_engine": "v2",
        },
    }


def build_financial_margin_scenario(
    source: Mapping[str, Any],
    difficulty: str = "ADVANCED",
    seed: int = 0,
) -> dict[str, Any]:
    """SCENARIO_TYPE: WORKLOAD_CAPACITY_MISMATCH - Cognitive Level: APPLY"""
    rng = random.Random(seed + 909)
    pph_rate = rng.choice([20.0, 22.0, 25.0])
    cost_rate = round(pph_rate * rng.choice([0.70, 0.75, 0.80]), 2)
    hours = rng.choice([5000, 10000, 15000])

    revenue = round(pph_rate * hours, 2)
    costs = round(cost_rate * hours, 2)

    calc_res = execute_calculation(
        "calculate_estimated_gross_margin",
        net_revenue=revenue,
        direct_costs=costs,
    )
    margin_amount = float(calc_res.outputs["gross_margin_amount"])
    margin_pct = float(calc_res.result)

    markup_pct = round((margin_amount / costs) * 100.0, 2) if costs else 0.0

    correct = f"${margin_amount:,.2f} gross margin ({margin_pct:.1f}% gross margin)"
    d1 = f"${margin_amount:,.2f} gross margin ({markup_pct:.1f}% gross margin - markup vs margin error)"
    d2 = f"${revenue - (costs * 0.9):,.2f} gross margin (omitting indirect production overhead)"
    d3 = f"${margin_amount * 1.2:,.2f} gross margin (confusing billable hours with gross scheduled hours)"

    distractor_explanations = {
        d1: (
            f"Misconception: Markup vs Margin confusion. Divides margin by cost (${margin_amount:,.2f} / ${costs:,.2f} = "
            f"{markup_pct:.1f}%) instead of dividing by revenue (${margin_amount:,.2f} / ${revenue:,.2f} = {margin_pct:.1f}%)."
        ),
        d2: "Misconception: Incomplete direct cost accounting.",
        d3: "Misconception: Confuses gross paid hours with billable productive hours delivered.",
    }

    topic = str(source.get("primary_topic") or "financial-and-commercial-wfm")
    subtopic = "Gross Margin Modeling & BPO Commercial Economics"

    question_text = (
        f"Operational Scenario: A BPO contract pays ${pph_rate:.2f} per Paid Present Hour (PPH, excl. NHT). "
        f"The fully loaded direct agent labor cost per PPH is ${cost_rate:.2f}. For a monthly billing period "
        f"with {hours:,} delivered PPH, what are the estimated direct gross margin amount and gross margin percentage?"
    )

    return {
        "question_type": "SCENARIO",
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "cognitive_level": "APPLY",
        "scenario_type": "WORKLOAD_CAPACITY_MISMATCH",
        "skills_tested": ["gross_margin_calculation", "commercial_modeling", "bpo_financial_governance"],
        "calculation_dependencies": ["calculate_estimated_gross_margin"],
        "question_text": question_text,
        "correct_answer": correct,
        "distractors": [d1, d2, d3],
        "distractor_explanations": distractor_explanations,
        "explanation": (
            f"Approved BPO Financial Formulas:\n"
            f"Revenue = Delivered PPH * Billing Rate = {hours:,} * ${pph_rate:.2f} = ${revenue:,.2f}\n"
            f"Direct Costs = Delivered PPH * Cost Rate = {hours:,} * ${cost_rate:.2f} = ${costs:,.2f}\n"
            f"Gross Margin Amount = Revenue - Direct Costs = ${margin_amount:,.2f}\n"
            f"Gross Margin % = Margin Amount / Revenue = ${margin_amount:,.2f} / ${revenue:,.2f} = {margin_pct:.1f}%\n"
            f"Note: Gross margin is always denominated by revenue, not cost."
        ),
        "tags": ["finance", "gross-margin", "commercial", "bpo", "scenario"],
        "source_references": _source_refs(source),
        "operational_data": {
            "pph_rate": pph_rate,
            "cost_rate": cost_rate,
            "hours": hours,
            "margin_amount": margin_amount,
            "margin_percent": margin_pct,
        },
        "generation_metadata": {
            "generated": True,
            "scenario_engine": "v2",
            "calculation": {
                "verification_status": "VERIFIED",
                "calculation_key": "calculate_estimated_gross_margin",
                "inputs": {"net_revenue": revenue, "direct_costs": costs},
                "expected_result": str(calc_res.result),
                "result_unit": "$",
                "formula": calc_res.formula,
                "steps": calc_res.calculation_steps,
            },
        },
    }


def build_service_level_calculation_scenario(
    source: Mapping[str, Any],
    difficulty: str = "INTERMEDIATE",
    seed: int = 0,
) -> dict[str, Any]:
    """SCENARIO_TYPE: SERVICE_LEVEL_DROP / FORECAST_ERROR - Cognitive Level: APPLY"""
    rng = random.Random(seed + 1010)
    total_offered = rng.choice([800, 1000, 1200])
    short_abandons = int(total_offered * 0.10)
    target_answered = int((total_offered - short_abandons) * 0.80)
    slow_answered = int((total_offered - short_abandons) * 0.10)
    long_abandons = total_offered - short_abandons - target_answered - slow_answered

    adjusted_offered = total_offered - short_abandons
    correct_sl = round((target_answered * 100.0) / adjusted_offered, 1)

    # Distractor 1: Raw offered in denominator
    raw_sl = round((target_answered * 100.0) / total_offered, 1)
    # Distractor 2: Only answered calls in denominator
    total_ans = target_answered + slow_answered
    ans_only_sl = round((target_answered * 100.0) / total_ans, 1)
    # Distractor 3: Raw abandons ignored
    dist3_sl = round(((target_answered + slow_answered) * 100.0) / adjusted_offered, 1)

    correct = f"{correct_sl:.1f}% ({target_answered} answered in threshold / {adjusted_offered} adjusted offered calls)"
    d1 = f"{raw_sl:.1f}% (dividing by total offered calls including short abandons: {target_answered} / {total_offered})"
    d2 = f"{ans_only_sl:.1f}% (calculating against answered calls only: {target_answered} / {total_ans})"
    d3 = f"{dist3_sl:.1f}% (combining on-time and delayed answered calls: {total_ans} / {adjusted_offered})"

    distractor_explanations = {
        d1: (
            "Misconception: Failing to deduct short abandons (<5 seconds) penalizes the contact center for calls that "
            "abandoned before the ACD could reasonably route them."
        ),
        d2: (
            "Misconception: Denominating by answered calls only calculates 'Answer Service Level' and ignores customers who "
            "abandoned while waiting in queue, giving a falsely optimistic metric."
        ),
        d3: (
            "Misconception: Service level strictly counts contacts answered WITHIN the agreed threshold (e.g. 20s), not "
            "total contacts answered eventually."
        ),
    }

    topic = str(source.get("primary_topic") or "wfm-foundations")
    subtopic = "Service Level Formulation & Short Abandon Handling"

    question_text = (
        f"Operational Scenario: In an interval measuring 80/20 Service Level, {total_offered} incoming calls are offered. "
        f"{short_abandons} calls abandon within 5 seconds (classified as short abandons). {target_answered} calls are answered "
        f"within 20 seconds. {slow_answered} calls are answered after 45 seconds. {long_abandons} calls abandon after waiting "
        f"over 60 seconds. Under Global WFM Standards excluding short abandons, what is the calculated Service Level?"
    )

    return {
        "question_type": "SCENARIO",
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "cognitive_level": "APPLY",
        "scenario_type": "SERVICE_LEVEL_DROP",
        "skills_tested": ["service_level_formulation", "short_abandon_exclusion", "kpi_reporting"],
        "calculation_dependencies": [],
        "question_text": question_text,
        "correct_answer": correct,
        "distractors": [d1, d2, d3],
        "distractor_explanations": distractor_explanations,
        "explanation": (
            f"Approved Standard Service Level Formula:\n"
            f"Service Level = Contacts Answered Within Threshold / (Offered Contacts - Short Abandons)\n"
            f"Adjusted Offered = {total_offered} - {short_abandons} = {adjusted_offered}\n"
            f"Service Level = {target_answered} / {adjusted_offered} = {correct_sl:.1f}%\n"
            f"Short abandons (<5-10s) represent immediate wrong numbers or accidental dials and are standardly excluded."
        ),
        "tags": ["service-level", "kpis", "short-abandons", "standards", "scenario"],
        "source_references": _source_refs(source),
        "operational_data": {
            "total_offered": total_offered,
            "short_abandons": short_abandons,
            "target_answered": target_answered,
            "service_level_percent": correct_sl,
        },
        "generation_metadata": {
            "generated": True,
            "scenario_engine": "v2",
        },
    }


def build_multiskill_routing_scenario(
    source: Mapping[str, Any],
    difficulty: str = "ADVANCED",
    seed: int = 0,
) -> dict[str, Any]:
    """SCENARIO_TYPE: STAFFING_SHORTAGE / INTERVAL_COVERAGE_MISMATCH - Cognitive Level: DECIDE"""
    correct = (
        "Temporarily gate or throttle new incoming chat sessions, reassigning blended multiskill agents to priority "
        "voice queue handling until voice queue backlog clears and queue wait time normalizes"
    )
    d1 = (
        "Increase chat concurrency to 6 concurrent chats per agent while simultaneously handling inbound voice calls"
    )
    d2 = (
        "Silently terminate and drop all ongoing customer chat sessions without notice"
    )
    d3 = (
        "Automatically route all incoming voice callers to an external answering service without diagnostic screening"
    )

    distractor_explanations = {
        d1: (
            "Misconception: Imposing extreme concurrency during voice calls causes severe cognitive overload, mistakes, "
            "and surges voice handle times, compounding queue delays."
        ),
        d2: (
            "Misconception: Dropping active chat customers violates customer service SLAs and causes customers to immediately "
            "redial the voice queue, aggravating the crisis."
        ),
        d3: (
            "Misconception: Bypasses internal multiskill skill-based routing rules before exhausting existing capacity."
        ),
    }

    topic = str(source.get("primary_topic") or "routing-and-multiskill")
    subtopic = "Multiskill Blending & Omnichannel Queue Prioritization"

    question_text = (
        "Operational Scenario: An omnichannel center operates both Voice and Chat queues. Voice operates under strict "
        "80/20 SLA. Chat operates under a 90-second response SLA with standard concurrency of 2 chats per agent. "
        "During an unexpected voice call arrival surge, voice SLA drops sharply from 82% to 38% with a 45-call queue backlog. "
        "What dynamic intraday routing adjustment should the WFM team execute?"
    )

    return {
        "question_type": "SCENARIO",
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "cognitive_level": "DECIDE",
        "scenario_type": "STAFFING_SHORTAGE",
        "skills_tested": ["multiskill_routing", "omnichannel_prioritization", "rtm_mitigation"],
        "calculation_dependencies": [],
        "question_text": question_text,
        "correct_answer": correct,
        "distractors": [d1, d2, d3],
        "distractor_explanations": distractor_explanations,
        "explanation": (
            "In omnichannel operations, synchronous real-time voice takes precedence over asynchronous or semi-synchronous "
            "channels. Blended agents should be temporarily reassigned to voice while deferring chat intake, stabilizing "
            "immediate wait times before releasing agents back to secondary channels."
        ),
        "tags": ["routing", "multiskill", "omnichannel", "concurrency", "scenario"],
        "source_references": _source_refs(source),
        "operational_data": {
            "primary_channel": "Voice",
            "secondary_channel": "Chat",
            "crisis_metric": "Voice SLA drop to 38%",
        },
        "generation_metadata": {
            "generated": True,
            "scenario_engine": "v2",
        },
    }


def build_vacation_planning_scenario(
    source: Mapping[str, Any],
    difficulty: str = "INTERMEDIATE",
    seed: int = 0,
) -> dict[str, Any]:
    """SCENARIO_TYPE: VACATION_DEFICIT - Cognitive Level: ANALYZE"""
    topic = str(source.get("primary_topic") or "vacation-and-timeoff")
    subtopic = "Vacation Slot Allocation & Seasonal Demand Alignment"

    correct = (
        "Reject the blanket approval: enforce seasonal vacation capping or blackout thresholds, because approving "
        "100 vacation days/week in a peak volume period consumes 16% of total weekly capacity, triggering severe "
        "interval understaffing and SLA failure"
    )
    d1 = (
        "Approve all vacation requests unconditionally on a first-come, first-served basis regardless of seasonal volume curve"
    )
    d2 = (
        "Cancel all future vacation entitlements permanently across the remainder of the calendar year"
    )
    d3 = (
        "Require all agents on vacation to remain on unpaid standby phone duty during their approved leave"
    )

    distractor_explanations = {
        d1: (
            "Misconception: First-come, first-served scheduling without capacity capping violates WFM fundamentals. "
            "Vacation allowances must be modeled inversely to seasonal workload to protect service levels."
        ),
        d2: (
            "Misconception: Arbitrarily revoking statutory earned vacation violates labor standards, employment contracts, "
            "and employee trust."
        ),
        d3: (
            "Misconception: Requiring duty while on approved leave violates labor laws and triggers severe employee turnover."
        ),
    }

    question_text = (
        "Operational Scenario: A 100-FTE operation has an annual contractual vacation entitlement of 25 days per agent "
        "(2,500 total days annually). To prevent intraday understaffing, WFM policy models maximum weekly vacation allowance "
        "based on seasonal volume distribution. During a peak seasonal 4-week promotion period where call arrival volume is "
        "35% higher than annual average, the operations manager proposes approving 100 vacation days per week because "
        "'agents have earned their entitlement'. How should WFM leadership evaluate and act on this request?"
    )

    return {
        "question_type": "SCENARIO",
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "cognitive_level": "ANALYZE",
        "scenario_type": "INTERVAL_COVERAGE_MISMATCH",
        "skills_tested": ["vacation_slot_modeling", "entitlement_distribution", "blackout_policy"],
        "calculation_dependencies": [],
        "question_text": question_text,
        "correct_answer": correct,
        "distractors": [d1, d2, d3],
        "distractor_explanations": distractor_explanations,
        "explanation": (
            "Standard WFM Vacation Planning requires shaping vacation allocations across the 52-week planning horizon. "
            "During peak demand periods, vacation capacity must be restricted (or blacked out) and shifted into low-volume "
            "troughs to ensure adequate coverage without relying on expensive overtime."
        ),
        "tags": ["vacation", "shrinkage", "capacity-planning", "time-off", "scenario"],
        "source_references": _source_refs(source),
        "operational_data": {
            "headcount": 100,
            "entitlement_days": 25,
            "peak_volume_increase_percent": 35,
        },
        "generation_metadata": {
            "generated": True,
            "scenario_engine": "v2",
        },
    }


def build_telephony_outage_scenario(
    source: Mapping[str, Any],
    difficulty: str = "ADVANCED",
    seed: int = 0,
) -> dict[str, Any]:
    """SCENARIO_TYPE: OUTAGE_CONTINGENCY - Cognitive Level: DECIDE"""
    topic = str(source.get("primary_topic") or "real-time-management")
    subtopic = "Telephony Infrastructure Outage & BCP Execution"

    correct = (
        "Declare P1 Sev-1 telephony incident, initiate BCP carrier failover / backup trunk rerouting, enable emergency "
        "incident deflection banners on web portals, and transition idle voice agents to asynchronous back-office / email queue backlogs"
    )
    d1 = (
        "Instruct voice agents to remain completely idle at their desks waiting for lines to restore without touching back-office queues"
    )
    d2 = (
        "Send all 150 rostered agents home immediately on unpaid leave without establishing communication channels"
    )
    d3 = (
        "Manually mark all lost calls as 'Answered within SLA' in the ACD database to preserve team performance bonuses"
    )

    distractor_explanations = {
        d1: (
            "Misconception: Leaving agents idle during an outage wastes payroll and delays clearing omnichannel backlogs."
        ),
        d2: (
            "Misconception: Disbanding the frontline prevents rapid service recovery when telecom routes are restored and violates "
            "labor agreements."
        ),
        d3: (
            "Misconception: Altering historical telephony records is fraudulent and violates audit and governance policies."
        ),
    }

    question_text = (
        "Operational Scenario: At 11:15 AM, the primary SIP trunk carrier suffers an unexpected fiber severance, "
        "causing 100% of incoming customer calls to terminate in fast-busy signals. The CRM and agent desktop tools "
        "remain fully operational. Interval SLA drops instantly to 0% and repeat web contact submissions begin surging. "
        "According to standard WFM Incident Management governance, what is the immediate priority sequence?"
    )

    return {
        "question_type": "SCENARIO",
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "cognitive_level": "DECIDE",
        "scenario_type": "SERVICE_LEVEL_DROP",
        "skills_tested": ["rtm_incident_management", "telephony_outage_protocol", "bcp_execution"],
        "calculation_dependencies": [],
        "question_text": question_text,
        "correct_answer": correct,
        "distractors": [d1, d2, d3],
        "distractor_explanations": distractor_explanations,
        "explanation": (
            "Under WFM Outage and Business Continuity Protocols, immediate tactical steps are: (1) declare high-severity incident, "
            "(2) engage carrier failover, (3) activate self-service IVR/web deflection, and (4) redeploy active rostered agents to "
            "secondary asynchronous work streams."
        ),
        "tags": ["rtm", "incident-management", "outage", "bcp", "scenario"],
        "source_references": _source_refs(source),
        "operational_data": {
            "incident_type": "Carrier fiber cut",
            "impact": "100% inbound voice loss",
        },
        "generation_metadata": {
            "generated": True,
            "scenario_engine": "v2",
        },
    }


def build_attrition_capacity_scenario(
    source: Mapping[str, Any],
    difficulty: str = "ADVANCED",
    seed: int = 0,
) -> dict[str, Any]:
    """SCENARIO_TYPE: ATTRITION_SURGE - Cognitive Level: ANALYZE"""
    topic = str(source.get("primary_topic") or "staffing-and-training")
    subtopic = "Attrition Lead-Time Impact & Pipeline Waterfall Sizing"

    correct = (
        "Net deficit of approximately 24 productive FTEs (loss of 36 FTEs vs replacement intake of 12 FTEs), reducing "
        "productive frontline capacity to 176 FTEs and creating widespread SLA failure"
    )
    d1 = (
        "Zero net deficit because training academy throughput automatically scales up without adding recruitment classes"
    )
    d2 = (
        "Net surplus of 10 FTEs because departing agents are immediately replaced on their resignation notice date"
    )
    d3 = (
        "Net deficit of only 4 FTEs because attrition only impacts weekend shifts"
    )

    distractor_explanations = {
        d1: (
            "Misconception: Training throughput is bounded by classroom seats and trainer availability; capacity cannot scale "
            "without intentional pipeline lead-time planning."
        ),
        d2: (
            "Misconception: Recruits require 10 weeks of sourcing, classroom training, and nesting before reaching full productivity, "
            "creating an unavoidable staffing lag."
        ),
        d3: (
            "Misconception: Agent attrition reduces overall rostered headcount across all shifts and planning intervals."
        ),
    }

    question_text = (
        "Operational Scenario: A contact center requires 200 productive FTEs to handle steady-state volume. Historically, "
        "monthly voluntary attrition is 2.0% (4 FTEs/month). Due to a new competitive employer entering the local market, "
        "monthly attrition surges to 6.0% (12 FTEs/month). The recruitment-to-production pipeline has a 10-week lag "
        "(4 weeks recruitment, 4 weeks training academy, 2 weeks 50%-productive nesting). If hiring requisitions are not "
        "resized immediately, what is the projected net production FTE deficit at the end of 3 months (12 weeks) assuming "
        "replacement cohorts remain at historical 4 FTEs/month?"
    )

    return {
        "question_type": "SCENARIO",
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "cognitive_level": "ANALYZE",
        "scenario_type": "STAFFING_SHORTAGE",
        "skills_tested": ["attrition_waterfall", "hiring_lead_time", "capacity_gap_analysis"],
        "calculation_dependencies": [],
        "question_text": question_text,
        "correct_answer": correct,
        "distractors": [d1, d2, d3],
        "distractor_explanations": distractor_explanations,
        "explanation": (
            "Capacity Waterfall Analysis:\n"
            "At 12 FTEs/month attrition over 3 months = 36 departures.\n"
            "Historical replacement pipeline produces 4 FTEs/month = 12 arrivals.\n"
            "Net Deficit = 36 - 12 = 24 FTEs. Sizing hiring pipelines requires factoring in recruitment and nesting lead times."
        ),
        "tags": ["attrition", "capacity-planning", "recruitment", "training", "scenario"],
        "source_references": _source_refs(source),
        "operational_data": {
            "required_fte": 200,
            "departures_3mo": 36,
            "arrivals_3mo": 12,
            "net_deficit": 24,
        },
        "generation_metadata": {
            "generated": True,
            "scenario_engine": "v2",
        },
    }


def build_scheduling_efficiency_scenario(
    source: Mapping[str, Any],
    difficulty: str = "INTERMEDIATE",
    seed: int = 0,
) -> dict[str, Any]:
    """SCENARIO_TYPE: INTERVAL_COVERAGE_MISMATCH - Cognitive Level: APPLY"""
    intervals = [
        (10, 10), (12, 11), (15, 15), (20, 18),
        (25, 20), (30, 22), (28, 28), (22, 22),
        (18, 18), (14, 15), (10, 10), (8, 8),
    ]
    calc_res = execute_calculation("calculate_scheduling_efficiency", intervals=intervals)
    eff_pct = round(float(calc_res.result), 1)
    in_band = int(calc_res.outputs["intervals_in_band"])
    total_int = int(calc_res.outputs["total_intervals"])
    under_hrs = float(calc_res.outputs["total_under_hours"])

    correct = f"{eff_pct}% Scheduling Efficiency ({in_band} of {total_int} intervals within the ±15% tolerance band, with {under_hrs:.0f} hours under-scheduled)"
    d1 = f"100.0% Scheduling Efficiency because total scheduled hours were within 10% of total required hours"
    d2 = f"50.0% Scheduling Efficiency (counting only intervals with exact 100% hour match)"
    d3 = f"15.0% Scheduling Efficiency (confusing tolerance band range with efficiency score)"

    distractor_explanations = {
        d1: (
            "Misconception: Daily aggregate equivalence error. Scheduling efficiency is computed interval-by-interval; "
            "matching aggregate daily hours does not mean interval coverage is efficient."
        ),
        d2: (
            "Misconception: Requires exact zero-variance match rather than applying the standard industry ±15% tolerance band."
        ),
        d3: (
            "Misconception: Confuses the width of the tolerance band (±15%) with the resulting schedule efficiency score."
        ),
    }

    topic = str(source.get("primary_topic") or "scheduling-and-employee-convenience")
    subtopic = "Scheduling Efficiency & Tolerance Band Adherence"

    question_text = (
        f"Operational Scenario: A scheduler builds a daily schedule across 12 operational intervals with a standard "
        f"±15% tolerance band (0.85 to 1.15 coverage ratio). Across the 12 intervals, 10 intervals achieve coverage ratios "
        f"between 0.85 and 1.15, while 2 peak afternoon intervals achieve only 0.80 and 0.73 coverage (generating {under_hrs:.0f} "
        f"hours of under-staffing). Under Global WFM Standards, what is the Scheduling Efficiency score for this schedule?"
    )

    return {
        "question_type": "SCENARIO",
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "cognitive_level": "APPLY",
        "scenario_type": "INTERVAL_COVERAGE_MISMATCH",
        "skills_tested": ["scheduling_efficiency", "tolerance_band_analysis", "over_under_variance"],
        "calculation_dependencies": ["calculate_scheduling_efficiency"],
        "question_text": question_text,
        "correct_answer": correct,
        "distractors": [d1, d2, d3],
        "distractor_explanations": distractor_explanations,
        "explanation": (
            f"Approved Formula: Scheduling Efficiency % = (Intervals within Band / Total Intervals) × 100%\n"
            f"Calculation: ({in_band} / {total_int}) × 100% = {eff_pct}%\n"
            f"Standard tolerance band is typically [0.85, 1.15]. Intervals falling below 0.85 represent peak queue risk."
        ),
        "tags": ["scheduling", "efficiency", "coverage", "tolerance-band", "scenario"],
        "source_references": _source_refs(source),
        "operational_data": {
            "in_band_intervals": in_band,
            "total_intervals": total_int,
            "efficiency_percent": eff_pct,
            "under_hours": under_hrs,
        },
        "generation_metadata": {
            "generated": True,
            "scenario_engine": "v2",
            "calculation": {
                "verification_status": "VERIFIED",
                "calculation_key": "calculate_scheduling_efficiency",
                "inputs": {"intervals": intervals},
                "expected_result": str(calc_res.result),
                "result_unit": "%",
                "formula": calc_res.formula,
                "steps": calc_res.calculation_steps,
            },
        },
    }


def build_governance_reconciliation_scenario(
    source: Mapping[str, Any],
    difficulty: str = "ADVANCED",
    seed: int = 0,
) -> dict[str, Any]:
    """SCENARIO_TYPE: WORKLOAD_CAPACITY_MISMATCH - Cognitive Level: DECIDE"""
    topic = str(source.get("primary_topic") or "governance-reporting-and-audit")
    subtopic = "BPO Invoice Telemetry Reconciliation & Audit Governance"

    correct = (
        "Withhold payment on disputed hours pending joint audit: mandate ACD CDR session log reconciliation against physical "
        "badge-in/badge-out data, requiring vendor substantiation of legitimate offline billable time (training, system downtime) "
        "prior to settlement"
    )
    d1 = (
        "Immediately approve and pay the full invoice to maintain positive vendor relations without verification"
    )
    d2 = (
        "Unilaterally deduct 50% of the entire invoice as a punitive fine without examining session logs"
    )
    d3 = (
        "Discard ACD automated telephony telemetry and adopt manual paper punch-cards as the contractual golden source"
    )

    distractor_explanations = {
        d1: (
            "Misconception: Unconditionally paying unverified discrepancies violates corporate governance, audit standards, "
            "and fiduciary duties."
        ),
        d2: (
            "Misconception: Commercial contracts require formal dispute resolution with evidence-based reconciliation, "
            "not arbitrary punitive sanctions."
        ),
        d3: (
            "Misconception: ACD telephony telemetry is tamper-evident and represents the primary industry source of truth "
            "over manual attendance records."
        ),
    }

    question_text = (
        "Operational Scenario: During monthly BPO invoice reconciliation, the vendor bills for 18,500 Paid Present Hours (PPH) "
        "based on agent manual punch-clock records. However, the client's automated ACD telemetry logs record only 15,800 "
        "logged-in agent session hours across all queues, revealing an unexplained 2,700-hour discrepancy (14.6% variance). "
        "How should the enterprise WFM Governance and Audit team resolve this billing dispute?"
    )

    return {
        "question_type": "SCENARIO",
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "cognitive_level": "DECIDE",
        "scenario_type": "WORKLOAD_CAPACITY_MISMATCH",
        "skills_tested": ["bpo_billing_audit", "telemetry_reconciliation", "governance_compliance"],
        "calculation_dependencies": [],
        "question_text": question_text,
        "correct_answer": correct,
        "distractors": [d1, d2, d3],
        "distractor_explanations": distractor_explanations,
        "explanation": (
            "Under WFM Governance and BPO Audit Standards, billing discrepancies exceeding threshold (typically >1%) trigger "
            "formal dispute management: withholding the disputed portion while reconciling ACD session records with physical access "
            "and verified offline activity codes."
        ),
        "tags": ["governance", "audit", "bpo", "reconciliation", "billing", "scenario"],
        "source_references": _source_refs(source),
        "operational_data": {
            "billed_pph": 18500,
            "acd_pph": 15800,
            "discrepancy_hours": 2700,
        },
        "generation_metadata": {
            "generated": True,
            "scenario_engine": "v2",
        },
    }


SCENARIO_BUILDERS: list[Callable[..., dict[str, Any]]] = [
    build_shrinkage_scenario,
    build_occupancy_burnout_scenario,
    build_adherence_vs_conformance_scenario,
    build_staffing_shortage_action_scenario,
    build_aht_spike_scenario,
    build_volume_surge_forecast_scenario,
    build_overstaffing_tactical_scenario,
    build_interval_coverage_mismatch_scenario,
    build_financial_margin_scenario,
    build_service_level_calculation_scenario,
    build_multiskill_routing_scenario,
    build_vacation_planning_scenario,
    build_telephony_outage_scenario,
    build_attrition_capacity_scenario,
    build_scheduling_efficiency_scenario,
    build_governance_reconciliation_scenario,
]


def generate_scenario_question(
    source_record: Mapping[str, Any],
    difficulty: str = "INTERMEDIATE",
    scenario_type: str | None = None,
    created_by: str = "scenario-engine-v2",
    seed: int = 0,
) -> dict[str, Any]:
    """Generate a high-fidelity scenario question grounded in the supplied source record."""
    matching_builders = SCENARIO_BUILDERS
    if scenario_type:
        st_clean = scenario_type.strip().upper()
        # Filter builders whose default output matches scenario_type if possible
        matched = []
        for b in SCENARIO_BUILDERS:
            try:
                candidate = b(source_record, difficulty=difficulty, seed=seed)
                if candidate.get("scenario_type") == st_clean:
                    matched.append(b)
            except Exception:
                pass
        if matched:
            matching_builders = matched

    builder = matching_builders[seed % len(matching_builders)]
    result = builder(source_record, difficulty=difficulty, seed=seed)
    result["created_by"] = created_by
    return result
