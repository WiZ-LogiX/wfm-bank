from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Mapping

VERIFIED = "verified"
INTERNALLY_CONSISTENT = "internally consistent only"
PROVISIONAL = "provisional"
NOT_APPLICABLE = "not_applicable"

VALID_STATUSES = (VERIFIED, INTERNALLY_CONSISTENT, PROVISIONAL)

# Keys used by wfm_ask.calculations map onto the registry keys listed in MODELS.md.
CALCULATION_MODEL_KEYS = {
    "fte_with_shrinkage": "fte_with_shrinkage",
    "shrinkage_adjustment": "apply_shrinkage",
    "coverage_rate": "coverage_rate",
}

_ROW = re.compile(r"^\|\s*`([a-zA-Z0-9_]+)`\s*\|([^|]*)\|([^|]*)\|([^|]*)\|", re.MULTILINE)


def models_md_path() -> Path:
    override = os.environ.get("WFM_MODELS_MD")
    if override:
        return Path(override)
    return Path(__file__).resolve().parent.parent / "MODELS.md"


def _canonical_status(cell: str) -> str | None:
    text = cell.lower().replace("*", "").strip()
    if "verified against external source" in text or text == VERIFIED:
        return VERIFIED
    if "internally consistent only" in text:
        return INTERNALLY_CONSISTENT
    if "provisional" in text:
        return PROVISIONAL
    return None


def load_model_statuses(path: Path | None = None) -> dict[str, dict[str, str]]:
    """Read model verification statuses from MODELS.md's per-key tables."""
    source = Path(path) if path is not None else models_md_path()
    try:
        text = source.read_text(encoding="utf-8")
    except OSError:
        return {}
    statuses: dict[str, dict[str, str]] = {}
    for match in _ROW.finditer(text):
        key = match.group(1)
        status = _canonical_status(match.group(3))
        if status is None:
            continue
        reason = match.group(4).strip().strip("|").strip()
        statuses[key] = {
            "key": key,
            "status": status,
            "reason": reason,
            "source": source.name,
        }
    return statuses


def resolve_model_status(model_key: str, path: Path | None = None) -> dict[str, str]:
    """Return the MODELS.md status for a calculation/registry model key.

    Unknown keys fail closed as provisional so they can never be repeated as fact.
    """
    raw = str(model_key or "").strip().casefold()
    registry_key = CALCULATION_MODEL_KEYS.get(raw, raw)
    statuses = load_model_statuses(path)
    entry = statuses.get(registry_key)
    if entry is not None:
        return dict(entry)
    source = Path(path) if path is not None else models_md_path()
    return {
        "key": registry_key,
        "status": PROVISIONAL,
        "reason": f"Key is not listed in {source.name}; treated as provisional (not externally verified).",
        "source": source.name,
    }


def _status_text(entry: Mapping[str, str]) -> str:
    status = entry["status"]
    if status == VERIFIED:
        return f"Model status (MODELS.md): verified — {entry['key']}."
    if status == INTERNALLY_CONSISTENT:
        return (
            f"Model status (MODELS.md): internally consistent only — {entry['key']} "
            "(arithmetic identities checked, not verified against an external source)."
        )
    return (
        f"Model status (MODELS.md): provisional — {entry['key']} is not externally verified. "
        "Do not treat this result as fact."
    )


def annotate_ask_response(
    response: Mapping[str, Any],
    *,
    model_key: str | None = None,
    models_md: Path | None = None,
) -> dict[str, Any]:
    """Attach MODELS.md verification status to an Ask WFM response.

    For provisional models the caveat is written into answer, explanation and
    key_points as well as structured fields, so any text consumer (Minova)
    cannot repeat the result as established fact.
    """
    annotated = dict(response)
    key = model_key
    if not key:
        calculation = annotated.get("calculation")
        if isinstance(calculation, Mapping):
            candidate = calculation.get("calculation_key")
            if isinstance(candidate, str) and candidate.strip():
                key = candidate
    annotated["model_status_source"] = (Path(models_md) if models_md else models_md_path()).name
    if not key:
        annotated["model_status"] = NOT_APPLICABLE
        annotated["model"] = None
        annotated["provisional"] = False
        annotated["model_status_note"] = "No deterministic calculation model was used."
        return annotated

    entry = resolve_model_status(key, models_md)
    annotated["model"] = entry
    annotated["model_status"] = entry["status"]
    note = _status_text(entry)
    answer = str(annotated.get("answer") or "").strip()
    explanation = str(annotated.get("explanation") or "").strip()
    if entry["status"] == PROVISIONAL:
        annotated["provisional"] = True
        caveat = (
            f"Provisional model — {entry['key']} is marked provisional in {entry['source']} "
            f"({entry['reason']}). This result must not be repeated as fact."
        )
        annotated["warning"] = caveat
        annotated["answer"] = f"{caveat}\n\n{answer}" if answer else caveat
        annotated["explanation"] = f"{caveat}\n\n{explanation}" if explanation else caveat
        points = list(annotated.get("key_points") or [])
        points.insert(0, caveat)
        annotated["key_points"] = points
    else:
        annotated["provisional"] = False
        suffix = f"\n\n{note}"
        if answer:
            annotated["answer"] = answer + suffix
        if explanation:
            annotated["explanation"] = explanation + suffix
    return annotated
