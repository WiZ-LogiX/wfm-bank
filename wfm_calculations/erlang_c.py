from __future__ import annotations

import math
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


def erlang_c_probability(agents: int, traffic_intensity: float) -> float:
    """
    Numerically stable Erlang C probability of delay (waiting) C(m, u).
    Uses log-sum-exp (softmax parameterization) to completely prevent float overflow for large m and u.
    
    Formula:
      C(m, u) = (u^m / m! * (m / (m - u))) / (sum_{k=0}^{m-1} (u^k / k!) + u^m / m! * (m / (m - u)))
    """
    if traffic_intensity <= 0:
        return 0.0
    if agents <= traffic_intensity:
        return 1.0

    m = agents
    u = float(traffic_intensity)

    # Compute log terms: a_k = k*ln(u) - ln(k!)
    log_terms = [k * math.log(u) - math.lgamma(k + 1) for k in range(m)]

    # Queue delay term: ln( (u^m / m!) * (m / (m - u)) )
    log_queue_term = m * math.log(u) - math.lgamma(m + 1) + math.log(m) - math.log(m - u)
    log_terms.append(log_queue_term)

    # Log-sum-exp trick: subtract max term
    max_log = max(log_terms)
    denominator_sum = sum(math.exp(val - max_log) for val in log_terms)
    numerator = math.exp(log_queue_term - max_log)

    prob = numerator / denominator_sum
    # Bound within [0.0, 1.0] to handle tiny floating point inaccuracies
    return max(0.0, min(1.0, prob))


def erlang_c_service_level(
    agents: int,
    traffic_intensity: float,
    aht_seconds: float,
    target_seconds: float,
) -> float:
    """
    Calculate Service Level SL(t): Probability of waiting less than target_seconds.
    
    Formula: SL(t) = 1 - C(m, u) * exp(-(m - u) * (t / AHT))
    """
    if traffic_intensity <= 0:
        return 1.0
    if agents <= traffic_intensity:
        return 0.0
    if aht_seconds <= 0:
        raise CalculationValidationError("aht_seconds must be greater than 0")

    pw = erlang_c_probability(agents, traffic_intensity)
    exponent = -(agents - traffic_intensity) * (target_seconds / aht_seconds)
    # Avoid overflow in exp if exponent is very negative
    decay = math.exp(exponent) if exponent > -700 else 0.0
    sl = 1.0 - (pw * decay)
    return max(0.0, min(1.0, sl))


def erlang_c_asa(
    agents: int,
    traffic_intensity: float,
    aht_seconds: float,
) -> float:
    """
    Calculate Average Speed of Answer (ASA) in seconds.
    
    Formula: ASA = (C(m, u) * AHT) / (m - u)
    """
    if traffic_intensity <= 0:
        return 0.0
    if agents <= traffic_intensity:
        return float("inf")

    pw = erlang_c_probability(agents, traffic_intensity)
    asa = (pw * aht_seconds) / (agents - traffic_intensity)
    return max(0.0, asa)


def calculate_erlang_c_metrics(
    agents: Any,
    traffic_intensity: Any,
    aht_seconds: Any,
    target_seconds: Any = Decimal("20.0"),
) -> CalculationResult:
    """
    Calculate all Erlang C operational performance metrics for a given agent staffing level.
    """
    m_dec = clean_positive_decimal(agents, "agents")
    m = int(m_dec)
    if Decimal(m) != m_dec:
        raise CalculationValidationError("agents must be an integer count")

    u_dec = clean_positive_decimal(traffic_intensity, "traffic_intensity")
    u = float(u_dec)
    aht_dec = clean_positive_decimal(aht_seconds, "aht_seconds")
    aht = float(aht_dec)
    t_dec = clean_non_negative_decimal(target_seconds, "target_seconds")
    t = float(t_dec)

    if m <= u:
        minimum_stable = int(math.floor(u)) + 1
        raise CalculationValidationError(
            f"Queue is mathematically unstable: with {format_decimal(u_dec)} Erlangs of traffic "
            f"the minimum stable staffing is {minimum_stable} agents "
            f"(agents must be strictly greater than traffic intensity)."
        )

    pw = erlang_c_probability(m, u)
    sl = erlang_c_service_level(m, u, aht, t)
    asa = erlang_c_asa(m, u, aht)
    occupancy = u / m

    minimum_stable = int(math.floor(u)) + 1

    pw_dec = Decimal(str(round(pw, 6)))
    sl_dec = Decimal(str(round(sl, 6)))
    asa_dec = Decimal(str(round(asa, 2)))
    occ_dec = Decimal(str(round(occupancy, 6)))

    steps = [
        f"1. Inputs: Agents m = {m}, Traffic u = {format_decimal(u_dec)} Erlangs, AHT = {format_decimal(aht_dec)}s, Target threshold t = {format_decimal(t_dec)}s.",
        f"2. Probability of Delay C(m, u): P(Wait > 0) = {format_decimal(pw_dec * 100, 2)}%.",
        f"3. Service Level SL({int(t)}s) = 1 - C(m, u) × e^(-(m - u) × t / AHT) = {format_decimal(sl_dec * 100, 2)}%.",
        f"4. Average Speed of Answer (ASA) = (C(m, u) × AHT) ÷ (m - u) = {format_decimal(asa_dec)} seconds.",
        f"5. Agent Occupancy = u ÷ m = {format_decimal(u_dec)} ÷ {m} = {format_decimal(occ_dec * 100, 2)}%.",
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="calculate_erlang_c_metrics",
        formula="C(m, u) and SL(t) = 1 - C(m, u) * e^(-(m - u)*t/AHT)",
        result=sl_dec,
        result_unit="ratio",
        inputs={
            "agents": agents,
            "traffic_intensity": traffic_intensity,
            "aht_seconds": aht_seconds,
            "target_seconds": target_seconds,
        },
        normalized_inputs={
            "agents": m,
            "traffic_intensity": u_dec,
            "aht_seconds": aht_dec,
            "target_seconds": t_dec,
        },
        outputs={
            "service_level": sl_dec,
            "service_level_percentage": f"{format_decimal(sl_dec * Decimal('100'), 2)}%",
            "probability_of_wait": pw_dec,
            "probability_of_wait_percentage": f"{format_decimal(pw_dec * Decimal('100'), 2)}%",
            "asa_seconds": asa_dec,
            "occupancy_rate": occ_dec,
            "occupancy_percentage": f"{format_decimal(occ_dec * Decimal('100'), 2)}%",
            "agents": m,
            "minimum_stable_agents": minimum_stable,
            "traffic_intensity_erlangs": u_dec,
        },
        calculation_steps=steps,
        assumptions=[
            "Standard M/M/m Erlang C queueing assumptions (Poisson arrivals, exponential handling duration, infinite queue patience).",
            "Agents m > u Erlangs for steady-state queue stability.",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §3.1",
            "WFM CoE Reference: forecasting.md (Erlang C queueing parameters)",
        ],
    )


def calculate_erlang_c_staffing(
    traffic_intensity: Any = None,
    volume: Any = None,
    aht_seconds: Any = None,
    target_seconds: Any = Decimal("20.0"),
    target_service_level: Any = Decimal("0.80"),
    max_occupancy: Any = None,
    interval_seconds: Any = Decimal("3600.0"),
) -> CalculationResult:
    """
    Calculate the minimum required agents (m) to meet target Service Level and optional maximum Occupancy constraint.
    
    Inputs can be supplied as (traffic_intensity, aht_seconds) or (volume, aht_seconds, interval_seconds).
    """
    aht_dec = clean_positive_decimal(aht_seconds, "aht_seconds")
    aht = float(aht_dec)

    if traffic_intensity is not None:
        u_dec = clean_positive_decimal(traffic_intensity, "traffic_intensity")
        u = float(u_dec)
    elif volume is not None:
        vol_dec = clean_non_negative_decimal(volume, "volume")
        int_dec = clean_positive_decimal(interval_seconds, "interval_seconds")
        u_dec = (vol_dec * aht_dec) / int_dec
        u = float(u_dec)
    else:
        raise CalculationValidationError("Either traffic_intensity or volume must be provided")

    t_dec = clean_non_negative_decimal(target_seconds, "target_seconds")
    t = float(t_dec)

    target_sl_dec = clean_ratio(target_service_level, "target_service_level", allow_zero=False, allow_one=True)
    target_sl = float(target_sl_dec)

    max_occ_dec = (
        clean_ratio(max_occupancy, "max_occupancy", allow_zero=False, allow_one=True)
        if max_occupancy is not None
        else None
    )
    max_occ = float(max_occ_dec) if max_occ_dec is not None else None

    # Determine starting search agent count
    m_min_traffic = math.floor(u) + 1
    m_min_occ = math.ceil(u / max_occ) if max_occ else m_min_traffic
    m_start = max(m_min_traffic, m_min_occ)

    m = m_start
    achieved_sl = 0.0
    achieved_pw = 1.0
    achieved_asa = float("inf")
    achieved_occ = 1.0

    max_search_ceiling = m_start + 1000
    while m <= max_search_ceiling:
        pw = erlang_c_probability(m, u)
        sl = erlang_c_service_level(m, u, aht, t)
        occ = u / m
        asa = erlang_c_asa(m, u, aht)

        meets_sl = sl >= target_sl
        meets_occ = (max_occ is None) or (occ <= max_occ)

        if meets_sl and meets_occ:
            achieved_sl = sl
            achieved_pw = pw
            achieved_asa = asa
            achieved_occ = occ
            break
        m += 1
    else:
        raise CalculationValidationError(
            f"Could not satisfy Erlang C targets within search horizon of {max_search_ceiling} agents"
        )

    required_agents = m
    sl_dec = Decimal(str(round(achieved_sl, 6)))
    pw_dec = Decimal(str(round(achieved_pw, 6)))
    asa_dec = Decimal(str(round(achieved_asa, 2)))
    occ_dec = Decimal(str(round(achieved_occ, 6)))

    steps = [
        f"1. Offered traffic intensity u = {format_decimal(u_dec)} Erlangs. Stability requires m > {format_decimal(u_dec)}.",
        f"2. Constraints: Target SL = {format_decimal(target_sl_dec * 100, 2)}% within {format_decimal(t_dec)}s"
        + (f", Max Occupancy = {format_decimal(max_occ_dec * 100, 2)}%." if max_occ_dec else "."),
        f"3. Evaluated agent counts starting from m = {m_start}.",
        f"4. Sizing solution found at m = {required_agents} agents:",
        f"   - Achieved Service Level: {format_decimal(sl_dec * 100, 2)}% (Target: {format_decimal(target_sl_dec * 100, 2)}%)",
        f"   - Probability of Wait: {format_decimal(pw_dec * 100, 2)}%",
        f"   - Average Speed of Answer (ASA): {format_decimal(asa_dec)} seconds",
        f"   - Achieved Occupancy: {format_decimal(occ_dec * 100, 2)}%"
        + (f" (Max cap: {format_decimal(max_occ_dec * 100, 2)}%)" if max_occ_dec else ""),
    ]

    return CalculationResult(
        status=CalculationStatus.CALCULATED,
        calculator_name="erlang_c_staffing",
        formula="min m s.t. SL(m, u, t) >= Target_SL and u/m <= Max_Occ",
        result=required_agents,
        result_unit="agents",
        inputs={
            "traffic_intensity": traffic_intensity,
            "volume": volume,
            "aht_seconds": aht_seconds,
            "target_seconds": target_seconds,
            "target_service_level": target_service_level,
            "max_occupancy": max_occupancy,
            "interval_seconds": interval_seconds,
        },
        normalized_inputs={
            "traffic_intensity": u_dec,
            "aht_seconds": aht_dec,
            "target_seconds": t_dec,
            "target_service_level": target_sl_dec,
            "max_occupancy": max_occ_dec,
        },
        outputs={
            "required_agents": required_agents,
            "achieved_service_level": sl_dec,
            "achieved_service_level_percentage": f"{format_decimal(sl_dec * Decimal('100'), 2)}%",
            "probability_of_wait": pw_dec,
            "probability_of_wait_percentage": f"{format_decimal(pw_dec * Decimal('100'), 2)}%",
            "asa_seconds": asa_dec,
            "achieved_occupancy": occ_dec,
            "achieved_occupancy_percentage": f"{format_decimal(occ_dec * Decimal('100'), 2)}%",
            "traffic_intensity_erlangs": u_dec,
        },
        calculation_steps=steps,
        assumptions=[
            "Deterministic iterative search over Erlang C queueing formula.",
            "Arrivals follow a Poisson process with constant rate across the interval.",
            "Queue patience is infinite (Erlang C model without abandonment).",
        ],
        source_references=[
            "Global WFM Standards Procedure v24.0.0 §3.1",
            "WFM CoE Reference: forecasting.md (Lines 75-110)",
        ],
    )
