# WFM Calculation Engine Audit

> **Date:** 2026-09-06  
> **Auditor:** Antigravity (Senior WFM Consultant & Software Architect)  
> **Scope:** Full audit of existing calculations, tests, and source knowledge corpus (`wfm-reference-24.md`, `actual_ingestion_output/`, `work/pdf_text.md`, and WFM CoE reference library).

---

## 1. Executive Summary

This audit establishes the mathematical and architectural basis for the **deterministic WFM Calculation Engine**.

### Guiding Principles
1. **Zero LLM Math**: LLMs must never perform arithmetic, Erlang queueing models, or financial calculations. All math must execute in deterministic, unit-tested Python functions.
2. **Explicit Units**: Every calculator must explicitly define and validate input and output units (e.g. seconds vs. minutes vs. hours; percentages as 0.0–1.0 vs. 0–100; calls vs. FTE vs. Erlangs).
3. **Traceability**: Every calculator must provide structured outputs containing calculation steps, formula representations, assumptions, and source provenance.
4. **No Unsubstantiated Formulas**: When source documents lack required parameters or distributions (such as Erlang A, which only appears as a feature backlog stub without mathematical specifications), the calculation must be explicitly deferred and documented rather than fabricated.

---

## 2. Existing Calculations Audit

Currently, `wfm_ask/calculations.py` contains an initial implementation of three calculators embedded within `CalculationEngine`:

| Calculator Key | Purpose | Existing Status | Deficiencies Identified |
| :--- | :--- | :--- | :--- |
| `fte_with_shrinkage` | Calculates adjusted FTE from workload, AHT, interval, and shrinkage rate. | Working (Passing tests) | Monolithic function; limited unit validation; outputs strings; tightly coupled to regex input extraction. |
| `shrinkage_adjustment` | Inflates net FTE to gross FTE given shrinkage rate: $\text{Gross} = \text{Net} / (1 - S)$. | Working (Passing tests) | Single-point calculation; does not support multi-category shrinkage or rate-from-hours. |
| `coverage_rate` | Computes requirement coverage: $\text{Capacity} / \text{Requirement}$. | Working (Passing tests) | Does not specify waterfall rung (Production vs. Present vs. Scheduled). |

### Existing Tests
- `tests/test_ask_wfm.py`:
  - `test_supported_calculation_is_deterministic_and_shows_steps`: Verifies `fte_with_shrinkage` with workload=1000, AHT=300s, interval=60m, shrinkage=30% yields `119.0476` FTE and 3 explanation steps.
  - `test_calculation_validates_inputs_and_does_not_guess_missing_values`: Verifies refusal on missing inputs, negative/invalid shrinkage ($\ge 1$), and unsupported inputs.
- `tests/test_generation.py`:
  - `test_calculation_is_programmatically_verified_and_stored`: Verifies question generation verifies calculations against the engine before persisting.

---

## 3. Comprehensive Corpus Survey & Candidate Calculations

Below is the structured audit of all candidate calculations surveyed across the 30,085-record corpus, the official Global WFM Standards Procedure v24.0.0, and the WFM CoE reference library.

---

### Candidate 1: Shrinkage Rate & Conversion

- **Name**: `calculate_shrinkage_rate` / `calculate_shrinkage_hours`
- **Purpose**: Calculate shrinkage rates from hours or calculate required shrinkage hours from planned base hours and shrinkage rate. Distinguish between in-office, unplanned out-office, and planned out-office shrinkage.
- **Formula**:
  $$\text{Rate}_{\text{in-office}} = \frac{\text{In-Office Shrinkage Hours}}{\text{Present Hours (excl. NHT)}}$$
  $$\text{Rate}_{\text{unplanned out}} = \frac{\text{Unplanned Out-Office Hours}}{\text{Scheduled Hours Net}}$$
  $$\text{Rate}_{\text{planned out}} = \frac{\text{Planned Out-Office Hours}}{\text{Scheduled Hours Gross}}$$
  $$\text{Shrinkage Hours} = \text{Base Hours} \times \frac{\text{Shrinkage Rate}}{1 - \text{Shrinkage Rate}}$$
- **Inputs**:
  - `shrinkage_hours` (Hours, $\ge 0$)
  - `base_hours` (Hours, $> 0$)
  - `shrinkage_rate` (Ratio, $0 \le S < 1.0$)
  - `category` (Optional enum: `IN_OFFICE`, `UNPLANNED_OUT_OFFICE`, `PLANNED_OUT_OFFICE`, `COMBINED`)
- **Units**: Hours, Ratio ($0.0 \le S < 1.0$)
- **Outputs**:
  - `shrinkage_rate` (Decimal ratio, e.g. `0.25`)
  - `percentage` (Decimal percent, e.g. `25.0%`)
- **Assumptions**: Rate represents the proportion of the higher waterfall tier absorbed by shrinkage.
- **Source References**:
  - `wfm-reference-24.md` §2.2
  - WFM CoE Reference: `hourly-breakdown-model.md` Lines 47–49, 65–100
- **Existing Implementation**: None for rate calculation (only net-to-gross adjustment in `wfm_ask/calculations.py`).
- **Existing Tests**: None.
- **Missing Information**: None. Mathematically complete.
- **Implementation Status**: **READY TO IMPLEMENT**.

---

### Candidate 2: Multi-Level Shrinkage Inflation (Net to Gross Staffing)

- **Name**: `calculate_staffing_shrinkage_adjustment`
- **Purpose**: Inflate net workload/production FTE or hours to required scheduled FTE or hours across single or multiple shrinkage tiers.
- **Formula**:
  - Single combined:
    $$\text{Gross Staffing} = \frac{\text{Net Staffing}}{1 - S}$$
  - Multi-tier waterfall (A-O chain compounding):
    $$\text{Present} = \frac{\text{Production}}{1 - S_{\text{in}}}$$
    $$\text{Scheduled Net} = \frac{\text{Present}}{1 - S_{\text{unplanned}}}$$
    $$\text{Scheduled Gross} = \frac{\text{Scheduled Net}}{1 - S_{\text{planned}}}$$
    $$\text{Effective Multiplicative Shrinkage} = 1 - (1 - S_{\text{in}})(1 - S_{\text{unplanned}})(1 - S_{\text{planned}})$$
- **Inputs**:
  - `net_staffing` (FTE or Hours, $\ge 0$)
  - `shrinkage_rate` (Ratio, $0 \le S < 1.0$)
  - *or* `in_office_shrinkage` ($0 \le S_{\text{in}} < 1$), `unplanned_out_office` ($0 \le S_{\text{unplanned}} < 1$), `planned_out_office` ($0 \le S_{\text{planned}} < 1$)
- **Units**: FTE or Hours, Ratios ($0.0 \le S < 1.0$)
- **Outputs**: `gross_staffing`, `effective_shrinkage_rate`, `hours_breakdown`
- **Assumptions**: Shrinkage rates compound successively across rungs. Shrinkage cannot be $\ge 100\%$.
- **Source References**:
  - `wfm-reference-24.md` §2.2, §3.2
  - WFM CoE Reference: `hourly-breakdown-model.md` Lines 58–64; `capacity-planning.md` Lines 78–87
- **Existing Implementation**: Simple 1-step division `values["net_fte"] / (1 - values["shrinkage_rate"])` in `wfm_ask/calculations.py`.
- **Existing Tests**: `test_calculation_validates_inputs_and_does_not_guess_missing_values` in `test_ask_wfm.py`.
- **Missing Information**: None.
- **Implementation Status**: **READY TO IMPLEMENT (UPGRADE)**.

---

### Candidate 3: Workload & Traffic Intensity (Erlangs)

- **Name**: `calculate_workload`
- **Purpose**: Calculate handled volume, total contact workload (in seconds, minutes, and hours), and traffic intensity in Erlangs ($u$).
- **Formula**:
  $$\text{Handled Volume} = \text{Offered Volume} - \text{Abandoned Transactions} = \text{Offered Volume} \times (1 - \text{Abandonment Rate})$$
  $$\text{Effective AHT} = \frac{\text{Single AHT}}{\text{Concurrency Rate}} = \frac{\text{Talk} + \text{Hold} + \text{ACW}}{\text{Concurrency Rate}}$$
  $$\text{Workload (Hours)} = \frac{\text{Handled Volume} \times \text{Effective AHT (seconds)}}{3600}$$
  $$u \text{ (Erlangs)} = \frac{\text{Handled Volume} \times \text{Effective AHT (seconds)}}{\text{Interval Duration (seconds)}}$$
- **Inputs**:
  - `offered_volume` (Contacts, $\ge 0$)
  - `abandoned_volume` (Contacts, $\ge 0$, $\le \text{offered\_volume}$) *or* `abandonment_rate` ($0.0 \le \text{rate} \le 1.0$)
  - `aht` (Seconds or minutes, $> 0$)
  - `concurrency` (Contacts/Agent, $\ge 1.0$, default 1.0)
  - `interval_duration` (Seconds, minutes, or hours, $> 0$)
- **Units**: Contacts, Seconds, Erlangs
- **Outputs**: `handled_volume`, `workload_hours`, `erlangs` ($u$)
- **Assumptions**: Homogeneous arrival during the interval; concurrency applies evenly to non-voice channels.
- **Source References**:
  - `wfm-reference-24.md` §2.2 Lines 11–17
  - WFM CoE Reference: `hourly-breakdown-model.md` Lines 11–17
- **Existing Implementation**: Implicit product in `fte_with_shrinkage`.
- **Existing Tests**: Partial coverage in `test_supported_calculation_is_deterministic_and_shows_steps`.
- **Missing Information**: None.
- **Implementation Status**: **READY TO IMPLEMENT**.

---

### Candidate 4: Occupancy & Availability Rate

- **Name**: `calculate_occupancy` / `calculate_availability`
- **Purpose**: Calculate agent occupancy ($\rho$), availability rate, and production hours needed to satisfy an occupancy target.
- **Formula**:
  $$\text{Occupancy} = \frac{\text{Transaction Hours}}{\text{Production Hours}} = \frac{u}{m}$$
  $$\text{Availability Rate} = \frac{\text{Available Hours}}{\text{Production Hours}} = 1 - \text{Occupancy}$$
  $$\text{Production Hours Required} = \frac{\text{Transaction Hours}}{\text{Target Occupancy}} = \frac{\text{Transaction Hours}}{1 - \text{Availability Rate}}$$
- **Inputs**:
  - `transaction_hours` (Hours, $\ge 0$)
  - `production_hours` (Hours, $> 0$, $\ge \text{transaction\_hours}$)
  - *or* `erlangs` ($u \ge 0$) and `agents` ($m > u$)
- **Units**: Hours, Agent count, Ratio ($0.0 \le \text{Occupancy} \le 1.0$)
- **Outputs**: `occupancy_rate`, `availability_rate`, `production_hours`
- **Assumptions**:
  - **Terminology Discipline**: Occupancy ($\text{Transaction} / \text{Production}$) $\neq$ Utilization ($\text{Production} / \text{Present}$).
  - Occupancy $> 100\%$ is mathematically impossible in a queueing system in steady state.
- **Source References**:
  - `wfm-reference-24.md` §2.1, §2.2
  - WFM CoE Reference: `terminology.md` Line 21; `hourly-breakdown-model.md` Line 46, 60
- **Existing Implementation**: None.
- **Existing Tests**: None.
- **Missing Information**: None.
- **Implementation Status**: **READY TO IMPLEMENT**.

---

### Candidate 5: Erlang C (M/M/m Queueing Model)

- **Name**: `calculate_erlang_c` / `erlang_c_staffing`
- **Purpose**: Deterministically compute probability of waiting ($P_w$), Average Speed of Answer (ASA), Service Level ($SL$), and the minimum number of agents ($m$) required to meet predefined SLA targets.
- **Formula**:
  - Offered Traffic:
    $$u = \frac{\lambda \times \text{AHT}}{T_{\text{interval}}}$$
  - Probability of Delay (Erlang C formula):
    $$C(m, u) = \frac{\frac{u^m}{m!} \frac{m}{m - u}}{\sum_{k=0}^{m-1} \frac{u^k}{k!} + \frac{u^m}{m!} \frac{m}{m - u}}$$
  - Service Level ($SL$) within threshold $t$:
    $$SL(t) = 1 - C(m, u) \cdot e^{-(m - u) \frac{t}{\text{AHT}}}$$
  - Average Speed of Answer (ASA):
    $$\text{ASA} = \frac{C(m, u) \times \text{AHT}}{m - u}$$
  - Staffing Sizing ($m_{\text{req}}$):
    $$\min m \in \mathbb{Z}^+ \quad \text{s.t.} \quad m > u, \quad SL(m, u, t) \ge SL_{\text{target}}, \quad \frac{u}{m} \le \text{Occupancy}_{\text{max}}$$
- **Inputs**:
  - `volume` (Arrivals per interval, $\ge 0$)
  - `aht` (Seconds, $> 0$)
  - `interval_seconds` (Seconds, $> 0$, default 1800 or 3600)
  - `target_seconds` (SLA threshold time $t$, seconds, $\ge 0$, e.g. 20)
  - `target_service_level` (Ratio, $0 < SL \le 1.0$, e.g. 0.80)
  - `max_occupancy` (Optional ratio, $0 < \rho \le 1.0$, e.g. 0.85)
- **Units**: Calls, Seconds, Erlangs, Staff count ($m$)
- **Outputs**:
  - `required_agents` (Integer $m$)
  - `achieved_service_level` (Ratio)
  - `achieved_occupancy` (Ratio)
  - `asa` (Seconds)
  - `probability_of_wait` ($C(m, u)$)
  - `traffic_intensity` ($u$ Erlangs)
- **Numerical Stability Requirement**:
  Direct evaluation of $u^m / m!$ overflows float64 when $m > 150$. The implementation must use:
  1. Logarithmic gamma functions ($\ln \Gamma(m + 1)$) or
  2. Stable iterative recurrence relations:
     $$p_0 = \left( \sum_{k=0}^{m-1} \frac{u^k}{k!} + \frac{u^m}{m!} \frac{m}{m - u} \right)^{-1}$$
     computed via consecutive terms $T_k = T_{k-1} \times \frac{u}{k}$.
- **Source References**:
  - `wfm-reference-24.md` §3.1 "Erlang C: an automated mathematical formula used to calculate the availability rate based on predefined project objectives..."
  - WFM CoE Reference: `forecasting.md`, `hourly-breakdown-model.md`
- **Existing Implementation**: None.
- **Existing Tests**: None.
- **Missing Information**: None. The mathematical theory of Erlang C is standard and fully aligned with the reference text.
- **Implementation Status**: **READY TO IMPLEMENT (HIGH PRIORITY)**.

---

### Candidate 6: Erlang A (M/M/m + Abandonment)

- **Name**: `calculate_erlang_a`
- **Purpose**: Model queues with caller abandonment / customer patience distribution.
- **Formula**:
  Requires customer abandonment distribution parameter $\theta$ (mean customer patience time):
  $$\text{Abandonment Rate} = \int_0^\infty f_{\text{wait}}(t) \cdot P(\text{Patience} < t) \, dt$$
- **Inputs**: Volume, AHT, Agents, Threshold, and Customer Patience parameter ($\theta$).
- **Source Search Audit Findings**:
  - Search across 30,085 records and `wfm-reference-24.md` produced **0 occurrences** of Erlang A in operational guidance.
  - Erlang A appears only 4 times across the entire repository, solely within product roadmap / feature backlog tables:
    `Feature & Task Tracker d0a14d5f691544e59c080e6856014093.csv`:
    *Name: B3 — Multi-channel staffing (Erlang A + chat + backlog) | Status: Backlog | Phase: P2*
  - The organization's documented standard does **not** specify customer patience distribution parameters, default mean patience times, or abandonment integration formulas.
- **Missing Information**: Lacks distribution specification, mathematical definitions, and standard baseline assumptions in the organizational source material.
- **Implementation Status**: **DEFERRED / NOT IMPLEMENTED** per instruction: *"Do not invent formulas when the source material is insufficient."*

---

### Candidate 7: Schedule Adherence & Conformance

- **Name**: `calculate_adherence` / `calculate_conformance`
- **Purpose**: Measure schedule compliance in real-time management and post-shift reporting.
- **Formula**:
  $$\text{Adherence \%} = \frac{\text{Time in Scheduled Activity While Adherent}}{\text{Total Scheduled Time}} \times 100\%$$
  $$\text{Conformance \%} = \frac{\text{Total Actual Work Time Delivered}}{\text{Total Scheduled Work Time}} \times 100\%$$
- **Inputs**:
  - `adherent_time` (Seconds or Minutes, $\ge 0$)
  - `scheduled_time` (Seconds or Minutes, $> 0$)
  - `actual_work_time` (Seconds or Minutes, $\ge 0$)
- **Units**: Minutes/Seconds, Percentage ($0\% - 100\%$ for adherence; conformance can exceed $100\%$ if overtime is worked).
- **Outputs**: `adherence_rate`, `conformance_rate`
- **Assumptions**: Adherence requires temporal alignment (doing the right thing at the right time). Conformance measures volume of hours regardless of shift timing.
- **Source References**:
  - `wfm-reference-24.md` §3.4, §4.1
  - WFM CoE Reference: `scheduling.md`, `real-time-management.md`, `reports-and-analysis.md`
- **Existing Implementation**: None.
- **Existing Tests**: None.
- **Missing Information**: None.
- **Implementation Status**: **READY TO IMPLEMENT**.

---

### Candidate 8: Scheduling Efficiency & Over/Under Metrics

- **Name**: `calculate_scheduling_efficiency` / `calculate_scheduling_over_under`
- **Purpose**: Quantify how well scheduled shifts match interval requirements across a day or week.
- **Formula**:
  $$\text{Scheduling Efficiency} = \frac{\text{Number of Intervals with Coverage within Band}}{\text{Total Number of Intervals}} \times 100\%$$
  $$\text{Over \%} = \frac{\sum \max(0, \text{Scheduled}_i - \text{Required}_i)}{\sum \text{Required}_i} \times 100\%$$
  $$\text{Under \%} = \frac{\sum \max(0, \text{Required}_i - \text{Scheduled}_i)}{\sum \text{Required}_i} \times 100\%$$
- **Inputs**:
  - `intervals`: List of tuples or dicts with `required_hours` and `scheduled_hours`
  - `tolerance_band_low`: e.g. 0.85 (85%)
  - `tolerance_band_high`: e.g. 1.15 (115%)
- **Units**: Hours per interval, Percentage.
- **Outputs**: `efficiency_percentage`, `over_percentage`, `under_percentage`, `intervals_in_band`, `total_intervals`
- **Assumptions**: Default tolerance band is 85%–115% per §3.3 worked example.
- **Source References**:
  - `wfm-reference-24.md` §3.3
  - WFM CoE Reference: `scheduling.md` Lines 84–106
- **Existing Implementation**: None.
- **Existing Tests**: None.
- **Missing Information**: None. Worked examples with exact numbers exist in §3.3.
- **Implementation Status**: **READY TO IMPLEMENT**.

---

### Candidate 9: A-O Hourly Breakdown Waterfall (Forward & Reverse)

- **Name**: `calculate_hourly_waterfall`
- **Purpose**: Calculate the complete master hours chain (Lines A through O) either forward (Offered Volume to Scheduled Hours Gross) or reverse (Gross Scheduled FTE to Offered Volume Capacity).
- **Formula**:
  - **Forward (Requirement)**:
    1. $A$: Offered Volume
    2. $B$: Abandoned = $A \times \text{abandonment\_rate}$
    3. $C$: Handled = $A - B$
    4. $D$: Single AHT
    5. $E$: Concurrency
    6. $F$: Effective AHT = $D / E$
    7. $G$: Transaction Hours = $C \times F / 3600$
    8. $I$: Production Hours = $G / \text{occupancy}$ (or $G / (1 - \text{availability})$)
    9. $H$: Available Hours = $I - G$
    10. $K$: Present Hours (excl. NHT) = $I / (1 - S_{\text{in}})$
    11. $J$: In-office shrinkage = $K - I$
    12. $M$: Scheduled Hours Net = $K / (1 - S_{\text{unplanned}})$
    13. $L$: Unplanned out-office shrinkage = $M - K$
    14. $O$: Scheduled Hours Gross = $M / (1 - S_{\text{planned}})$
    15. $N$: Planned out-office shrinkage = $O - M$
  - **Reverse (Capacity)**:
    Reversed algebraic chain starting from Gross FTE $\times$ Full-Time Hours/Week down to Capable Handled and Offered Volume.
- **Inputs**: Volume, AHT, Concurrency, Occupancy/Availability, and Shrinkage rates ($S_{\text{in}}, S_{\text{unplanned}}, S_{\text{planned}}$).
- **Units**: Contacts, Seconds, Hours, FTE, Ratios ($0.0 \le \text{rate} < 1.0$).
- **Outputs**: Full dictionary containing values for every line A through O, plus efficiency and utilization rates.
- **Assumptions**: Linear conservation of hours across rungs; New Hire Training (NHT) tracked outside base present hours.
- **Source References**:
  - `wfm-reference-24.md` §2.2
  - WFM CoE Reference: `hourly-breakdown-model.md` Lines 5–64; `capacity-planning.md` Lines 78–107
- **Existing Implementation**: None.
- **Existing Tests**: None.
- **Missing Information**: None. Fully specified with exact algebra.
- **Implementation Status**: **READY TO IMPLEMENT**.

---

### Candidate 10: Direct Cost / PPH & Estimated Gross Margin

- **Name**: `calculate_direct_cost_pph` / `calculate_estimated_gross_margin`
- **Purpose**: Operational financial metrics enabling WFM to quantify direct cost per present hour and project gross margin impact of operational assumption changes (e.g. AHT reduction or shrinkage shift).
- **Formula**:
  $$\text{Direct Cost per PPH} = \frac{\text{Total Direct Costs}}{\text{Total Agent Present Hours}}$$
  $$\text{Net Revenue} = \text{Billed Units} \times \text{Price per Unit}$$
  $$\text{Direct Costs} = \text{Present Hours} \times \text{Direct Cost per PPH}$$
  $$\text{Estimated Gross Margin \%} = \frac{\text{Net Revenue} - \text{Direct Costs}}{\text{Net Revenue}} \times 100\%$$
- **Inputs**:
  - Direct cost breakdown (salaries, taxes, bonuses, benefits, recruiting, etc.)
  - Present hours
  - Revenue terms (price per transaction or price per hour, volume or hours)
- **Units**: Currency (e.g. EUR, USD, EGP), Hours, Percentage.
- **Outputs**: `cost_per_pph`, `net_revenue`, `direct_costs`, `gross_margin_amount`, `gross_margin_percentage`
- **Assumptions**: "PPH" (Paid Production Hours) in this organization's financial standard represents **Paid Present Hours (excl. NHT)** per §2.2 and §3.7.
- **Source References**:
  - `wfm-reference-24.md` §3.7
  - WFM CoE Reference: `optimized-gm.md` Lines 42–89
- **Existing Implementation**: None.
- **Existing Tests**: None.
- **Missing Information**: None. The reference contains complete worked examples with line-item dollar/euro figures.
- **Implementation Status**: **READY TO IMPLEMENT**.

---

## 4. Implementation Matrix Summary

| # | Calculator Module | Function(s) | Status | Priority | Notes |
|---|---|---|---|---|---|
| 1 | `shrinkage.py` | `calculate_shrinkage_rate`, `apply_shrinkage`, `multi_tier_shrinkage` | **Ready** | P0 | Core prerequisite for all sizing |
| 2 | `staffing.py` | `fte_with_shrinkage`, `headcount_to_fte`, `coverage_rate` | **Ready** | P0 | Preserves & expands existing API |
| 3 | `workload.py` | `calculate_workload`, `effective_aht`, `traffic_intensity` | **Ready** | P0 | Traffic in Erlangs & transaction hours |
| 4 | `occupancy.py` | `calculate_occupancy`, `calculate_availability`, `production_hours` | **Ready** | P0 | Strictly maintains Occupancy $\neq$ Utilization |
| 5 | `erlang_c.py` | `erlang_c_probability`, `erlang_c_service_level`, `erlang_c_asa`, `erlang_c_staffing` | **Ready** | P0 | Numerically stable with log-gamma / recurrence |
| 6 | `erlang_a.py` | — | **Deferred** | — | **Not in source documentation**; lacks patience distribution |
| 7 | `adherence.py` | `calculate_adherence`, `calculate_conformance` | **Ready** | P1 | RTM schedule compliance metrics |
| 8 | `scheduling.py` | `scheduling_efficiency`, `scheduling_over_under` | **Ready** | P1 | Interval tolerance band evaluation (85%–115%) |
| 9 | `waterfall.py` | `hourly_waterfall_forward`, `hourly_waterfall_reverse` | **Ready** | P1 | Complete A $\to$ O master chain |
| 10 | `finance.py` | `direct_cost_per_pph`, `estimated_gross_margin` | **Ready** | P2 | PPH and GM sensitivity modeling |
