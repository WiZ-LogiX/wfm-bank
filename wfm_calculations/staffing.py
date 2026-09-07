from __future__ import annotations

from decimal import Decimal
from typing import Any

from .models import CalculationResult, CalculationStatus, CalculationValidationError
from .units import (
    clean_non_negative_decimal,
    clean_positive_decimal,
    clean_ratio,
    format_decimal,
)


def calculate_base_fte(
    workload_minutes: Any,
    interval_minutes: Any,
) -> CalculationResult:
    """
    Calculate base (un-inflated) FTE required to handle a given workload within a planning interval.
    
    Formula: Base FTE = Workload Minutes / Interval Minutes
    """
    w_min = clean_non_negative_decimal(workload_minutes, "workload_minutes")
    int_min = clean_positive_decimal(interval_minutes, "interval_minutes")

    base_fte = w_min / int_min

    steps = [
        f"1. Workload minutes = {format_decimal(w_min)}.",
        f"2. Interval duration = {format_decimal(int_min)} minutes.",
        f"3. Base FTE = {format_decimal(w_min)} ÷ {format_decimal(int_min)} = {format_decimal(base_fte)}.",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="calculate_base_fte",
        formula="Base FTE = Workload Minutes / Interval Minutes",
        result=base_fte,
        result_unit="FTE",
        inputs={"workload_minutes": workload_minutes, "interval_minutes": interval_minutes},
        normalized_inputs={"workload_minutes": w_min, "interval_minutes": int_min},
        outputs={"base_fte": base_fte, "workload_minutes": w_min, "interval_minutes": int_min},
        calculation_steps=steps,
        assumptions=[
            "Base FTE assumes 100% agent productive occupancy and zero shrinkage.",
            "Workload minutes is evenly distributed across the interval.",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §2.2",
            "WFM CoE Reference: capacity-planning.md (Lines 22-35)",
        ],
    )


def calculate_fte_with_shrinkage(
    workload: Any,
    aht_minutes: Any,
    interval_minutes: Any,
    shrinkage_rate: Any,
) -> CalculationResult:
    """
    Calculate required gross FTE from workload, AHT, interval duration, and shrinkage rate.
    
    Formula:
      Workload Minutes = Workload * AHT Minutes
      Base FTE = Workload Minutes / Interval Minutes
      Adjusted FTE = Base FTE / (1 - Shrinkage Rate)
    """
    wl = clean_non_negative_decimal(workload, "workload")
    aht = clean_positive_decimal(aht_minutes, "aht_minutes")
    int_min = clean_positive_decimal(interval_minutes, "interval_minutes")
    s_rate = clean_ratio(shrinkage_rate, "shrinkage_rate", allow_zero=True, allow_one=False)

    workload_minutes = wl * aht
    base_fte = workload_minutes / int_min
    adjusted_fte = base_fte / (Decimal("1") - s_rate)
    shrinkage_fte = adjusted_fte - base_fte

    steps = [
        f"Workload minutes = {format_decimal(wl)} × {format_decimal(aht)} = {format_decimal(workload_minutes)}",
        f"Base FTE = {format_decimal(workload_minutes)} ÷ {format_decimal(int_min)} = {format_decimal(base_fte)}",
        f"Adjusted FTE = {format_decimal(base_fte)} ÷ (1 − {format_decimal(s_rate)}) = {format_decimal(adjusted_fte)}",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="fte_with_shrinkage",
        formula="Adjusted FTE = (Workload × AHT) / (Interval × (1 - Shrinkage Rate))",
        result=adjusted_fte,
        result_unit="FTE",
        inputs={
            "workload": workload,
            "aht_minutes": aht_minutes,
            "interval_minutes": interval_minutes,
            "shrinkage_rate": shrinkage_rate,
        },
        normalized_inputs={
            "workload": wl,
            "aht_minutes": aht,
            "interval_minutes": int_min,
            "shrinkage_rate": s_rate,
        },
        outputs={
            "workload_minutes": workload_minutes,
            "base_fte": base_fte,
            "adjusted_fte": adjusted_fte,
            "shrinkage_fte": shrinkage_fte,
            "shrinkage_rate": s_rate,
        },
        calculation_steps=steps,
        assumptions=[
            "Linear net-to-gross staffing model.",
            "Workload represents handled or offered volume with negligible abandonment unless pre-deducted.",
            "Shrinkage rate is between 0.0 and 1.0 (exclusive).",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §2.2, §3.2",
            "WFM CoE Reference: capacity-planning.md (Lines 22-45)",
        ],
    )


def headcount_to_fte(
    headcount: Any,
    contract_hours_per_week: Any = Decimal("40.0"),
    standard_fte_weekly_hours: Any = Decimal("40.0"),
) -> CalculationResult:
    """
    Convert physical agent headcount to Full-Time Equivalents (FTE).
    
    Formula: FTE = Headcount * (Contract Hours per Week / Standard Weekly Hours)
    """
    hc = clean_non_negative_decimal(headcount, "headcount")
    c_hours = clean_positive_decimal(contract_hours_per_week, "contract_hours_per_week")
    std_hours = clean_positive_decimal(standard_fte_weekly_hours, "standard_fte_weekly_hours")

    factor = c_hours / std_hours
    fte = hc * factor

    steps = [
        f"1. Headcount = {format_decimal(hc)} agents.",
        f"2. Contract hours per week = {format_decimal(c_hours)} hrs; Standard full-time hours = {format_decimal(std_hours)} hrs.",
        f"3. FTE factor = {format_decimal(c_hours)} ÷ {format_decimal(std_hours)} = {format_decimal(factor)}.",
        f"4. Total FTE = {format_decimal(hc)} × {format_decimal(factor)} = {format_decimal(fte)} FTE.",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="headcount_to_fte",
        formula="FTE = Headcount × (Contract Weekly Hours / Standard Weekly Hours)",
        result=fte,
        result_unit="FTE",
        inputs={
            "headcount": headcount,
            "contract_hours_per_week": contract_hours_per_week,
            "standard_fte_weekly_hours": standard_fte_weekly_hours,
        },
        normalized_inputs={
            "headcount": hc,
            "contract_hours_per_week": c_hours,
            "standard_fte_weekly_hours": std_hours,
        },
        outputs={
            "fte": fte,
            "headcount": hc,
            "fte_factor": factor,
        },
        calculation_steps=steps,
        assumptions=[
            "All agents in this headcount cohort share identical contract weekly hours.",
            "Standard full-time baseline is typically 40 hours/week (or 35-48 hours/week per regional labor contract).",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §2.2",
            "WFM CoE Reference: capacity-planning.md (Lines 48-62)",
        ],
    )


def calculate_coverage_rate(
    capacity: Any,
    requirement: Any,
    unit: str = "FTE",
) -> CalculationResult:
    """
    Calculate requirement coverage rate: Capacity / Requirement.
    
    Formula: Coverage Rate = Capacity / Requirement
    """
    cap = clean_non_negative_decimal(capacity, "capacity")
    req = clean_positive_decimal(requirement, "requirement")

    rate = cap / req
    pct = rate * Decimal("100")
    variance = cap - req

    if rate < Decimal("0.98"):
        status_eval = "UNDER_STAFFED"
    elif rate > Decimal("1.02"):
        status_eval = "OVER_STAFFED"
    else:
        status_eval = "BALANCED"

    steps = [
        f"Coverage rate = {format_decimal(cap)} ÷ {format_decimal(req)} = {format_decimal(rate)}",
        f"Variance = {format_decimal(cap)} - {format_decimal(req)} = {format_decimal(variance)} {unit} ({format_decimal(pct)}% coverage).",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="coverage_rate",
        formula="Coverage Rate = Capacity / Requirement",
        result=rate,
        result_unit="rate",
        inputs={"capacity": capacity, "requirement": requirement, "unit": unit},
        normalized_inputs={"capacity": cap, "requirement": req, "unit": unit},
        outputs={
            "coverage_rate": rate,
            "coverage_percentage": f"{format_decimal(pct)}%",
            "variance": variance,
            "status": status_eval,
            "capacity": cap,
            "requirement": req,
        },
        calculation_steps=steps,
        assumptions=[
            "Capacity and Requirement must be evaluated at the identical waterfall tier (e.g. Scheduled Gross vs. Required Gross, or Production vs. Required Production).",
            "Balanced coverage is typically defined within 98%–102% of requirement.",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §2.2, §3.3",
            "WFM CoE Reference: capacity-planning.md (Lines 108-124)",
        ],
    )
