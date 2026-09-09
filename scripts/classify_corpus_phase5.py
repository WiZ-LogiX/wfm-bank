import json
import sqlite3
import re
from datetime import datetime, timezone
from pathlib import Path
from collections import Counter, defaultdict

# Taxonomy Constants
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

CALCULATOR_MAP = {
    "erlang_c_staffing": ["interval-requirement-modeling"],
    "calculate_erlang_c_metrics": ["interval-requirement-modeling"],
    "apply_shrinkage": ["shrinkage-framework", "requirement-waterfall"],
    "calculate_shrinkage_rate": ["shrinkage-framework"],
    "calculate_shrinkage_hours": ["shrinkage-framework"],
    "calculate_multi_tier_shrinkage": ["shrinkage-framework"],
    "fte_with_shrinkage": ["shrinkage-framework", "requirement-waterfall"],
    "calculate_occupancy": ["occupancy-and-utilization"],
    "calculate_utilization": ["occupancy-and-utilization"],
    "calculate_availability": ["occupancy-and-utilization"],
    "calculate_adherence": ["schedule-adherence-and-conformance"],
    "calculate_conformance": ["schedule-adherence-and-conformance"],
    "calculate_workload": ["aht-and-concurrency", "volume-and-arrival-patterns"],
    "calculate_traffic_intensity": ["volume-and-arrival-patterns", "interval-requirement-modeling"],
    "calculate_effective_aht": ["aht-and-concurrency"],
    "coverage_rate": ["coverage-and-gap-analysis"],
    "headcount_to_fte": ["core-terminology-and-metrics", "capacity-waterfall"],
    "calculate_base_fte": ["requirement-waterfall"],
    "calculate_hourly_waterfall_forward": ["hourly-breakdown-model", "requirement-waterfall"],
    "calculate_hourly_waterfall_reverse": ["hourly-breakdown-model", "capacity-waterfall"],
    "calculate_direct_cost_pph": ["direct-cost-and-pph"],
    "calculate_estimated_gross_margin": ["gross-margin-and-profitability"],
    "calculate_gross_margin_sensitivity": ["gross-margin-and-profitability"],
    "calculate_scheduling_efficiency": ["scheduling-metrics-and-efficiency"],
    "calculate_required_production_hours": ["hourly-breakdown-model", "requirement-waterfall"],
}

print("Taxonomy definition loaded.")
