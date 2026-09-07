"""
WFM Deterministic Calculation Engine
====================================
Rigorous, zero-LLM mathematical calculation engine for enterprise workforce management.
Every formula is strictly grounded in the Global WFM Standards Procedure v24.0.0
and internal CoE operating documentation.
"""

from __future__ import annotations

from typing import Any, Callable

from .models import (
    CalculationError,
    CalculationResult,
    CalculationStatus,
    CalculationValidationError,
)
from .units import (
    clean_decimal,
    clean_non_negative_decimal,
    clean_positive_decimal,
    clean_ratio,
    format_decimal,
    hours_to_minutes,
    hours_to_seconds,
    minutes_to_hours,
    minutes_to_seconds,
    seconds_to_hours,
    seconds_to_minutes,
)
from .shrinkage import (
    apply_shrinkage,
    calculate_multi_tier_shrinkage,
    calculate_shrinkage_hours,
    calculate_shrinkage_rate,
)
from .staffing import (
    calculate_base_fte,
    calculate_coverage_rate,
    calculate_fte_with_shrinkage,
    headcount_to_fte,
)
from .workload import (
    calculate_effective_aht,
    calculate_traffic_intensity,
    calculate_workload,
)
from .occupancy import (
    calculate_availability,
    calculate_occupancy,
    calculate_required_production_hours,
    calculate_utilization,
)
from .erlang_c import (
    calculate_erlang_c_metrics,
    calculate_erlang_c_staffing,
    erlang_c_asa,
    erlang_c_probability,
    erlang_c_service_level,
)
from .adherence import (
    calculate_adherence,
    calculate_conformance,
)
from .scheduling import (
    calculate_scheduling_efficiency,
)
from .waterfall import (
    calculate_hourly_waterfall_forward,
    calculate_hourly_waterfall_reverse,
)
from .finance import (
    calculate_direct_cost_pph,
    calculate_estimated_gross_margin,
    calculate_gross_margin_sensitivity,
)


REGISTRY: dict[str, dict[str, Any]] = {
    "calculate_shrinkage_rate": {
        "function": calculate_shrinkage_rate,
        "description": "Calculate shrinkage rate from shrinkage hours and base hours.",
        "category": "shrinkage",
    },
    "calculate_shrinkage_hours": {
        "function": calculate_shrinkage_hours,
        "description": "Calculate required shrinkage hours from net hours and shrinkage rate.",
        "category": "shrinkage",
    },
    "apply_shrinkage": {
        "function": apply_shrinkage,
        "description": "Single-tier net-to-gross staffing inflation (Gross = Net / (1 - S)).",
        "category": "shrinkage",
    },
    "calculate_multi_tier_shrinkage": {
        "function": calculate_multi_tier_shrinkage,
        "description": "Multi-tier compound shrinkage inflation across in-office, unplanned out-office, and planned out-office tiers.",
        "category": "shrinkage",
    },
    "calculate_base_fte": {
        "function": calculate_base_fte,
        "description": "Calculate base un-inflated FTE from workload minutes and interval duration.",
        "category": "staffing",
    },
    "fte_with_shrinkage": {
        "function": calculate_fte_with_shrinkage,
        "description": "Calculate adjusted FTE from workload, AHT, interval, and shrinkage rate.",
        "category": "staffing",
    },
    "headcount_to_fte": {
        "function": headcount_to_fte,
        "description": "Convert physical agent headcount to full-time equivalents (FTE).",
        "category": "staffing",
    },
    "coverage_rate": {
        "function": calculate_coverage_rate,
        "description": "Calculate capacity requirement coverage rate.",
        "category": "staffing",
    },
    "calculate_effective_aht": {
        "function": calculate_effective_aht,
        "description": "Calculate single AHT and concurrency-adjusted effective AHT.",
        "category": "workload",
    },
    "calculate_traffic_intensity": {
        "function": calculate_traffic_intensity,
        "description": "Calculate traffic intensity in Erlangs (u).",
        "category": "workload",
    },
    "calculate_workload": {
        "function": calculate_workload,
        "description": "Calculate handled volume, effective AHT, workload hours, and Erlangs.",
        "category": "workload",
    },
    "calculate_occupancy": {
        "function": calculate_occupancy,
        "description": "Calculate agent occupancy and availability from transaction and production hours.",
        "category": "occupancy",
    },
    "calculate_availability": {
        "function": calculate_availability,
        "description": "Calculate availability rate and derived occupancy from available and production hours.",
        "category": "occupancy",
    },
    "calculate_required_production_hours": {
        "function": calculate_required_production_hours,
        "description": "Calculate required production hours from transaction hours and target occupancy.",
        "category": "occupancy",
    },
    "calculate_utilization": {
        "function": calculate_utilization,
        "description": "Calculate agent utilization (Production Hours / Present Hours excl. NHT).",
        "category": "occupancy",
    },
    "calculate_erlang_c_metrics": {
        "function": calculate_erlang_c_metrics,
        "description": "Compute Erlang C probability of wait, service level, ASA, and occupancy for given agents.",
        "category": "erlang_c",
    },
    "erlang_c_staffing": {
        "function": calculate_erlang_c_staffing,
        "description": "Determine minimum agents to satisfy target Service Level and max occupancy.",
        "category": "erlang_c",
    },
    "calculate_adherence": {
        "function": calculate_adherence,
        "description": "Calculate schedule adherence percentage (temporal state alignment).",
        "category": "adherence",
    },
    "calculate_conformance": {
        "function": calculate_conformance,
        "description": "Calculate schedule conformance percentage (total hours volume delivered).",
        "category": "adherence",
    },
    "calculate_scheduling_efficiency": {
        "function": calculate_scheduling_efficiency,
        "description": "Calculate scheduling efficiency percentage within tolerance band and over/under hours.",
        "category": "scheduling",
    },
    "calculate_hourly_waterfall_forward": {
        "function": calculate_hourly_waterfall_forward,
        "description": "A through O master hourly breakdown waterfall from Offered Volume down to Gross Scheduled FTE.",
        "category": "waterfall",
    },
    "calculate_hourly_waterfall_reverse": {
        "function": calculate_hourly_waterfall_reverse,
        "description": "Reverse capacity waterfall from Gross Scheduled Hours down to capable handled and offered volume.",
        "category": "waterfall",
    },
    "calculate_direct_cost_pph": {
        "function": calculate_direct_cost_pph,
        "description": "Calculate direct cost per paid present hour (PPH, excl. NHT).",
        "category": "finance",
    },
    "calculate_estimated_gross_margin": {
        "function": calculate_estimated_gross_margin,
        "description": "Calculate gross margin amount and percentage from revenue and direct costs.",
        "category": "finance",
    },
    "calculate_gross_margin_sensitivity": {
        "function": calculate_gross_margin_sensitivity,
        "description": "Model gross margin expansion resulting from AHT and shrinkage reduction.",
        "category": "finance",
    },
}


def execute_calculation(calculator_key: str, **kwargs: Any) -> CalculationResult:
    """Execute a registered deterministic calculation by key with kwargs."""
    key = calculator_key.strip().casefold()
    if key not in REGISTRY:
        raise CalculationError(f"Unknown or unsupported calculator: {calculator_key}")
    calc_func: Callable[..., CalculationResult] = REGISTRY[key]["function"]
    try:
        return calc_func(**kwargs)
    except TypeError as exc:
        raise CalculationValidationError(f"Invalid or missing arguments for calculator '{calculator_key}': {exc}") from exc


__all__ = [
    "CalculationError",
    "CalculationValidationError",
    "CalculationStatus",
    "CalculationResult",
    "REGISTRY",
    "execute_calculation",
    "clean_decimal",
    "clean_positive_decimal",
    "clean_non_negative_decimal",
    "clean_ratio",
    "format_decimal",
    "seconds_to_hours",
    "hours_to_seconds",
    "minutes_to_hours",
    "hours_to_minutes",
    "seconds_to_minutes",
    "minutes_to_seconds",
    "calculate_shrinkage_rate",
    "calculate_shrinkage_hours",
    "apply_shrinkage",
    "calculate_multi_tier_shrinkage",
    "calculate_base_fte",
    "calculate_fte_with_shrinkage",
    "headcount_to_fte",
    "calculate_coverage_rate",
    "calculate_effective_aht",
    "calculate_traffic_intensity",
    "calculate_workload",
    "calculate_occupancy",
    "calculate_availability",
    "calculate_required_production_hours",
    "calculate_utilization",
    "erlang_c_probability",
    "erlang_c_service_level",
    "erlang_c_asa",
    "calculate_erlang_c_metrics",
    "calculate_erlang_c_staffing",
    "calculate_adherence",
    "calculate_conformance",
    "calculate_scheduling_efficiency",
    "calculate_hourly_waterfall_forward",
    "calculate_hourly_waterfall_reverse",
    "calculate_direct_cost_pph",
    "calculate_estimated_gross_margin",
    "calculate_gross_margin_sensitivity",
]
