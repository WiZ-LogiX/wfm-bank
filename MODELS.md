# MODELS.md — Verification status of the deterministic calculator registry

Scope: the 25 keys in `wfm_calculations.REGISTRY` (served by the server at
`POST /api/calculators/{key}/calculate`). "Externally verified" means a test in
`tests/test_model_correctness.py` pins the model's output to values computed by
something outside this codebase. "Internally consistent" means the arithmetic
identities between related models hold for every valid input (same test file),
but the absolute values have not been checked against any external source.
"Provisional" means neither.

Last updated: 2026-12-17, commit at time of writing (feat/api-v1 branch).

## Externally verified (1 of 25)

| Key | Implementation | Status | Reason |
|---|---|---|---|
| `erlang_c_staffing` | `wfm_calculations/erlang_c.py::calculate_erlang_c_staffing` | **verified against external source** | Pinned in `tests/test_model_correctness.py::TestErlangCExternalReference` to values from `callsiq-erlang-c` v1.0.0 (MIT, npm: https://www.npmjs.com/package/callsiq-erlang-c): agents required (56 and 33), probability of wait, service level, ASA and occupancy for two standard cases, matched to 10 decimal places. The upstream package implements the standard
stable M/M/m Erlang B/C recursion (Erlang, 1917; see its source, lines 8–29). |

`calculate_erlang_c_metrics` shares `erlang_c_probability` /
`erlang_c_service_level` / `erlang_c_asa` with the verified staffing solver, and
those three primitives are individually pinned to the same external values —
but the metrics wrapper's own output assembly has no direct external check, so
it is listed as internally consistent below rather than verified.

## Internally consistent (16 of 25)

These were not compared with any outside source; identities checked are listed
so a reviewer can re-derive them.

| Key | Implementation | Status | Reason |
|---|---|---|---|
| `fte_with_shrinkage` | `wfm_calculations/staffing.py::calculate_fte_with_shrinkage` | internally consistent only | Identity: adjusted FTE = base FTE ÷ (1 − S) exactly, and adjusted > base for every S in (0, 1); zero shrinkage is the identity map. Base FTE value itself is not externally sourced. |
| `calculate_base_fte` | `wfm_calculations/staffing.py::calculate_base_fte` | internally consistent only | Identity: base FTE × interval minutes reproduces the workload-minutes output of `calculate_workload` exactly. The minutes-per-FTE definition is not externally checked. |
| `headcount_to_fte` | `wfm_calculations/staffing.py::headcount_to_fte` | internally consistent only | Identity: FTE = headcount × contract hours ÷ standard FTE hours; agrees with `coverage_rate`'s use of the same FTE definition. Convention (40 h FTE week) is a parameter default, not an external standard. |
| `coverage_rate` | `wfm_calculations/staffing.py::calculate_coverage_rate` | internally consistent only | Identity: coverage = capacity ÷ requirement, consistent with `headcount_to_fte`. |
| `calculate_shrinkage_rate` | `wfm_calculations/shrinkage.py::calculate_shrinkage_rate` | internally consistent only | Round-trip identity with `apply_shrinkage` (S = (gross − net)/gross recovers the applied rate to 1e-24). |
| `apply_shrinkage` | `wfm_calculations/shrinkage.py::apply_shrinkage` | internally consistent only | Identity: gross = net ÷ (1 − S), the algebraic inverse of `calculate_shrinkage_rate`; also round-trips through `calculate_shrinkage_hours`. |
| `calculate_shrinkage_hours` | `wfm_calculations/shrinkage.py::calculate_shrinkage_hours` | internally consistent only | Identity: shrinkage hours = gross − net and rate = hours/gross recovers S. |
| `calculate_multi_tier_shrinkage` | `wfm_calculations/shrinkage.py::calculate_multi_tier_shrinkage` | internally consistent only | Identity: retention factors compound multiplicatively (0.9 × 0.9 = 0.81 → effective 19%, not the naive additive 20%); matches the formula in its own docstring. Tier semantics not externally sourced. |
| `calculate_occupancy` | `wfm_calculations/occupancy.py::calculate_occupancy` | internally consistent only | Identity: occupancy + availability = 1 exactly; occupancy equals u/m in the externally verified Erlang C case; strictly monotone in transaction hours; >100% rejected. |
| `calculate_availability` | `wfm_calculations/occupancy.py::calculate_availability` | internally consistent only | Identity: availability = 1 − occupancy (complement check above). |
| `calculate_traffic_intensity` | `wfm_calculations/workload.py::calculate_traffic_intensity` | internally consistent only | Identity: A = offered volume × AHT ÷ interval = 50 Erlangs in the externally verified case (the number the reference package computes as `traffic`), and matches `erlang_c_staffing`'s internal intensity. |
| `calculate_workload` | `wfm_calculations/workload.py::calculate_workload` | internally consistent only | Identity: its workload-minutes output feeds `calculate_base_fte` with no residual (checked above). |
| `calculate_erlang_c_metrics` | `wfm_calculations/erlang_c.py::calculate_erlang_c_metrics` | internally consistent only | Its primitives (`erlang_c_probability`, `erlang_c_service_level`, `erlang_c_asa`) are pinned to the external npm reference to 10 dp; the wrapper's assembly is not directly checked. |
| `calculate_effective_aht` | `wfm_calculations/workload.py::calculate_effective_aht` | internally consistent only | Not externally checked. Definition (talk + hold + ACW, per-concurrency handling) is industry-standard in form but no external values compared. |
| `calculate_required_production_hours` | `wfm_calculations/occupancy.py::calculate_required_production_hours` | internally consistent only | Algebraic inverse of `calculate_occupancy` (production = transaction ÷ occupancy); no external values compared. |
| `calculate_utilization` | `wfm_calculations/occupancy.py::calculate_utilization` | internally consistent only | Not externally checked; distinct denominator (present hours) from occupancy by design. |

## Provisional (8 of 25)

| Key | Implementation | Status | Reason |
|---|---|---|---|
| `calculate_adherence` | `wfm_calculations/adherence.py::calculate_adherence` | provisional | Simple ratio, but no identity links it to another model and no external source was compared. |
| `calculate_conformance` | `wfm_calculations/adherence.py::calculate_conformance` | provisional | Same as adherence; adherence/conformance distinction is definitional, unverified. |
| `calculate_direct_cost_pph` | `wfm_calculations/finance.py::calculate_direct_cost_pph` | provisional | Straight division; no external source or cross-model identity checked. |
| `calculate_estimated_gross_margin` | `wfm_calculations/finance.py::calculate_estimated_gross_margin` | provisional | Straight division; unverified. |
| `calculate_gross_margin_sensitivity` | `wfm_calculations/finance.py::calculate_gross_margin_sensitivity` | provisional | Composite what-if arithmetic (AHT/shrinkage reductions feeding margin); unverified. |
| `calculate_scheduling_efficiency` | `wfm_calculations/scheduling.py::calculate_scheduling_efficiency` | provisional | Tolerance-band interval counting (defaults 0.85–1.15); band is a convention, unverified. |
| `calculate_hourly_waterfall_forward` | `wfm_calculations/waterfall.py::calculate_hourly_waterfall_forward` | provisional | Composes workload → occupancy → shrinkage → FTE (Lines A–O). Its components carry the identities above, but the composed chain output itself has no end-to-end external check and the interval/spread conventions are unverified. |
| `calculate_hourly_waterfall_reverse` | `wfm_calculations/waterfall.py::calculate_hourly_waterfall_reverse` | provisional | Inverse of the forward waterfall; round-trip with the forward direction is not yet asserted in tests, so not even internal consistency is pinned. |

## How to re-verify

```
python3 -m unittest tests.test_model_correctness -v
```

The external reference values are documented in the module docstring of
`tests/test_model_correctness.py`, with the npm package and the classical
M/M/m formulation cited. If `callsiq-erlang-c` publishes a new version, rerun
its `calcular` on the two documented cases and update the pinned decimals.
