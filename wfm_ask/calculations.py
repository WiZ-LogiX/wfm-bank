from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any, Mapping


class CalculationError(ValueError):
    pass


SUPPORTED_CALCULATIONS: dict[str, dict[str, Any]] = {
    "fte_with_shrinkage": {
        "required_inputs": ("workload", "aht_minutes", "interval_minutes", "shrinkage_rate"),
        "result_unit": "FTE",
    },
    "shrinkage_adjustment": {
        "required_inputs": ("net_fte", "shrinkage_rate"),
        "result_unit": "FTE",
    },
    "coverage_rate": {
        "required_inputs": ("capacity", "requirement"),
        "result_unit": "rate",
    },
}


_NUMBER = r"([-+]?[0-9][0-9,]*(?:\.[0-9]+)?)"


def _clean_number(value: Any, field_name: str) -> Decimal:
    if isinstance(value, bool) or value is None:
        raise CalculationError(f"{field_name} must be a finite number")
    try:
        number = Decimal(str(value).replace(",", "").strip())
    except (InvalidOperation, ValueError) as exc:
        raise CalculationError(f"{field_name} must be a finite number") from exc
    if not number.is_finite():
        raise CalculationError(f"{field_name} must be a finite number")
    return number


def _format_decimal(value: Decimal, places: int = 4) -> str:
    quantum = Decimal("1") if places == 0 else Decimal("1") / (Decimal("10") ** places)
    rounded = value.quantize(quantum, rounding=ROUND_HALF_UP)
    text = format(rounded, "f").rstrip("0").rstrip(".")
    return text or "0"


class CalculationEngine:
    """Run only explicitly supported calculations linked to approved formula records."""

    @staticmethod
    def calculation_key(record: Mapping[str, Any]) -> str | None:
        content = record.get("content") or {}
        key = content.get("calculation_key") or record.get("calculation_key")
        if isinstance(key, str):
            k = key.strip().casefold()
            if k in SUPPORTED_CALCULATIONS:
                return k
        related = (record.get("related_calculators") or []) + (content.get("related_calculators") or [])
        for item in related:
            item_clean = str(item).strip().casefold()
            if item_clean in SUPPORTED_CALCULATIONS:
                return item_clean
            if item_clean == "apply_shrinkage":
                return "shrinkage_adjustment"
        return None

    @staticmethod
    def is_calculation_question(question: str) -> bool:
        text = question.casefold()
        return any(
            term in text
            for term in (
                "calculate",
                "calculation",
                "how many fte",
                "how much staffing",
                "how many agents",
                "how many employees",
                "adjust for shrinkage",
                "what is the fte formula",
                "compute",
            )
        )

    def calculate(
        self,
        formula_record: Mapping[str, Any],
        question: str,
        supplied_inputs: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        key = self.calculation_key(formula_record)
        if key is None:
            return {
                "status": "UNSUPPORTED_FORMULA",
                "message": "The approved formula is not connected to a supported deterministic calculator.",
                "calculation_key": None,
                "steps": [],
                "missing_inputs": [],
                "errors": [],
            }

        content = formula_record.get("content") or {}
        required = tuple(content.get("required_inputs") or SUPPORTED_CALCULATIONS[key]["required_inputs"])
        values = self.extract_inputs(question)
        try:
            values.update(self._normalize_supplied_inputs(supplied_inputs or {}))
        except CalculationError as exc:
            formula = str(
                content.get("formula_expression")
                or formula_record.get("original_content")
                or formula_record.get("normalized_content")
                or ""
            ).strip()
            return {
                "status": "INVALID_INPUTS",
                "message": str(exc),
                "calculation_key": key,
                "formula": formula,
                "required_inputs": list(required),
                "inputs": {},
                "missing_inputs": [],
                "source_knowledge_version_id": formula_record.get("knowledge_version_id"),
                "steps": [],
                "errors": [str(exc)],
                "result": None,
                "result_unit": SUPPORTED_CALCULATIONS[key]["result_unit"],
            }
        missing = [name for name in required if name not in values]
        formula = str(
            content.get("formula_expression")
            or formula_record.get("original_content")
            or formula_record.get("normalized_content")
            or ""
        ).strip()
        base = {
            "calculation_key": key,
            "formula": formula,
            "required_inputs": list(required),
            "inputs": {name: _format_decimal(values[name]) for name in values},
            "missing_inputs": missing,
            "source_knowledge_version_id": formula_record.get("knowledge_version_id"),
            "steps": [],
            "errors": [],
        }
        if missing:
            base.update(
                {
                    "status": "INPUTS_REQUIRED",
                    "message": "The approved formula was found, but more inputs are required.",
                    "result": None,
                    "result_unit": SUPPORTED_CALCULATIONS[key]["result_unit"],
                }
            )
            return base
        try:
            self._validate_inputs(key, values)
            result, steps = self._run(key, values)
        except CalculationError as exc:
            base.update(
                {
                    "status": "INVALID_INPUTS",
                    "message": str(exc),
                    "result": None,
                    "result_unit": SUPPORTED_CALCULATIONS[key]["result_unit"],
                    "errors": [str(exc)],
                }
            )
            return base
        base.update(
            {
                "status": "CALCULATED",
                "message": "Calculation completed using the approved formula and validated inputs.",
                "result": _format_decimal(result),
                "result_unit": SUPPORTED_CALCULATIONS[key]["result_unit"],
                "steps": steps,
            }
        )
        return base

    @staticmethod
    def _normalize_supplied_inputs(inputs: Mapping[str, Any]) -> dict[str, Decimal]:
        output: dict[str, Decimal] = {}
        aliases = {
            "shrinkage_percent": ("shrinkage_rate", Decimal("0.01")),
            "shrinkage_percentage": ("shrinkage_rate", Decimal("0.01")),
            "aht_seconds": ("aht_minutes", Decimal(1) / Decimal(60)),
            "interval_hours": ("interval_minutes", Decimal(60)),
        }
        for raw_name, raw_value in inputs.items():
            name = str(raw_name).strip().casefold()
            if name in aliases:
                target, multiplier = aliases[name]
                output[target] = _clean_number(raw_value, name) * multiplier
            else:
                # Accept any input name and pass it through to the calculator.
                # The calculator's own clean_* validators reject invalid values
                # and missing required parameters. This avoids rejecting valid
                # calculator-specific inputs (agents, traffic_intensity, volume,
                # target_seconds, direct_costs, net_revenue, baseline_revenue,
                # talk_time, hold_time, acw_time, concurrency, abandonment_rate,
                # transaction_hours, production_hours, present_hours, etc.).
                output[name] = _clean_number(raw_value, name)
        return output

    def extract_inputs(self, question: str) -> dict[str, Decimal]:
        text = question.casefold().replace(",", "")
        values: dict[str, Decimal] = {}

        def find(pattern: str, name: str, multiplier: Decimal = Decimal(1)) -> None:
            match = re.search(pattern, text, re.IGNORECASE)
            if not match:
                return
            number = _clean_number(match.group(1), name)
            values[name] = number * multiplier

        find(r"\b(?:workload|volume|contacts?)\b\s*(?:is|=|:)?\s*" + _NUMBER, "workload")
        find(r"\b(?:aht|average\s+handling\s+time)\b\s*(?:is|=|:)?\s*" + _NUMBER + r"\s*(?:minutes?|mins?)", "aht_minutes")
        find(r"\b(?:aht|average\s+handling\s+time)\b\s*(?:is|=|:)?\s*" + _NUMBER + r"\s*(?:seconds?|secs?)", "aht_minutes", Decimal(1) / Decimal(60))
        find(r"\b(?:interval|planning\s+interval|horizon|period)\b\s*(?:is|=|:)?\s*" + _NUMBER + r"\s*(?:minutes?|mins?)", "interval_minutes")
        find(r"\b(?:interval|planning\s+interval|horizon|period)\b\s*(?:is|=|:)?\s*" + _NUMBER + r"\s*(?:hours?|hrs?)", "interval_minutes", Decimal(60))

        shrinkage = re.search(r"\bshrinkage\b\s*(?:is|=|:)?\s*" + _NUMBER + r"\s*(%|percent|percentage)?", text, re.IGNORECASE)
        if shrinkage:
            value = _clean_number(shrinkage.group(1), "shrinkage_rate")
            values["shrinkage_rate"] = value / Decimal(100) if shrinkage.group(2) else value
        find(r"\b(?:net\s+fte|fte)\b\s*(?:is|=|:)?\s*" + _NUMBER, "net_fte")
        find(r"\bcapacity\b\s*(?:is|=|:)?\s*" + _NUMBER, "capacity")
        find(r"\brequirement\b\s*(?:is|=|:)?\s*" + _NUMBER, "requirement")
        return values

    @staticmethod
    def _validate_inputs(key: str, values: Mapping[str, Decimal]) -> None:
        for name, value in values.items():
            if value < 0:
                raise CalculationError(f"{name} cannot be negative")
        if "shrinkage_rate" in values and not Decimal(0) <= values["shrinkage_rate"] < Decimal(1):
            raise CalculationError("shrinkage_rate must be at least 0 and less than 1")
        if key == "fte_with_shrinkage" and values["interval_minutes"] <= 0:
            raise CalculationError("interval_minutes must be greater than 0")
        if key == "coverage_rate" and values["requirement"] <= 0:
            raise CalculationError("requirement must be greater than 0")

    @staticmethod
    def _run(key: str, values: Mapping[str, Decimal]) -> tuple[Decimal, list[str]]:
        if key == "fte_with_shrinkage":
            workload_minutes = values["workload"] * values["aht_minutes"]
            base_fte = workload_minutes / values["interval_minutes"]
            result = base_fte / (Decimal(1) - values["shrinkage_rate"])
            steps = [
                f"Workload minutes = { _format_decimal(values['workload']) } × { _format_decimal(values['aht_minutes']) } = { _format_decimal(workload_minutes) }",
                f"Base FTE = { _format_decimal(workload_minutes) } ÷ { _format_decimal(values['interval_minutes']) } = { _format_decimal(base_fte) }",
                f"Adjusted FTE = { _format_decimal(base_fte) } ÷ (1 − { _format_decimal(values['shrinkage_rate']) }) = { _format_decimal(result) }",
            ]
            return result, steps
        if key == "shrinkage_adjustment":
            result = values["net_fte"] / (Decimal(1) - values["shrinkage_rate"])
            return result, [
                f"Adjusted FTE = { _format_decimal(values['net_fte']) } ÷ (1 − { _format_decimal(values['shrinkage_rate']) }) = { _format_decimal(result) }"
            ]
        if key == "coverage_rate":
            result = values["capacity"] / values["requirement"]
            return result, [
                f"Coverage rate = { _format_decimal(values['capacity']) } ÷ { _format_decimal(values['requirement']) } = { _format_decimal(result) }"
            ]
        raise CalculationError("unsupported deterministic calculation")
