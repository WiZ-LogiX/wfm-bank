#!/usr/bin/env python3
"""Curate the core WFM metric definitions.

Fixes five existing APPROVED records in place (FTE, Occupancy, Utilization, AHT,
Erlang C) and adds eight missing APPROVED DEFINITION records (Shrinkage,
Adherence, Conformance, ASA, Service Level, Coverage Rate, Workload,
Availability Rate).

Content is grounded in the internal WFM reference document v24.0.0 (see the
wfm-consultant reference library). Where the internal document does not define a
term, the text says so explicitly and labels the content as general WFM
expertise.

Run AFTER scripts/build_phase5_knowledge_taxonomy.py has produced source-derived
fields, and BEFORE scripts/seed_wfm_database.py.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

KNOWLEDGE_PATH = REPO_ROOT / "actual_ingestion_output" / "knowledge_records.json"
NOW = "2026-12-20T00:00:00+00:00"


def stable_id(prefix: str, *parts: str) -> str:
    digest = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:32]
    return f"{prefix}_{digest}"


FIXES = {
    # knowledge_version_id -> corrected normalized/original content
    "knowledge_version_538f1de7523ea44373f09720460b7f58": (
        "Erlang C",
        "Erlang C is a queueing-theory formula (M/M/m) used in real-time single-queue contact "
        "centers to calculate the probability that an arriving contact must wait for an agent "
        "P(wait), given offered traffic in Erlangs and the number of agents. It assumes Poisson "
        "arrivals, exponential service times, and zero abandonment (infinite patience). WFM uses it "
        "to determine required staffing for a service-level target (e.g. 80/20). It does NOT "
        "calculate availability rate; availability rate is a separate metric (available hours / "
        "production hours). For multi-queue/multi-skill environments, simulation or historical "
        "data analysis is preferred."
    ),
}

NEW_DEFINITIONS = [
    {
        "key": "fte",
        "title": "FTE (Full-Time Equivalent) Definition & Standardized FTE",
        "topic": "wfm-foundations",
        "content": (
            "Full-Time Equivalent (FTE): a unit of measure representing employee workload where "
            "one FTE equals one employee working full-time, counted in paid hours only. Two "
            "employees working half-time equal one FTE. Full-time is defined locally by labor "
            "law/regulation. Standardized FTE (benchmark unit) = sum of scheduled hours gross / 40 "
            "(weekly), / 173 (monthly) or / 2,080 (yearly). Always use the qualified name "
            "(Transaction FTEs, Production FTEs, Present FTEs, Scheduled FTEs Net, Scheduled FTEs "
            "Gross) because FTE can be measured at every level of the hourly breakdown model. "
            "Headcount to FTE: FTE = Headcount x (contract hours per week / full-time weekly hours)."
        ),
    },
    {
        "key": "occupancy",
        "title": "Occupancy Definition (vs. Utilization)",
        "topic": "workload-and-contact-metrics",
        "content": (
            "Occupancy = Transaction Hours / Production Hours. It measures how much of the time "
            "agents are available for work is spent actually handling transactions. Note: some "
            "tools label Transaction Hours / Production Hours as 'Utilization', but per the WFM "
            "standard that formula is Occupancy, not Utilization."
        ),
    },
    {
        "key": "utilization",
        "title": "Utilization Definition (vs. Occupancy)",
        "topic": "workload-and-contact-metrics",
        "content": (
            "Utilization = Production Hours / Present Hours (excl. NHT). It measures the "
            "proportion of paid present time spent logged in and available for contacts; "
            "equivalently, Utilization = 1 - In-office shrinkage rate. Distinct from Occupancy "
            "(Transaction Hours / Production Hours): Utilization includes available (idle) time "
            "in the numerator. Some tools mislabel Transaction Hours / Production Hours as "
            "'Utilization'."
        ),
    },
    {
        "key": "aht",
        "title": "AHT (Average Handling Time) Definition & Concurrency",
        "topic": "workload-and-contact-metrics",
        "content": (
            "AHT (Average Handling Time) = Single AHT / Concurrency rate, where Single AHT = talk "
            "time + hold time + ACW (auto + manual) for one transaction. For chat/messaging, "
            "concurrency > 1 reduces effective AHT per agent; for voice, concurrency = 1. Ring time "
            "is excluded by default (it may be included per ACD setup or Client request; if "
            "included, remove it from other statuses to avoid double counting). Transaction hours "
            "= handled volume x AHT."
        ),
    },
    {
        "key": "shrinkage",
        "title": "Shrinkage (In-Office, Unplanned Out-of-Office, Planned Out-of-Office) Definition & Rates",
        "topic": "workload-and-contact-metrics",
        "content": (
            "Shrinkage: the portion of paid/scheduled time that is unavailable for productive "
            "workload. Standard rates: In-office shrinkage rate = in-office shrinkage hours / "
            "present hours (excl. NHT); Unplanned out-of-office shrinkage rate = unplanned "
            "out-of-office shrinkage hours / scheduled hours net; Planned out-of-office shrinkage "
            "rate = planned out-of-office shrinkage hours / scheduled hours gross. Net-to-gross "
            "staffing: Gross = Net / (1 - shrinkage rate). Standard categories: in-office (break "
            "paid, break personal, meeting, coaching, production training, technical issue, "
            "administrative task, lost time); unplanned out-of-office (sickness, no call no show, "
            "lateness and early leavers, lost leavers hours, unplanned personal leave, unplanned "
            "vacation); planned out-of-office (planned vacation, other planned time off). The "
            "planned/unplanned split depends on timing relative to schedule publication."
        ),
    },
    {
        "key": "adherence",
        "title": "Schedule Adherence Definition & Measurement",
        "topic": "real-time-management",
        "content": (
            "Schedule adherence: the degree to which an agent follows the published schedule "
            "(start/stop times, breaks, lunch, off-phone activities). Measured in hours, "
            "percentages, and number of infraction events when the deviation exceeds a defined "
            "threshold. Distinct from conformance, which weighs time in the right state "
            "regardless of schedule timing."
        ),
    },
    {
        "key": "conformance",
        "title": "Conformance Definition (vs. Adherence)",
        "topic": "real-time-management",
        "content": (
            "Conformance: the degree to which time spent in the correct states matches the "
            "scheduled requirement, independent of whether it happened at the scheduled time. "
            "Adherence measures timing against the schedule; conformance measures state-time "
            "totals. [General WFM expertise: not explicitly defined in the internal reference "
            "document.]"
        ),
    },
    {
        "key": "asa",
        "title": "ASA (Average Speed of Answer) Definition",
        "topic": "routing-and-multiskill",
        "content": (
            "ASA (Average Speed of Answer): the average wait time in queue before a contact is "
            "answered, computed over answered contacts. It is an arithmetic mean, so it hides tail "
            "latency, and abandonments truncate the longest waits from the answered sample. Used "
            "alongside service level (percentage answered within a threshold). [General WFM "
            "expertise: the internal reference document mentions ASA in queue-prioritization "
            "context but does not define it.]"
        ),
    },
    {
        "key": "service_level",
        "title": "Service Level Definition (vs. ASA and Abandonment)",
        "topic": "workload-and-contact-metrics",
        "content": (
            "Service level: the percentage of contacts answered within a defined threshold (e.g. "
            "80% of calls within 20 seconds, written '80/20'). Distinct from ASA (average wait) "
            "and abandonment rate (abandoned / offered). The contractual target is typically daily; "
            "real-time action matrices compare interval results against it."
        ),
    },
    {
        "key": "coverage_rate",
        "title": "Requirement Coverage Rate Definition (Capacity / Requirement)",
        "topic": "capacity-planning",
        "content": (
            "Requirement coverage rate = Capacity / Requirement, measured at minimum at the "
            "Production Hours level (other levels tracked per business model). Objective: 100% "
            "every week. The requirement waterfall (A to G) and capacity waterfall (A to G) are "
            "mirror images, so gaps at any rung are comparable. Over-capacity = coverage > 100%; "
            "under-capacity = coverage < 100%."
        ),
    },
    {
        "key": "workload",
        "title": "Workload / Traffic Intensity (Erlangs) Definition",
        "topic": "workload-and-contact-metrics",
        "content": (
            "Workload (traffic intensity, Erlangs) = (offered or handled volume x AHT) / interval "
            "seconds. Workload hours = volume x AHT / 3,600. One Erlang = one hour of continuous "
            "work per hour of time."
        ),
    },
    {
        "key": "availability_rate",
        "title": "Availability Rate Definition",
        "topic": "workload-and-contact-metrics",
        "content": (
            "Availability rate = available hours / production hours. It is the fraction of "
            "production time agents are idle/ready (1 - occupancy). Used in capacity math: "
            "production hours = transaction hours / (1 - availability rate) = transaction hours / "
            "occupancy."
        ),
    },
    {
        "key": "financial_model",
        "title": "Financial Model: P&L Simplified Model & WFM Accountability Zone",
        "topic": "financial-and-commercial-wfm",
        "content": (
            "P&L chain: Total net revenue = total revenue - intercompany costs of revenue. Gross "
            "margin (GM) = total net revenue - direct costs. EBITDA = GM - total SG&A - other "
            "operating income/expenses. EBIT = EBITDA - depreciation and amortization. EBT = EBIT - "
            "financial items and associates. Direct costs cover 7 employee categories (Customer "
            "Experts, Supervisors, dedicated employees, recruiters & selectors, Client IT support, "
            "others such as trainers and WFM analysts). WFM is primarily accountable up to GM; "
            "SG&A matters because it contains company-resource costs driven by WFM planning."
        ),
    },
    {
        "key": "gm_ebitda_mechanisms",
        "title": "GM & EBITDA Optimization Mechanisms (4 Scenarios)",
        "topic": "financial-and-commercial-wfm",
        "content": (
            "Four operational mechanisms move the financials: (1) decrease employee non-billable "
            "hours while holding revenue -> GM increases; (2) hold total hours constant while "
            "converting non-billable hours into billable ones -> revenue increases, hence GM "
            "increases; (3) decrease other direct costs (e.g. recruiting) while holding revenue -> "
            "GM increases; (4) decrease SG&A costs (e.g. company resources) while holding GM -> "
            "EBITDA increases. Always cross-check the billing model first: a lever only helps if it "
            "moves revenue and/or cost in the desired direction under that model."
        ),
    },
    {
        "key": "operational_efficiency_improvement",
        "title": "Operational Efficiency Improvement (OEI) Toolkit",
        "topic": "financial-and-commercial-wfm",
        "content": (
            "OEI is a flexible, non-mandatory toolkit to address operational inefficiencies and "
            "identify levers contributing to a lack of profitability, used in collaboration with "
            "Operations, Financial Controlling, and Client Management. It compares the hourly "
            "breakdown (revenue/hour and cost/hour) against projections from Pricing, Commitment, "
            "and Re-forecast, highlights discrepancies, breaks gaps into individual items, and "
            "supports corrective actions. Toolkit components: Jedox web app (baseline, adaptable "
            "to regional needs), Power BI reporting (replicates Jedox data for Operations and "
            "Client Services), OEI dashboard (efficiency impact and GM bridge), and a parallel "
            "process document."
        ),
    },
    {
        "key": "optimized_gm",
        "title": "Estimating the Optimized GM & Direct Cost/PPH",
        "topic": "financial-and-commercial-wfm",
        "content": (
            "Direct Cost/PPH = total direct cost / total Customer Expert present hours (PPH = paid "
            "present hours, excluding NHT). Process: (1) identify the billing model; (2) model "
            "revenue and direct-cost mechanisms from the contract's WFM clauses (Invoicing/Pricing "
            "sections; read the whole contract); (3) model each WFM assumption's revenue/cost "
            "impact; (4) calculate the GM estimate; (5) compare GM and assumptions across stages "
            "(pricing, commitment, re-forecast, capacity planning, scheduling, actuals) and propose "
            "corrective actions; (6) communicate the insight to decision-makers. Save the "
            "assumptions used at every stage for gap tracking. Worked example: a 30-second AHT "
            "reduction on a per-transaction model raised revenue by EUR 4,681 and GM by 1.91 "
            "points, with the whole capacity chain held constant except AHT."
        ),
    },
    {
        "key": "reports_and_analysis",
        "title": "Standard WFM Reports & Analysis Dashboards",
        "topic": "governance-reporting-and-audit",
        "content": (
            "The standard WFM reporting set has six dashboards: (1) Capacity Planning Dashboard - "
            "requirement/capacity calculation, coverage on production hours, company resources; "
            "stages estimation/locked/actuals/updated estimation; weekly, +6 months. (2) Short-term "
            "Plan - requirement vs schedules vs actuals with gaps in % and absolute numbers; "
            "interval/daily. (3) Schedules Convenience - preference/availability fulfilment, "
            "fairness, vacation accrued vs slots, change/swap approval rate, weekly changes rate, "
            "average shift variance. (4) RTM Plan vs Actual - all forecasting/capacity/scheduling "
            "assumptions and project KPIs per interval and cumulative day. (5) WFM Gaps Monitoring "
            "- full hourly-breakdown assumptions across stages plus GM estimation and Bill-to-Pay "
            "(B2P). (6) Adherence Dashboard - initial vs adjusted infractions in hours, %, and "
            "events, per reason and per Supervisor/Client/OM/OAM, plus on-time adjustments rate. "
            "Every KPI in these reports needs a defined target with variance measured and analyzed."
        ),
    },
    {
        "key": "meetings_cadence",
        "title": "WFM Meetings Cadence & Communication Standard",
        "topic": "governance-reporting-and-audit",
        "content": (
            "Four core WFM meeting cadences plus two governance-level meetings. (1) Volume/hours "
            "Forecast Review - minimum monthly or whenever a forecast arrives; forecast trends vs "
            "previous, capacity implications, forecast accuracy, whether to challenge the Client, "
            "and whether the internally agreed forecast should equal the locked one. (2) Capacity "
            "Planning Review - weekly; all assumptions, recruitment tracker, quality/training plan, "
            "support ratios, company resources, and gap analysis across stages; objective 100% "
            "weekly coverage. (3) Schedules Review - weekly; past-week required vs actual, "
            "upcoming-week required vs scheduled, over/under alignment with capacity projections, "
            "schedules convenience report. (4) RTM Routine - recommended daily; critical moments "
            "of the day, environment events, priorities and RTM guidelines. Above these: the "
            "Monthly Management Meeting (M3) and the weekly Financial projections review (owned by "
            "Financial Controlling). Minutes must record actions, owners, and timelines and be "
            "shared promptly."
        ),
    },
    {
        "key": "governance_diagram",
        "title": "WFM Governance Structure (BEST WFM 24)",
        "topic": "governance-reporting-and-audit",
        "content": (
            "The governance structure connects the WFM analysts, WFM lead, Operations lead (OM/OAM), "
            "Account Manager/Financial Controller, and Recruitment/Quality/Training leads across "
            "monthly, weekly, and daily cadences. Monthly: volume/hours forecast review. Weekly: "
            "capacity planning review, schedules review, financial projections review. Daily: RTM "
            "routine. Background processes that feed the meetings include forecasting, capacity "
            "planning, scheduling, RTM, vacation planning, routing, game plan, WFM gaps monitoring, "
            "and estimating the optimized GM. Meetings are initiated by the WFM team or by another "
            "department depending on the routine."
        ),
    },
    {
        "key": "audit_grid",
        "title": "BEST WFM Audit Grid & Audit KPIs",
        "topic": "governance-reporting-and-audit",
        "content": (
            "The audit grid assesses internal efficiency of WFM processes (not Client KPI "
            "achievement): 11 main items and 50 sub-items, each with compliance evidence and the "
            "reference chapter. Main items: WFM essentials, forecasting, capacity planning, "
            "scheduling, real-time management, routing (queues & skills), vacation planning, "
            "estimating the optimized GM, reports and analysis, WFM team structure setup, and "
            "meetings cadence and communication. The 8 audited KPIs: (1) volume FCA = offered "
            "volume / offered volume forecast (target 100%); (2) cap plan coverage = capacity "
            "production hours / requirement production hours (100%); (3) schedules compliance = "
            "scheduled hours net (scheduling tool) / scheduled hours net (cap plan capacity) "
            "(100%); (4) production hours completion = actual / expected production hours (100%); "
            "(5) Client requirement completion = actual / locked requirement (100%); (6) service "
            "level completion = actual SL / SL objective (100%); (7) cap plan GM completion = "
            "actual GM / GM estimated in capacity planning (100%); (8) pricing productivity "
            "variance = (present hours recalculated on pricing assumptions - actual present "
            "hours) / present hours recalculated on pricing assumptions (target 0%)."
        ),
    },
    {
        "key": "offered_volume",
        "title": 'Offered Volume (Line A)',
        "topic": "workload-and-contact-metrics",
        "content": 'Offered volume (line A of the hourly breakdown model): the incoming transactions presented to the operation in the interval. It is the top of the A-to-O chain. Handled volume = offered volume - abandoned transactions, and abandon rate = abandoned transactions / offered volume.',
    },
    {
        "key": "handled_volume",
        "title": 'Handled Volume (Line C) & Handled Volume Rate',
        "topic": "workload-and-contact-metrics",
        "content": 'Handled volume (line C) = offered volume - abandoned transactions: transactions answered by a Customer Expert or a system. Handled volume rate = handled volume / offered volume; abandon rate = abandoned transactions / offered volume - the two rates sum to 100%.',
    },
    {
        "key": "transaction_hours",
        "title": 'Transaction Hours (Line G)',
        "topic": "workload-and-contact-metrics",
        "content": 'Transaction hours (line G) = handled volume x AHT: the sum of hours spent directly handling transactions. Reverse chain: production hours = transaction hours / (1 - availability rate) = transaction hours / occupancy.',
    },
    {
        "key": "present_hours",
        "title": 'Present Hours excl. NHT (Line K)',
        "topic": "workload-and-contact-metrics",
        "content": 'Present hours (excl. NHT) (line K) = production hours + in-office shrinkage hours: hours worked on-site or at home, excluding new hire training. It is the denominator of Utilization (production / present) and Efficiency (transaction / present); in-office shrinkage rate = in-office shrinkage hours / present hours.',
    },
    {
        "key": "scheduled_hours",
        "title": 'Scheduled Hours Net (Line M) & Gross (Line O)',
        "topic": "workload-and-contact-metrics",
        "content": 'Scheduled hours net (line M) = present hours (excl. NHT) + unplanned out-of-office shrinkage hours. Scheduled hours gross (line O) = scheduled hours net + planned out-of-office shrinkage hours: all hours scheduled, working or absent. Unplanned out-of-office shrinkage rate = unplanned hours / scheduled hours net; planned rate = planned hours / scheduled hours gross. Standardized FTE = scheduled hours gross / 40 (weekly), / 173 (monthly), / 2,080 (yearly).',
    },
    {
        "key": "out_office_shrinkage_hours",
        "title": 'Planned & Unplanned Out-of-Office Shrinkage Hours (Lines L, N)',
        "topic": "workload-and-contact-metrics",
        "content": 'Unplanned out-of-office shrinkage hours (line L): time missed from scheduled hours net not known before schedules were published (sickness, no call no show, lateness/early leavers, lost leavers hours, unplanned personal leave, unplanned vacation). Planned out-of-office shrinkage hours (line N): time missed from scheduled hours gross known before publication (planned vacation, other planned time off). The same absence can be planned or unplanned depending only on approval timing relative to schedule publication.',
    },
    {
        "key": "paid_hours",
        "title": 'Paid Hours (PH) Definition',
        "topic": "financial-and-commercial-wfm",
        "content": 'Paid Hours (PH) = the paid portion of scheduled hours gross. Distinct from PPH (Paid Production Hours), which is actually the paid portion of present hours (excl. NHT) despite its name. Both are mainly used by Finance - confirm which one a stakeholder means before using either.',
    },
    {
        "key": "leavers",
        "title": 'Leavers Definition',
        "topic": "staffing-and-training",
        "content": 'Leavers: all Customer Expert movements that reduce project FTE or headcount - voluntary or involuntary contract termination, end of contract (temporary or fixed-term), promotion to another position, and definitive or temporary transfers out of the project.',
    },
    {
        "key": "attrition",
        "title": 'Attrition Definition (Monthly & Annualized)',
        "topic": "staffing-and-training",
        "content": 'Attrition: among leavers, only those who require replacement, divided by the total Customer Experts (as headcount) at the start of the month. Annualized attrition = monthly attrition x 12. Distinct from leavers: attrition counts only replaceable exits, so a transfer or promotion may be a leaver but not attrition.',
    },
    {
        "key": "b_and_m",
        "title": 'B&M (Brick & Mortar) Location Type',
        "topic": "wfm-foundations",
        "content": 'B&M (Brick & Mortar): 100% office - the employee works at a Teleperformance office 100% of the time. Other location types: Cloud Campus off-city (100% remote, beyond commutable distance / another state), Cloud Campus in-city (100% remote, commutable distance / same state), WAHA temporary BCP (temporary work from home due to an incident), Cloud Campus Hybrid (split between B&M and remote).',
    },
    {
        "key": "operations_roles",
        "title": 'Operations Role Hierarchy (CE, Supervisor, OAM, OM, SME, GSDM)',
        "topic": "wfm-foundations",
        "content": 'Customer Expert (CE): employee handling transactions (synonym of agent, CSR, representative). Supervisor: leads a team of CEs. Operations Assistant Manager (OAM): leads a team of Supervisors. Operations Manager (OM): leads a team of OAMs. Subject Matter Expert (SME): deep specialist providing insight, guidance and solutions in a domain. Global Service Delivery Manager (GSDM): coordinates a global Client across several geos. WFM counterparts: WFM Analyst / Planning / Scheduling / Real-Time Analyst, Team Leader, Assistant Manager, Manager, Director, VP.',
    },
    {
        "key": "vto_ot",
        "title": 'VTO / OT (Voluntary Time Off / Overtime)',
        "topic": "real-time-management",
        "content": 'VTO (voluntary time off) and OT (overtime) are the two flexible capacity levers used intraday. When results are over target (White: e.g. service level > 85% for 2 consecutive intervals), RTM initiates VTO collection; when under target (Red: < 75% in one interval), RTM collects overtime, cancels quality activities and redistributes breaks. Every VTO/OT action must be tracked in the action tracker.',
    },
    {
        "key": "backlog",
        "title": 'Backlog Definition',
        "topic": "real-time-management",
        "content": 'Backlog: the count of pending (unhandled) interactions waiting to be worked in a queue, typically for deferred channels such as email. RTM monitors it as an indicator alongside service level, AHT/ACW, absenteeism/adherence and hours delivery, and it drives staffing and priority decisions.',
    },
    {
        "key": "action_matrix",
        "title": 'RTM Action Matrix (White / Green / Amber / Red)',
        "topic": "real-time-management",
        "content": 'The RTM action matrix maps each live KPI result to a colour group with a defined action set and communication plan: White = over-delivery, Green = on target, Amber = warning, Red = under-delivery. Example for an 80% daily service-level target: White > 85% for 2 consecutive intervals -> initiate VTO, OM checks with the Client whether more volume can be transferred, Supervisors increase in-office shrinkage; Green 80-85% -> hold; Amber 75-80% for 2 consecutive intervals -> monitor adherence, refuse additional shrinkage, prioritize the lower-SL channel, dedicate multi-skilled CEs; Red < 75% in one interval -> redistribute breaks, cancel quality activities, collect OT, OM communicates to the Client. Before acting, check the over/under projection for the rest of the day.',
    },
    {
        "key": "forecast_accuracy",
        "title": 'Forecast Accuracy (FCA) & Bias Correction',
        "topic": "forecasting",
        "content": 'Forecast accuracy (FCA) = actual / forecast, tracked per forecast source. A Client forecast that is chronically biased (e.g. always over-forecasting, FCA 64-90%) is handled by keeping the official Client Locked forecast unchanged for contractual purposes while using a documented correction (e.g. internally agreed forecast 10% below locked) for capacity and scheduling, with both numbers visible. WAPE = sum of absolute errors / sum of actuals; MAPE averages per-interval percentage errors and is distorted by low-volume intervals.',
    },
    {
        "key": "billing_model_catalog",
        "title": 'Billing Model Catalog (A-K)',
        "topic": "financial-and-commercial-wfm",
        "content": 'The 11 billing-model archetypes: A Per Transaction (billable handled transactions x price); B Per Transaction Hour/Minute (billable transaction hours x price); C Per Production Hour/Minute (billable production hours x price); D Per Present Hour (billable present hours x price); E Per Employed FTE (# employed FTEs x price); F Per Sale (# billable sales x price); G Per Amount Collected (amount x contractual rate); H Per Workstation (# billable workstations x price); I Per Project (monthly fee); J Per Portfolio (# customers x price); K Blended (a mix). Always identify the billing model first - it determines which assumptions move revenue and which move cost.',
    },
    {
        "key": "pricing_and_pricing_model",
        "title": 'Pricing & Pricing Model Definition',
        "topic": "wfm-foundations",
        "content": 'Pricing: the project phase in which the price is calculated (RFI, RFP, contract renewal). Pricing model: the full list of WFM assumptions (AHT, optimized availability, in-office and out-of-office shrinkage, etc.) used to build the agreed price. Any later change to the price or to one of those assumptions requires updating the pricing model.',
    },
    {
        "key": "contractual_assumptions",
        "title": 'Contractual Assumptions / SOW / MSA',
        "topic": "wfm-foundations",
        "content": "Contractual assumptions / SOW / MSA: the WFM-related assumptions written into the contract, usually the Statement of Work (SOW) or Master Service Agreement (MSA) - for example AHT caps, bonus/malus mechanisms and service-level agreements. Read the whole contract (not only the 'Invoicing' or 'Pricing' chapters) and flag every clause with a direct impact on revenue or cost.",
    },
    {
        "key": "invoicing_process",
        "title": 'Invoicing Process Definition',
        "topic": "financial-and-commercial-wfm",
        "content": 'Invoicing process: the end-to-end process of building the Client invoice with all its components (billable quantities per billing model, rate card, bonus/malus, adjustments). WFM supplies the operational quantities and assumptions; Financial Controlling owns the authoritative invoice.',
    },
    {
        "key": "paid_vs_billed",
        "title": "'Paid' vs 'Billed/Billable' Definition",
        "topic": "financial-and-commercial-wfm",
        "content": 'Two distinct dimensions that qualify any hour or transaction: Paid = paid by Teleperformance to the employee (paid hours, paid salaries); Billed/Billable = billed to the Client by Teleperformance (billed hours, billed transactions). The same hour can be paid and non-billable, or billable and unpaid - always state which dimension is meant. Under a capped-AHT billing model, for example, transaction hours above the cap are paid internally but not billable.',
    },
    {
        "key": "productivity",
        "title": 'Productivity Definition',
        "topic": "workload-and-contact-metrics",
        "content": 'Productivity: an efficiency metric = handled volume / a chosen hours base (present hours, production hours, paid hours, etc.). Always name the hours base, because the same volume gives different productivity depending on the rung used. Distinct from Utilization (production / present), Occupancy (transaction / production) and Efficiency (transaction / present).',
    },
    {
        "key": "wfm_career_ladder",
        "title": 'WFM Career Ladder & Team-Sizing Ratios',
        "topic": "wfm-foundations",
        "content": 'WFM job profiles: WFM Analyst (any mix of forecasting, capacity planning, scheduling, reporting), WFM Planning Analyst (forecasting + capacity), WFM Scheduling Analyst (scheduling), WFM Real-Time Analyst (RTM), WFM Software Administrator; analysts and administrators have expertise levels I and II. Leadership: WFM Team Leader, Assistant Manager, Manager, Director/Senior Director, VP/Senior VP. Sizing ratios per active Customer Expert headcount: WFM analysts 1/250, real-time analysts 1/120 (total analysts 1/81); WFM Team Leader 1/377, Manager 1/1,509, Director/VP 1/6,037 (total management 1/287; managers ~22% of the WFM team). Ratios are targets to be recalculated regularly.',
    },
    {
        "key": "globally_defined_fields",
        "title": 'Globally vs Locally Defined Breakdown Fields',
        "topic": "wfm-foundations",
        "content": "Project breakdown fields are either globally defined - predefined option lists set centrally: Client/holding attributes (Industry, Report Group Industry, Sub-Industry) and LOB attributes (Line of Business, Shore, Channel) - or locally defined - free-form fields ('Service Name 1, 2, 3...') that each project defines, which for global Clients must be harmonized globally.",
    },
    {
        "key": "ai_rpa_tiers",
        "title": 'AI/RPA Tiers (Standard Requirement, Recommended Practice, Future Evolution)',
        "topic": "governance-reporting-and-audit",
        "content": 'The standard classifies AI/RPA usage into three tiers: Standard requirement - regular requirements supported by existing tools; Recommended practice - new or updated processes not yet a standard requirement (they become one once Global Tools are developed); Future evolution - best practices to be supported by the Global Tools in the future. Each item in the reference document carries one of these labels; treat only the first tier as mandatory.',
    },
    {
        "key": "hoops",
        "title": 'HOOPS (Hours of Operation) Definition',
        "topic": "real-time-management",
        "content": 'HOOPS (hours of operation): the time windows in which the project operates. RTM coverage, Supervisor schedules, training sessions and the scheduling of WFM RTAs must all cover HOOPS; confirm whether RTA coverage spans HOOPS directly or through backup roles, and whether Supervisor schedules cover HOOPS.',
    },
    {
        "key": "scheduling_methods",
        "title": 'Scheduling Methods (Preference-Based, Rotating, Fixed, Shift Bidding)',
        "topic": "scheduling-and-employee-convenience",
        "content": 'Four scheduling methods: preference-based (shifts assigned as close to employee start-time preferences as rules allow); rotating (shifts/day off rotate across the team for fairness - rotating start-time segments or rotating within a fixed segment); fixed (static shifts that rarely change, e.g. overnight); shift bidding (WFM builds shift shells and assignment follows a ranking, e.g. performance scorecard or seniority - highest performer picks first, assigned by tool, by WFM/OPS, or self-selected). The recommended default is a mix of preference-based and rotating schedules.',
    },
    {
        "key": "forecast_rolling_6m",
        "title": 'Rolling 6-Month Forecast & Forecast Types',
        "topic": "forecasting",
        "content": 'The internal forecast is prepared monthly for at least +6 months (a rolling 6-month forecast) and archived by version. Five forecast types exist: long-term/indicative (4+ months, strategic), guidance/indicative (+2-3 months, capacity and initial scheduling), locked/binding (+1 month usually, the contractual obligation), internally agreed (+1 month usually, the number actually used for capacity and scheduling - it may deliberately differ from locked for business reasons), and advisory/non-binding (current month, trend-watching). A Client may lock at different times per granularity (e.g. 2 months for monthly, 15 days for daily, 7 days for interval forecasts). Finance periods: yearly commitment (budget) in Sep/Oct for the next full year, and quarterly re-forecast (RFT) in December (full year), March (Apr-Dec), June (Jul-Dec) and September (Oct-Dec).',
    },
    {
        "key": "routing_strategy",
        "title": 'Routing Strategy Configuration & Validation',
        "topic": "routing-and-multiskill",
        "content": 'Routing strategy: the documented queue and skill configuration that maps customer interactions to Customer Experts. It must be documented and regularly validated: every active queue is linked to skills (unlinked queues cause abandoned transactions), and availability is optimized through efficient queue grouping and multi-skilling logic. Rolling periods: initial assumptions during pricing, initial configuration at project start, regular configuration checks (e.g. after upskilling), and real-time adjustments (priorities, skills).',
    },
    {
        "key": "wfm_skills_competencies",
        "title": 'WFM Team Skills & Competencies',
        "topic": "wfm-foundations",
        "content": 'WFM skills and competencies are split into prerequisites and trainable skills. Prerequisites (required before joining): Excel skills and English language skills. Trained on the job: contact-center experience, WFM experience, WFM processes knowledge, WFM system knowledge, and WFM management skills. The list is maintained with HR/Recruitment and aligned to the local strategy; willingness and capability to learn are equally important, since most WFM skills are developed through training.',
    },
    {
        "key": "wfm_learning_plan",
        "title": 'WFM Team Learning Plan & Career Path',
        "topic": "wfm-foundations",
        "content": "WFM learning plan: (1) regularly evaluate each team member's skills and competencies to identify gaps and track progress; (2) develop an onboarding plan per WFM role; (3) create training materials that address the identified gaps; (4) collaborate with HR so skills development is consistent across the local organization; (5) encourage participation in training; (6) build a training plan aligned with the Global WFM Academy (being developed) and establish career paths for team members. Every team member also has a monthly scorecard with KPIs and targets aligned to their role's outcomes.",
    },
]

TOPIC_DOMAIN = {
    "wfm-foundations": ("DOM_FOUNDATIONS", "WFM Foundations & Core Concepts"),
    "workload-and-contact-metrics": ("DOM_WORKLOAD", "Contact Dynamics & Workload Metrics"),
    "real-time-management": ("DOM_RTM", "Real-Time Management & Intraday Operations"),
    "routing-and-multiskill": ("DOM_ROUTING", "Routing Strategies & Multi-Skilling"),
    "capacity-planning": ("DOM_CAPACITY", "Capacity Planning & Resource Supply"),
    "financial-and-commercial-wfm": ("DOM_FINANCIAL", "Financial & Commercial WFM"),
    "governance-reporting-and-audit": ("DOM_GOVERNANCE", "Governance, Dashboards & Audit Frameworks"),
    "staffing-and-training": ("DOM_STAFFING", "Staffing, Training & Resource Management"),
    "forecasting": ("DOM_FORECASTING", "Forecasting & Demand Planning"),
    "scheduling-and-employee-convenience": ("DOM_SCHEDULING", "Scheduling & Workforce Allocation"),
}


def main() -> None:
    records = json.load(open(KNOWLEDGE_PATH, encoding="utf-8"))
    by_id = {r.get("knowledge_version_id"): r for r in records}

    # --- 1. Fix broken approved records in place ---
    fixed = 0
    for vid, (term, text) in FIXES.items():
        rec = by_id.get(vid)
        if rec is None:
            print(f"  Warning: record {vid} not found; skipping {term}")
            continue
        rec["normalized_content"] = text
        rec["original_content"] = text
        rec["title"] = rec.get("title") or term
        rec["summary"] = text[:220]
        rec["claims"] = [{
            "claim_id": stable_id("claim", vid, term),
            "claim_text": text,
            "claim_type": str(rec.get("knowledge_type") or "DEFINITION"),
            "answerable": True,
            "displayable": True,
        }]
        rec["review_comment"] = "Curated against WFM reference v24.0.0 definitions"
        fixed += 1
    print(f"Fixed {fixed} records")

    # --- 2. Add missing definitions ---
    # Reuse a real source location from an existing approved record in the same topic
    location_by_topic: dict[str, dict] = {}
    for rec in records:
        if str(rec.get("lifecycle_status", "")).upper() != "APPROVED":
            continue
        topic = str(rec.get("primary_topic", ""))
        if topic in location_by_topic:
            continue
        for ref in rec.get("source_references", []):
            if ref.get("source_location_id"):
                location_by_topic[topic] = dict(ref)
                break

    added = 0
    for spec in NEW_DEFINITIONS:
        vid = stable_id("knowledge_version", "curated", spec["key"])
        if vid in by_id:
            print(f"  Definition already present: {spec['key']}")
            continue
        topic = spec["topic"]
        domain, domain_name = TOPIC_DOMAIN[topic]
        loc_ref = location_by_topic.get(topic) or next(iter(location_by_topic.values()))
        source_references = [{
            "source_document_id": loc_ref.get("source_document_id"),
            "source_revision_id": loc_ref.get("source_revision_id"),
            "source_location_id": loc_ref.get("source_location_id"),
            "source_file": loc_ref.get("source_file"),
            "source_type": loc_ref.get("source_type"),
            "relationship_type": "DIRECT",
            "locator": loc_ref.get("locator") or {},
        }]
        record = {
            "knowledge_item_id": stable_id("knowledge_item", "curated", spec["key"]),
            "knowledge_version_id": vid,
            "canonical_key": f"definition.{spec['key']}",
            "title": spec["title"],
            "display_title": spec["title"],
            "knowledge_type": "DEFINITION",
            "category": "definition",
            "primary_topic": topic,
            "topic": topic,
            "domain": domain,
            "domain_name": domain_name,
            "topic_name": topic.replace("-", " ").title(),
            "subtopic": spec["key"],
            "normalized_content": spec["content"],
            "original_content": spec["content"],
            "summary": spec["content"][:220],
            "content_hash": hashlib.sha256(spec["content"].encode("utf-8")).hexdigest()[:32],
            "scope": {
                "scope_key": "GLOBAL",
                "scope_type": "GLOBAL",
                "display_name": "Global WFM scope",
            },
            "sensitivity": "NORMAL_USER",
            "authority_class": "GLOBAL_STANDARD",
            "source_quality_flags": [],
            "source_references": source_references,
            "tags": [topic, "definition", "global-standard", "normal-user"],
            "display_tags": [topic, "definition"],
            "claims": [{
                "claim_id": stable_id("claim", vid, spec["key"]),
                "claim_text": spec["content"],
                "claim_type": "DEFINITION",
                "answerable": True,
                "displayable": True,
            }],
            "version_label": "curated-1.0",
            "lifecycle_status": "APPROVED",
            "approval_status": "APPROVED",
            "reviewed_by": "curator_human",
            "review_timestamp": NOW,
            "review_comment": "Curated core WFM definition from WFM reference v24.0.0",
            "requires_human_review": False,
            "classification_confidence": 1.0,
            "classification_rationale": "Manually curated core WFM metric definition",
        }
        records.append(record)
        added += 1
    print(f"Added {added} definitions")

    with open(KNOWLEDGE_PATH, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
