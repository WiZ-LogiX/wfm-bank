"""
WFM Platform Calculator Specifications & Metadata
=================================================
Declarative catalog of supported deterministic WFM calculations,
grouped by operational domain with parameter definitions, units,
and standard defaults.
"""

from __future__ import annotations

from typing import Any

CALCULATOR_SPECS: list[dict[str, Any]] = [
    # --- STAFFING DOMAIN ---
    {
        "key": "fte_with_shrinkage",
        "name": "FTE Requirement with Shrinkage",
        "domain": "STAFFING",
        "description": "Calculate gross required FTE inflated for agent unavailability (shrinkage).",
        "formula": "FTE = (Workload × AHT) / (Interval × (1 - Shrinkage Rate))",
        "inputs": [
            {"id": "workload", "label": "Offered / Handled Workload", "unit": "contacts", "default": 1000, "step": 10, "min": 1},
            {"id": "aht_minutes", "label": "Average Handle Time (AHT)", "unit": "minutes", "default": 5.0, "step": 0.1, "min": 0.01},
            {"id": "interval_minutes", "label": "Planning Interval Duration", "unit": "minutes", "default": 60.0, "step": 15, "min": 1},
            {"id": "shrinkage_rate", "label": "Shrinkage Rate (e.g. 0.30 for 30%)", "unit": "ratio or %", "default": 0.30, "step": 0.01, "min": 0.0, "max": 0.99},
        ],
        "notes": "Uses standard linear net-to-gross shrinkage inflation. Never multiply by (1 + S).",
    },
    {
        "key": "calculate_base_fte",
        "name": "Base Un-inflated FTE",
        "domain": "STAFFING",
        "description": "Calculate net full-time equivalents required to handle pure contact workload without shrinkage.",
        "formula": "Base FTE = Workload Minutes / Interval Minutes",
        "inputs": [
            {"id": "workload_minutes", "label": "Total Workload Minutes", "unit": "minutes", "default": 5000.0, "step": 10, "min": 1},
            {"id": "interval_duration_minutes", "label": "Interval Duration", "unit": "minutes", "default": 60.0, "step": 15, "min": 1},
        ],
        "notes": "Direct net staffing requirement before shrinkage or occupancy adjustments.",
    },
    {
        "key": "headcount_to_fte",
        "name": "Headcount to FTE Converter",
        "domain": "STAFFING",
        "description": "Convert physical agent headcount to Full-Time Equivalents (FTE).",
        "formula": "FTE = (Headcount × Weekly Paid Hours) / Standard Weekly Hours",
        "inputs": [
            {"id": "headcount", "label": "Physical Headcount", "unit": "agents", "default": 50, "step": 1, "min": 1},
            {"id": "weekly_paid_hours", "label": "Weekly Paid Hours per Agent", "unit": "hours", "default": 40.0, "step": 1, "min": 1},
            {"id": "standard_weekly_fte_hours", "label": "Standard FTE Weekly Hours", "unit": "hours", "default": 40.0, "step": 1, "min": 1},
        ],
        "notes": "Standardizes mixed full-time and part-time employee schedules.",
    },
    {
        "key": "coverage_rate",
        "name": "Capacity Coverage Rate",
        "domain": "STAFFING",
        "description": "Determine coverage percentage of supplied hours against required capacity.",
        "formula": "Coverage Rate = Supplied Hours / Required Hours",
        "inputs": [
            {"id": "supplied_hours", "label": "Supplied / Scheduled Hours", "unit": "hours", "default": 950.0, "step": 10, "min": 0},
            {"id": "required_hours", "label": "Required Capacity Hours", "unit": "hours", "default": 1000.0, "step": 10, "min": 1},
        ],
        "notes": "Coverage ≥ 100% indicates fully staffed or surplus capacity.",
    },
    {
        "key": "calculate_shrinkage_rate",
        "name": "Shrinkage Rate",
        "domain": "STAFFING",
        "description": "Calculate shrinkage percentage from shrinkage hours and total base hours.",
        "formula": "Shrinkage Rate = Shrinkage Hours / Base Hours",
        "inputs": [
            {"id": "shrinkage_hours", "label": "Total Shrinkage Hours", "unit": "hours", "default": 120.0, "step": 5, "min": 0},
            {"id": "base_hours", "label": "Total Base Hours", "unit": "hours", "default": 400.0, "step": 10, "min": 0.1},
        ],
        "notes": "Reflects the total percentage of paid time agents are unavailable for productive work.",
    },
    {
        "key": "apply_shrinkage",
        "name": "Single-Tier Staffing Inflation",
        "domain": "STAFFING",
        "description": "Inflate net required hours or FTE to gross hours/FTE.",
        "formula": "Gross = Net / (1 - Shrinkage Rate)",
        "inputs": [
            {"id": "net_fte_or_hours", "label": "Net FTE or Hours", "unit": "FTE / hours", "default": 50.0, "step": 1, "min": 0.1},
            {"id": "shrinkage_rate", "label": "Shrinkage Rate", "unit": "ratio or %", "default": 0.28, "step": 0.01, "min": 0, "max": 0.99},
        ],
        "notes": "Standard single-tier gross staffing inflation.",
    },
    {
        "key": "calculate_multi_tier_shrinkage",
        "name": "Multi-Tier Compound Shrinkage",
        "domain": "STAFFING",
        "description": "Compound staffing inflation across in-office, unplanned out-office, and planned out-office tiers.",
        "formula": "Gross = Net / ((1 - InOffice) × (1 - Unplanned) × (1 - Planned))",
        "inputs": [
            {"id": "net_workload", "label": "Net Workload / Base FTE", "unit": "FTE", "default": 50.0, "step": 1, "min": 1},
            {"id": "in_office_rate", "label": "In-Office Shrinkage Rate", "unit": "ratio (e.g. 0.10)", "default": 0.10, "step": 0.01, "min": 0, "max": 0.99},
            {"id": "unplanned_out_office_rate", "label": "Unplanned Out-Office Rate", "unit": "ratio (e.g. 0.08)", "default": 0.08, "step": 0.01, "min": 0, "max": 0.99},
            {"id": "planned_out_office_rate", "label": "Planned Out-Office Rate", "unit": "ratio (e.g. 0.12)", "default": 0.12, "step": 0.01, "min": 0, "max": 0.99},
        ],
        "notes": "Rigorous compounding ensures tiers do not dilute or overlap unproductively.",
    },
    {
        "key": "calculate_erlang_c_metrics",
        "name": "Erlang C Performance Metrics",
        "domain": "STAFFING",
        "description": "Compute probability of wait, Service Level %, ASA, and occupancy for specified agent staffing.",
        "formula": "Erlang C M/M/c queuing formulation",
        "inputs": [
            {"id": "offered_volume", "label": "Offered Calls", "unit": "calls", "default": 200, "step": 10, "min": 1},
            {"id": "aht_seconds", "label": "AHT", "unit": "seconds", "default": 180.0, "step": 5, "min": 1},
            {"id": "interval_seconds", "label": "Interval Duration", "unit": "seconds", "default": 1800.0, "step": 60, "min": 1},
            {"id": "target_seconds", "label": "Service Level Threshold", "unit": "seconds", "default": 20.0, "step": 1, "min": 1},
            {"id": "num_agents", "label": "Scheduled Agents (c)", "unit": "agents", "default": 25, "step": 1, "min": 1},
        ],
        "notes": "Calculates queuing probability and SLA for voice inbound queues.",
    },
    {
        "key": "erlang_c_staffing",
        "name": "Erlang C Staffing Solver",
        "domain": "STAFFING",
        "description": "Find minimum agents to satisfy target Service Level and stay below max occupancy.",
        "formula": "Deterministic search for min agents c satisfying SL ≥ target and Occ ≤ max",
        "inputs": [
            {"id": "offered_volume", "label": "Offered Calls", "unit": "calls", "default": 200, "step": 10, "min": 1},
            {"id": "aht_seconds", "label": "AHT", "unit": "seconds", "default": 180.0, "step": 5, "min": 1},
            {"id": "interval_seconds", "label": "Interval Duration", "unit": "seconds", "default": 1800.0, "step": 60, "min": 1},
            {"id": "target_service_level", "label": "Target Service Level", "unit": "ratio (e.g. 0.80)", "default": 0.80, "step": 0.05, "min": 0.1, "max": 0.99},
            {"id": "target_seconds", "label": "Service Level Threshold Time", "unit": "seconds", "default": 20.0, "step": 1, "min": 1},
            {"id": "max_occupancy", "label": "Maximum Occupancy Cap", "unit": "ratio (e.g. 0.85)", "default": 0.85, "step": 0.05, "min": 0.1, "max": 1.0},
        ],
        "notes": "Determines required net agent staffing for inbound voice queues.",
    },

    # --- PERFORMANCE DOMAIN ---
    {
        "key": "calculate_occupancy",
        "name": "Agent Occupancy",
        "domain": "PERFORMANCE",
        "description": "Calculate the proportion of logged-in productive time agents spend actively handling contacts.",
        "formula": "Occupancy = Transaction Hours / Production Hours",
        "inputs": [
            {"id": "transaction_hours", "label": "Transaction Hours (Talk + Hold + ACW)", "unit": "hours", "default": 75.0, "step": 1, "min": 0},
            {"id": "production_hours", "label": "Total Production Hours (Logged-in time)", "unit": "hours", "default": 90.0, "step": 1, "min": 0.1},
        ],
        "notes": "Occupancy + Availability = 100%. Target range is typically 80%–85%.",
    },
    {
        "key": "calculate_availability",
        "name": "Agent Availability",
        "domain": "PERFORMANCE",
        "description": "Calculate availability percentage (idle waiting for contacts) from available and production hours.",
        "formula": "Availability = Available Hours / Production Hours",
        "inputs": [
            {"id": "available_hours", "label": "Available / Ready Hours", "unit": "hours", "default": 15.0, "step": 1, "min": 0},
            {"id": "production_hours", "label": "Total Production Hours", "unit": "hours", "default": 90.0, "step": 1, "min": 0.1},
        ],
        "notes": "Availability represents idle buffer capacity preventing queue spikes.",
    },
    {
        "key": "calculate_required_production_hours",
        "name": "Required Production Hours (Occupancy Cap)",
        "domain": "PERFORMANCE",
        "description": "Determine production hours required to handle transaction workload at a target occupancy ceiling.",
        "formula": "Production Hours = Transaction Hours / Target Occupancy",
        "inputs": [
            {"id": "transaction_hours", "label": "Transaction Hours", "unit": "hours", "default": 75.0, "step": 1, "min": 0},
            {"id": "target_occupancy", "label": "Target Occupancy Ceiling", "unit": "ratio (e.g. 0.85)", "default": 0.85, "step": 0.01, "min": 0.1, "max": 1.0},
        ],
        "notes": "Prevents agent burnout by sizing hours to safe occupancy levels.",
    },
    {
        "key": "calculate_utilization",
        "name": "Agent Utilization",
        "domain": "PERFORMANCE",
        "description": "Calculate agent utilization: ratio of productive time to total present scheduled time (excl. NHT).",
        "formula": "Utilization = Production Hours / Present Hours (excl. NHT)",
        "inputs": [
            {"id": "production_hours", "label": "Production Hours", "unit": "hours", "default": 34.0, "step": 0.5, "min": 0},
            {"id": "present_hours_excl_nht", "label": "Present Hours (excl. NHT)", "unit": "hours", "default": 40.0, "step": 0.5, "min": 0.1},
        ],
        "notes": "Distinct from Occupancy: includes break, coaching, and meeting shrinkage in the denominator.",
    },
    {
        "key": "calculate_adherence",
        "name": "Schedule Adherence",
        "domain": "PERFORMANCE",
        "description": "Measure exact temporal alignment of actual agent states to scheduled activity.",
        "formula": "Adherence = In-Adherence Minutes / Scheduled Minutes",
        "inputs": [
            {"id": "in_adherence_minutes", "label": "In-Adherence Time", "unit": "minutes", "default": 430.0, "step": 1, "min": 0},
            {"id": "scheduled_minutes", "label": "Scheduled Time", "unit": "minutes", "default": 480.0, "step": 1, "min": 1},
        ],
        "notes": "Evaluates whether agents were in the right state at the right time.",
    },
    {
        "key": "calculate_conformance",
        "name": "Schedule Conformance",
        "domain": "PERFORMANCE",
        "description": "Measure total delivered hours volume relative to scheduled hours regardless of timing.",
        "formula": "Conformance = Delivered Minutes / Scheduled Minutes",
        "inputs": [
            {"id": "total_delivered_minutes", "label": "Delivered Time", "unit": "minutes", "default": 475.0, "step": 1, "min": 0},
            {"id": "scheduled_minutes", "label": "Scheduled Time", "unit": "minutes", "default": 480.0, "step": 1, "min": 1},
        ],
        "notes": "Measures total volume delivered vs scheduled; complements temporal Adherence.",
    },

    # --- WORKLOAD DOMAIN ---
    {
        "key": "calculate_workload",
        "name": "Comprehensive Workload & Erlangs",
        "domain": "WORKLOAD",
        "description": "Calculate workload minutes, workload hours, and Erlangs traffic intensity from volume and AHT.",
        "formula": "Workload = Volume × AHT; Erlangs = Workload Seconds / Interval Seconds",
        "inputs": [
            {"id": "offered_volume", "label": "Offered / Handled Volume", "unit": "contacts", "default": 360, "step": 10, "min": 1},
            {"id": "aht_seconds", "label": "Average Handle Time (AHT)", "unit": "seconds", "default": 240.0, "step": 5, "min": 1},
            {"id": "interval_minutes", "label": "Interval Duration", "unit": "minutes", "default": 30.0, "step": 15, "min": 1},
        ],
        "notes": "Foundational calculation for all downstream contact center sizing and staffing.",
    },
    {
        "key": "calculate_traffic_intensity",
        "name": "Traffic Intensity (Erlangs)",
        "domain": "WORKLOAD",
        "description": "Calculate pure traffic intensity u in Erlangs.",
        "formula": "Erlangs = (Offered Volume × AHT Seconds) / Interval Seconds",
        "inputs": [
            {"id": "offered_calls", "label": "Offered Calls", "unit": "calls", "default": 500, "step": 10, "min": 1},
            {"id": "aht_seconds", "label": "Average Handle Time (AHT)", "unit": "seconds", "default": 180.0, "step": 5, "min": 1},
            {"id": "interval_seconds", "label": "Interval Duration", "unit": "seconds", "default": 1800.0, "step": 60, "min": 1},
        ],
        "notes": "One Erlang represents one full hour of continuous call workload.",
    },
    {
        "key": "calculate_effective_aht",
        "name": "Effective AHT with Concurrency",
        "domain": "WORKLOAD",
        "description": "Calculate effective AHT for digital/chat channels with agent concurrency.",
        "formula": "Effective AHT = (Talk + Wrap + Hold) / Concurrency",
        "inputs": [
            {"id": "talk_time_seconds", "label": "Talk / Active Time", "unit": "seconds", "default": 300.0, "step": 5, "min": 0},
            {"id": "wrap_up_seconds", "label": "Wrap-up / ACW Time", "unit": "seconds", "default": 60.0, "step": 5, "min": 0},
            {"id": "hold_time_seconds", "label": "Hold Time", "unit": "seconds", "default": 20.0, "step": 5, "min": 0},
            {"id": "concurrency", "label": "Agent Concurrency (Concurrent Chats)", "unit": "chats", "default": 2.0, "step": 0.5, "min": 0.1},
        ],
        "notes": "Adjusts digital handle time downward based on parallel conversation handling.",
    },

    # --- FINANCE DOMAIN ---
    {
        "key": "calculate_direct_cost_pph",
        "name": "Direct Cost per Paid Present Hour (PPH)",
        "domain": "FINANCE",
        "description": "Calculate direct labor cost per productive present hour excluding Non-Handled Time.",
        "formula": "Cost PPH = Direct Labor Cost / Paid Present Hours (excl. NHT)",
        "inputs": [
            {"id": "direct_labor_cost", "label": "Total Direct Labor Cost", "unit": "$", "default": 45000.0, "step": 500, "min": 0},
            {"id": "paid_present_hours_excl_nht", "label": "Paid Present Hours (excl. NHT)", "unit": "hours", "default": 3000.0, "step": 50, "min": 0.1},
        ],
        "notes": "Standard BPO financial metric for hourly direct delivery cost.",
    },
    {
        "key": "calculate_estimated_gross_margin",
        "name": "Estimated Gross Margin",
        "domain": "FINANCE",
        "description": "Calculate gross margin dollar amount and margin percentage from revenue and direct costs.",
        "formula": "Gross Margin = (Revenue - Direct Costs) / Revenue",
        "inputs": [
            {"id": "billable_revenue", "label": "Billable Revenue", "unit": "$", "default": 100000.0, "step": 1000, "min": 0},
            {"id": "direct_labor_cost", "label": "Direct Labor Cost", "unit": "$", "default": 60000.0, "step": 1000, "min": 0},
            {"id": "other_direct_costs", "label": "Other Direct Costs", "unit": "$", "default": 5000.0, "step": 500, "min": 0},
        ],
        "notes": "Assesses project and account profitability.",
    },
    {
        "key": "calculate_gross_margin_sensitivity",
        "name": "Gross Margin Sensitivity Modeling",
        "domain": "FINANCE",
        "description": "Model margin expansion resulting from AHT and shrinkage reduction.",
        "formula": "Margin sensitivity over direct labor cost savings",
        "inputs": [
            {"id": "base_revenue", "label": "Base Revenue", "unit": "$", "default": 100000.0, "step": 1000, "min": 0},
            {"id": "base_direct_cost", "label": "Base Direct Cost", "unit": "$", "default": 65000.0, "step": 1000, "min": 0},
            {"id": "aht_reduction_pct", "label": "AHT Reduction", "unit": "ratio (e.g. 0.05 for 5%)", "default": 0.05, "step": 0.01, "min": 0, "max": 0.5},
            {"id": "shrinkage_reduction_pct", "label": "Shrinkage Reduction", "unit": "ratio (e.g. 0.03 for 3%)", "default": 0.03, "step": 0.01, "min": 0, "max": 0.5},
        ],
        "notes": "Demonstrates operational ROI of WFM continuous improvement initiatives.",
    },
]
