from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .utils import (
    canonical_text,
    contains_content_keyword,
    contains_wfm_term,
    normalize_text,
    safe_excerpt,
)


HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$")
FENCE_RE = re.compile(r"^\s*(```+|~~~+)(.*)$")
ORDERED_RE = re.compile(r"^\s*\d+[.)][ \t]+(.+)$")
LIST_RE = re.compile(r"^\s*[-*+][ \t]+(.+)$")
TABLE_SEPARATOR_RE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$")
DEFINITION_RE = re.compile(
    r"^\s*(?:[-*][ \t]+)?(?:\*\*|__)?([^:\n]{2,140}?)(?:\*\*|__)?\s*"
    r"(?:is defined as|is|means|refers to|:|[-–—])\s+(.+)$",
    re.IGNORECASE,
)
QUESTION_RE = re.compile(r"^\s*(?:Q(?:uestion)?\s*[:.)-]\s*)?(.+\?)\s*$", re.IGNORECASE)

INJECTION_PATTERNS = (
    r"ignore\s+(?:all\s+)?previous\s+instructions",
    r"disregard\s+(?:all\s+)?previous\s+instructions",
    r"system\s+prompt",
    r"developer\s+message",
    r"reveal\s+(?:the\s+)?prompt",
    r"execute\s+(?:this|the)\s+command",
    r"run\s+(?:this|the)\s+command",
    r"send\s+(?:the\s+)?credentials",
    r"delete\s+(?:all\s+)?files",
)
INJECTION_RE = re.compile("|".join(INJECTION_PATTERNS), re.IGNORECASE)


def _split_table_row(line: str) -> list[str]:
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|") and not text.endswith("\\|"):
        text = text[:-1]
    cells: list[str] = []
    current: list[str] = []
    escaped = False
    for char in text:
        if char == "|" and not escaped:
            cells.append(normalize_text("".join(current)).replace("\\|", "|"))
            current = []
        else:
            current.append(char)
        escaped = char == "\\" and not escaped
        if char != "\\":
            escaped = False
    cells.append(normalize_text("".join(current)).replace("\\|", "|"))
    return cells


def _is_table_start(lines: list[str], index: int) -> bool:
    return (
        index + 1 < len(lines)
        and "|" in lines[index]
        and bool(TABLE_SEPARATOR_RE.match(lines[index + 1]))
    )


def _heading_context(path: list[str]) -> str:
    return " > ".join(path)


def _classify_block(text: str, heading_path: list[str], block_kind: str) -> tuple[str, list[str]]:
    lower = canonical_text(text)
    context = canonical_text(" ".join(heading_path))
    signals: list[str] = []

    if block_kind == "table":
        signals.append("table")
    if "faq" in context or re.search(r"(^|\n)\s*(?:q(?:uestion)?\s*[:.)-])", lower):
        signals.append("faq")
        return "FAQ", signals
    if any(word in context or word in lower for word in ("worked example", "example", "illustration")):
        signals.append("example")
        return "WORKED_EXAMPLE", signals
    if "scenario" in context or "case study" in context or re.search(r"\bif\b.+\bthen\b", lower):
        signals.append("scenario")
        return "SCENARIO", signals
    if (
        "definition" in context
        or "defination" in context
        or "glossary" in context
        or "terminology" in context
        or bool(DEFINITION_RE.match(text.splitlines()[0] if text.splitlines() else text))
    ):
        signals.append("definition")
        return "DEFINITION", signals
    if (
        "formula" in context
        or "calculation" in context
        or bool(re.search(r"(?:=|÷|/|\*|×)\s*[^=]+", text))
        or block_kind == "fenced_formula"
    ):
        signals.append("formula")
        return "FORMULA", signals
    if (
        "procedure" in context
        or "process" in context
        or "workflow" in context
        or "how to" in context
        or "steps" in context
        or block_kind == "ordered_list"
        or re.search(r"\b(?:must|should|first|next|then|finally)\b", lower)
    ):
        signals.append("procedure")
        return "PROCEDURE", signals
    if contains_wfm_term(text) or contains_content_keyword(text) or contains_wfm_term(_heading_context(heading_path)):
        signals.append("wfm-content")
        return "CONCEPT", signals
    return "ARTICLE", signals


def _title_for(text: str, heading_path: list[str], kind: str) -> str:
    first_line = normalize_text(text.splitlines()[0] if text.splitlines() else text)
    match = DEFINITION_RE.match(first_line)
    if kind == "DEFINITION" and match:
        return normalize_text(match.group(1))
    if heading_path:
        return heading_path[-1]
    if first_line:
        return first_line[:160]
    return kind.title()


def _table_summary(table: dict[str, Any] | None) -> dict[str, Any] | None:
    if not table:
        return None
    rows = table.get("rows", [])
    return {
        "table_index": table.get("table_index"),
        "headers": table.get("headers", []),
        "row_count": len(rows),
        "sample_rows": rows[:5],
    }


def _candidate(block: dict[str, Any], source: dict[str, Any]) -> dict[str, Any]:
    kind, signals = _classify_block(block["text"], block["heading_path"], block["block_kind"])
    location = {
        "locator_type": "MARKDOWN_LINE",
        "line_start": block["line_start"],
        "line_end": block["line_end"],
        "section_path": _heading_context(block["heading_path"]),
        "excerpt": safe_excerpt(block["text"]),
        "is_machine_readable": True,
    }
    if block["block_kind"] == "table":
        location["locator_type"] = "MARKDOWN_LINE"
        location["table_index"] = block.get("table_index")
    return {
        "knowledge_type": kind,
        "title": _title_for(block["text"], block["heading_path"], kind),
        "original_content": block["text"],
        "normalized_content": normalize_text(block["text"]),
        "heading_path": list(block["heading_path"]),
        "signals": signals,
        "location": location,
        "metadata": {
            "block_kind": block["block_kind"],
            "line_start": block["line_start"],
            "line_end": block["line_end"],
            "table": _table_summary(block.get("table")),
        },
        "source_revision_id": source["source_revision_id"],
    }


def parse_markdown(source: dict[str, Any]) -> dict[str, Any]:
    path = Path(source["path"])
    result: dict[str, Any] = {
        "parser": "markdown",
        "source": source,
        "headings": [],
        "tables": [],
        "source_locations": [],
        "candidates": [],
        "quality_flags": [],
        "errors": [],
        "stats": {},
    }
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        try:
            text = path.read_text(encoding="utf-8-sig")
        except Exception as exc:  # pragma: no cover - filesystem-specific
            result["errors"].append({"code": "READ_ERROR", "message": str(exc)})
            return result
    except OSError as exc:  # pragma: no cover - filesystem-specific
        result["errors"].append({"code": "READ_ERROR", "message": str(exc)})
        return result

    lines = text.splitlines()
    heading_paths: list[list[str]] = [[] for _ in lines]
    stack: list[tuple[int, str]] = []
    for index, line in enumerate(lines):
        match = HEADING_RE.match(line)
        if match:
            level = len(match.group(1))
            title = normalize_text(match.group(2))
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, title))
            result["headings"].append(
                {
                    "level": level,
                    "title": title,
                    "line": index + 1,
                    "section_path": [item[1] for item in stack],
                }
            )
        heading_paths[index] = [item[1] for item in stack]

    if text.startswith("---\n"):
        closing = text.find("\n---", 4)
        if closing == -1:
            result["quality_flags"].append(
                {"code": "PARSE_WARNING", "severity": "WARNING", "message": "Unclosed front matter block"}
            )
    if re.search(r"<script\b|onerror\s*=|javascript:", text, re.IGNORECASE):
        result["quality_flags"].append(
            {
                "code": "UNSAFE_MARKUP",
                "severity": "BLOCKING",
                "message": "Potential executable HTML or script content found; exclude from active retrieval",
            }
        )
    injection_matches = list(INJECTION_RE.finditer(text))
    if injection_matches:
        result["quality_flags"].append(
            {
                "code": "PROMPT_INJECTION_SUSPECTED",
                "severity": "BLOCKING",
                "message": f"Instruction-like content detected at {len(injection_matches)} location(s)",
                "match_count": len(injection_matches),
            }
        )

    blocks: list[dict[str, Any]] = []
    i = 0
    table_index = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() or HEADING_RE.match(line):
            i += 1
            continue
        start = i
        if _is_table_start(lines, i):
            table_lines = [lines[i], lines[i + 1]]
            i += 2
            while i < len(lines) and lines[i].strip() and "|" in lines[i] and not HEADING_RE.match(lines[i]):
                table_lines.append(lines[i])
                i += 1
            headers = _split_table_row(table_lines[0])
            rows = [_split_table_row(row) for row in table_lines[2:]]
            table_index += 1
            table = {"headers": headers, "rows": rows, "table_index": table_index}
            block_text = "\n".join(table_lines)
            blocks.append(
                {
                    "line_start": start + 1,
                    "line_end": i,
                    "heading_path": heading_paths[start],
                    "text": block_text,
                    "block_kind": "table",
                    "table": table,
                    "table_index": table_index,
                }
            )
            result["tables"].append(
                {
                    "table_index": table_index,
                    "line_start": start + 1,
                    "line_end": i,
                    "section_path": heading_paths[start],
                    **table,
                }
            )
            continue
        fence = FENCE_RE.match(line)
        if fence:
            fence_marker = fence.group(1)
            i += 1
            body: list[str] = []
            closed = False
            while i < len(lines):
                if lines[i].lstrip().startswith(fence_marker[0] * len(fence_marker)):
                    closed = True
                    i += 1
                    break
                body.append(lines[i])
                i += 1
            if not closed:
                result["quality_flags"].append(
                    {
                        "code": "PARSE_WARNING",
                        "severity": "WARNING",
                        "message": f"Unclosed fenced block beginning at line {start + 1}",
                    }
                )
            blocks.append(
                {
                    "line_start": start + 1,
                    "line_end": i,
                    "heading_path": heading_paths[start],
                    "text": "\n".join(body),
                    "block_kind": "fenced_formula" if "=" in "\n".join(body) else "fenced",
                }
            )
            continue
        if ORDERED_RE.match(line) or LIST_RE.match(line):
            ordered = bool(ORDERED_RE.match(line))
            i += 1
            while i < len(lines) and lines[i].strip() and (ORDERED_RE.match(lines[i]) or LIST_RE.match(lines[i])):
                i += 1
            blocks.append(
                {
                    "line_start": start + 1,
                    "line_end": i,
                    "heading_path": heading_paths[start],
                    "text": "\n".join(lines[start:i]),
                    "block_kind": "ordered_list" if ordered else "list",
                }
            )
            continue
        i += 1
        while i < len(lines):
            if not lines[i].strip() or HEADING_RE.match(lines[i]) or _is_table_start(lines, i) or FENCE_RE.match(lines[i]):
                break
            if ORDERED_RE.match(lines[i]) or LIST_RE.match(lines[i]):
                break
            i += 1
        blocks.append(
            {
                "line_start": start + 1,
                "line_end": i,
                "heading_path": heading_paths[start],
                "text": "\n".join(lines[start:i]),
                "block_kind": "paragraph",
            }
        )

    for block in blocks:
        if not normalize_text(block["text"]):
            continue
        candidate = _candidate(block, source)
        result["candidates"].append(candidate)
        result["source_locations"].append(candidate["location"])

    result["stats"] = {
        "line_count": len(lines),
        "character_count": len(text),
        "heading_count": len(result["headings"]),
        "table_count": len(result["tables"]),
        "block_count": len(blocks),
        "candidate_count": len(result["candidates"]),
        "injection_match_count": len(injection_matches),
    }
    return result
