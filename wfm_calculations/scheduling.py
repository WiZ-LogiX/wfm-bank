from __future__ import annotations

from decimal import Decimal
from typing import Any, Sequence, Mapping

from .models import CalculationResult, CalculationStatus, CalculationValidationError
from .units import (
    clean_decimal,
    clean_non_negative_decimal,
    clean_positive_decimal,
    clean_ratio,
    format_decimal,
)


def calculate_scheduling_efficiency(
    intervals: Sequence[Mapping[str, Any] | tuple[Any, Any]],
    tolerance_band_low: Any = Decimal("0.85"),
    tolerance_band_high: Any = Decimal("1.15"),
) -> CalculationResult:
    """
    Calculate scheduling efficiency and over/under staffing percentages across planning intervals.
    
    Formula:
      Scheduling Efficiency % = (Intervals within Tolerance Band / Total Intervals) * 100%
      Over % = (Total Over Hours / Total Required Hours) * 100%
      Under % = (Total Under Hours / Total Required Hours) * 100%
    """
    if not intervals:
        raise CalculationValidationError("intervals sequence cannot be empty")

    band_low = clean_ratio(tolerance_band_low, "tolerance_band_low", allow_zero=False, allow_one=True, max_ratio=Decimal("2.0"))
    band_high = clean_ratio(tolerance_band_high, "tolerance_band_high", allow_zero=False, allow_one=False, max_ratio=Decimal("5.0"))

    if band_low >= band_high:
        raise CalculationValidationError(
            f"tolerance_band_low ({band_low}) must be strictly less than tolerance_band_high ({band_high})"
        )

    total_req = Decimal("0")
    total_sch = Decimal("0")
    total_over = Decimal("0")
    total_under = Decimal("0")
    in_band_count = 0
    total_count = len(intervals)

    interval_details: list[dict[str, Any]] = []

    for idx, item in enumerate(intervals):
        if isinstance(item, (tuple, list)):
            if len(item) < 2:
                raise CalculationValidationError(f"interval index {idx} must have (required, scheduled) values")
            raw_req, raw_sch = item[0], item[1]
        elif isinstance(item, Mapping):
            raw_req = item.get("required") if "required" in item else item.get("required_hours")
            raw_sch = item.get("scheduled") if "scheduled" in item else item.get("scheduled_hours")
        else:
            raise CalculationValidationError(f"invalid interval item at index {idx}: {item}")

        req = clean_decimal(raw_req, f"interval {idx} required", allow_negative=False)
        sch = clean_decimal(raw_sch, f"interval {idx} scheduled", allow_negative=False)

        total_req += req
        total_sch += sch

        if req > Decimal("0"):
            cov_ratio = sch / req
        else:
            cov_ratio = Decimal("1.0") if sch == Decimal("0") else Decimal("999.0")

        in_band = band_low <= cov_ratio <= band_high
        if in_band:
            in_band_count += 1

        over = max(Decimal("0"), sch - req)
        under = max(Decimal("0"), req - sch)
        total_over += over
        total_under += under

        interval_details.append({
            "interval_index": idx + 1,
            "required": req,
            "scheduled": sch,
            "coverage_ratio": cov_ratio,
            "in_band": in_band,
            "over": over,
            "under": under,
        })

    if total_req <= Decimal("0"):
        raise CalculationValidationError("Total required hours across all intervals must be greater than 0")

    efficiency_pct = (Decimal(in_band_count) / Decimal(total_count)) * Decimal("100")
    over_pct = (total_over / total_req) * Decimal("100")
    under_pct = (total_under / total_req) * Decimal("100")
    net_variance = total_sch - total_req

    steps = [
        f"1. Evaluated {total_count} intervals. Tolerance band = [{format_decimal(band_low * 100)}%, {format_decimal(band_high * 100)}%].",
        f"2. Intervals within band = {in_band_count} of {total_count}.",
        f"3. Scheduling Efficiency = ({in_band_count} ÷ {total_count}) × 100% = {format_decimal(efficiency_pct)}%.",
        f"4. Total required = {format_decimal(total_req)} hrs, Total scheduled = {format_decimal(total_sch)} hrs (Net variance = {format_decimal(net_variance)} hrs).",
        f"5. Total over-scheduled = {format_decimal(total_over)} hrs ({format_decimal(over_pct)}% of required).",
        f"6. Total under-scheduled = {format_decimal(total_under)} hrs ({format_decimal(under_pct)}% of required).",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="calculate_scheduling_efficiency",
        formula="Efficiency % = (Intervals in Band / Total Intervals) × 100%",
        result=efficiency_pct,
        result_unit="percentage",
        inputs={
            "interval_count": total_count,
            "tolerance_band_low": tolerance_band_low,
            "tolerance_band_high": tolerance_band_high,
        },
        normalized_inputs={
            "interval_count": total_count,
            "tolerance_band_low": band_low,
            "tolerance_band_high": band_high,
        },
        outputs={
            "scheduling_efficiency_percentage": efficiency_pct,
            "intervals_in_band": in_band_count,
            "total_intervals": total_count,
            "total_required_hours": total_req,
            "total_scheduled_hours": total_sch,
            "net_variance_hours": net_variance,
            "total_over_hours": total_over,
            "over_percentage": over_pct,
            "total_under_hours": total_under,
            "under_percentage": under_pct,
            "interval_details": interval_details,
        },
        calculation_steps=steps,
        assumptions=[
            "Standard scheduling tolerance band is 85% to 115% coverage of required interval staffing.",
            "Over-staffing and under-staffing do not cancel out interval-by-interval; both represent scheduling inefficiency.",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §3.3",
            "WFM CoE Reference: scheduling.md (Lines 84-106)",
        ],
    )
