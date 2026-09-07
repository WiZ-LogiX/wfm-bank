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


def calculate_shrinkage_rate(
    shrinkage_hours: Any,
    base_hours: Any,
    category: str = "COMBINED",
) -> CalculationResult:
    """
    Calculate the shrinkage rate from shrinkage hours and base hours.
    
    Formula: Shrinkage Rate = Shrinkage Hours / Base Hours
    """
    s_hours = clean_non_negative_decimal(shrinkage_hours, "shrinkage_hours")
    b_hours = clean_positive_decimal(base_hours, "base_hours")

    if s_hours > b_hours:
        raise CalculationValidationError(
            f"shrinkage_hours ({s_hours}) cannot exceed base_hours ({b_hours})"
        )

    rate = s_hours / b_hours
    percentage = rate * Decimal("100")

    steps = [
        f"1. Identify shrinkage hours = {format_decimal(s_hours)} and base hours = {format_decimal(b_hours)}.",
        f"2. Compute shrinkage rate = {format_decimal(s_hours)} ÷ {format_decimal(b_hours)} = {format_decimal(rate)}.",
        f"3. Convert to percentage: {format_decimal(rate)} × 100% = {format_decimal(percentage)}%.",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="calculate_shrinkage_rate",
        formula="Shrinkage Rate = Shrinkage Hours / Base Hours",
        result=rate,
        result_unit="ratio",
        inputs={"shrinkage_hours": shrinkage_hours, "base_hours": base_hours, "category": category},
        normalized_inputs={"shrinkage_hours": s_hours, "base_hours": b_hours, "category": category},
        outputs={
            "shrinkage_rate": rate,
            "shrinkage_percentage": f"{format_decimal(percentage)}%",
            "category": category,
        },
        calculation_steps=steps,
        assumptions=[
            "Base hours represent the full higher-tier time pool containing shrinkage hours.",
            "Shrinkage hours and base hours are measured over identical time horizons.",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §2.2",
            "WFM CoE Reference: hourly-breakdown-model.md (Lines 47-49)",
        ],
    )


def calculate_shrinkage_hours(
    net_hours: Any,
    shrinkage_rate: Any,
) -> CalculationResult:
    """
    Calculate the required shrinkage hours to add to net production hours given a shrinkage rate.
    
    Formula: Shrinkage Hours = Net Hours * (Shrinkage Rate / (1 - Shrinkage Rate))
    """
    n_hours = clean_non_negative_decimal(net_hours, "net_hours")
    rate = clean_ratio(shrinkage_rate, "shrinkage_rate", allow_zero=True, allow_one=False)

    multiplier = rate / (Decimal("1") - rate)
    shrinkage_hours = n_hours * multiplier
    gross_hours = n_hours + shrinkage_hours

    steps = [
        f"1. Net hours = {format_decimal(n_hours)}, Shrinkage rate = {format_decimal(rate)}.",
        f"2. Retention factor (1 - S) = 1 - {format_decimal(rate)} = {format_decimal(Decimal('1') - rate)}.",
        f"3. Shrinkage multiplier = {format_decimal(rate)} ÷ {format_decimal(Decimal('1') - rate)} = {format_decimal(multiplier)}.",
        f"4. Required shrinkage hours = {format_decimal(n_hours)} × {format_decimal(multiplier)} = {format_decimal(shrinkage_hours)}.",
        f"5. Total gross hours = {format_decimal(n_hours)} + {format_decimal(shrinkage_hours)} = {format_decimal(gross_hours)}.",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="calculate_shrinkage_hours",
        formula="Shrinkage Hours = Net Hours × (S / (1 - S))",
        result=shrinkage_hours,
        result_unit="hours",
        inputs={"net_hours": net_hours, "shrinkage_rate": shrinkage_rate},
        normalized_inputs={"net_hours": n_hours, "shrinkage_rate": rate},
        outputs={
            "shrinkage_hours": shrinkage_hours,
            "gross_hours": gross_hours,
            "net_hours": n_hours,
            "retention_factor": Decimal("1") - rate,
        },
        calculation_steps=steps,
        assumptions=[
            "Shrinkage rate S applies to Gross Hours: Net = Gross * (1 - S).",
            "Shrinkage rate must be strictly less than 1.0 (100%).",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §2.2",
            "WFM CoE Reference: capacity-planning.md (Lines 78-87)",
        ],
    )


def apply_shrinkage(
    net_value: Any,
    shrinkage_rate: Any,
    unit: str = "FTE",
) -> CalculationResult:
    """
    Inflate net staffing/hours to gross staffing/hours using the standard net-to-gross formula.
    
    Formula: Gross = Net / (1 - S)
    """
    net = clean_non_negative_decimal(net_value, "net_value")
    rate = clean_ratio(shrinkage_rate, "shrinkage_rate", allow_zero=True, allow_one=False)

    retention = Decimal("1") - rate
    gross = net / retention
    shrinkage_amount = gross - net

    steps = [
        f"1. Net {unit} = {format_decimal(net)}, Shrinkage rate S = {format_decimal(rate)}.",
        f"2. Retention factor (1 - S) = 1 - {format_decimal(rate)} = {format_decimal(retention)}.",
        f"3. Gross {unit} = {format_decimal(net)} ÷ {format_decimal(retention)} = {format_decimal(gross)}.",
        f"4. Additional {unit} required for shrinkage = {format_decimal(gross)} - {format_decimal(net)} = {format_decimal(shrinkage_amount)}.",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="apply_shrinkage",
        formula="Gross = Net / (1 - S)",
        result=gross,
        result_unit=unit,
        inputs={"net_value": net_value, "shrinkage_rate": shrinkage_rate, "unit": unit},
        normalized_inputs={"net_value": net, "shrinkage_rate": rate, "unit": unit},
        outputs={
            "gross": gross,
            "net": net,
            "shrinkage_amount": shrinkage_amount,
            "shrinkage_rate": rate,
            "retention_factor": retention,
        },
        calculation_steps=steps,
        assumptions=[
            "Net-to-gross inflation uses division by (1 - S), not multiplication by (1 + S).",
            "Shrinkage cannot be 100% or greater.",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §2.2, §3.2",
            "WFM CoE Reference: hourly-breakdown-model.md (Lines 58-64)",
        ],
    )


def calculate_multi_tier_shrinkage(
    net_value: Any,
    in_office_rate: Any,
    unplanned_out_rate: Any,
    planned_out_rate: Any,
    unit: str = "FTE",
) -> CalculationResult:
    """
    Calculate gross staffing across the complete multi-tier shrinkage waterfall:
    - Tier 1: In-office shrinkage (breaks, coaching, 1-on-1s)
    - Tier 2: Unplanned out-office shrinkage (sick, emergency absence)
    - Tier 3: Planned out-office shrinkage (vacation, holidays)
    
    Formula: Gross = Net / ((1 - S_in) * (1 - S_unplanned) * (1 - S_planned))
    Effective Multiplicative Shrinkage = 1 - ((1 - S_in) * (1 - S_unplanned) * (1 - S_planned))
    """
    net = clean_non_negative_decimal(net_value, "net_value")
    s_in = clean_ratio(in_office_rate, "in_office_rate", allow_zero=True, allow_one=False)
    s_unp = clean_ratio(unplanned_out_rate, "unplanned_out_rate", allow_zero=True, allow_one=False)
    s_pln = clean_ratio(planned_out_rate, "planned_out_rate", allow_zero=True, allow_one=False)

    ret_in = Decimal("1") - s_in
    ret_unp = Decimal("1") - s_unp
    ret_pln = Decimal("1") - s_pln

    # Multiplicative retention factor
    combined_retention = ret_in * ret_unp * ret_pln
    if combined_retention <= Decimal("0"):
        raise CalculationValidationError("Combined retention factor must be greater than 0")

    effective_shrinkage_rate = Decimal("1") - combined_retention
    gross = net / combined_retention

    # Waterfall tiers
    present_value = net / ret_in
    scheduled_net_value = present_value / ret_unp
    scheduled_gross_value = scheduled_net_value / ret_pln

    in_office_amount = present_value - net
    unplanned_amount = scheduled_net_value - present_value
    planned_amount = scheduled_gross_value - scheduled_net_value
    total_shrinkage_amount = scheduled_gross_value - net

    additive_sum = s_in + s_unp + s_pln

    steps = [
        f"1. Net {unit} (Production) = {format_decimal(net)}.",
        f"2. Tier 1 (In-Office): S_in = {format_decimal(s_in * 100)}%. Retention = {format_decimal(ret_in)}. Present = {format_decimal(net)} ÷ {format_decimal(ret_in)} = {format_decimal(present_value)}.",
        f"3. Tier 2 (Unplanned Out-Office): S_unp = {format_decimal(s_unp * 100)}%. Retention = {format_decimal(ret_unp)}. Scheduled Net = {format_decimal(present_value)} ÷ {format_decimal(ret_unp)} = {format_decimal(scheduled_net_value)}.",
        f"4. Tier 3 (Planned Out-Office): S_pln = {format_decimal(s_pln * 100)}%. Retention = {format_decimal(ret_pln)}. Scheduled Gross = {format_decimal(scheduled_net_value)} ÷ {format_decimal(ret_pln)} = {format_decimal(scheduled_gross_value)}.",
        f"5. Combined retention factor = {format_decimal(ret_in)} × {format_decimal(ret_unp)} × {format_decimal(ret_pln)} = {format_decimal(combined_retention)}.",
        f"6. Effective compound shrinkage rate = 1 - {format_decimal(combined_retention)} = {format_decimal(effective_shrinkage_rate)} ({format_decimal(effective_shrinkage_rate * 100)}%).",
        f"   (Note: Naive additive shrinkage sum is {format_decimal(additive_sum * 100)}%; true compound rate is {format_decimal(effective_shrinkage_rate * 100)}% due to base escalation).",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="calculate_multi_tier_shrinkage",
        formula="Gross = Net / ((1 - S_in) * (1 - S_unplanned) * (1 - S_planned))",
        result=scheduled_gross_value,
        result_unit=unit,
        inputs={
            "net_value": net_value,
            "in_office_rate": in_office_rate,
            "unplanned_out_rate": unplanned_out_rate,
            "planned_out_rate": planned_out_rate,
            "unit": unit,
        },
        normalized_inputs={
            "net_value": net,
            "in_office_rate": s_in,
            "unplanned_out_rate": s_unp,
            "planned_out_rate": s_pln,
            "unit": unit,
        },
        outputs={
            "production_net": net,
            "in_office_amount": in_office_amount,
            "present": present_value,
            "unplanned_out_amount": unplanned_amount,
            "scheduled_net": scheduled_net_value,
            "planned_out_amount": planned_amount,
            "scheduled_gross": scheduled_gross_value,
            "total_shrinkage_amount": total_shrinkage_amount,
            "effective_shrinkage_rate": effective_shrinkage_rate,
            "effective_shrinkage_percentage": f"{format_decimal(effective_shrinkage_rate * Decimal('100'))}%",
            "combined_retention_factor": combined_retention,
        },
        calculation_steps=steps,
        assumptions=[
            "Shrinkage tiers compound successively across the A-O hourly breakdown waterfall.",
            "In-office shrinkage applies to Present Hours (excl. NHT).",
            "Unplanned out-office shrinkage applies to Scheduled Hours Net.",
            "Planned out-office shrinkage applies to Scheduled Hours Gross.",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §2.2, §3.2",
            "WFM CoE Reference: hourly-breakdown-model.md (Lines 58-64)",
            "WFM CoE Reference: capacity-planning.md (Lines 78-87)",
        ],
    )
