from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any

from .models import CalculationValidationError


def clean_decimal(value: Any, field_name: str, allow_negative: bool = False) -> Decimal:
    """Validate and convert an arbitrary value into a finite Decimal."""
    if isinstance(value, bool) or value is None:
        raise CalculationValidationError(f"{field_name} must be a finite number")
    try:
        raw_str = str(value).replace(",", "").strip()
        if raw_str.endswith("%"):
            raw_str = raw_str[:-1].strip()
        number = Decimal(raw_str)
    except (InvalidOperation, ValueError) as exc:
        raise CalculationValidationError(f"{field_name} must be a finite number") from exc

    if not number.is_finite():
        raise CalculationValidationError(f"{field_name} must be a finite number")
    if not allow_negative and number < Decimal(0):
        raise CalculationValidationError(f"{field_name} cannot be negative")
    return number


def clean_non_negative_decimal(value: Any, field_name: str) -> Decimal:
    """Validate and convert to a Decimal >= 0."""
    dec = clean_decimal(value, field_name, allow_negative=False)
    return dec


def clean_positive_decimal(value: Any, field_name: str) -> Decimal:
    """Validate and convert to a Decimal > 0."""
    dec = clean_decimal(value, field_name, allow_negative=False)
    if dec <= Decimal(0):
        raise CalculationValidationError(f"{field_name} must be greater than 0")
    return dec


def clean_ratio(
    value: Any,
    field_name: str,
    allow_zero: bool = True,
    allow_one: bool = False,
    max_ratio: Decimal = Decimal("1.0"),
) -> Decimal:
    """
    Validate and convert a ratio/percentage into a Decimal ratio in [0.0, max_ratio].
    Automatically scales values with '%' or values > max_ratio by dividing by 100.
    """
    raw_str = str(value).strip() if value is not None and not isinstance(value, bool) else ""
    is_explicit_percent = raw_str.endswith("%")

    dec = clean_decimal(value, field_name, allow_negative=False)

    if is_explicit_percent:
        dec = dec / Decimal("100")
    elif dec > max_ratio and dec <= max_ratio * Decimal("100"):
        dec = dec / Decimal("100")

    if not allow_zero and dec == Decimal(0):
        raise CalculationValidationError(f"{field_name} must be greater than 0")
    if not allow_one and dec >= max_ratio:
        raise CalculationValidationError(f"{field_name} must be less than {max_ratio}")
    if dec > max_ratio:
        raise CalculationValidationError(f"{field_name} cannot exceed {max_ratio}")
    return dec


def format_decimal(value: Decimal | float | int, places: int = 4) -> str:
    """Format a number with rounded precision, stripping unnecessary trailing zeros."""
    if isinstance(value, int):
        return str(value)
    if not isinstance(value, Decimal):
        value = Decimal(str(value))
    quantum = Decimal("1") if places == 0 else Decimal("1") / (Decimal("10") ** places)
    rounded = value.quantize(quantum, rounding=ROUND_HALF_UP)
    text = format(rounded, "f").rstrip("0").rstrip(".")
    return text or "0"


def seconds_to_hours(seconds: Decimal) -> Decimal:
    return seconds / Decimal("3600")


def hours_to_seconds(hours: Decimal) -> Decimal:
    return hours * Decimal("3600")


def minutes_to_hours(minutes: Decimal) -> Decimal:
    return minutes / Decimal("60")


def hours_to_minutes(hours: Decimal) -> Decimal:
    return hours * Decimal("60")


def seconds_to_minutes(seconds: Decimal) -> Decimal:
    return seconds / Decimal("60")


def minutes_to_seconds(minutes: Decimal) -> Decimal:
    return minutes * Decimal("60")
