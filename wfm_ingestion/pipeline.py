from __future__ import annotations

import json
import gzip
import io
from collections import Counter
from pathlib import Path
from typing import Any, Iterable

from .csv_parser import parse_csv
from .discovery import discover_sources
from .excel_parser import parse_excel
from .markdown_parser import parse_markdown
from .normalize import (
    build_source_record,
    detect_conflicts,
    detect_duplicates,
    normalize_records,
)
from .utils import json_dumps, stable_id
from .validate import validate_report


PARSER_VERSION = "wfm-ingestion-1.0"


def _parse(source: dict[str, Any]) -> dict[str, Any]:
    if source["source_type"] == "XLSX":
        return parse_excel(source)
    if source["source_type"] == "MARKDOWN":
        return parse_markdown(source)
    if source["source_type"] == "CSV":
        return parse_csv(source)
    return {
        "parser": None,
        "source": source,
        "candidates": [],
        "source_locations": [],
        "quality_flags": [],
        "errors": [{"code": "UNSUPPORTED_SOURCE_TYPE", "message": source["source_type"]}],
        "stats": {},
    }


def _markdown_report(report: dict[str, Any]) -> str:
    lines = [
        "# WFM Ingestion Report",
        "",
        f"- Run ID: `{report['run_id']}`",
        f"- Pipeline: `{report['pipeline_version']}`",
        f"- Deterministic: `{report['deterministic']}`",
        f"- Status: **{report['validation']['status']}**",
        "",
        "## Summary",
        "",
    ]
    for key, value in report["summary"].items():
        if isinstance(value, dict):
            lines.append(f"- {key}: `{json.dumps(value, ensure_ascii=False, sort_keys=True)}`")
        else:
            lines.append(f"- {key}: `{value}`")
    lines.extend(["", "## Supported sources", ""])
    for source in report["sources"]:
        document = source["source_document"]
        revision = source["source_revision"]
        lines.append(f"### {document['title']}")
        lines.append("")
        lines.append(f"- Path: `{document['original_uri']}`")
        lines.append(f"- Type: `{document['format']}`; status: `{document['status']}`")
        lines.append(f"- Revision: `{revision['content_hash']}`; extraction: `{revision['extraction_status']}`")
        lines.append(f"- Stats: `{json.dumps(source.get('stats', {}), ensure_ascii=False, sort_keys=True)}`")
        if source.get("sheets"):
            lines.append("- Sheets:")
            for sheet in source["sheets"]:
                lines.append(
                    f"  - `{sheet['name']}` ({sheet['state']}, {sheet['kind']}): "
                    f"{sheet['nonempty_cells']} non-empty cells, {sheet['formula_count']} formulas"
                )
        if source.get("headings"):
            lines.append(f"- Headings extracted: {len(source['headings'])}")
        if source.get("tables"):
            lines.append(f"- Tables extracted: {len(source['tables'])}")
        if source.get("quality_flags"):
            lines.append("- Quality flags:")
            for flag in source["quality_flags"][:40]:
                lines.append(f"  - `{flag.get('severity', 'WARNING')}` {flag.get('code')}: {flag.get('message')}")
        if source.get("errors"):
            lines.append("- Errors:")
            for error in source["errors"]:
                lines.append(f"  - `{error.get('code')}`: {error.get('message')}")
        lines.append("")

    lines.extend(["## Extracted knowledge records", ""])
    by_type = Counter(record["knowledge_type"] for record in report["knowledge_records"])
    for key, value in sorted(by_type.items()):
        lines.append(f"- `{key}`: {value}")
    lines.extend(["", "## Duplicates", ""])
    if report["duplicates"]:
        for finding in report["duplicates"]:
            lines.append(f"- `{finding['kind']}`: {finding['message']}")
    else:
        lines.append("- None detected.")
    lines.extend(["", "## Conflicts requiring review", ""])
    if report["conflicts"]:
        for finding in report["conflicts"]:
            lines.append(
                f"- `{finding['severity']}` `{finding['subject']}`: {finding['message']}"
            )
    else:
        lines.append("- None detected by the deterministic candidate comparison.")
    lines.extend(["", "## Validation issues", ""])
    if report["validation"]["issues"]:
        for issue in report["validation"]["issues"][:500]:
            lines.append(f"- `{issue['severity']}` `{issue['code']}`: {issue['message']}")
        if len(report["validation"]["issues"]) > 500:
            lines.append(f"- ... {len(report['validation']['issues']) - 500} additional issues are in the JSON report.")
    else:
        lines.append("- None.")
    lines.extend(["", "## Unsupported source-like files", ""])
    if report["discovery"]["unsupported"]:
        for item in report["discovery"]["unsupported"]:
            lines.append(f"- `{item['path']}`: {item['reason']}")
    else:
        lines.append("- None.")
    lines.append("")
    return "\n".join(lines)


class IngestionPipeline:
    """Deterministic source-to-normalized-record pipeline."""

    def __init__(self, roots: Iterable[str | Path], output_dir: str | Path | None = None):
        self.roots = [str(Path(root).expanduser().resolve()) for root in roots]
        self.output_dir = Path(output_dir).expanduser().resolve() if output_dir else None

    def run(self, write_outputs: bool = True) -> dict[str, Any]:
        discovery = discover_sources(self.roots)
        parsed_sources: list[dict[str, Any]] = []
        for source in discovery["supported"]:
            parsed_sources.append(_parse(source))
        source_records = [build_source_record(parsed) for parsed in parsed_sources]
        records = normalize_records(parsed_sources, source_records)
        duplicates = detect_duplicates(source_records, records)
        conflicts = detect_conflicts(records)
        validation = validate_report(discovery, source_records, records, conflicts)

        run_material = {
            "pipeline_version": PARSER_VERSION,
            "roots": self.roots,
            "sources": [
                {
                    "path": item["path"],
                    "source_type": item["source_type"],
                    "content_hash": item["content_hash"],
                }
                for item in discovery["supported"]
            ],
        }
        report: dict[str, Any] = {
            "report_version": "1.0",
            "pipeline_version": PARSER_VERSION,
            "run_id": stable_id("ingestion_run", json_dumps(run_material)),
            "deterministic": True,
            "roots": self.roots,
            "discovery": discovery,
            "sources": source_records,
            "knowledge_records": records,
            "duplicates": duplicates,
            "conflicts": conflicts,
            "validation": validation,
            "summary": {
                "source_count": len(source_records),
                "source_types": dict(sorted(Counter(item["source_document"]["format"] for item in source_records).items())),
                "sheet_count": sum(item.get("stats", {}).get("sheet_count", 0) for item in source_records),
                "visible_sheet_count": sum(item.get("stats", {}).get("visible_sheet_count", 0) for item in source_records),
                "hidden_sheet_count": sum(item.get("stats", {}).get("hidden_sheet_count", 0) for item in source_records),
                "table_count": sum(item.get("stats", {}).get("table_count", 0) for item in source_records),
                "formula_count": sum(item.get("stats", {}).get("formula_count", 0) for item in source_records),
                "candidate_count": sum(item.get("stats", {}).get("candidate_count", 0) for item in source_records),
                "knowledge_record_count": len(records),
                "duplicate_count": len(duplicates),
                "conflict_count": len(conflicts),
                "parser_error_count": sum(len(item.get("errors", [])) for item in source_records),
                "quality_flag_count": sum(len(item.get("quality_flags", [])) for item in source_records),
                "unsupported_source_like_count": len(discovery["unsupported"]),
            },
            "errors": [
                {
                    "source_document_id": item["source_document"]["source_document_id"],
                    **error,
                }
                for item in source_records
                for error in item.get("errors", [])
            ],
            "artifacts": {},
        }
        if write_outputs and self.output_dir:
            self._write_outputs(report, parsed_sources)
        return report

    def _write_outputs(self, report: dict[str, Any], parsed_sources: list[dict[str, Any]]) -> None:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        report_path = self.output_dir / "ingestion_report.json"
        records_path = self.output_dir / "knowledge_records.json"
        markdown_path = self.output_dir / "ingestion_report.md"
        formula_path = self.output_dir / "formula_inventory.jsonl.gz"
        locations_path = self.output_dir / "source_locations.jsonl.gz"

        report["artifacts"] = {
            "report_json": str(report_path),
            "knowledge_records_json": str(records_path),
            "report_markdown": str(markdown_path),
            "formula_inventory_jsonl": str(formula_path),
            "source_locations_jsonl": str(locations_path),
        }
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        records_path.write_text(json.dumps(report["knowledge_records"], ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        markdown_path.write_text(_markdown_report(report), encoding="utf-8")

        formula_records: list[dict[str, Any]] = []
        location_records: list[dict[str, Any]] = []
        for parsed in parsed_sources:
            source = parsed["source"]
            for formula in parsed.get("formula_inventory", []):
                formula_records.append(
                    {
                        "source_document_id": source["source_document_id"],
                        "source_revision_id": source["source_revision_id"],
                        "source_file": source["filename"],
                        **formula,
                    }
                )
            for location in parsed.get("source_locations", []):
                location_records.append(
                    {
                        "source_document_id": source["source_document_id"],
                        "source_revision_id": source["source_revision_id"],
                        "source_file": source["filename"],
                        **location,
                    }
                )
        formula_records.sort(key=lambda item: (item["source_file"], item.get("sheet_name", ""), item.get("cell", "")))
        location_records.sort(key=lambda item: (item["source_file"], item.get("sheet_name", ""), item.get("line_start", 0), item.get("range_reference", "")))
        self._write_jsonl_gzip(formula_path, formula_records)
        self._write_jsonl_gzip(locations_path, location_records)

    @staticmethod
    def _write_jsonl_gzip(path: Path, records: list[dict[str, Any]]) -> None:
        """Write deterministic compressed JSONL without embedding a current timestamp."""

        with path.open("wb") as binary_handle:
            with gzip.GzipFile(fileobj=binary_handle, mode="wb", mtime=0) as gzip_handle:
                with io.TextIOWrapper(gzip_handle, encoding="utf-8", newline="") as text_handle:
                    for item in records:
                        text_handle.write(json_dumps(item) + "\n")


def run_ingestion(
    roots: Iterable[str | Path],
    output_dir: str | Path | None = None,
    write_outputs: bool = True,
) -> dict[str, Any]:
    return IngestionPipeline(roots, output_dir=output_dir).run(write_outputs=write_outputs)
