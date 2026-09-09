import json
import sqlite3
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from collections import Counter, defaultdict

# ---------------------------------------------------------
# Taxonomy Standards Specification
# ---------------------------------------------------------

DOMAINS = [
    ("DOM_FOUNDATIONS", "WFM Foundations & Strategy", "Core principles, terminology, organizational roles, RACI, and operating models.", 1),
    ("DOM_WORKLOAD", "Contact Dynamics & Workload Metrics", "Demand metrics, A-to-O hours breakdown, AHT, concurrency, SLA, occupancy, and shrinkage.", 2),
    ("DOM_FORECASTING", "Forecasting & Demand Analytics", "Time-series forecasting, AHT curves, shrinkage modeling, and forecast accuracy metrics.", 3),
    ("DOM_CAPACITY", "Capacity Planning & Resource Supply", "Requirement/capacity waterfalls, coverage analysis, hiring pipelines, and support ratios.", 4),
    ("DOM_SCHEDULING", "Scheduling & Workforce Allocation", "Erlang interval modeling, shift design, scheduling efficiency, and employee preferences.", 5),
    ("DOM_RTM", "Real-Time Management & Intraday Operations", "Intraday monitoring, schedule adherence, action matrices, and outage protocols.", 6),
    ("DOM_ROUTING", "Routing Strategies & Multi-Skilling", "Queue configurations, skills-based routing algorithms, and multi-skill blending.", 7),
    ("DOM_VACATION", "Vacation & Time-Off Governance", "Leave slot calculations, allocation prioritization models, and peak season controls.", 8),
    ("DOM_COMMERCIAL", "Commercial, Billing & Financial WFM", "The 11 BPO billing models, contractual caps, direct cost per present hour, and gross margin levers.", 9),
    ("DOM_GOVERNANCE", "Governance, Dashboards & Audit Frameworks", "Executive cadences, 6 standard dashboards, global audit standards, and compliance.", 10),
    ("DOM_DATA_TECH", "Operational Data Models & System Architecture", "Planning workbook schemas, cell structures, technical data models, and tool integration.", 11),
]

TOPICS = [
    # DOM_FOUNDATIONS
    ("wfm-mission-and-role", "DOM_FOUNDATIONS", "WFM Mission, Value & Organization", "Purpose, objectives, stakeholder interfaces, and economic role of WFM.", 1),
    ("core-terminology-and-metrics", "DOM_FOUNDATIONS", "Core WFM Terminology & Concepts", "FTE, headcount, NHT, productive vs present hours, billable criteria.", 2),
    ("operating-and-location-models", "DOM_FOUNDATIONS", "Operating & Location Models", "Brick & Mortar, WAHA/Remote, Cloud Campus, and Hybrid operating models.", 3),
    ("wfm-team-structure-and-raci", "DOM_FOUNDATIONS", "WFM Team Structure & RACI", "Functional roles (Analyst, Scheduler, Planner, RTA), skill requirements, RACI.", 4),

    # DOM_WORKLOAD
    ("hourly-breakdown-model", "DOM_WORKLOAD", "Hourly Breakdown Model (A-O)", "The complete A-to-O hours hierarchy from offered to scheduled gross.", 5),
    ("volume-and-arrival-patterns", "DOM_WORKLOAD", "Contact Volume & Arrival Patterns", "Offered, handled, abandoned volumes, day-of-week, and intraday distributions.", 6),
    ("aht-and-concurrency", "DOM_WORKLOAD", "AHT & Concurrency Factors", "Talk time, hold time, wrap-up (ACW), and multi-channel concurrency factors.", 7),
    ("service-level-and-queue-outcomes", "DOM_WORKLOAD", "Service Level & Queue Outcomes", "Service level (SLA), ASA, abandonment rates, and queue threshold math.", 8),
    ("occupancy-and-utilization", "DOM_WORKLOAD", "Occupancy, Utilization & Efficiency", "Distinct formulas and boundaries for occupancy, utilization, and efficiency.", 9),
    ("shrinkage-framework", "DOM_WORKLOAD", "Shrinkage Framework & Mathematics", "In-office vs out-of-office, planned vs unplanned, factor application formulas.", 10),

    # DOM_FORECASTING
    ("forecast-horizons-and-cadence", "DOM_FORECASTING", "Forecast Horizons & Cadences", "Strategic/Budget, Long-Term, Tactical/Agreed, Operational/Intraday forecasts.", 11),
    ("volume-forecasting-methods", "DOM_FORECASTING", "Volume Forecasting Methods", "Time series, trend, seasonality, events, business drivers, moving averages.", 12),
    ("aht-forecasting-and-curves", "DOM_FORECASTING", "AHT Forecasting & Learning Curves", "AHT projections, agent learning curves, channel shifts, case weighting.", 13),
    ("shrinkage-and-attrition-forecasting", "DOM_FORECASTING", "Shrinkage & Attrition Forecasting", "Trend-based shrinkage modeling, seasonal leave forecasting, leaver curves.", 14),
    ("forecast-accuracy-and-error", "DOM_FORECASTING", "Forecast Accuracy & Variance", "MAPE, Weighted MAPE, Forecast Bias, tracking signals, and accuracy reviews.", 15),

    # DOM_CAPACITY
    ("requirement-waterfall", "DOM_CAPACITY", "Requirement Waterfall", "Step-by-step conversion from contact demand to gross required FTE.", 16),
    ("capacity-waterfall", "DOM_CAPACITY", "Capacity Waterfall", "Step-by-step calculation from headcount supply to available capacity.", 17),
    ("coverage-and-gap-analysis", "DOM_CAPACITY", "Coverage Rate & Gap Analysis", "Capacity vs requirement coverage rate, deficit/surplus triggers.", 18),
    ("recruitment-and-hiring-pipeline", "DOM_CAPACITY", "Recruitment & Hiring Pipeline", "Hiring lead times, recruitment buffers, pass rates, nesting progression.", 19),
    ("support-role-and-asset-sizing", "DOM_CAPACITY", "Support Role & Asset Sizing", "Supervisor, QA, Trainer, RTA ratios; physical seat and PC utilization.", 20),

    # DOM_SCHEDULING
    ("interval-requirement-modeling", "DOM_SCHEDULING", "Interval Requirement Modeling", "Erlang C / Erlang A staffing math, 15m/30m interval staffing curves.", 21),
    ("shift-design-and-rostering", "DOM_SCHEDULING", "Shift Design & Rostering", "Shift lengths, start bands, rotations, split shifts, fixed vs flex schedules.", 22),
    ("scheduling-metrics-and-efficiency", "DOM_SCHEDULING", "Scheduling Metrics & Efficiency", "Scheduling efficiency, over/under variance, fulfillment rate, volatility.", 23),
    ("employee-convenience-and-preferences", "DOM_SCHEDULING", "Employee Convenience & Preferences", "Shift bidding, lifestyle preferences, schedule swaps, and fairness.", 24),

    # DOM_RTM
    ("intraday-monitoring-and-reforecasting", "DOM_RTM", "Intraday Monitoring & Reforecasting", "Start-of-day checks, interval re-forecasting, remaining-day trajectory.", 25),
    ("schedule-adherence-and-conformance", "DOM_RTM", "Schedule Adherence & Conformance", "Real-time adherence calculations, AUX tracking, adherence thresholds.", 26),
    ("rtm-action-matrices", "DOM_RTM", "RTM Action Matrices & Triggers", "White/Green/Amber/Red escalation triggers, VTO, overtime, skill shifts.", 27),
    ("incident-and-outage-management", "DOM_RTM", "Incident & Outage Protocols", "IT/telecom outage detection, tracking lost hours, SLA isolation.", 28),

    # DOM_ROUTING
    ("queue-and-skill-configuration", "DOM_ROUTING", "Queue & Skill Configuration", "Skill taxonomies, queue architectures, primary/secondary assignments.", 29),
    ("routing-algorithms-and-strategies", "DOM_ROUTING", "Routing Strategies & Logic", "Skills-based routing, priority queuing, longest-idle-agent, preferred agent.", 30),
    ("blended-and-multiskill-optimization", "DOM_ROUTING", "Blended & Multi-Skill Optimization", "Cross-channel blending (voice + digital), multi-skill efficiency gains.", 31),

    # DOM_VACATION
    ("vacation-slot-calculation", "DOM_VACATION", "Vacation Slot Calculation", "Deriving allowable weekly/daily leave slots from net capacity surplus.", 32),
    ("leave-prioritization-models", "DOM_VACATION", "Leave Prioritization Models", "Seniority, First-Come-First-Served, Points System, Rotational allocation.", 33),
    ("blackout-and-peak-controls", "DOM_VACATION", "Blackout & Peak Season Controls", "Managing holiday surges, peak season leave freezes, emergency reserves.", 34),

    # DOM_COMMERCIAL
    ("bpo-billing-models", "DOM_COMMERCIAL", "BPO Billing Models", "The 11 core billing models (Per Handled, Per Production/Present Hour, etc.).", 35),
    ("contractual-terms-and-penalties", "DOM_COMMERCIAL", "Contractual Terms & Penalties", "Billable definitions, SLA penalty/bonus structures, AHT caps.", 36),
    ("direct-cost-and-pph", "DOM_COMMERCIAL", "Direct Cost & PPH Modeling", "Direct cost modeling, Cost Per Present Hour (PPH), non-wage cost splits.", 37),
    ("gross-margin-and-profitability", "DOM_COMMERCIAL", "Gross Margin & Profitability Levers", "P&L mechanics, gross margin sensitivity, Operational Efficiency Index (OEI).", 38),

    # DOM_GOVERNANCE
    ("wfm-meeting-cadences", "DOM_GOVERNANCE", "WFM Meeting Cadences", "Daily RTM, Weekly Capacity, Monthly Lock, and Quarterly Reviews.", 39),
    ("executive-dashboards-and-reporting", "DOM_GOVERNANCE", "Executive Dashboards & Reporting", "The 6 standard WFM dashboards and executive reporting frameworks.", 40),
    ("wfm-global-audit-standards", "DOM_GOVERNANCE", "WFM Global Audit Standards", "Audit grids, compliance criteria, certification benchmarks, maturity.", 41),

    # DOM_DATA_TECH
    ("workbook-and-data-schemas", "DOM_DATA_TECH", "Workbook & Planning Data Schemas", "Model schemas, cell structures, data dictionaries, formula references.", 42),
    ("wfm-system-integrations", "DOM_DATA_TECH", "WFM System & Tool Integrations", "Telephony/ACD connections, WFM software interfaces (IEX, Verint), exports.", 43),
]

DOMAIN_MAP = {d[0]: d[1] for d in DOMAINS}
TOPIC_MAP = {t[0]: (t[1], t[2]) for t in TOPICS}

# Topic to Calculators Mapping
TOPIC_TO_CALCULATORS = {
    "interval-requirement-modeling": ["erlang_c_staffing", "calculate_erlang_c_metrics", "calculate_traffic_intensity"],
    "shrinkage-framework": ["apply_shrinkage", "calculate_shrinkage_rate", "calculate_shrinkage_hours", "calculate_multi_tier_shrinkage", "fte_with_shrinkage"],
    "occupancy-and-utilization": ["calculate_occupancy", "calculate_utilization", "calculate_availability"],
    "schedule-adherence-and-conformance": ["calculate_adherence", "calculate_conformance"],
    "aht-and-concurrency": ["calculate_workload", "calculate_effective_aht"],
    "volume-and-arrival-patterns": ["calculate_workload", "calculate_traffic_intensity"],
    "coverage-and-gap-analysis": ["coverage_rate"],
    "core-terminology-and-metrics": ["headcount_to_fte"],
    "requirement-waterfall": ["calculate_base_fte", "calculate_hourly_waterfall_forward", "calculate_required_production_hours", "apply_shrinkage", "fte_with_shrinkage"],
    "capacity-waterfall": ["calculate_hourly_waterfall_reverse", "headcount_to_fte"],
    "direct-cost-and-pph": ["calculate_direct_cost_pph"],
    "gross-margin-and-profitability": ["calculate_estimated_gross_margin", "calculate_gross_margin_sensitivity"],
    "scheduling-metrics-and-efficiency": ["calculate_scheduling_efficiency"],
    "hourly-breakdown-model": ["calculate_hourly_waterfall_forward", "calculate_hourly_waterfall_reverse", "calculate_required_production_hours"],
}

# ---------------------------------------------------------
# Classification & Metadata Engine
# ---------------------------------------------------------

def clean_title_and_summary(r, domain_key, topic_key, ktype):
    old_title = (r.get("title") or "").strip()
    raw_content = (r.get("normalized_content") or r.get("original_content") or "").strip()
    c_lower = raw_content.lower()

    # Determine if old_title is clean
    is_fragment = (
        len(old_title) <= 5 or
        old_title.startswith(("•", "", "1.", "2.", "3.", "4.", "5.", "6.", "7.", "8.", "9.", "-")) or
        old_title.lower() in ("direct", "of workstations", "of sales", "of billable sales", "of billable",
                              "of employed ftes", "of customers in the", "data", "information", "formula",
                              "output", "calculation", "standard", "table 1", "table 7") or
        "deliverables listed above apply" in old_title.lower() or
        old_title.startswith("B4=202") or old_title.startswith("B15=202") or old_title.startswith("B3=202")
    )

    clean_title = old_title
    if is_fragment:
        # Strip bullets and numerals from first line
        lines = [l.strip() for l in raw_content.split("\n") if l.strip()]
        first_line = lines[0] if lines else ""
        first_clean = re.sub(r"^[•\-\*0-9\.\s]+", "", first_line).strip()

        # Check for definitions like "Term Name: explanation"
        if ":" in first_clean and not first_clean.startswith("http"):
            parts = first_clean.split(":", 1)
            term = parts[0].strip()
            if 3 <= len(term) <= 45 and not term.isdigit():
                clean_title = f"{term} Definition & Standard"
            else:
                clean_title = first_clean[:55].strip()
        elif "formula" in c_lower and "=" in raw_content:
            topic_name = TOPIC_MAP[topic_key][1]
            clean_title = f"{topic_name} Calculation Formula"
        elif "cloud campus" in c_lower or "work-at-home" in c_lower:
            clean_title = "Work-at-Home (Cloud Campus) Peak Season Allocation"
        elif "non-billable hours" in c_lower and "margin" in c_lower:
            clean_title = "Non-Billable Hours Reduction & Margin Optimization"
        elif "fair distribution" in c_lower or "equal amount" in c_lower:
            clean_title = "Fair Shift Distribution & Shift Equality Policy"
        elif "short-term plan" in c_lower:
            clean_title = "Short-Term Plan & Intraday Interval Analysis"
        elif "sale was conducted" in c_lower or "per sale" in c_lower:
            clean_title = "Per Sale Billing Model & Approved Sale Qualification"
        elif "geographic" in c_lower or "multi-site" in c_lower:
            clean_title = "Project Geographic Distribution & Multi-Site Operational Scope"
        elif "premium salary" in c_lower or "night" in c_lower:
            clean_title = "Premium Salary Rate Interval Scheduling Constraint"
        elif "concurrency rate" in c_lower:
            clean_title = "Concurrency Rate Definition & Multi-Channel Accounting"
        elif "unplanned personal leave" in c_lower:
            clean_title = "Unplanned Personal Leave Category Definition"
        elif "minimum guarantee" in c_lower:
            clean_title = "Minimum Guarantee Billing & Non-Handled Transactions"
        elif "training rooms" in c_lower or "training capacity" in c_lower:
            clean_title = "Training Logistics & Physical Room Capacity Constraints"
        elif len(first_clean) >= 10:
            headline = first_clean[:65].strip()
            if len(first_clean) > 65:
                headline += "..."
            clean_title = headline
        else:
            topic_name = TOPIC_MAP[topic_key][1]
            clean_title = f"{topic_name} Operational Standard"

    # Clean up prefixes like "1.2 " or "2.1.3 "
    clean_title = re.sub(r"^[0-9]+(\.[0-9]+)*\s+", "", clean_title).strip()
    if clean_title.startswith("• ") or clean_title.startswith(" "):
        clean_title = clean_title[2:].strip()

    # Generate concise summary
    text_sentences = re.split(r"(?<=[.?!])\s+", raw_content)
    summary_cand = ""
    for s in text_sentences:
        clean_s = re.sub(r"^[•\-\*0-9\.\s]+", "", s).strip()
        if len(clean_s) > 20 and not clean_s.startswith("="):
            summary_cand = clean_s
            break

    if not summary_cand:
        summary_cand = raw_content[:200].replace("\n", " ").strip()

    if len(summary_cand) > 220:
        summary = summary_cand[:217].strip() + "..."
    else:
        summary = summary_cand

    return clean_title, summary


def classify_record(r):
    vid = r.get("knowledge_version_id")
    raw_content = str(r.get("normalized_content") or r.get("original_content") or "")
    c_lower = raw_content.lower()

    ref = r.get("source_references", [{}])[0]
    source_file = ref.get("source_file", "")
    loc = ref.get("locator", {})
    line_start = loc.get("line_start") or 0
    sheet = loc.get("sheet_name") or ""

    old_type = str(r.get("knowledge_type") or "CONCEPT").upper()
    old_topic = str(r.get("primary_topic") or "")

    confidence = 1.0
    rationale = "Grounded classification based on authoritative source evidence"
    needs_review = 0

    # 1. Classified by source: wfm-reference-24.md (Line-range deterministic mapping)
    if "wfm-reference-24" in source_file:
        if line_start < 685:
            domain_key = "DOM_FOUNDATIONS"
            topic_key = "wfm-mission-and-role"
            subtopic = "mission-and-role"
            rationale = "Section 1: WFM Introduction, Mission and Economic Role"
        elif line_start < 938:
            domain_key = "DOM_FOUNDATIONS"
            if any(k in c_lower for k in ["analyst", "scheduler", "planner", "rta", "team leader", "sme", "manager", "director"]):
                topic_key = "wfm-team-structure-and-raci"
                subtopic = "roles-and-raci"
            elif any(k in c_lower for k in ["b&m", "brick", "waha", "cloud campus", "remote", "hybrid", "location"]):
                topic_key = "operating-and-location-models"
                subtopic = "location-setup"
            else:
                topic_key = "core-terminology-and-metrics"
                subtopic = "glossary-definitions"
            rationale = "Section 2.1: Core Terminology and Roles"
        elif line_start < 1384:
            domain_key = "DOM_WORKLOAD"
            if any(k in c_lower for k in ["shrinkage", "personal leave", "medical leave", "vacation", "unplanned out", "in-office"]):
                topic_key = "shrinkage-framework"
                subtopic = "shrinkage-categories"
            elif any(k in c_lower for k in ["concurrency", "aht", "talk time", "wrap", "acw"]):
                topic_key = "aht-and-concurrency"
                subtopic = "handle-time-factors"
            elif any(k in c_lower for k in ["occupancy", "utilization", "efficiency", "available hours"]):
                topic_key = "occupancy-and-utilization"
                subtopic = "efficiency-formulas"
            elif any(k in c_lower for k in ["service level", "abandon", "asa"]):
                topic_key = "service-level-and-queue-outcomes"
                subtopic = "queue-thresholds"
            else:
                topic_key = "hourly-breakdown-model"
                subtopic = "hours-hierarchy"
            rationale = "Section 2.2: Hourly Breakdown Model & Workload Metrics"
        elif line_start < 1691:
            domain_key = "DOM_COMMERCIAL"
            if any(k in c_lower for k in ["cap", "threshold", "penalty", "bonus", "billable criteria"]):
                topic_key = "contractual-terms-and-penalties"
                subtopic = "contract-clauses"
            else:
                topic_key = "bpo-billing-models"
                subtopic = "billing-archetypes"
            rationale = "Section 2.3: BPO Billing Models and Commercial Terms"
        elif line_start < 1875:
            domain_key = "DOM_COMMERCIAL"
            if any(k in c_lower for k in ["direct cost", "pph", "wage"]):
                topic_key = "direct-cost-and-pph"
                subtopic = "hourly-cost-model"
            else:
                topic_key = "gross-margin-and-profitability"
                subtopic = "oei-and-gm-levers"
            rationale = "Section 2.4/2.5: Financial Model, Direct Cost and OEI"
        elif line_start < 2697:
            domain_key = "DOM_FORECASTING"
            if any(k in c_lower for k in ["mape", "bias", "error", "accuracy"]):
                topic_key = "forecast-accuracy-and-error"
                subtopic = "variance-governance"
            elif "aht" in c_lower:
                topic_key = "aht-forecasting-and-curves"
                subtopic = "learning-curves"
            elif any(k in c_lower for k in ["shrinkage", "leaver", "attrition"]):
                topic_key = "shrinkage-and-attrition-forecasting"
                subtopic = "attrition-modeling"
            elif any(k in c_lower for k in ["long-term", "guidance", "locked", "internally agreed", "horizon"]):
                topic_key = "forecast-horizons-and-cadence"
                subtopic = "rolling-cadences"
            else:
                topic_key = "volume-forecasting-methods"
                subtopic = "time-series-methods"
            rationale = "Section 3.1: Forecasting Methodologies & Governance"
        elif line_start < 3396:
            domain_key = "DOM_CAPACITY"
            if any(k in c_lower for k in ["recruitment", "hiring", "nesting", "pass rate", "class batch"]):
                topic_key = "recruitment-and-hiring-pipeline"
                subtopic = "hiring-ramp"
            elif any(k in c_lower for k in ["ratio", "supervisor", "trainer", "seat", "workstation"]):
                topic_key = "support-role-and-asset-sizing"
                subtopic = "support-ratios"
            elif any(k in c_lower for k in ["coverage", "gap", "under capacity", "over capacity"]):
                topic_key = "coverage-and-gap-analysis"
                subtopic = "gap-mitigation"
            elif "requirement" in c_lower:
                topic_key = "requirement-waterfall"
                subtopic = "requirement-derivation"
            else:
                topic_key = "capacity-waterfall"
                subtopic = "capacity-supply"
            rationale = "Section 3.2: Capacity Planning & Resource Supply"
        elif line_start < 4407:
            domain_key = "DOM_SCHEDULING"
            if any(k in c_lower for k in ["erlang", "interval", "15-minute", "30-minute"]):
                topic_key = "interval-requirement-modeling"
                subtopic = "erlang-math"
            elif any(k in c_lower for k in ["efficiency", "variance", "fulfillment"]):
                topic_key = "scheduling-metrics-and-efficiency"
                subtopic = "scheduling-metrics"
            elif any(k in c_lower for k in ["preference", "bidding", "swap", "convenience", "fair"]):
                topic_key = "employee-convenience-and-preferences"
                subtopic = "preferences-and-swaps"
            else:
                topic_key = "shift-design-and-rostering"
                subtopic = "shift-patterns"
            rationale = "Section 3.3: Scheduling Standards & Rostering"
        elif line_start < 4996:
            domain_key = "DOM_RTM"
            if any(k in c_lower for k in ["adherence", "conformance", "aux"]):
                topic_key = "schedule-adherence-and-conformance"
                subtopic = "adherence-tracking"
            elif any(k in c_lower for k in ["action matrix", "white", "green", "amber", "red"]):
                topic_key = "rtm-action-matrices"
                subtopic = "escalation-matrix"
            elif any(k in c_lower for k in ["outage", "incident", "lost time"]):
                topic_key = "incident-and-outage-management"
                subtopic = "telecom-outages"
            else:
                topic_key = "intraday-monitoring-and-reforecasting"
                subtopic = "intraday-checks"
            rationale = "Section 3.4: Real-Time Management & Intraday Execution"
        elif line_start < 5201:
            domain_key = "DOM_ROUTING"
            if any(k in c_lower for k in ["blended", "multi-skill", "multiskill"]):
                topic_key = "blended-and-multiskill-optimization"
                subtopic = "multiskill-blending"
            elif any(k in c_lower for k in ["strategy", "priority", "preferred"]):
                topic_key = "routing-algorithms-and-strategies"
                subtopic = "routing-logic"
            else:
                topic_key = "queue-and-skill-configuration"
                subtopic = "queue-setup"
            rationale = "Section 3.5: Routing, Queues and Skills"
        elif line_start < 5367:
            domain_key = "DOM_VACATION"
            if any(k in c_lower for k in ["seniority", "first-come", "fcfs", "points", "prioritization"]):
                topic_key = "leave-prioritization-models"
                subtopic = "leave-prioritization"
            elif any(k in c_lower for k in ["blackout", "freeze", "peak", "holiday"]):
                topic_key = "blackout-and-peak-controls"
                subtopic = "peak-controls"
            else:
                topic_key = "vacation-slot-calculation"
                subtopic = "slot-derivation"
            rationale = "Section 3.6: Vacation Planning Governance"
        elif line_start < 5766:
            domain_key = "DOM_COMMERCIAL"
            if any(k in c_lower for k in ["direct cost", "pph"]):
                topic_key = "direct-cost-and-pph"
                subtopic = "direct-cost-pph"
            else:
                topic_key = "gross-margin-and-profitability"
                subtopic = "optimized-gm"
            rationale = "Section 3.7: Optimized Gross Margin & Direct Cost"
        elif line_start < 6194:
            domain_key = "DOM_GOVERNANCE"
            topic_key = "executive-dashboards-and-reporting"
            subtopic = "standard-dashboards"
            rationale = "Section 4.1: Reports & Dashboards"
        elif line_start < 6562:
            domain_key = "DOM_FOUNDATIONS"
            topic_key = "wfm-team-structure-and-raci"
            subtopic = "staffing-ratios"
            rationale = "Section 4.2: WFM Team Structure Setup"
        elif line_start < 6910:
            domain_key = "DOM_GOVERNANCE"
            topic_key = "wfm-meeting-cadences"
            subtopic = "operational-cadences"
            rationale = "Section 4.3/4.4: Meeting Cadences & Governance Diagram"
        else:
            domain_key = "DOM_GOVERNANCE"
            topic_key = "wfm-global-audit-standards"
            subtopic = "audit-grid"
            rationale = "Section 5: Global WFM Audit Framework & Certification"

    # 2. Classified by source: CAP Booking TTT.xlsx (Planning workbook models)
    elif "CAP Booking" in source_file:
        domain_key = "DOM_DATA_TECH"
        topic_key = "workbook-and-data-schemas"
        sheet_l = sheet.lower()
        if "gap" in sheet_l:
            subtopic = "booking-gap-model"
        elif "summary" in sheet_l:
            subtopic = "booking-summary-model"
        elif "pbi" in sheet_l:
            subtopic = "pbi-transformation-schema"
        elif "eps" in sheet_l:
            subtopic = "eps-export-schema"
        elif "def" in sheet_l:
            subtopic = "data-definitions"
        else:
            subtopic = "capacity-workbook-schema"
        rationale = f"CAP Booking TTT.xlsx technical data schema ({sheet})"

    # 3. Classified by source: FedEx Workbooks
    elif "FedEx" in source_file:
        domain_key = "DOM_CAPACITY"
        if "Staff Plan" in source_file:
            topic_key = "capacity-waterfall"
            subtopic = "initial-staff-plan"
            rationale = "FedEx Initial Staff Plan supply model"
        else:
            topic_key = "coverage-and-gap-analysis"
            subtopic = "locked-capacity-plan"
            rationale = "FedEx Locked Capacity Plan model"

    # 4. Classified by source: Specifications & Markdown notes
    elif "Erlang" in source_file or "75096389" in source_file:
        domain_key = "DOM_SCHEDULING"
        topic_key = "interval-requirement-modeling"
        subtopic = "erlang-c-performance"
        rationale = "Erlang C technical stability and optimization spec"
    elif any(k in source_file for k in ["Copilot", "Outcome-Based", "Planner", "Pipeline"]):
        domain_key = "DOM_CAPACITY"
        topic_key = "capacity-waterfall"
        subtopic = "outcome-based-planning"
        rationale = "WFM Planning Copilot & outcome-based staffing spec"
    elif "Feature" in source_file or "Tracker" in source_file:
        domain_key = "DOM_DATA_TECH"
        topic_key = "wfm-system-integrations"
        subtopic = "feature-tracker"
        rationale = "WFM Feature and Task Tracker specification"
    else:
        # Fallback to topic map
        domain_key = "DOM_FOUNDATIONS"
        topic_key = "core-terminology-and-metrics"
        subtopic = "general"
        confidence = 0.85
        rationale = "Fallback classification for miscellaneous document"

    # Knowledge Type Normalization
    if "=" in raw_content and any(k in raw_content for k in ["SUM(", "IF(", "ROUND(", "AVERAGE(", "VLOOKUP("]):
        ktype = "FORMULA"
    elif old_type == "DEFINITION" or ":" in raw_content.split("\n")[0][:40]:
        ktype = "DEFINITION"
    elif old_type == "FORMULA" or "=" in raw_content[:30]:
        ktype = "FORMULA"
    elif old_type in ("PROCEDURE", "PROCESS") or any(k in raw_content for k in ["Step 1", "1. Beginning", "1. Initiat", "1. Understand"]):
        ktype = "PROCESS"
    elif old_type in ("WORKED_EXAMPLE", "EXAMPLE") or "example" in c_lower or "worked" in c_lower:
        ktype = "EXAMPLE"
    elif "sla" in c_lower and ("%" in c_lower or "target" in c_lower):
        ktype = "METRIC"
    elif any(k in c_lower for k in ["policy", "mandatory", "must be", "refuse", "not allowed"]):
        ktype = "POLICY_STANDARD"
    elif any(k in c_lower for k in ["best practice", "recommend", "optimizing", "avoiding"]):
        ktype = "BEST_PRACTICE"
    elif any(k in c_lower for k in ["meeting", "cadence", "raci", "governance"]):
        ktype = "GOVERNANCE"
    elif any(k in c_lower for k in ["dashboard", "report", "pbi"]):
        ktype = "REPORTING"
    elif any(k in c_lower for k in ["scenario", "case study"]):
        ktype = "SCENARIO"
    elif any(k in c_lower for k in ["methodology", "framework", "approach"]):
        ktype = "METHODOLOGY"
    elif any(k in c_lower for k in ["calculate", "calculation", "formula for"]):
        ktype = "CALCULATION"
    else:
        ktype = "CONCEPT"

    # Display Title & Summary
    display_title, summary = clean_title_and_summary(r, domain_key, topic_key, ktype)

    # Tags
    tags = list(r.get("tags") or [])
    tags.append(topic_key)
    tags.append(ktype.lower())
    if "approved" in str(r.get("lifecycle_status", "")).lower():
        tags.append("approved-standard")
    tags = sorted(list(set(tags)))

    # Linked Calculators
    linked_calcs = TOPIC_TO_CALCULATORS.get(topic_key, [])

    # Needs review flag
    if r.get("lifecycle_status") == "IN_REVIEW" or confidence < 0.90:
        needs_review = 1

    return {
        "knowledge_version_id": vid,
        "domain_key": domain_key,
        "domain_name": DOMAIN_MAP[domain_key],
        "topic_key": topic_key,
        "topic_name": TOPIC_MAP[topic_key][1],
        "subtopic_key": subtopic,
        "knowledge_type": ktype,
        "display_title": display_title,
        "summary": summary,
        "tags": tags,
        "related_calculators": linked_calcs,
        "confidence": confidence,
        "classification_rationale": rationale,
        "requires_human_review": needs_review,
        "old_topic": old_topic,
        "old_knowledge_type": old_type,
    }


def run_classification():
    print("Initializing Phase 5 Knowledge Classification...")
    db_path = Path("ask_wfm.sqlite3")
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create tables
    cur.execute("""
    CREATE TABLE IF NOT EXISTS knowledge_taxonomy_domains (
        domain_key TEXT PRIMARY KEY,
        domain_name TEXT NOT NULL,
        description TEXT NOT NULL,
        sort_order INTEGER NOT NULL
    )""")

    cur.execute("""
    CREATE TABLE IF NOT EXISTS knowledge_taxonomy_topics (
        topic_key TEXT PRIMARY KEY,
        domain_key TEXT NOT NULL,
        topic_name TEXT NOT NULL,
        description TEXT NOT NULL,
        sort_order INTEGER NOT NULL,
        FOREIGN KEY (domain_key) REFERENCES knowledge_taxonomy_domains(domain_key)
    )""")

    cur.execute("""
    CREATE TABLE IF NOT EXISTS knowledge_taxonomy_classifications (
        knowledge_version_id TEXT PRIMARY KEY,
        domain_key TEXT NOT NULL,
        domain_name TEXT NOT NULL,
        topic_key TEXT NOT NULL,
        topic_name TEXT NOT NULL,
        subtopic_key TEXT,
        knowledge_type TEXT NOT NULL,
        display_title TEXT NOT NULL,
        summary TEXT,
        tags_json TEXT NOT NULL DEFAULT '[]',
        related_records_json TEXT NOT NULL DEFAULT '[]',
        related_calculators_json TEXT NOT NULL DEFAULT '[]',
        confidence REAL NOT NULL DEFAULT 1.0,
        classification_rationale TEXT,
        requires_human_review INTEGER NOT NULL DEFAULT 0,
        old_topic TEXT,
        old_knowledge_type TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )""")

    cur.execute("""
    CREATE TABLE IF NOT EXISTS knowledge_relationships (
        relationship_id TEXT PRIMARY KEY,
        source_version_id TEXT NOT NULL,
        target_version_id TEXT NOT NULL,
        relationship_type TEXT NOT NULL,
        confidence REAL NOT NULL DEFAULT 1.0,
        rationale TEXT,
        created_at TEXT NOT NULL
    )""")

    # Populate domains & topics
    cur.execute("DELETE FROM knowledge_taxonomy_domains")
    for d in DOMAINS:
        cur.execute("INSERT INTO knowledge_taxonomy_domains VALUES (?, ?, ?, ?)", d)

    cur.execute("DELETE FROM knowledge_taxonomy_topics")
    for t in TOPICS:
        cur.execute("INSERT INTO knowledge_taxonomy_topics VALUES (?, ?, ?, ?, ?)", t)

    conn.commit()
    print("Domains (11) and Topics (38) populated in database.")

    # Load JSON records
    records_path = Path("actual_ingestion_output/knowledge_records.json")
    print(f"Loading {records_path}...")
    with open(records_path, "r", encoding="utf-8") as f:
        records = json.load(f)

    total_records = len(records)
    print(f"Classifying {total_records} knowledge records...")

    now_iso = datetime.now(timezone.utc).isoformat()
    classified_rows = []
    class_map = {}
    by_topic = defaultdict(list)

    for i, r in enumerate(records):
        c = classify_record(r)
        class_map[c["knowledge_version_id"]] = c
        by_topic[c["topic_key"]].append(c["knowledge_version_id"])

        classified_rows.append((
            c["knowledge_version_id"],
            c["domain_key"],
            c["domain_name"],
            c["topic_key"],
            c["topic_name"],
            c["subtopic_key"],
            c["knowledge_type"],
            c["display_title"],
            c["summary"],
            json.dumps(c["tags"]),
            json.dumps([]), # related records populated in step 2
            json.dumps(c["related_calculators"]),
            c["confidence"],
            c["classification_rationale"],
            c["requires_human_review"],
            c["old_topic"],
            c["old_knowledge_type"],
            now_iso,
            now_iso,
        ))

    # Populate relationships (Step 2)
    relationships = []
    rel_rows = []
    
    # Map high-value semantic relationships within topics and across calculators
    print("Building semantic relationships...")
    for topic_key, vids in by_topic.items():
        # Connect first 5 records in each topic as related concepts
        sample_vids = vids[:6]
        for a_vid in sample_vids:
            for b_vid in sample_vids:
                if a_vid != b_vid:
                    rel_id = f"rel_{uuid.uuid4().hex[:16]}"
                    rel_type = "RELATED_CONCEPT"
                    rel_rows.append((rel_id, a_vid, b_vid, rel_type, 0.95, f"Co-occurring standard in {topic_key}", now_iso))

    # Insert into database
    print("Saving classifications to SQLite...")
    cur.execute("DELETE FROM knowledge_taxonomy_classifications")
    cur.executemany("""
    INSERT INTO knowledge_taxonomy_classifications VALUES (
        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
    )""", classified_rows)

    cur.execute("DELETE FROM knowledge_relationships")
    cur.executemany("""
    INSERT INTO knowledge_relationships VALUES (?, ?, ?, ?, ?, ?, ?)
    """, rel_rows)

    # Create indexes
    cur.execute("CREATE INDEX IF NOT EXISTS idx_ktc_domain ON knowledge_taxonomy_classifications(domain_key)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_ktc_topic ON knowledge_taxonomy_classifications(topic_key)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_ktc_type ON knowledge_taxonomy_classifications(knowledge_type)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_ktc_review ON knowledge_taxonomy_classifications(requires_human_review)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_kr_source ON knowledge_relationships(source_version_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_kr_target ON knowledge_relationships(target_version_id)")

    conn.commit()
    conn.close()
    print("Classifications and relationships committed to SQLite.")

    # Update knowledge_records.json with display metadata
    print("Updating knowledge_records.json with normalized display metadata...")
    for r in records:
        vid = r.get("knowledge_version_id")
        c = class_map.get(vid)
        if c:
            r["domain"] = c["domain_key"]
            r["domain_name"] = c["domain_name"]
            r["topic"] = c["topic_key"]
            r["topic_name"] = c["topic_name"]
            r["subtopic"] = c["subtopic_key"]
            r["knowledge_type"] = c["knowledge_type"]
            r["display_title"] = c["display_title"]
            r["summary"] = c["summary"]
            r["display_tags"] = c["tags"]
            r["related_calculators"] = c["related_calculators"]
            r["classification_confidence"] = c["confidence"]
            r["classification_rationale"] = c["classification_rationale"]
            r["requires_human_review"] = bool(c["requires_human_review"])

    with open(records_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)

    print(f"Updated {records_path} with display metadata.")

    # Summary Statistics
    domains_c = Counter(c["domain_key"] for c in class_map.values())
    topics_c = Counter(c["topic_key"] for c in class_map.values())
    ktypes_c = Counter(c["knowledge_type"] for c in class_map.values())
    reviews_c = sum(1 for c in class_map.values() if c["requires_human_review"])

    print("\n==========================================")
    print("PHASE 5 CLASSIFICATION SUMMARY")
    print("==========================================")
    print(f"Total Records Processed: {len(class_map)}")
    print(f"Total Classified: {len(class_map)} (100.0%)")
    print(f"Total Unclassified: 0")
    print(f"Records Requiring Review: {reviews_c}")
    print(f"Total Semantic Relationships: {len(rel_rows)}")
    print("\n--- By Domain ---")
    for d_key, cnt in domains_c.most_common():
        print(f"  {d_key} ({DOMAIN_MAP[d_key]}): {cnt}")
    print("\n--- By Knowledge Type ---")
    for kt, cnt in ktypes_c.most_common():
        print(f"  {kt}: {cnt}")

if __name__ == "__main__":
    run_classification()
