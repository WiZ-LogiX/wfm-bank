from __future__ import annotations

from decimal import Decimal
from typing import Any, Mapping

from .models import CalculationResult, CalculationStatus, CalculationValidationError
from .units import (
    clean_decimal,
    clean_non_negative_decimal,
    clean_positive_decimal,
    clean_ratio,
    format_decimal,
)


def calculate_direct_cost_pph(
    total_direct_costs: Any,
    paid_present_hours: Any,
    currency: str = "USD",
) -> CalculationResult:
    """
    Calculate Direct Cost per Paid Present Hour (PPH, excl. NHT).
    
    Formula: Direct Cost per PPH = Total Direct Costs / Total Paid Present Hours
    """
    costs = clean_non_negative_decimal(total_direct_costs, "total_direct_costs")
    pph = clean_positive_decimal(paid_present_hours, "paid_present_hours")

    cost_per_hour = costs / pph

    steps = [
        f"1. Total direct costs = {format_decimal(costs)} {currency}.",
        f"2. Total paid present hours (PPH) = {format_decimal(pph)} hrs.",
        f"3. Direct cost per PPH = {format_decimal(costs)} ÷ {format_decimal(pph)} = {format_decimal(cost_per_hour)} {currency}/hr.",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="calculate_direct_cost_pph",
        formula="Direct Cost per PPH = Total Direct Costs / Total Paid Present Hours",
        result=cost_per_hour,
        result_unit=f"{currency}/hour",
        inputs={
            "total_direct_costs": total_direct_costs,
            "paid_present_hours": paid_present_hours,
            "currency": currency,
        },
        normalized_inputs={
            "total_direct_costs": costs,
            "paid_present_hours": pph,
            "currency": currency,
        },
        outputs={
            "direct_cost_per_pph": cost_per_hour,
            "total_direct_costs": costs,
            "paid_present_hours": pph,
            "currency": currency,
        },
        calculation_steps=steps,
        assumptions=[
            "PPH represents Paid Present Hours (Line K in the standard waterfall, excl. New Hire Training).",
            "Total direct costs include agent salaries, payroll taxes, allowances, benefits, and direct line supervision.",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §3.7",
            "WFM CoE Reference: optimized-gm.md (Lines 42-65)",
        ],
    )


def calculate_estimated_gross_margin(
    net_revenue: Any,
    direct_costs: Any,
    currency: str = "USD",
) -> CalculationResult:
    """
    Calculate Gross Margin amount and percentage.
    
    Formula:
      Gross Margin Amount = Net Revenue - Total Direct Costs
      Gross Margin % = (Gross Margin Amount / Net Revenue) * 100%
    """
    rev = clean_positive_decimal(net_revenue, "net_revenue")
    cost = clean_non_negative_decimal(direct_costs, "direct_costs")

    gm_amount = rev - cost
    gm_percentage = (gm_amount / rev) * Decimal("100")

    steps = [
        f"1. Net Revenue = {format_decimal(rev)} {currency}.",
        f"2. Direct Costs = {format_decimal(cost)} {currency}.",
        f"3. Gross Margin Amount = {format_decimal(rev)} - {format_decimal(cost)} = {format_decimal(gm_amount)} {currency}.",
        f"4. Gross Margin % = ({format_decimal(gm_amount)} ÷ {format_decimal(rev)}) × 100% = {format_decimal(gm_percentage)}%.",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="calculate_estimated_gross_margin",
        formula="Gross Margin % = ((Net Revenue - Direct Costs) / Net Revenue) × 100%",
        result=gm_percentage,
        result_unit="percentage",
        inputs={"net_revenue": net_revenue, "direct_costs": direct_costs, "currency": currency},
        normalized_inputs={"net_revenue": rev, "direct_costs": cost, "currency": currency},
        outputs={
            "gross_margin_percentage": gm_percentage,
            "gross_margin_amount": gm_amount,
            "net_revenue": rev,
            "direct_costs": cost,
            "currency": currency,
        },
        calculation_steps=steps,
        assumptions=[
            "Direct costs reflect full loaded cost of service delivery agents and direct management.",
            "Net revenue represents client billings net of SLA penalties and pass-through credits.",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §3.7",
            "WFM CoE Reference: optimized-gm.md (Lines 66-89)",
        ],
    )


def calculate_gross_margin_sensitivity(
    baseline_revenue: Any,
    baseline_present_hours: Any,
    direct_cost_per_pph: Any,
    aht_reduction_pct: Any = Decimal("0.0"),
    shrinkage_reduction_pct: Any = Decimal("0.0"),
    currency: str = "USD",
) -> CalculationResult:
    """
    Project the Gross Margin financial impact of operational improvements
    (such as reducing AHT or in-office shrinkage).
    """
    rev = clean_positive_decimal(baseline_revenue, "baseline_revenue")
    base_pph = clean_positive_decimal(baseline_present_hours, "baseline_present_hours")
    cost_pph = clean_positive_decimal(direct_cost_per_pph, "direct_cost_per_pph")

    aht_red = clean_ratio(aht_reduction_pct, "aht_reduction_pct", allow_zero=True, allow_one=False)
    shrink_red = clean_ratio(shrinkage_reduction_pct, "shrinkage_reduction_pct", allow_zero=True, allow_one=False)

    baseline_cost = base_pph * cost_pph
    baseline_gm = rev - baseline_cost
    baseline_gm_pct = (baseline_gm / rev) * Decimal("100")

    # Savings multiplier: (1 - aht_reduction) * (1 - shrinkage_reduction)
    pph_efficiency_factor = (Decimal("1") - aht_red) * (Decimal("1") - shrink_red)
    projected_pph = base_pph * pph_efficiency_factor
    projected_cost = projected_pph * cost_pph
    cost_savings = baseline_cost - projected_cost
    projected_gm = rev - projected_cost
    projected_gm_pct = (projected_gm / rev) * Decimal("100")
    gm_expansion_bps = (projected_gm_pct - baseline_gm_pct) * Decimal("100")

    steps = [
        f"1. Baseline: Revenue = {format_decimal(rev)} {currency}, Present Hours = {format_decimal(base_pph)} hrs @ {format_decimal(cost_pph)} {currency}/hr.",
        f"2. Baseline Direct Cost = {format_decimal(baseline_cost)} {currency}; Baseline GM = {format_decimal(baseline_gm)} {currency} ({format_decimal(baseline_gm_pct)}%).",
        f"3. Improvements: AHT reduction = {format_decimal(aht_red * 100)}%, Shrinkage reduction = {format_decimal(shrink_red * 100)}%.",
        f"4. Projected Present Hours = {format_decimal(projected_pph)} hrs (Saved: {format_decimal(base_pph - projected_pph)} hrs).",
        f"5. Projected Direct Cost = {format_decimal(projected_cost)} {currency} (Direct savings = {format_decimal(cost_savings)} {currency}).",
        f"6. Projected GM = {format_decimal(projected_gm)} {currency} ({format_decimal(projected_gm_pct)}%, expansion of +{format_decimal(gm_expansion_bps, 0)} bps).",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="calculate_gross_margin_sensitivity",
        formula="GM Impact = Delta(PPH) * Cost_per_PPH",
        result=projected_gm_pct,
        result_unit="percentage",
        inputs={
            "baseline_revenue": baseline_revenue,
            "baseline_present_hours": baseline_present_hours,
            "direct_cost_per_pph": direct_cost_per_pph,
            "aht_reduction_pct": aht_reduction_pct,
            "shrinkage_reduction_pct": shrinkage_reduction_pct,
            "currency": currency,
        },
        normalized_inputs={
            "baseline_revenue": rev,
            "baseline_present_hours": base_pph,
            "direct_cost_per_pph": cost_pph,
            "aht_reduction_pct": aht_red,
            "shrinkage_reduction_pct": shrink_red,
            "currency": currency,
        },
        outputs={
            "baseline_gross_margin_amount": baseline_gm,
            "baseline_gross_margin_percentage": baseline_gm_pct,
            "projected_gross_margin_amount": projected_gm,
            "projected_gross_margin_percentage": projected_gm_pct,
            "cost_savings": cost_savings,
            "hours_saved": base_pph - projected_pph,
            "gm_expansion_basis_points": gm_expansion_bps,
            "currency": currency,
        },
        calculation_steps=steps,
        assumptions=[
            "Direct cost per PPH remains constant as volume scales down.",
            "Client billing rate and contract terms remain unchanged (revenue fixed or decoupled).",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §3.7",
            "WFM CoE Reference: optimized-gm.md (Lines 90-125)",
        ],
    )
