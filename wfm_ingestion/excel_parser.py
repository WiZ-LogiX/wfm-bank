from __future__ import annotations

import re
import json
import warnings
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

try:
    from openpyxl import load_workbook
    from openpyxl.utils.cell import get_column_letter, range_boundaries
except ImportError as exc:  # pragma: no cover - environment-specific
    load_workbook = None
    _OPENPYXL_ERROR = exc
else:
    _OPENPYXL_ERROR = None

from .utils import (
    canonical_text,
    contains_content_keyword,
    contains_wfm_term,
    normalize_formula,
    normalize_text,
    safe_excerpt,
)
from .markdown_parser import INJECTION_RE


EXTERNAL_REFERENCE_RE = re.compile(r"\[[^\]]+\]|#REF!|#NAME\?", re.IGNORECASE)
ERROR_VALUES = {"#REF!", "#N/A", "#VALUE!", "#NAME?", "#DIV/0!", "#NUM!", "#NULL!"}
MAX_CELLS_IN_CANDIDATE_ROW = 80


def _as_text(value: Any) -> str:
    if value is None:
        return ""
    # openpyxl represents array/data-table formulas as objects. Their default string
    # representation contains a process-specific memory address, which would make
    # formula grouping and derived IDs change between identical runs. Prefer the
    # stable formula text or the object's serializable attributes instead.
    formula_text = getattr(value, "text", None)
    if formula_text is not None:
        return normalize_text(formula_text)
    if type(value).__module__.startswith("openpyxl.worksheet.formula"):
        try:
            return normalize_text(json.dumps(dict(value), ensure_ascii=False, sort_keys=True))
        except (TypeError, ValueError):
            return normalize_text(type(value).__name__)
    if hasattr(value, "isoformat") and not isinstance(value, (str, bytes)):
        try:
            return value.isoformat()
        except (AttributeError, TypeError):
            pass
    return normalize_text(value)


def _sheet_kind(title: str, state: str, sample_text: str) -> str:
    text = canonical_text(f"{title} {sample_text}")
    if state != "visible":
        return "RESTRICTED_HIDDEN"
    if any(token in text for token in ("definition", "defination", "glossary")):
        return "DEFINITION_SET"
    if any(token in text for token in ("query", "raw", "historical", "eps", "export", "pbi", "reference")):
        return "RAW_OR_ADMIN"
    if "summary old" in text or "old summary" in text:
        return "HISTORICAL"
    if "training" in text or "nesting" in text:
        return "TRAINING_MODEL"
    if any(token in text for token in ("dashboard", "opsdash", "report")):
        return "REPORT"
    if any(
        token in text
        for token in (
            "capacity",
            "requirement",
            "staffing",
            "forecast",
            "fte",
            "schedule",
            "shrinkage",
            "headcount",
            "coverage",
        )
    ):
        return "WFM_MODEL"
    return "WORKBOOK_SHEET"


def _classify_row(text: str, has_formula: bool, sheet_kind: str) -> tuple[str, list[str]]:
    lower = canonical_text(text)
    signals: list[str] = []
    if "faq" in lower or "question" in lower or "answer" in lower:
        signals.append("faq")
        return "FAQ", signals
    if "worked example" in lower or "example" in lower or "illustration" in lower:
        signals.append("example")
        return "WORKED_EXAMPLE", signals
    if "scenario" in lower or "case study" in lower:
        signals.append("scenario")
        return "SCENARIO", signals
    if any(token in lower for token in ("definition", "defination", "meaning", "glossary")):
        signals.append("definition")
        return "DEFINITION", signals
    if has_formula or any(token in lower for token in ("formula", "calculation")):
        signals.append("formula")
        return "FORMULA", signals
    if any(token in lower for token in ("procedure", "process", "step", "workflow", "rule")):
        signals.append("procedure")
        return "PROCEDURE", signals
    if contains_wfm_term(text) or sheet_kind in {"WFM_MODEL", "DEFINITION_SET", "TRAINING_MODEL"}:
        signals.append("wfm-content")
        return "CONCEPT", signals
    return "ARTICLE", signals


def _cell_range(row: int, min_col: int, max_col: int) -> str:
    if min_col <= 0 or max_col <= 0:
        return f"{row}:{row}"
    return f"{get_column_letter(min_col)}{row}:{get_column_letter(max_col)}{row}"


def _meaningful_ranges(row_records: dict[int, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    row_numbers = sorted(row_records)
    if not row_numbers:
        return []
    ranges: list[dict[str, Any]] = []
    start = previous = row_numbers[0]
    for row_number in row_numbers[1:]:
        if row_number != previous + 1:
            records = [record for row in range(start, previous + 1) for record in row_records[row]]
            ranges.append(
                {
                    "min_row": start,
                    "max_row": previous,
                    "min_col": min(record["column"] for record in records),
                    "max_col": max(record["column"] for record in records),
                    "row_count": previous - start + 1,
                }
            )
            start = row_number
        previous = row_number
    records = [record for row in range(start, previous + 1) for record in row_records[row]]
    ranges.append(
        {
            "min_row": start,
            "max_row": previous,
            "min_col": min(record["column"] for record in records),
            "max_col": max(record["column"] for record in records),
            "row_count": previous - start + 1,
        }
    )
    return ranges


def _table_membership(ws: Any) -> tuple[list[dict[str, Any]], dict[tuple[int, int], str]]:
    tables: list[dict[str, Any]] = []
    membership: dict[tuple[int, int], str] = {}
    for table in sorted(ws.tables.values(), key=lambda item: (item.name or "", item.ref or "")):
        try:
            min_col, min_row, max_col, max_row = range_boundaries(table.ref)
        except (TypeError, ValueError):
            min_col = min_row = max_col = max_row = 0
        columns = []
        for column in getattr(table, "tableColumns", []) or []:
            columns.append(getattr(column, "name", ""))
        table_record = {
            "name": table.name,
            "ref": table.ref,
            "display_name": getattr(table, "displayName", None),
            "columns": columns,
            "min_row": min_row,
            "max_row": max_row,
            "min_col": min_col,
            "max_col": max_col,
            "row_count": max(0, max_row - min_row + 1),
        }
        tables.append(table_record)
        if min_row and min_col:
            for row in range(min_row, max_row + 1):
                for column in range(min_col, max_col + 1):
                    membership[(row, column)] = table.name
    return tables, membership


def _defined_names(workbook: Any) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    defined = getattr(workbook, "defined_names", None)
    if defined is None:
        return output
    try:
        values = defined.items()
    except AttributeError:
        values = []
    for name, definition in sorted(values, key=lambda pair: str(pair[0])):
        output.append(
            {
                "name": str(name),
                "attr_text": getattr(definition, "attr_text", None),
                "hidden": bool(getattr(definition, "hidden", False)),
                "localSheetId": getattr(definition, "localSheetId", None),
            }
        )
    return output


def parse_excel(source: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {
        "parser": "openpyxl",
        "source": source,
        "sheets": [],
        "defined_names": [],
        "formula_inventory": [],
        "formula_groups": [],
        "tables": [],
        "candidates": [],
        "source_locations": [],
        "quality_flags": [],
        "errors": [],
        "stats": {},
    }
    if load_workbook is None:
        result["errors"].append({"code": "DEPENDENCY_MISSING", "message": str(_OPENPYXL_ERROR)})
        return result

    path = Path(source["path"])
    try:
        with warnings.catch_warnings(record=True) as caught_warnings:
            warnings.simplefilter("always")
            formula_wb = load_workbook(
                filename=path,
                data_only=False,
                read_only=False,
                keep_links=True,
            )
            value_wb = load_workbook(
                filename=path,
                data_only=True,
                read_only=False,
                keep_links=True,
            )
            for warning in caught_warnings:
                result["quality_flags"].append(
                    {
                        "code": "PARSER_WARNING",
                        "severity": "WARNING",
                        "message": str(warning.message),
                    }
                )
    except Exception as exc:
        result["errors"].append({"code": "PARSE_ERROR", "message": f"{type(exc).__name__}: {exc}"})
        return result

    result["defined_names"] = _defined_names(formula_wb)
    total_nonempty = 0
    total_formulas = 0
    total_rows = 0
    total_tables = 0
    formula_group_data: dict[tuple[str, str], dict[str, Any]] = {}

    try:
        for sheet_name in formula_wb.sheetnames:
            ws = formula_wb[sheet_name]
            values_ws = value_wb[sheet_name]
            state = getattr(ws, "sheet_state", "visible")
            cells = sorted(
                getattr(ws, "_cells", {}).values(),
                key=lambda cell: (cell.row, cell.column),
            )
            cell_records: list[dict[str, Any]] = []
            row_records: dict[int, list[dict[str, Any]]] = defaultdict(list)
            formula_count = 0
            nonempty_count = 0
            min_row = min_col = None
            max_row = max_col = 0
            sample_text_parts: list[str] = []
            for cell in cells:
                formula = cell.value if getattr(cell, "data_type", None) == "f" else None
                raw_value = formula if formula is not None else cell.value
                if raw_value is None and formula is None:
                    continue
                cached_value = None
                if formula is not None:
                    try:
                        cached_value = values_ws[cell.coordinate].value
                    except (KeyError, AttributeError):
                        cached_value = None
                value_text = _as_text(raw_value)
                cached_text = _as_text(cached_value)
                record = {
                    "coordinate": cell.coordinate,
                    "row": cell.row,
                    "column": cell.column,
                    "value": value_text,
                    "data_type": getattr(cell, "data_type", None),
                    "formula": _as_text(formula) if formula is not None else None,
                    "cached_value": cached_text if formula is not None else None,
                }
                cell_records.append(record)
                row_records[cell.row].append(record)
                nonempty_count += 1
                if min_row is None:
                    min_row = max_row = cell.row
                    min_col = max_col = cell.column
                else:
                    min_row = min(min_row, cell.row)
                    max_row = max(max_row, cell.row)
                    min_col = min(min_col, cell.column)
                    max_col = max(max_col, cell.column)
                if len(sample_text_parts) < 80 and value_text:
                    sample_text_parts.append(value_text)
                if isinstance(value_text, str) and INJECTION_RE.search(value_text):
                    result["quality_flags"].append(
                        {
                            "code": "PROMPT_INJECTION_SUSPECTED",
                            "severity": "BLOCKING",
                            "sheet_name": sheet_name,
                            "cell": cell.coordinate,
                            "message": "Instruction-like text detected in an Excel cell; exclude from active retrieval",
                        }
                    )
                if formula is not None:
                    formula_count += 1
                    total_formulas += 1
                    external_reference = bool(EXTERNAL_REFERENCE_RE.search(_as_text(formula)))
                    if external_reference:
                        result["quality_flags"].append(
                            {
                                "code": "EXTERNAL_REFERENCE",
                                "severity": "BLOCKING",
                                "sheet_name": sheet_name,
                                "cell": cell.coordinate,
                                "message": "Formula contains an external/unresolved reference pattern",
                            }
                        )
                    if cached_text in ERROR_VALUES:
                        result["quality_flags"].append(
                            {
                                "code": "CACHED_FORMULA_ERROR",
                                "severity": "BLOCKING",
                                "sheet_name": sheet_name,
                                "cell": cell.coordinate,
                                "message": f"Cached formula value is {cached_text}",
                            }
                        )
                    formula_text = _as_text(formula)
                    normalized = normalize_formula(formula_text)
                    inventory_record = {
                        "sheet_name": sheet_name,
                        "sheet_state": state,
                        "cell": cell.coordinate,
                        "formula": formula_text,
                        "normalized_formula": normalized,
                        "cached_value": cached_text,
                        "external_reference": external_reference,
                    }
                    result["formula_inventory"].append(inventory_record)
                    group_key = (sheet_name, normalized)
                    group = formula_group_data.setdefault(
                        group_key,
                        {
                            "sheet_name": sheet_name,
                            "sheet_state": state,
                            "normalized_formula": normalized,
                            "count": 0,
                            "occurrences": [],
                            "cached_error_count": 0,
                        },
                    )
                    group["count"] += 1
                    if cached_text in ERROR_VALUES:
                        group["cached_error_count"] += 1
                    if len(group["occurrences"]) < 5:
                        group["occurrences"].append(
                            {
                                "cell": cell.coordinate,
                                "formula": formula_text,
                                "cached_value": cached_text,
                            }
                        )
            total_nonempty += nonempty_count
            total_rows += len(row_records)
            tables, membership = _table_membership(ws)
            total_tables += len(tables)
            sample_text = " ".join(sample_text_parts)
            kind = _sheet_kind(sheet_name, state, sample_text)
            sheet_report = {
                "name": sheet_name,
                "state": state,
                "kind": kind,
                "dimension": getattr(ws, "calculate_dimension", lambda: None)(),
                "nonempty_bounds": (
                    None
                    if min_row is None
                    else {
                        "min_row": min_row,
                        "max_row": max_row,
                        "min_col": min_col,
                        "max_col": max_col,
                    }
                ),
                "row_count": len(row_records),
                "nonempty_cells": nonempty_count,
                "formula_count": formula_count,
                "merged_ranges": sorted(str(item) for item in ws.merged_cells.ranges),
                "tables": tables,
                "meaningful_ranges": _meaningful_ranges(row_records),
                "candidate_row_count": 0,
            }
            result["tables"].extend(
                [{"sheet_name": sheet_name, **table} for table in tables]
            )

            for row_number in sorted(row_records):
                records = row_records[row_number]
                row_values = []
                row_has_formula = False
                row_min_col = min(record["column"] for record in records)
                row_max_col = max(record["column"] for record in records)
                display_records = records
                row_truncated = len(records) > MAX_CELLS_IN_CANDIDATE_ROW
                if row_truncated:
                    half = MAX_CELLS_IN_CANDIDATE_ROW // 2
                    display_records = records[:half] + records[-half:]
                for record in display_records:
                    coordinate = record["coordinate"]
                    table_name = membership.get((row_number, record["column"]))
                    value = record["value"]
                    formula = record["formula"]
                    row_has_formula = row_has_formula or formula is not None
                    suffix = f" [formula={formula}]" if formula is not None else ""
                    table_suffix = f" [table={table_name}]" if table_name else ""
                    row_values.append(f"{coordinate}={value}{suffix}{table_suffix}")
                if row_truncated:
                    row_values.insert(half, f"... {len(records) - len(display_records)} cells omitted; see formula inventory/source file ...")
                row_text = " | ".join(row_values)
                if not (contains_wfm_term(row_text) or contains_content_keyword(row_text) or row_has_formula):
                    continue
                # A purely numeric formula row is retained in the source inventory but is not
                # promoted to candidate knowledge without a semantic label.
                has_text_label = any(
                    isinstance(record["value"], str)
                    and record["value"]
                    and not record["value"].startswith("=")
                    for record in records
                )
                if not has_text_label and not contains_content_keyword(row_text):
                    continue
                knowledge_type, signals = _classify_row(row_text, row_has_formula, kind)
                location = {
                    "locator_type": "XLSX_RANGE",
                    "sheet_name": sheet_name,
                    "range_reference": _cell_range(row_number, row_min_col, row_max_col),
                    "row_number": row_number,
                    "section_path": sheet_name,
                    "excerpt": safe_excerpt(row_text),
                    "is_machine_readable": True,
                    "cell_count": len(records),
                    "truncated": row_truncated,
                    "table_names": sorted(
                        {membership[(row_number, record["column"])] for record in records if (row_number, record["column"]) in membership}
                    ),
                }
                candidate = {
                    "knowledge_type": knowledge_type,
                    "title": next(
                        (
                            record["value"][:160]
                            for record in records
                            if record["value"] and not record["value"].startswith("=")
                        ),
                        f"{sheet_name} row {row_number}",
                    ),
                    "original_content": row_text,
                    "normalized_content": normalize_text(row_text),
                    "heading_path": [sheet_name],
                    "signals": signals,
                    "location": location,
                    "metadata": {
                        "sheet_kind": kind,
                        "sheet_state": state,
                        "row_number": row_number,
                        "has_formula": row_has_formula,
                        "cell_count": len(records),
                        "truncated": row_truncated,
                        "table_names": location["table_names"],
                    },
                    "source_revision_id": source["source_revision_id"],
                }
                result["candidates"].append(candidate)
                result["source_locations"].append(location)
                sheet_report["candidate_row_count"] += 1

            result["sheets"].append(sheet_report)

    except Exception as exc:  # pragma: no cover - defensive for workbook edge cases
        result["errors"].append({"code": "SHEET_PARSE_ERROR", "message": f"{type(exc).__name__}: {exc}"})

    for group_key in sorted(formula_group_data):
        group = formula_group_data[group_key]
        result["formula_groups"].append(group)
        if not group["occurrences"]:
            continue
        first = group["occurrences"][0]
        location = {
            "locator_type": "FORMULA",
            "sheet_name": group["sheet_name"],
            "cell_reference": first["cell"],
            "range_reference": first["cell"],
            "section_path": group["sheet_name"],
            "excerpt": safe_excerpt(first["formula"]),
            "raw_formula": first["formula"],
            "raw_value": first["cached_value"],
            "is_machine_readable": True,
        }
        candidate = {
            "knowledge_type": "FORMULA",
            "title": f"Formula pattern in {group['sheet_name']}",
            "original_content": first["formula"],
            "normalized_content": group["normalized_formula"],
            "heading_path": [group["sheet_name"]],
            "signals": ["formula", "formula-group"],
            "location": location,
            "metadata": {
                "sheet_name": group["sheet_name"],
                "sheet_state": group["sheet_state"],
                "normalized_formula": group["normalized_formula"],
                "occurrence_count": group["count"],
                "sample_occurrences": group["occurrences"],
                "cached_error_count": group["cached_error_count"],
            },
            "source_revision_id": source["source_revision_id"],
        }
        result["candidates"].append(candidate)
        result["source_locations"].append(location)

    if result["defined_names"]:
        for defined_name in result["defined_names"]:
            if defined_name.get("hidden"):
                result["quality_flags"].append(
                    {
                        "code": "HIDDEN_DEFINED_NAME",
                        "severity": "WARNING",
                        "message": f"Hidden defined name: {defined_name['name']}",
                    }
                )

    result["stats"] = {
        "sheet_count": len(result["sheets"]),
        "visible_sheet_count": sum(1 for sheet in result["sheets"] if sheet["state"] == "visible"),
        "hidden_sheet_count": sum(1 for sheet in result["sheets"] if sheet["state"] != "visible"),
        "row_count": total_rows,
        "nonempty_cell_count": total_nonempty,
        "formula_count": total_formulas,
        "formula_group_count": len(result["formula_groups"]),
        "table_count": total_tables,
        "candidate_count": len(result["candidates"]),
        "defined_name_count": len(result["defined_names"]),
    }
    return result
