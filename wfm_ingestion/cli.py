from __future__ import annotations

import argparse
import json
from pathlib import Path

from .pipeline import IngestionPipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Discover and ingest WFM Excel, Markdown, and CSV sources")
    parser.add_argument("roots", nargs="+", help="Files or directories to scan")
    parser.add_argument(
        "--output-dir",
        default="ingestion_output",
        help="Directory for deterministic JSON/Markdown/JSONL reports (default: ingestion_output)",
    )
    parser.add_argument(
        "--no-write",
        action="store_true",
        help="Run the pipeline without writing output artifacts",
    )
    parser.add_argument(
        "--fail-on-errors",
        action="store_true",
        help="Return a non-zero exit code when validation has errors",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    output_dir = None if args.no_write else Path(args.output_dir).expanduser().resolve()
    report = IngestionPipeline(args.roots, output_dir=output_dir).run(write_outputs=not args.no_write)
    print(
        json.dumps(
            {
                "run_id": report["run_id"],
                "status": report["validation"]["status"],
                "summary": report["summary"],
                "artifacts": report.get("artifacts", {}),
            },
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
    )
    return 1 if args.fail_on_errors and report["validation"]["error_count"] else 0
