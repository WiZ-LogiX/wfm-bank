from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Any

from .utils import (
    canonical_text,
    contains_content_keyword,
    contains_wfm_term,
    normalize_formula,
    normalize_text,
    safe_excerpt,
)


def _classify(text: str, has_formula: bool) -> tuple[str, list[str]]:
    lower = canonical_text(text)
    if any(term in lower for term in ("faq", "question", "answer")):
        return "FAQ", ["faq"]
    if any(term in lower for term in ("example", "illustration")):
        return "WORKED_EXAMPLE", ["example"]
    if "scenario" in lower or "case study" in lower:
        return "SCENARIO", ["scenario"]
    if any(term in lower for term in ("definition", "defination", "meaning", "glossary")):
        return "DEFINITION", ["definition"]
    if has_formula or "formula" in lower or "calculation" in lower:
        return "FORMULA", ["formula"]
    if any(term in lower for term in ("procedure", "process", "step", "workflow", "rule")):
        return "PROCEDURE", ["procedure"]
    if contains_wfm_term(text) or contains_content_keyword(text):
        return "CONCEPT", ["wfm-content"]
    return "ARTICLE", []


def parse_csv(source: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {
        "parser": "csv",
        "source": source,
        "headings": [],
        "tables": [],
        "source_locations": [],
        "candidates": [],
        "quality_flags": [],
        "errors": [],
        "stats": {},
    }
    path = Path(source["path"])
    try:
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = raw.decode("utf-8-sig")
        sample = text[:8192]
        try:
            dialect = csv.Sniffer().sniff(sample)
        except csv.Error:
            dialect = csv.excel
        reader = csv.reader(text.splitlines(), dialect)
        rows = [list(row) for row in reader]
    except Exception as exc:  # pragma: no cover - filesystem-specific
        result["errors"].append({"code": "READ_ERROR", "message": f"{type(exc).__name__}: {exc}"})
        return result

    if not rows:
        result["quality_flags"].append(
            {"code": "MISSING_VALUE", "severity": "WARNING", "message": "CSV has no rows"}
        )
        result["stats"] = {"row_count": 0, "column_count": 0, "candidate_count": 0}
        return result

    headers = [normalize_text(value) for value in rows[0]]
    result["headings"].append({"level": 1, "title": "CSV columns", "line": 1, "columns": headers})
    table_rows: list[list[str]] = []
    for row_number, row in enumerate(rows[1:], 2):
        values = [normalize_text(value) for value in row]
        if not any(values):
            continue
        table_rows.append(values)
        row_values = []
        for index, value in enumerate(values):
            header = headers[index] if index < len(headers) and headers[index] else f"column_{index + 1}"
            row_values.append(f"{header}={value}")
        row_text = " | ".join(row_values)
        has_formula = any(value.startswith("=") for value in values)
        if not (contains_wfm_term(row_text) or contains_content_keyword(row_text) or has_formula):
            continue
        kind, signals = _classify(row_text, has_formula)
        location = {
            "locator_type": "CSV_ROW",
            "row_key": str(row_number),
            "line_start": row_number,
            "line_end": row_number,
            "section_path": "CSV columns",
            "excerpt": safe_excerpt(row_text),
            "is_machine_readable": True,
        }
        result["candidates"].append(
            {
                "knowledge_type": kind,
                "title": next((value for value in values if value), f"CSV row {row_number}"),
                "original_content": row_text,
                "normalized_content": normalize_text(row_text),
                "heading_path": ["CSV columns"],
                "signals": signals,
                "location": location,
                "metadata": {
                    "headers": headers,
                    "row_number": row_number,
                    "has_formula": has_formula,
                    "formula_values": [normalize_formula(value) for value in values if value.startswith("=")],
                },
                "source_revision_id": source["source_revision_id"],
            }
        )
        result["source_locations"].append(location)

    result["tables"].append(
        {
            "table_index": 1,
            "line_start": 1,
            "line_end": len(rows),
            "headers": headers,
            "rows": table_rows,
        }
    )
    result["stats"] = {
        "row_count": len(rows),
        "column_count": max(len(row) for row in rows),
        "candidate_count": len(result["candidates"]),
        "table_count": 1,
    }
    return result
