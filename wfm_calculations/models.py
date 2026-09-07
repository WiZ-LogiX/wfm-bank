from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Mapping


class CalculationStatus(str, Enum):
    CALCULATED = "CALCULATED"
    INVALID_INPUTS = "INVALID_INPUTS"
    INPUTS_REQUIRED = "INPUTS_REQUIRED"
    UNSUPPORTED_FORMULA = "UNSUPPORTED_FORMULA"
    ERROR = "ERROR"


class CalculationError(ValueError):
    """Base exception for deterministic WFM calculation errors."""
    pass


class CalculationValidationError(CalculationError):
    """Raised when calculation inputs fail mathematical or domain validation."""
    pass


@dataclass
class CalculationResult:
    """Structured, fully traceable result of a deterministic WFM calculation."""
    status: CalculationStatus
    calculator_name: str
    formula: str
    result: Decimal | float | int
    result_unit: str
    inputs: dict[str, Any] = field(default_factory=dict)
    normalized_inputs: dict[str, Any] = field(default_factory=dict)
    outputs: dict[str, Any] = field(default_factory=dict)
    calculation_steps: list[str] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    source_references: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Serialize result to a plain dictionary suitable for JSON/APIs."""
        def _serialize_val(val: Any) -> Any:
            if isinstance(val, Decimal):
                return float(val) if val.is_finite() else str(val)
            if isinstance(val, Enum):
                return val.value
            if isinstance(val, dict):
                return {k: _serialize_val(v) for k, v in val.items()}
            if isinstance(val, (list, tuple)):
                return [_serialize_val(item) for item in val]
            return val

        return {
            "status": self.status.value if isinstance(self.status, Enum) else str(self.status),
            "calculator_name": self.calculator_name,
            "formula": self.formula,
            "result": _serialize_val(self.result),
            "result_unit": self.result_unit,
            "inputs": _serialize_val(self.inputs),
            "normalized_inputs": _serialize_val(self.normalized_inputs),
            "outputs": _serialize_val(self.outputs),
            "calculation_steps": list(self.calculation_steps),
            "assumptions": list(self.assumptions),
            "source_references": list(self.source_references),
        }
