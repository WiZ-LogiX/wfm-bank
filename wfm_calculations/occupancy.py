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


def calculate_occupancy(
    transaction_hours: Any,
    production_hours: Any,
) -> CalculationResult:
    """
    Calculate agent occupancy rate and availability rate from transaction and production hours.
    
    Formula:
      Occupancy = Transaction Hours / Production Hours
      Availability Rate = 1 - Occupancy
    """
    tx_hours = clean_non_negative_decimal(transaction_hours, "transaction_hours")
    prod_hours = clean_positive_decimal(production_hours, "production_hours")

    if tx_hours > prod_hours:
        raise CalculationValidationError(
            f"transaction_hours ({tx_hours}) cannot exceed production_hours ({prod_hours})"
        )

    occupancy = tx_hours / prod_hours
    availability = Decimal("1") - occupancy
    avail_hours = prod_hours - tx_hours

    steps = [
        f"1. Transaction hours (handling contacts) = {format_decimal(tx_hours)} hrs.",
        f"2. Production hours (total logged in / ready) = {format_decimal(prod_hours)} hrs.",
        f"3. Occupancy = {format_decimal(tx_hours)} ÷ {format_decimal(prod_hours)} = {format_decimal(occupancy)} ({format_decimal(occupancy * 100)}%).",
        f"4. Available (idle waiting) hours = {format_decimal(prod_hours)} - {format_decimal(tx_hours)} = {format_decimal(avail_hours)} hrs.",
        f"5. Availability rate = 1 - {format_decimal(occupancy)} = {format_decimal(availability)} ({format_decimal(availability * 100)}%).",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="calculate_occupancy",
        formula="Occupancy = Transaction Hours / Production Hours",
        result=occupancy,
        result_unit="ratio",
        inputs={"transaction_hours": transaction_hours, "production_hours": production_hours},
        normalized_inputs={"transaction_hours": tx_hours, "production_hours": prod_hours},
        outputs={
            "occupancy_rate": occupancy,
            "occupancy_percentage": f"{format_decimal(occupancy * 100)}%",
            "availability_rate": availability,
            "availability_percentage": f"{format_decimal(availability * 100)}%",
            "available_hours": avail_hours,
            "production_hours": prod_hours,
            "transaction_hours": tx_hours,
        },
        calculation_steps=steps,
        assumptions=[
            "Strict Terminology Discipline: Occupancy measures Transaction Hours / Production Hours.",
            "Occupancy is strictly within [0.0, 1.0]. Steady-state contact centers typically target 80%–88% to prevent burnout.",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §2.1, §2.2 (Lines G, H, I)",
            "WFM CoE Reference: terminology.md (Line 21)",
            "WFM CoE Reference: hourly-breakdown-model.md (Lines 29-37)",
        ],
    )


def calculate_availability(
    available_hours: Any,
    production_hours: Any,
) -> CalculationResult:
    """
    Calculate availability rate (idle time waiting for contacts) from available and production hours.
    
    Formula:
      Availability Rate = Available Hours / Production Hours
      Occupancy Rate = 1 - Availability Rate
    """
    av_hours = clean_non_negative_decimal(available_hours, "available_hours")
    prod_hours = clean_positive_decimal(production_hours, "production_hours")

    if av_hours > prod_hours:
        raise CalculationValidationError(
            f"available_hours ({av_hours}) cannot exceed production_hours ({prod_hours})"
        )

    availability = av_hours / prod_hours
    occupancy = Decimal("1") - availability
    tx_hours = prod_hours - av_hours

    steps = [
        f"1. Available hours = {format_decimal(av_hours)} hrs, Production hours = {format_decimal(prod_hours)} hrs.",
        f"2. Availability rate = {format_decimal(av_hours)} ÷ {format_decimal(prod_hours)} = {format_decimal(availability)} ({format_decimal(availability * 100)}%).",
        f"3. Derived transaction hours = {format_decimal(prod_hours)} - {format_decimal(av_hours)} = {format_decimal(tx_hours)} hrs.",
        f"4. Derived occupancy rate = 1 - {format_decimal(availability)} = {format_decimal(occupancy)} ({format_decimal(occupancy * 100)}%).",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="calculate_availability",
        formula="Availability Rate = Available Hours / Production Hours",
        result=availability,
        result_unit="ratio",
        inputs={"available_hours": available_hours, "production_hours": production_hours},
        normalized_inputs={"available_hours": av_hours, "production_hours": prod_hours},
        outputs={
            "availability_rate": availability,
            "availability_percentage": f"{format_decimal(availability * 100)}%",
            "occupancy_rate": occupancy,
            "occupancy_percentage": f"{format_decimal(occupancy * 100)}%",
            "transaction_hours": tx_hours,
        },
        calculation_steps=steps,
        assumptions=[
            "Available hours represents ready/idle state waiting for incoming customer contacts.",
            "Production hours = Transaction hours + Available hours.",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §2.2 (Lines H, I)",
            "WFM CoE Reference: hourly-breakdown-model.md (Lines 33-37)",
        ],
    )


def calculate_required_production_hours(
    transaction_hours: Any,
    target_occupancy: Any,
) -> CalculationResult:
    """
    Calculate the required production hours needed to satisfy a target occupancy rate.
    
    Formula: Required Production Hours = Transaction Hours / Target Occupancy
    """
    tx_hours = clean_non_negative_decimal(transaction_hours, "transaction_hours")
    target_occ = clean_ratio(target_occupancy, "target_occupancy", allow_zero=False, allow_one=True)

    required_prod = tx_hours / target_occ
    available_hours = required_prod - tx_hours

    steps = [
        f"1. Transaction hours (workload) = {format_decimal(tx_hours)} hrs.",
        f"2. Target occupancy = {format_decimal(target_occ)} ({format_decimal(target_occ * 100)}%).",
        f"3. Required production hours = {format_decimal(tx_hours)} ÷ {format_decimal(target_occ)} = {format_decimal(required_prod)} hrs.",
        f"4. Resulting available (idle) buffer = {format_decimal(required_prod)} - {format_decimal(tx_hours)} = {format_decimal(available_hours)} hrs.",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="calculate_required_production_hours",
        formula="Production Hours = Transaction Hours / Target Occupancy",
        result=required_prod,
        result_unit="hours",
        inputs={"transaction_hours": transaction_hours, "target_occupancy": target_occupancy},
        normalized_inputs={"transaction_hours": tx_hours, "target_occupancy": target_occ},
        outputs={
            "required_production_hours": required_prod,
            "target_occupancy": target_occ,
            "transaction_hours": tx_hours,
            "available_hours": available_hours,
        },
        calculation_steps=steps,
        assumptions=[
            "Target occupancy must be strictly positive (> 0) and <= 1.0.",
            "Production hours represent Line I in the A-O hourly breakdown waterfall.",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §2.2 (Line I)",
            "WFM CoE Reference: hourly-breakdown-model.md (Lines 38-46)",
        ],
    )


def calculate_utilization(
    production_hours: Any,
    present_hours: Any,
) -> CalculationResult:
    """
    Calculate agent utilization rate: Production Hours / Present Hours (excl. NHT).
    
    CRITICAL DISTINCTION:
    - Occupancy = Transaction Hours / Production Hours (handling vs ready)
    - Utilization = Production Hours / Present Hours (ready vs paid on-site, after in-office shrinkage)
    
    Formula: Utilization = Production Hours / Present Hours
    """
    prod_hours = clean_non_negative_decimal(production_hours, "production_hours")
    pres_hours = clean_positive_decimal(present_hours, "present_hours")

    if prod_hours > pres_hours:
        raise CalculationValidationError(
            f"production_hours ({prod_hours}) cannot exceed present_hours ({pres_hours})"
        )

    utilization = prod_hours / pres_hours
    in_office_shrinkage = pres_hours - prod_hours
    in_office_shrinkage_rate = in_office_shrinkage / pres_hours

    steps = [
        f"1. Production hours (Line I) = {format_decimal(prod_hours)} hrs.",
        f"2. Present hours (Line K, excl. NHT) = {format_decimal(pres_hours)} hrs.",
        f"3. In-office shrinkage hours (Line J) = {format_decimal(pres_hours)} - {format_decimal(prod_hours)} = {format_decimal(in_office_shrinkage)} hrs.",
        f"4. Utilization = {format_decimal(prod_hours)} ÷ {format_decimal(pres_hours)} = {format_decimal(utilization)} ({format_decimal(utilization * 100)}%).",
        f"5. Verification: Utilization = 1 - In-Office Shrinkage Rate = 1 - {format_decimal(in_office_shrinkage_rate)} = {format_decimal(utilization)}.",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="calculate_utilization",
        formula="Utilization = Production Hours / Present Hours",
        result=utilization,
        result_unit="ratio",
        inputs={"production_hours": production_hours, "present_hours": present_hours},
        normalized_inputs={"production_hours": prod_hours, "present_hours": pres_hours},
        outputs={
            "utilization_rate": utilization,
            "utilization_percentage": f"{format_decimal(utilization * 100)}%",
            "in_office_shrinkage_hours": in_office_shrinkage,
            "in_office_shrinkage_rate": in_office_shrinkage_rate,
            "production_hours": prod_hours,
            "present_hours": pres_hours,
        },
        calculation_steps=steps,
        assumptions=[
            "CRITICAL WFM GOVERNANCE: Occupancy != Utilization.",
            "Utilization measures the proportion of paid present time spent logged in and ready for contacts (1 - In-Office Shrinkage).",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §2.1, §2.2",
            "WFM CoE Reference: terminology.md (Line 21)",
            "WFM CoE Reference: hourly-breakdown-model.md (Lines 47-64)",
        ],
    )
