from __future__ import annotations

from decimal import Decimal
from typing import Any

from .models import CalculationResult, CalculationStatus, CalculationValidationError
from .units import (
    clean_decimal,
    clean_non_negative_decimal,
    clean_positive_decimal,
    clean_ratio,
    format_decimal,
)


def calculate_hourly_waterfall_forward(
    offered_volume: Any,
    aht_seconds: Any,
    abandonment_rate: Any = Decimal("0.0"),
    concurrency: Any = Decimal("1.0"),
    occupancy_rate: Any = Decimal("0.85"),
    in_office_shrinkage: Any = Decimal("0.10"),
    unplanned_out_shrinkage: Any = Decimal("0.05"),
    planned_out_shrinkage: Any = Decimal("0.10"),
    weekly_fte_hours: Any = Decimal("40.0"),
) -> CalculationResult:
    """
    Calculate the complete forward master hourly breakdown waterfall (Lines A through O)
    from customer contact demand down to gross scheduled staffing hours and FTE.
    
    References:
      Global WFM Standards Procedure v24.0.0 §2.2
      WFM CoE Reference: hourly-breakdown-model.md
    """
    a_offered = clean_non_negative_decimal(offered_volume, "offered_volume")
    d_aht = clean_positive_decimal(aht_seconds, "aht_seconds")
    abn_rate = clean_ratio(abandonment_rate, "abandonment_rate", allow_zero=True, allow_one=True)
    e_conc = clean_positive_decimal(concurrency, "concurrency")
    if e_conc < Decimal("1.0"):
        raise CalculationValidationError("concurrency cannot be less than 1.0")

    occ = clean_ratio(occupancy_rate, "occupancy_rate", allow_zero=False, allow_one=True)
    s_in = clean_ratio(in_office_shrinkage, "in_office_shrinkage", allow_zero=True, allow_one=False)
    s_unp = clean_ratio(unplanned_out_shrinkage, "unplanned_out_shrinkage", allow_zero=True, allow_one=False)
    s_pln = clean_ratio(planned_out_shrinkage, "planned_out_shrinkage", allow_zero=True, allow_one=False)
    fte_hrs = clean_positive_decimal(weekly_fte_hours, "weekly_fte_hours")

    # Line B: Abandoned Volume
    b_abandoned = a_offered * abn_rate
    # Line C: Handled Volume
    c_handled = a_offered - b_abandoned

    # Line F: Effective AHT
    f_eff_aht = d_aht / e_conc

    # Line G: Transaction Hours
    g_tx_hours = (c_handled * f_eff_aht) / Decimal("3600")

    # Line I: Production Hours
    i_prod_hours = g_tx_hours / occ
    # Line H: Available Hours
    h_avail_hours = i_prod_hours - g_tx_hours

    # Line K: Present Hours (excl. NHT)
    k_present_hours = i_prod_hours / (Decimal("1") - s_in)
    # Line J: In-Office Shrinkage Hours
    j_in_shrink_hours = k_present_hours - i_prod_hours

    # Line M: Scheduled Hours Net
    m_sch_net_hours = k_present_hours / (Decimal("1") - s_unp)
    # Line L: Unplanned Out-Office Shrinkage Hours
    l_unp_shrink_hours = m_sch_net_hours - k_present_hours

    # Line O: Scheduled Hours Gross
    o_sch_gross_hours = m_sch_net_hours / (Decimal("1") - s_pln)
    # Line N: Planned Out-Office Shrinkage Hours
    n_pln_shrink_hours = o_sch_gross_hours - m_sch_net_hours

    # Summary metrics
    utilization_rate = i_prod_hours / k_present_hours
    total_shrinkage_hours = o_sch_gross_hours - i_prod_hours
    effective_shrinkage_rate = total_shrinkage_hours / o_sch_gross_hours if o_sch_gross_hours > 0 else Decimal("0")

    # FTE conversions
    fte_transaction = g_tx_hours / fte_hrs
    fte_production = i_prod_hours / fte_hrs
    fte_present = k_present_hours / fte_hrs
    fte_scheduled_net = m_sch_net_hours / fte_hrs
    fte_scheduled_gross = o_sch_gross_hours / fte_hrs

    steps = [
        f"Line A: Offered Volume = {format_decimal(a_offered)} contacts.",
        f"Line B: Abandoned Volume = {format_decimal(a_offered)} × {format_decimal(abn_rate * 100)}% = {format_decimal(b_abandoned)} contacts.",
        f"Line C: Handled Volume = {format_decimal(a_offered)} - {format_decimal(b_abandoned)} = {format_decimal(c_handled)} contacts.",
        f"Line D: Single AHT = {format_decimal(d_aht)} seconds.",
        f"Line E: Concurrency = {format_decimal(e_conc)}.",
        f"Line F: Effective AHT = {format_decimal(d_aht)} ÷ {format_decimal(e_conc)} = {format_decimal(f_eff_aht)} seconds.",
        f"Line G: Transaction Hours = ({format_decimal(c_handled)} × {format_decimal(f_eff_aht)}) ÷ 3600 = {format_decimal(g_tx_hours)} hrs ({format_decimal(fte_transaction)} FTE).",
        f"Line I: Production Hours = {format_decimal(g_tx_hours)} ÷ {format_decimal(occ)} = {format_decimal(i_prod_hours)} hrs ({format_decimal(fte_production)} FTE).",
        f"Line H: Available Hours = {format_decimal(i_prod_hours)} - {format_decimal(g_tx_hours)} = {format_decimal(h_avail_hours)} hrs.",
        f"Line K: Present Hours = {format_decimal(i_prod_hours)} ÷ (1 - {format_decimal(s_in)}) = {format_decimal(k_present_hours)} hrs ({format_decimal(fte_present)} FTE).",
        f"Line J: In-Office Shrinkage = {format_decimal(k_present_hours)} - {format_decimal(i_prod_hours)} = {format_decimal(j_in_shrink_hours)} hrs.",
        f"Line M: Scheduled Hours Net = {format_decimal(k_present_hours)} ÷ (1 - {format_decimal(s_unp)}) = {format_decimal(m_sch_net_hours)} hrs ({format_decimal(fte_scheduled_net)} FTE).",
        f"Line L: Unplanned Out-Office Shrinkage = {format_decimal(m_sch_net_hours)} - {format_decimal(k_present_hours)} = {format_decimal(l_unp_shrink_hours)} hrs.",
        f"Line O: Scheduled Hours Gross = {format_decimal(m_sch_net_hours)} ÷ (1 - {format_decimal(s_pln)}) = {format_decimal(o_sch_gross_hours)} hrs ({format_decimal(fte_scheduled_gross)} FTE).",
        f"Line N: Planned Out-Office Shrinkage = {format_decimal(o_sch_gross_hours)} - {format_decimal(m_sch_net_hours)} = {format_decimal(n_pln_shrink_hours)} hrs.",
        f"Summary: Effective Compound Shrinkage = {format_decimal(effective_shrinkage_rate * 100)}%; Utilization = {format_decimal(utilization_rate * 100)}%.",
    ]

    waterfall_lines = {
        "A_offered_volume": a_offered,
        "B_abandoned_volume": b_abandoned,
        "C_handled_volume": c_handled,
        "D_single_aht_seconds": d_aht,
        "E_concurrency": e_conc,
        "F_effective_aht_seconds": f_eff_aht,
        "G_transaction_hours": g_tx_hours,
        "H_available_hours": h_avail_hours,
        "I_production_hours": i_prod_hours,
        "J_in_office_shrinkage_hours": j_in_shrink_hours,
        "K_present_hours": k_present_hours,
        "L_unplanned_out_shrinkage_hours": l_unp_shrink_hours,
        "M_scheduled_hours_net": m_sch_net_hours,
        "N_planned_out_shrinkage_hours": n_pln_shrink_hours,
        "O_scheduled_hours_gross": o_sch_gross_hours,
    }

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="calculate_hourly_waterfall_forward",
        formula="A through O Master Hourly Breakdown Chain",
        result=o_sch_gross_hours,
        result_unit="hours",
        inputs={
            "offered_volume": offered_volume,
            "aht_seconds": aht_seconds,
            "abandonment_rate": abandonment_rate,
            "concurrency": concurrency,
            "occupancy_rate": occupancy_rate,
            "in_office_shrinkage": in_office_shrinkage,
            "unplanned_out_shrinkage": unplanned_out_shrinkage,
            "planned_out_shrinkage": planned_out_shrinkage,
            "weekly_fte_hours": weekly_fte_hours,
        },
        normalized_inputs={
            "offered_volume": a_offered,
            "aht_seconds": d_aht,
            "abandonment_rate": abn_rate,
            "concurrency": e_conc,
            "occupancy_rate": occ,
            "in_office_shrinkage": s_in,
            "unplanned_out_shrinkage": s_unp,
            "planned_out_shrinkage": s_pln,
            "weekly_fte_hours": fte_hrs,
        },
        outputs={
            "waterfall_lines": waterfall_lines,
            "scheduled_gross_hours": o_sch_gross_hours,
            "scheduled_gross_fte": fte_scheduled_gross,
            "production_hours": i_prod_hours,
            "present_hours": k_present_hours,
            "total_shrinkage_hours": total_shrinkage_hours,
            "effective_compound_shrinkage_rate": effective_shrinkage_rate,
            "effective_compound_shrinkage_percentage": f"{format_decimal(effective_shrinkage_rate * 100)}%",
            "utilization_rate": utilization_rate,
            "utilization_percentage": f"{format_decimal(utilization_rate * 100)}%",
            "occupancy_rate": occ,
        },
        calculation_steps=steps,
        assumptions=[
            "Linear conservation of hours across rungs A through O.",
            "New Hire Training (NHT) is budgeted outside baseline Present Hours K.",
            "Planned shrinkage applies to Gross Scheduled; Unplanned applies to Net Scheduled; In-Office applies to Present.",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §2.2",
            "WFM CoE Reference: hourly-breakdown-model.md (Lines 5-64)",
        ],
    )


def calculate_hourly_waterfall_reverse(
    gross_scheduled_hours: Any = None,
    gross_fte: Any = None,
    aht_seconds: Any = Decimal("300.0"),
    concurrency: Any = Decimal("1.0"),
    abandonment_rate: Any = Decimal("0.0"),
    occupancy_rate: Any = Decimal("0.85"),
    in_office_shrinkage: Any = Decimal("0.10"),
    unplanned_out_shrinkage: Any = Decimal("0.05"),
    planned_out_shrinkage: Any = Decimal("0.10"),
    weekly_fte_hours: Any = Decimal("40.0"),
) -> CalculationResult:
    """
    Reverse waterfall calculation (Capacity to Workload):
    Given gross scheduled staffing, determine maximum capable offered and handled contact volume.
    """
    fte_hrs = clean_positive_decimal(weekly_fte_hours, "weekly_fte_hours")
    if gross_scheduled_hours is not None:
        o_gross = clean_positive_decimal(gross_scheduled_hours, "gross_scheduled_hours")
    elif gross_fte is not None:
        fte_val = clean_positive_decimal(gross_fte, "gross_fte")
        o_gross = fte_val * fte_hrs
    else:
        raise CalculationValidationError("Either gross_scheduled_hours or gross_fte must be provided")

    d_aht = clean_positive_decimal(aht_seconds, "aht_seconds")
    e_conc = clean_positive_decimal(concurrency, "concurrency")
    abn_rate = clean_ratio(abandonment_rate, "abandonment_rate", allow_zero=True, allow_one=True)
    occ = clean_ratio(occupancy_rate, "occupancy_rate", allow_zero=False, allow_one=True)
    s_in = clean_ratio(in_office_shrinkage, "in_office_shrinkage", allow_zero=True, allow_one=False)
    s_unp = clean_ratio(unplanned_out_shrinkage, "unplanned_out_shrinkage", allow_zero=True, allow_one=False)
    s_pln = clean_ratio(planned_out_shrinkage, "planned_out_shrinkage", allow_zero=True, allow_one=False)

    # Reverse chain:
    # Line N: Planned Out-Office Shrinkage
    n_pln = o_gross * s_pln
    # Line M: Scheduled Hours Net
    m_net = o_gross - n_pln

    # Line L: Unplanned Out-Office Shrinkage
    l_unp = m_net * s_unp
    # Line K: Present Hours
    k_pres = m_net - l_unp

    # Line J: In-Office Shrinkage
    j_in = k_pres * s_in
    # Line I: Production Hours
    i_prod = k_pres - j_in

    # Line G: Transaction Hours
    g_tx = i_prod * occ
    # Line H: Available Hours
    h_avail = i_prod - g_tx

    # Line F: Effective AHT
    f_eff_aht = d_aht / e_conc

    # Line C: Capable Handled Volume
    c_handled = (g_tx * Decimal("3600")) / f_eff_aht

    # Line A: Capable Offered Volume
    a_offered = c_handled / (Decimal("1") - abn_rate) if abn_rate < Decimal("1.0") else c_handled
    # Line B: Abandoned Volume
    b_abandoned = a_offered - c_handled

    steps = [
        f"Line O: Gross Scheduled Hours = {format_decimal(o_gross)} hrs.",
        f"Line N: Planned Out-Office Shrinkage = {format_decimal(o_gross)} × {format_decimal(s_pln * 100)}% = {format_decimal(n_pln)} hrs.",
        f"Line M: Scheduled Hours Net = {format_decimal(o_gross)} - {format_decimal(n_pln)} = {format_decimal(m_net)} hrs.",
        f"Line L: Unplanned Out-Office Shrinkage = {format_decimal(m_net)} × {format_decimal(s_unp * 100)}% = {format_decimal(l_unp)} hrs.",
        f"Line K: Present Hours (excl. NHT) = {format_decimal(m_net)} - {format_decimal(l_unp)} = {format_decimal(k_pres)} hrs.",
        f"Line J: In-Office Shrinkage = {format_decimal(k_pres)} × {format_decimal(s_in * 100)}% = {format_decimal(j_in)} hrs.",
        f"Line I: Production Hours = {format_decimal(k_pres)} - {format_decimal(j_in)} = {format_decimal(i_prod)} hrs.",
        f"Line G: Transaction Hours = {format_decimal(i_prod)} × {format_decimal(occ)} = {format_decimal(g_tx)} hrs.",
        f"Line H: Available Hours = {format_decimal(i_prod)} - {format_decimal(g_tx)} = {format_decimal(h_avail)} hrs.",
        f"Line C: Capable Handled Volume = ({format_decimal(g_tx)} × 3600) ÷ {format_decimal(f_eff_aht)} = {format_decimal(c_handled)} contacts.",
        f"Line A: Capable Offered Volume = {format_decimal(c_handled)} ÷ (1 - {format_decimal(abn_rate)}) = {format_decimal(a_offered)} contacts.",
    ]

    waterfall_lines = {
        "A_offered_volume": a_offered,
        "B_abandoned_volume": b_abandoned,
        "C_handled_volume": c_handled,
        "D_single_aht_seconds": d_aht,
        "E_concurrency": e_conc,
        "F_effective_aht_seconds": f_eff_aht,
        "G_transaction_hours": g_tx,
        "H_available_hours": h_avail,
        "I_production_hours": i_prod,
        "J_in_office_shrinkage_hours": j_in,
        "K_present_hours": k_pres,
        "L_unplanned_out_shrinkage_hours": l_unp,
        "M_scheduled_hours_net": m_net,
        "N_planned_out_shrinkage_hours": n_pln,
        "O_scheduled_hours_gross": o_gross,
    }

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="calculate_hourly_waterfall_reverse",
        formula="Reverse Capacity Chain (Lines O down to A)",
        result=a_offered,
        result_unit="contacts",
        inputs={
            "gross_scheduled_hours": gross_scheduled_hours,
            "gross_fte": gross_fte,
            "aht_seconds": aht_seconds,
            "concurrency": concurrency,
            "abandonment_rate": abandonment_rate,
            "occupancy_rate": occupancy_rate,
            "in_office_shrinkage": in_office_shrinkage,
            "unplanned_out_shrinkage": unplanned_out_shrinkage,
            "planned_out_shrinkage": planned_out_shrinkage,
            "weekly_fte_hours": weekly_fte_hours,
        },
        normalized_inputs={
            "gross_scheduled_hours": o_gross,
            "aht_seconds": d_aht,
            "concurrency": e_conc,
            "abandonment_rate": abn_rate,
            "occupancy_rate": occ,
            "in_office_shrinkage": s_in,
            "unplanned_out_shrinkage": s_unp,
            "planned_out_shrinkage": s_pln,
            "weekly_fte_hours": fte_hrs,
        },
        outputs={
            "waterfall_lines": waterfall_lines,
            "capable_offered_volume": a_offered,
            "capable_handled_volume": c_handled,
            "transaction_hours": g_tx,
            "production_hours": i_prod,
            "present_hours": k_pres,
            "scheduled_gross_hours": o_gross,
        },
        calculation_steps=steps,
        assumptions=[
            "Reverse capacity chain assumes identical shrinkage and occupancy operational parameters.",
            "Contact handling capacity distributes evenly across available transaction hours.",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §2.2",
            "WFM CoE Reference: hourly-breakdown-model.md (Lines 5-64)",
            "WFM CoE Reference: capacity-planning.md (Lines 78-107)",
        ],
    )
