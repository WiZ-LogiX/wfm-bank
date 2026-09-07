from __future__ import annotations

from decimal import Decimal
from typing import Any

from .models import CalculationResult, CalculationStatus, CalculationValidationError
from .units import (
    clean_non_negative_decimal,
    clean_positive_decimal,
    format_decimal,
)


def calculate_adherence(
    adherent_minutes: Any,
    scheduled_minutes: Any,
) -> CalculationResult:
    """
    Calculate Schedule Adherence rate and percentage.
    
    Formula: Adherence % = (Adherent Minutes in Scheduled Activity / Total Scheduled Minutes) * 100%
    
    Adherence strictly measures temporal alignment: doing the right planned activity at the right scheduled time.
    """
    adh_min = clean_non_negative_decimal(adherent_minutes, "adherent_minutes")
    sch_min = clean_positive_decimal(scheduled_minutes, "scheduled_minutes")

    if adh_min > sch_min:
        raise CalculationValidationError(
            f"adherent_minutes ({adh_min}) cannot exceed scheduled_minutes ({sch_min})"
        )

    rate = adh_min / sch_min
    pct = rate * Decimal("100")
    non_adherent_min = sch_min - adh_min

    steps = [
        f"1. Adherent time in scheduled state = {format_decimal(adh_min)} minutes.",
        f"2. Total scheduled duration = {format_decimal(sch_min)} minutes.",
        f"3. Adherence rate = {format_decimal(adh_min)} ÷ {format_decimal(sch_min)} = {format_decimal(rate)}.",
        f"4. Adherence percentage = {format_decimal(rate)} × 100% = {format_decimal(pct)}%.",
        f"5. Non-adherent out-of-state time = {format_decimal(sch_min)} - {format_decimal(adh_min)} = {format_decimal(non_adherent_min)} minutes.",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="calculate_adherence",
        formula="Adherence % = (Adherent Minutes / Scheduled Minutes) × 100%",
        result=pct,
        result_unit="percentage",
        inputs={"adherent_minutes": adherent_minutes, "scheduled_minutes": scheduled_minutes},
        normalized_inputs={"adherent_minutes": adh_min, "scheduled_minutes": sch_min},
        outputs={
            "adherence_percentage": pct,
            "adherence_rate": rate,
            "adherent_minutes": adh_min,
            "scheduled_minutes": sch_min,
            "non_adherent_minutes": non_adherent_min,
        },
        calculation_steps=steps,
        assumptions=[
            "Adherence measures interval-by-interval state match between schedule and real-time state.",
            "Adherent minutes cannot mathematically exceed total scheduled minutes (max 100%).",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §3.4, §4.1",
            "WFM CoE Reference: real-time-management.md (Lines 35-52)",
        ],
    )


def calculate_conformance(
    actual_work_minutes: Any,
    scheduled_work_minutes: Any,
) -> CalculationResult:
    """
    Calculate Schedule Conformance rate and percentage.
    
    Formula: Conformance % = (Total Actual Work Minutes Delivered / Total Scheduled Work Minutes) * 100%
    
    Unlike adherence, conformance measures total duration volume delivered, irrespective of temporal alignment.
    Conformance can exceed 100% if overtime or extended hours are worked.
    """
    act_min = clean_non_negative_decimal(actual_work_minutes, "actual_work_minutes")
    sch_min = clean_positive_decimal(scheduled_work_minutes, "scheduled_work_minutes")

    rate = act_min / sch_min
    pct = rate * Decimal("100")
    variance_min = act_min - sch_min

    steps = [
        f"1. Total actual work minutes delivered = {format_decimal(act_min)} minutes.",
        f"2. Total scheduled work minutes = {format_decimal(sch_min)} minutes.",
        f"3. Conformance rate = {format_decimal(act_min)} ÷ {format_decimal(sch_min)} = {format_decimal(rate)}.",
        f"4. Conformance percentage = {format_decimal(rate)} × 100% = {format_decimal(pct)}%.",
        f"5. Variance to schedule = {format_decimal(act_min)} - {format_decimal(sch_min)} = {format_decimal(variance_min)} minutes.",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="calculate_conformance",
        formula="Conformance % = (Actual Work Minutes / Scheduled Work Minutes) × 100%",
        result=pct,
        result_unit="percentage",
        inputs={"actual_work_minutes": actual_work_minutes, "scheduled_work_minutes": scheduled_work_minutes},
        normalized_inputs={"actual_work_minutes": act_min, "scheduled_work_minutes": sch_min},
        outputs={
            "conformance_percentage": pct,
            "conformance_rate": rate,
            "actual_work_minutes": act_min,
            "scheduled_work_minutes": sch_min,
            "variance_minutes": variance_min,
        },
        calculation_steps=steps,
        assumptions=[
            "Conformance measures total work volume delivered regardless of shift start/end alignment.",
            "Conformance values > 100% indicate overtime / excess work hours.",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §3.4, §4.1",
            "WFM CoE Reference: real-time-management.md (Lines 53-68)",
        ],
    )
