from __future__ import annotations

import argparse
import json
from typing import Any

from .engine import KnowledgeIndex
from .models import RetrievalFilters


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Query an approved WFM knowledge index")
    parser.add_argument("knowledge_json", help="Path to knowledge_records.json or ingestion_report.json")
    parser.add_argument("question", help="Question to answer")
    parser.add_argument("--topic", action="append", default=[])
    parser.add_argument("--category", action="append", default=[])
    parser.add_argument("--tag", action="append", default=[])
    parser.add_argument("--type", dest="knowledge_types", action="append", default=[])
    parser.add_argument("--source-file", action="append", default=[])
    parser.add_argument("--sheet", action="append", default=[])
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--min-score", type=float, default=0.30)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    index = KnowledgeIndex.from_json(args.knowledge_json)
    filters = RetrievalFilters(
        topics=tuple(args.topic),
        categories=tuple(args.category),
        tags=tuple(args.tag),
        knowledge_types=tuple(args.knowledge_types),
        source_files=tuple(args.source_file),
        sheet_names=tuple(args.sheet),
        top_k=args.top_k,
        min_score=args.min_score,
    )
    response: dict[str, Any] = index.answer(args.question, filters)
    print(json.dumps(response, ensure_ascii=False, indent=2, sort_keys=True))
    return 0

