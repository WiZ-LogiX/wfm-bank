from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


SUPPORTED_EXTENSIONS = {
    ".xlsx": "XLSX",
    ".xlsm": "XLSX",
    ".csv": "CSV",
    ".md": "MARKDOWN",
    ".markdown": "MARKDOWN",
}

SOURCE_LIKE_UNSUPPORTED_EXTENSIONS = {
    ".xls": "Legacy XLS requires an optional binary spreadsheet parser",
    ".pdf": "PDF ingestion is planned but is not part of this implementation",
    ".docx": "DOCX ingestion is not part of this implementation",
    ".ods": "ODS ingestion is not part of this implementation",
}

WFM_TERMS = (
    "wfm",
    "workforce",
    "forecast",
    "capacity",
    "staffing",
    "schedule",
    "shrinkage",
    "occupancy",
    "utilization",
    "adherence",
    "coverage",
    "requirement",
    "headcount",
    "fte",
    "aht",
    "asa",
    "service level",
    "intraday",
    "real-time",
    "rtm",
    "queue",
    "skill",
    "training",
    "attrition",
    "leaver",
    "vacation",
    "routing",
    "billing",
    "gross margin",
    "ebitda",
    "productivity",
    "formula",
    "calculation",
    "definition",
    "procedure",
)

CONTENT_KEYWORDS = (
    "definition",
    "defination",
    "meaning",
    "assumption",
    "example",
    "worked example",
    "formula",
    "calculation",
    "rule",
    "procedure",
    "process",
    "faq",
    "question",
    "answer",
    "step",
    "input",
    "output",
    "requirement",
    "staffing",
    "gap",
    "capacity",
    "training",
    "shrinkage",
    "service level",
    "occupancy",
    "aht",
    "fte",
    "forecast",
)


def stable_id(prefix: str, *parts: Any) -> str:
    """Return a deterministic, readable ID for a logical derived record."""

    payload = "\x1f".join(str(part) for part in (prefix, *parts))
    return f"{prefix}_{hashlib.sha256(payload.encode('utf-8')).hexdigest()[:32]}"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def normalize_text(value: Any) -> str:
    if value is None:
        return ""
    text = unicodedata.normalize("NFKC", str(value))
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    return "\n".join(lines).strip()


def canonical_text(value: Any) -> str:
    """Normalize text for stable comparisons without destroying source text."""

    return re.sub(r"\s+", " ", normalize_text(value)).strip().casefold()


def normalize_formula(formula: Any) -> str:
    if formula is None:
        return ""
    text = normalize_text(formula).upper()
    text = re.sub(r"'[^']+'!", "SHEET!", text)
    text = re.sub(r"\$?[A-Z]{1,3}\$?\d+", "CELL", text)
    text = re.sub(r"\b\d+(?:\.\d+)?\b", "NUM", text)
    return text


def iso_mtime(path: Path) -> str:
    return datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).isoformat()


def json_dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def first_nonempty(values: Iterable[Any]) -> str:
    for value in values:
        text = normalize_text(value)
        if text:
            return text
    return ""


def contains_wfm_term(value: Any) -> bool:
    text = canonical_text(value)
    return any(term in text for term in WFM_TERMS)


def contains_content_keyword(value: Any) -> bool:
    text = canonical_text(value)
    return any(term in text for term in CONTENT_KEYWORDS)


def safe_excerpt(value: Any, limit: int = 1200) -> str:
    text = normalize_text(value)
    if len(text) <= limit:
        return text
    return f"{text[: limit - 3]}..."


def sorted_unique(values: Iterable[str]) -> list[str]:
    return sorted({value for value in values if value})
