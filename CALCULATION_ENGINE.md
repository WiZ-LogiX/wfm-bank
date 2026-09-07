# Deterministic WFM Calculation Engine

> **Architecture & Implementation Specification**  
> **Author:** Antigravity (Senior WFM Consultant & Software Architect)  
> **Status:** Production-Ready & Verified  
> **Package:** `wfm_calculations`  
> **Test Suite:** `tests/test_calculations.py` (33 unit tests, 84 total passing tests across platform)

---

## 1. Executive Summary & Design Principles

The **WFM Calculation Engine** is a deterministic, high-precision mathematical execution framework designed specifically for enterprise workforce management (WFM) contact center operations (100–50,000+ FTE).

### Guiding Principles

1. **Zero LLM Math**:
   Large Language Models (LLMs) are strictly prohibited from performing mathematical calculations, queueing models, staffing equations, or financial computations. All mathematics is executed by deterministic Python functions with explicit algebraic operations.
2. **Explicit Inputs & Units**:
   Every function validates inputs against strict domain constraints. Durations specify seconds, minutes, or hours; ratios and percentages are disambiguated and normalized; traffic intensity is quantified in Erlangs ($u$).
3. **Traceability & Step-by-Step Transparency**:
   Calculations return structured `CalculationResult` objects containing formula representations, intermediate calculation steps, normalized inputs, outputs, assumptions, and authoritative source references.
4. **Numerical Stability**:
   Queueing algorithms (such as Erlang C) are implemented using log-sum-exp / softmax parameterizations, completely eliminating IEEE 754 floating-point overflow for large contact center operations ($m > 500$ agents).
5. **Strict Grounding in Reference Documentation**:
   Formulas are grounded in the Global WFM Standards Procedure v24.0.0 and internal CoE operating documentation. Unsubstantiated models (such as Erlang A) are explicitly deferred rather than fabricated.
6. **Decoupled Architecture**:
   The calculation engine is built as an independent, reusable package (`wfm_calculations/`) separate from retrieval and Ask WFM chat workflows, maintaining complete backward compatibility with existing legacy calculators.

---

## 2. Package Architecture

```
wfm_calculations/
├── __init__.py          # Public exports, REGISTRY, and execute_calculation()
├── models.py            # CalculationResult, CalculationStatus, CalculationError, CalculationValidationError
├── units.py             # Validation helpers, ratio cleaners, decimal formatters, time converters
├── shrinkage.py         # Rate, hours, single-tier and multi-tier compound shrinkage
├── staffing.py          # Base FTE, fte_with_shrinkage, headcount_to_fte, coverage_rate
├── workload.py          # Effective AHT (concurrency), workload hours, traffic intensity (Erlangs)
├── occupancy.py         # Occupancy, availability, required production hours, utilization
├── erlang_c.py          # Log-sum-exp Erlang C: P(wait), Service Level, ASA, staffing search
├── adherence.py         # Schedule adherence and schedule conformance
├── scheduling.py        # Scheduling efficiency (band coverage) and over/under staffing
├── waterfall.py         # Complete A through O master hourly breakdown (forward & reverse)
└── finance.py           # Direct cost per PPH, gross margin %, and operational sensitivity
```

---

## 3. Core Calculators & Mathematical Formulas

### 3.1. Shrinkage Calculations (`wfm_calculations/shrinkage.py`)

#### `calculate_shrinkage_rate(shrinkage_hours, base_hours, category="COMBINED")`
- **Formula**:
  $$\text{Shrinkage Rate} = \frac{\text{Shrinkage Hours}}{\text{Base Hours}}$$
- **Inputs**: `shrinkage_hours` ($\ge 0$), `base_hours` ($> 0$), with constraint $\text{shrinkage\_hours} \le \text{base\_hours}$.
- **Outputs**: `shrinkage_rate` (ratio), `shrinkage_percentage` (e.g. `20%`).
- **Citation**: Global WFM Standards Procedure v24.0.0 §2.2; `hourly-breakdown-model.md` Lines 47–49.

#### `calculate_shrinkage_hours(net_hours, shrinkage_rate)`
- **Formula**:
  $$\text{Shrinkage Hours} = \text{Net Hours} \times \frac{S}{1 - S}$$
- **Outputs**: `shrinkage_hours`, `gross_hours` ($\text{Net} + \text{Shrinkage Hours}$).

#### `apply_shrinkage(net_value, shrinkage_rate, unit="FTE")`
- **Formula**:
  $$\text{Gross} = \frac{\text{Net}}{1 - S}$$
  $$\text{Shrinkage Amount} = \text{Gross} - \text{Net}$$
- **Validation**: $0.0 \le S < 1.0$.

#### `calculate_multi_tier_shrinkage(net_value, in_office_rate, unplanned_out_rate, planned_out_rate, unit="FTE")`
- **Formula**:
  $$\text{Present} = \frac{\text{Production}}{1 - S_{\text{in}}}$$
  $$\text{Scheduled Net} = \frac{\text{Present}}{1 - S_{\text{unplanned}}}$$
  $$\text{Scheduled Gross} = \frac{\text{Scheduled Net}}{1 - S_{\text{planned}}}$$
  $$\text{Effective Multiplicative Shrinkage Rate} = 1 - (1 - S_{\text{in}})(1 - S_{\text{unplanned}})(1 - S_{\text{planned}})$$
- **Operational Context**:
  Illustrates why naive additive summation of shrinkage tiers (e.g. $10\% + 5\% + 10\% = 25\%$) is mathematically invalid in waterfall models. Because each shrinkage tier applies to an escalating base pool, the true compounded shrinkage rate is $1 - (0.90 \times 0.95 \times 0.90) = 23.05\%$.

---

### 3.2. Staffing & Capacity Requirements (`wfm_calculations/staffing.py`)

#### `calculate_base_fte(workload_minutes, interval_minutes)`
- **Formula**:
  $$\text{Base FTE} = \frac{\text{Workload Minutes}}{\text{Interval Minutes}}$$

#### `calculate_fte_with_shrinkage(workload, aht_minutes, interval_minutes, shrinkage_rate)`
- **Formula**:
  $$\text{Workload Minutes} = \text{Workload} \times \text{AHT Minutes}$$
  $$\text{Base FTE} = \frac{\text{Workload Minutes}}{\text{Interval Minutes}}$$
  $$\text{Adjusted FTE} = \frac{\text{Base FTE}}{1 - S}$$
- **Preserved Benchmark**: Handled workload 1000, AHT 5m, interval 60m, shrinkage 30% $\implies 119.0476$ FTE.

#### `headcount_to_fte(headcount, contract_hours_per_week=40, standard_fte_weekly_hours=40)`
- **Formula**:
  $$\text{FTE} = \text{Headcount} \times \frac{\text{Contract Hours per Week}}{\text{Standard Full-Time Weekly Hours}}$$

#### `calculate_coverage_rate(capacity, requirement, unit="FTE")`
- **Formula**:
  $$\text{Coverage Rate} = \frac{\text{Capacity}}{\text{Requirement}}$$
- **Outputs**: `coverage_rate`, `coverage_percentage`, `variance`, and status (`UNDER_STAFFED` if $< 98\%$, `BALANCED` if $98\% - 102\%$, `OVER_STAFFED` if $> 102\%$).

---

### 3.3. Workload & Traffic Intensity (`wfm_calculations/workload.py`)

#### `calculate_effective_aht(talk_time, hold_time, acw_time, concurrency=1.0)`
- **Formula**:
  $$\text{Single AHT} = \text{Talk Time} + \text{Hold Time} + \text{ACW}$$
  $$\text{Effective AHT} = \frac{\text{Single AHT}}{\text{Concurrency Rate}}$$
- **Validation**: Concurrency $\ge 1.0$ (strictly 1.0 for voice; $\ge 1.0$ for digital messaging/chat).

#### `calculate_traffic_intensity(volume, aht_seconds, interval_seconds=3600)`
- **Formula**:
  $$u = \frac{\text{Volume} \times \text{AHT (seconds)}}{\text{Interval Duration (seconds)}} \quad [\text{Erlangs}]$$

#### `calculate_workload(offered_volume, aht_seconds, abandonment_rate=0.0, concurrency=1.0, interval_seconds=3600)`
- **Formula**:
  $$\text{Handled Volume} = \text{Offered Volume} \times (1 - \text{Abandonment Rate})$$
  $$\text{Workload Hours} = \frac{\text{Handled Volume} \times \text{Effective AHT (seconds)}}{3600}$$
  $$\text{Traffic Intensity } u = \frac{\text{Handled Volume} \times \text{Effective AHT}}{\text{Interval Seconds}}$$

---

### 3.4. Occupancy and Availability (`wfm_calculations/occupancy.py`)

#### `calculate_occupancy(transaction_hours, production_hours)`
- **Formula**:
  $$\text{Occupancy Rate } \rho = \frac{\text{Transaction Hours}}{\text{Production Hours}}$$
  $$\text{Availability Rate} = 1 - \text{Occupancy Rate}$$
  $$\text{Available Hours} = \text{Production Hours} - \text{Transaction Hours}$$
- **Validation**: $0 \le \text{transaction\_hours} \le \text{production\_hours}$.

#### `calculate_required_production_hours(transaction_hours, target_occupancy)`
- **Formula**:
  $$\text{Required Production Hours} = \frac{\text{Transaction Hours}}{\text{Target Occupancy}}$$

#### `calculate_utilization(production_hours, present_hours)`
- **Formula**:
  $$\text{Utilization Rate} = \frac{\text{Production Hours}}{\text{Present Hours (excl. NHT)}}$$
- **Governance Discipline**:
  - **Occupancy** ($\text{Transaction} / \text{Production}$): Measures agent workload density while logged in ready.
  - **Utilization** ($\text{Production} / \text{Present}$): Measures proportion of paid on-site time spent in production after in-office shrinkage ($1 - S_{\text{in}}$).

---

### 3.5. Erlang C Queueing Model (`wfm_calculations/erlang_c.py`)

#### Probability of Delay $C(m, u)$
Standard formula:
$$C(m, u) = \frac{\frac{u^m}{m!} \frac{m}{m - u}}{\sum_{k=0}^{m-1} \frac{u^k}{k!} + \frac{u^m}{m!} \frac{m}{m - u}}$$

#### Numerical Stability via Log-Sum-Exp / Softmax
In standard floating point, $u^m / m!$ overflows when $m > 140$. To ensure rock-solid numerical stability up to tens of thousands of agents, `wfm_calculations` evaluates the denominator and numerator in log space:
1. Define log terms for $k = 0, \dots, m-1$:
   $$a_k = k \ln(u) - \ln\Gamma(k + 1)$$
2. Define log queue factor:
   $$a_m = m \ln(u) - \ln\Gamma(m + 1) + \ln(m) - \ln(m - u)$$
3. Shift by maximum $M = \max(a_0, \dots, a_m)$:
   $$C(m, u) = \frac{\exp(a_m - M)}{\sum_{j=0}^{m} \exp(a_j - M)}$$
Because every exponent $(a_j - M) \le 0$, overflow is mathematically impossible.

#### Service Level $SL(t)$
$$SL(t) = 1 - C(m, u) \cdot \exp\left(-(m - u) \frac{t}{\text{AHT}}\right)$$

#### Average Speed of Answer (ASA)
$$\text{ASA} = \frac{C(m, u) \times \text{AHT}}{m - u} \quad [\text{seconds}]$$

#### Staffing Sizing `calculate_erlang_c_staffing`
Finds the minimum integer agents $m$:
$$\min m \in \mathbb{Z}^+ \quad \text{s.t.} \quad m > u, \quad SL(m, u, t) \ge SL_{\text{target}}, \quad \frac{u}{m} \le \rho_{\max}$$

---

### 3.6. Schedule Adherence & Conformance (`wfm_calculations/adherence.py`)

#### `calculate_adherence(adherent_minutes, scheduled_minutes)`
- **Formula**:
  $$\text{Adherence \%} = \frac{\text{Adherent Minutes in Scheduled Activity}}{\text{Total Scheduled Minutes}} \times 100\%$$
- **Rule**: Evaluates **temporal state alignment** (doing what was scheduled when it was scheduled). Adherence cannot exceed 100%.

#### `calculate_conformance(actual_work_minutes, scheduled_work_minutes)`
- **Formula**:
  $$\text{Conformance \%} = \frac{\text{Total Actual Work Minutes Delivered}}{\text{Total Scheduled Work Minutes}} \times 100\%$$
- **Rule**: Evaluates **total work duration volume** delivered regardless of shift start/end alignment. Conformance can exceed 100% (e.g. overtime).

---

### 3.7. Scheduling Efficiency & Tolerance Bands (`wfm_calculations/scheduling.py`)

#### `calculate_scheduling_efficiency(intervals, tolerance_band_low="85%", tolerance_band_high="115%")`
- **Formula**:
  $$\text{Interval Coverage Ratio } R_i = \frac{\text{Scheduled Hours}_i}{\text{Required Hours}_i}$$
  $$\text{In Band} \iff 0.85 \le R_i \le 1.15$$
  $$\text{Scheduling Efficiency \%} = \frac{\text{Intervals In Band}}{\text{Total Intervals}} \times 100\%$$
  $$\text{Over \%} = \frac{\sum \max(0, \text{Scheduled}_i - \text{Required}_i)}{\sum \text{Required}_i} \times 100\%$$
  $$\text{Under \%} = \frac{\sum \max(0, \text{Required}_i - \text{Scheduled}_i)}{\sum \text{Required}_i} \times 100\%$$
- **Rule**: Over-staffing and under-staffing do not offset interval-by-interval; both represent operational schedule inefficiency.

---

### 3.8. Master Hourly Breakdown Waterfall (`wfm_calculations/waterfall.py`)

Lines A through O per Global WFM Standards Procedure v24.0.0 §2.2:

| Line | Label | Formula / Derivation |
|:---|:---|:---|
| **A** | Offered Volume | Input contact demand |
| **B** | Abandoned Volume | $A \times \text{abandonment\_rate}$ |
| **C** | Handled Volume | $A - B$ |
| **D** | Single AHT (seconds) | $\text{Talk} + \text{Hold} + \text{ACW}$ |
| **E** | Concurrency Rate | Simultaneous contact factor ($\ge 1.0$) |
| **F** | Effective AHT (seconds) | $D / E$ |
| **G** | Transaction Hours | $(C \times F) / 3600$ |
| **H** | Available Hours | $I - G$ |
| **I** | Production Hours | $G / \text{occupancy}$ |
| **J** | In-Office Shrinkage Hours | $K - I$ |
| **K** | Present Hours (excl. NHT) | $I / (1 - S_{\text{in}})$ |
| **L** | Unplanned Out-Office Shrinkage | $M - K$ |
| **M** | Scheduled Hours Net | $K / (1 - S_{\text{unplanned}})$ |
| **N** | Planned Out-Office Shrinkage | $O - M$ |
| **O** | Scheduled Hours Gross | $M / (1 - S_{\text{planned}})$ |

- **Reverse Waterfall (`calculate_hourly_waterfall_reverse`)**:
  Performs the exact reverse algebraic derivation from Gross Scheduled Staffing ($O$) down to Capable Handled ($C$) and Capable Offered ($A$) volume.
- **Roundtrip Algebraic Fidelity**: Tested and verified that feeding Forward Waterfall output ($O$) into Reverse Waterfall reproduces the original Offered Volume ($A$) with zero drift.

---

### 3.9. Direct Cost / PPH & Gross Margin (`wfm_calculations/finance.py`)

#### `calculate_direct_cost_pph(total_direct_costs, paid_present_hours, currency="USD")`
- **Formula**:
  $$\text{Direct Cost per PPH} = \frac{\text{Total Direct Costs}}{\text{Paid Present Hours (Line K, excl. NHT)}}$$

#### `calculate_estimated_gross_margin(net_revenue, direct_costs, currency="USD")`
- **Formula**:
  $$\text{Gross Margin Amount} = \text{Net Revenue} - \text{Direct Costs}$$
  $$\text{Gross Margin \%} = \frac{\text{Gross Margin Amount}}{\text{Net Revenue}} \times 100\%$$

#### `calculate_gross_margin_sensitivity(...)`
- Models Gross Margin expansion in basis points (bps) resulting from operational initiatives (e.g. AHT reduction or shrinkage reduction) that reduce required present hours while holding client billing constant.

---

## 4. Architectural Decision: Erlang A Status

### Audit Finding
During the Phase 1 calculation audit, an exhaustive search across all 30,085 normalized knowledge records, `wfm-reference-24.md`, and CoE operating documentation revealed:
- Erlang A appears **0 times** in operational or standard procedures.
- Erlang A appears only 4 times across the entire repository, solely within a backlog feature tracker table:
  `Feature & Task Tracker d0a14d5f691544e59c080e6856014093.csv`:
  *B3 — Multi-channel staffing (Erlang A + chat + backlog) | Status: Backlog | Phase: P2*
- The organization's documentation specifies **no** customer patience distribution parameters (e.g. mean time to abandon $\theta$), hazard rates, or default assumptions.

### Action Taken
Per core directive: *"Do not invent formulas when the source material is insufficient."*  
**Erlang A is formally DEFERRED**. It will not be fabricated until the organization establishes documented customer patience distributions and abandonment standards.

---

## 5. Execution API & Registry

All calculators are cataloged in `wfm_calculations.REGISTRY` and can be invoked either directly or via the generic runner:

```python
from wfm_calculations import execute_calculation

result = execute_calculation(
    "erlang_c_staffing",
    traffic_intensity=10.0,
    aht_seconds=180.0,
    target_seconds=20.0,
    target_service_level=0.80,
)

print(result.result)  # 14 agents
print(result.outputs["achieved_service_level_percentage"])  # "88.84%"
```

Each result contains:
```python
@dataclass
class CalculationResult:
    status: CalculationStatus
    calculator_name: str
    formula: str
    result: Decimal | float | int
    result_unit: str
    inputs: dict[str, Any]
    normalized_inputs: dict[str, Any]
    outputs: dict[str, Any]
    calculation_steps: list[str]
    assumptions: list[str]
    source_references: list[str]
```

---

## 6. Unit Testing & Verification

The test suite in `tests/test_calculations.py` executes 33 automated tests across 8 test suites:

1. `ShrinkageCalculationsTests`: Normal, zero boundary, 100% boundary, shrinkage > base errors, negative hours, multi-tier compounding.
2. `StaffingCalculationsTests`: Base FTE, benchmark parity (`119.0476` FTE), headcount to FTE, coverage rate statuses (`UNDER_STAFFED`, `BALANCED`, `OVER_STAFFED`).
3. `WorkloadCalculationsTests`: Voice vs chat concurrency, Erlangs conversion, comprehensive workload breakdown.
4. `OccupancyCalculationsTests`: Occupancy/availability, required production hours, utilization vs occupancy distinction.
5. `ErlangCCalculationsTests`: Standard textbook benchmark ($u=10, m=12 \implies P_w \approx 44.94\%, SL \approx 64.02\%, \text{ASA} \approx 40.44s$), zero traffic boundary, extreme scale stability ($u=500, m=530$), staffing sizing ($u=10 \implies 14$ agents for $\ge 80\%$), max occupancy constraints.
6. `AdherenceConformanceTests`: Adherence temporal check, conformance duration check with overtime ($> 100\%$).
7. `SchedulingEfficiencyTests`: Interval tolerance band evaluations (85%–115%), total over/under hours and percentages, invalid band error handling.
8. `HourlyWaterfallTests`: Full A $\to$ O forward waterfall and reverse capacity roundtrip validation.
9. `FinancialCalculationsTests`: Direct cost per PPH, gross margin amount/%, and sensitivity modeling.
10. `RegistryAndExecutionTests`: Registry completeness, generic runner, unknown key rejection.

### Test Results
```bash
python3 -m unittest discover -s tests -v
# Ran 84 tests in 0.804s -> OK (0 failures, 0 errors)
```
- **Zero regressions**: All 51 previously existing tests for ingestion, retrieval, curation, questions, and quizzes continue to pass with 100% success.
