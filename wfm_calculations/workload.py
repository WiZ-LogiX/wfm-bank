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


def calculate_effective_aht(
    talk_time: Any,
    hold_time: Any = Decimal("0"),
    acw_time: Any = Decimal("0"),
    concurrency: Any = Decimal("1.0"),
) -> CalculationResult:
    """
    Calculate single AHT and effective AHT factoring in multi-chat concurrency.
    
    Formula:
      Single AHT = Talk Time + Hold Time + ACW (After Call Work)
      Effective AHT = Single AHT / Concurrency Rate
    """
    talk = clean_non_negative_decimal(talk_time, "talk_time")
    hold = clean_non_negative_decimal(hold_time, "hold_time")
    acw = clean_non_negative_decimal(acw_time, "acw_time")
    conc = clean_positive_decimal(concurrency, "concurrency")

    if conc < Decimal("1.0"):
        raise CalculationValidationError("concurrency rate cannot be less than 1.0")

    single_aht = talk + hold + acw
    if single_aht <= Decimal("0"):
        raise CalculationValidationError("total single AHT must be greater than 0")

    effective_aht = single_aht / conc

    steps = [
        f"1. Single AHT = Talk ({format_decimal(talk)}s) + Hold ({format_decimal(hold)}s) + ACW ({format_decimal(acw)}s) = {format_decimal(single_aht)} seconds.",
        f"2. Concurrency rate = {format_decimal(conc)} simultaneous chats/contacts.",
        f"3. Effective AHT = {format_decimal(single_aht)} ÷ {format_decimal(conc)} = {format_decimal(effective_aht)} seconds/contact.",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="calculate_effective_aht",
        formula="Effective AHT = (Talk + Hold + ACW) / Concurrency",
        result=effective_aht,
        result_unit="seconds",
        inputs={
            "talk_time": talk_time,
            "hold_time": hold_time,
            "acw_time": acw_time,
            "concurrency": concurrency,
        },
        normalized_inputs={
            "talk_time": talk,
            "hold_time": hold,
            "acw_time": acw,
            "concurrency": conc,
        },
        outputs={
            "single_aht_seconds": single_aht,
            "effective_aht_seconds": effective_aht,
            "effective_aht_minutes": effective_aht / Decimal("60"),
            "concurrency": conc,
        },
        calculation_steps=steps,
        assumptions=[
            "Talk time, hold time, and ACW are all measured in seconds per transaction.",
            "Concurrency rate applies evenly across the active handling duration.",
            "For standard voice channels, concurrency is strictly 1.0.",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §2.2",
            "WFM CoE Reference: hourly-breakdown-model.md (Lines 11-17)",
        ],
    )


def calculate_traffic_intensity(
    volume: Any,
    aht_seconds: Any,
    interval_seconds: Any = Decimal("3600"),
) -> CalculationResult:
    """
    Calculate traffic intensity in Erlangs (u).
    
    Formula: u = (Volume * AHT Seconds) / Interval Duration Seconds
    """
    vol = clean_non_negative_decimal(volume, "volume")
    aht = clean_positive_decimal(aht_seconds, "aht_seconds")
    interval = clean_positive_decimal(interval_seconds, "interval_seconds")

    workload_seconds = vol * aht
    erlangs = workload_seconds / interval

    steps = [
        f"1. Volume = {format_decimal(vol)} contacts, AHT = {format_decimal(aht)} seconds.",
        f"2. Total workload = {format_decimal(vol)} × {format_decimal(aht)} = {format_decimal(workload_seconds)} contact-seconds.",
        f"3. Planning interval = {format_decimal(interval)} seconds ({format_decimal(interval / Decimal('60'))} minutes).",
        f"4. Traffic intensity (u) = {format_decimal(workload_seconds)} ÷ {format_decimal(interval)} = {format_decimal(erlangs)} Erlangs.",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="calculate_traffic_intensity",
        formula="u = (Volume × AHT) / Interval Seconds",
        result=erlangs,
        result_unit="Erlangs",
        inputs={
            "volume": volume,
            "aht_seconds": aht_seconds,
            "interval_seconds": interval_seconds,
        },
        normalized_inputs={
            "volume": vol,
            "aht_seconds": aht,
            "interval_seconds": interval,
        },
        outputs={
            "traffic_intensity_erlangs": erlangs,
            "workload_seconds": workload_seconds,
            "workload_hours": workload_seconds / Decimal("3600"),
        },
        calculation_steps=steps,
        assumptions=[
            "1 Erlang represents 1 hour (3600 seconds) of continuous traffic per hour of time.",
            "Arrivals are Poisson-distributed over the interval horizon.",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §2.2, §3.1",
            "WFM CoE Reference: hourly-breakdown-model.md (Lines 18-28)",
        ],
    )


def calculate_workload(
    offered_volume: Any,
    aht_seconds: Any,
    abandonment_rate: Any = Decimal("0.0"),
    concurrency: Any = Decimal("1.0"),
    interval_seconds: Any = Decimal("3600"),
) -> CalculationResult:
    """
    Calculate comprehensive workload metrics:
    - Handled volume (Offered - Abandoned)
    - Effective AHT
    - Total workload (seconds, minutes, hours)
    - Traffic intensity in Erlangs
    
    Formula:
      Handled Volume = Offered Volume * (1 - Abandonment Rate)
      Effective AHT = AHT Seconds / Concurrency
      Workload Hours = (Handled Volume * Effective AHT) / 3600
      Traffic Intensity u = (Handled Volume * Effective AHT) / Interval Seconds
    """
    offered = clean_non_negative_decimal(offered_volume, "offered_volume")
    aht = clean_positive_decimal(aht_seconds, "aht_seconds")
    abn_rate = clean_ratio(abandonment_rate, "abandonment_rate", allow_zero=True, allow_one=True)
    conc = clean_positive_decimal(concurrency, "concurrency")
    interval = clean_positive_decimal(interval_seconds, "interval_seconds")

    if conc < Decimal("1.0"):
        raise CalculationValidationError("concurrency cannot be less than 1.0")

    abandoned_volume = offered * abn_rate
    handled_volume = offered - abandoned_volume

    effective_aht = aht / conc
    workload_seconds = handled_volume * effective_aht
    workload_minutes = workload_seconds / Decimal("60")
    workload_hours = workload_seconds / Decimal("3600")
    erlangs = workload_seconds / interval

    steps = [
        f"1. Offered volume = {format_decimal(offered)} contacts; Abandonment rate = {format_decimal(abn_rate * 100)}%.",
        f"2. Handled volume = {format_decimal(offered)} × (1 - {format_decimal(abn_rate)}) = {format_decimal(handled_volume)} contacts.",
        f"3. Effective AHT = {format_decimal(aht)}s ÷ {format_decimal(conc)} = {format_decimal(effective_aht)} seconds.",
        f"4. Total workload = {format_decimal(handled_volume)} × {format_decimal(effective_aht)} = {format_decimal(workload_seconds)} seconds = {format_decimal(workload_hours)} transaction hours.",
        f"5. Traffic intensity (u) = {format_decimal(workload_seconds)} ÷ {format_decimal(interval)} = {format_decimal(erlangs)} Erlangs.",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="calculate_workload",
        formula="Workload Hours = (Handled Volume × Effective AHT) / 3600",
        result=workload_hours,
        result_unit="hours",
        inputs={
            "offered_volume": offered_volume,
            "aht_seconds": aht_seconds,
            "abandonment_rate": abandonment_rate,
            "concurrency": concurrency,
            "interval_seconds": interval_seconds,
        },
        normalized_inputs={
            "offered_volume": offered,
            "aht_seconds": aht,
            "abandonment_rate": abn_rate,
            "concurrency": conc,
            "interval_seconds": interval,
        },
        outputs={
            "handled_volume": handled_volume,
            "abandoned_volume": abandoned_volume,
            "effective_aht_seconds": effective_aht,
            "workload_seconds": workload_seconds,
            "workload_minutes": workload_minutes,
            "workload_hours": workload_hours,
            "traffic_intensity_erlangs": erlangs,
        },
        calculation_steps=steps,
        assumptions=[
            "Workload is measured on Handled Volume (Line C in the A-O waterfall).",
            "Effective AHT distributes multi-chat time equally across parallel chats.",
            "Workload hours is equivalent to Transaction Hours (Line G in standard waterfall).",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §2.2 (Lines A-G)",
            "WFM CoE Reference: hourly-breakdown-model.md (Lines 11-28)",
        ],
    )
