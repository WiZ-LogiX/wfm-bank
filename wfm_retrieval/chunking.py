from __future__ import annotations

import re
from typing import Any

from wfm_ingestion.utils import stable_id

# Target chunk size in tokens (approximate, based on whitespace-separated words)
TARGET_CHUNK_TOKENS = 600
MAX_CHUNK_TOKENS = 900
CHUNK_OVERLAP_TOKENS = 80

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")
_PARAGRAPH_SPLIT = re.compile(r"\n\s*\n")


def _word_count(text: str) -> int:
    return len(text.split())


def _split_sentences(text: str) -> list[str]:
    """Split text into sentences, preserving whitespace boundaries."""
    parts = _SENTENCE_SPLIT.split(text.strip())
    return [p.strip() for p in parts if p.strip()]


def _split_paragraphs(text: str) -> list[str]:
    """Split text into paragraphs."""
    parts = _PARAGRAPH_SPLIT.split(text.strip())
    return [p.strip().replace("\n", " ") for p in parts if p.strip()]


def _greedy_pack(items: list[str], max_tokens: int, overlap: int) -> list[str]:
    """Pack items into chunks of roughly max_tokens, with overlap between chunks."""
    chunks: list[str] = []
    current: list[str] = []
    current_tokens = 0

    for item in items:
        item_tokens = _word_count(item)
        if current and current_tokens + item_tokens > max_tokens:
            chunks.append(" ".join(current))
            # Start new chunk with overlap from previous chunk
            overlap_items: list[str] = []
            overlap_tokens = 0
            for prev in reversed(current):
                prev_tokens = _word_count(prev)
                if overlap_tokens + prev_tokens > overlap:
                    break
                overlap_items.insert(0, prev)
                overlap_tokens += prev_tokens
            current = overlap_items + [item]
            current_tokens = overlap_tokens + item_tokens
        else:
            current.append(item)
            current_tokens += item_tokens

    if current:
        chunks.append(" ".join(current))

    return chunks


def chunk_record(record: dict[str, Any]) -> list[dict[str, Any]]:
    """Split a knowledge record into claim-aware chunks.

    Each chunk preserves the original record's provenance (source references,
    scope, sensitivity, authority) while carrying its own bounded text for
    indexing. Returns at least one chunk per record.
    """
    knowledge_type = str(record.get("knowledge_type", "")).upper()
    content = str(record.get("normalized_content", "")).strip()
    title = str(record.get("title", "")).strip()
    version_id = str(record.get("knowledge_version_id", ""))

    if not content:
        return [
            {
                "chunk_id": stable_id("chunk", version_id, "0"),
                "chunk_index": 0,
                "chunk_type": knowledge_type.lower() or "unknown",
                "content": content,
                "title": title,
                "source_location_id": None,
            }
        ]

    chunks: list[dict[str, Any]] = []

    if knowledge_type == "PROCEDURE":
        step_chunks = _split_procedure_steps(content)
        chunk_index = 0
        for step_text in step_chunks:
            sub_chunks = _greedy_pack(
                _split_sentences(step_text), TARGET_CHUNK_TOKENS, CHUNK_OVERLAP_TOKENS
            )
            for sub in sub_chunks:
                chunks.append(
                    {
                        "chunk_id": stable_id("chunk", version_id, str(chunk_index)),
                        "chunk_index": chunk_index,
                        "chunk_type": "procedure_step",
                        "content": sub,
                        "title": f"{title} (step {chunk_index + 1})",
                        "source_location_id": None,
                    }
                )
                chunk_index += 1

    elif knowledge_type == "PROCESS":
        step_chunks = _split_procedure_steps(content)
        chunk_index = 0
        for step_text in step_chunks:
            sub_chunks = _greedy_pack(
                _split_sentences(step_text), TARGET_CHUNK_TOKENS, CHUNK_OVERLAP_TOKENS
            )
            for sub in sub_chunks:
                chunks.append(
                    {
                        "chunk_id": stable_id("chunk", version_id, str(chunk_index)),
                        "chunk_index": chunk_index,
                        "chunk_type": "process_step",
                        "content": sub,
                        "title": f"{title} (step {chunk_index + 1})",
                        "source_location_id": None,
                    }
                )
                chunk_index += 1

    elif knowledge_type in {"FORMULA", "CALCULATION"}:
        chunks.append(
            {
                "chunk_id": stable_id("chunk", version_id, "0"),
                "chunk_index": 0,
                "chunk_type": knowledge_type.lower(),
                "content": content,
                "title": title,
                "source_location_id": None,
            }
        )

    elif knowledge_type == "DEFINITION":
        chunks.append(
            {
                "chunk_id": stable_id("chunk", version_id, "0"),
                "chunk_index": 0,
                "chunk_type": "definition",
                "content": content,
                "title": title,
                "source_location_id": None,
            }
        )

    elif knowledge_type == "FAQ":
        chunks.append(
            {
                "chunk_id": stable_id("chunk", version_id, "0"),
                "chunk_index": 0,
                "chunk_type": "faq",
                "content": content,
                "title": title,
                "source_location_id": None,
            }
        )

    elif knowledge_type == "EXAMPLE":
        chunks.append(
            {
                "chunk_id": stable_id("chunk", version_id, "0"),
                "chunk_index": 0,
                "chunk_type": "worked_example",
                "content": content,
                "title": title,
                "source_location_id": None,
            }
        )

    else:
        paragraphs = _split_paragraphs(content)
        sub_chunks = _greedy_pack(
            paragraphs, TARGET_CHUNK_TOKENS, CHUNK_OVERLAP_TOKENS
        )
        chunk_index = 0
        for sub in sub_chunks:
            chunks.append(
                {
                    "chunk_id": stable_id("chunk", version_id, str(chunk_index)),
                    "chunk_index": chunk_index,
                    "chunk_type": knowledge_type.lower(),
                    "content": sub,
                    "title": title if chunk_index == 0 else f"{title} (part {chunk_index + 1})",
                    "source_location_id": None,
                }
            )
            chunk_index += 1

    return chunks if chunks else [
        {
            "chunk_id": stable_id("chunk", version_id, "0"),
            "chunk_index": 0,
            "chunk_type": "unknown",
            "content": content,
            "title": title,
            "source_location_id": None,
        }
    ]


def _split_procedure_steps(content: str) -> list[str]:
    """Split procedure content into steps by numbered patterns."""
    step_pattern = re.compile(r"^\s*(\d+[\.\)]|[a-z][\.\)]|step\s+\d+[:.]?)\s+", re.IGNORECASE | re.MULTILINE)
    lines = content.split("\n")
    steps: list[str] = []
    current: list[str] = []

    for line in lines:
        if step_pattern.match(line.strip()):
            if current:
                steps.append(" ".join(current).strip())
            current = [line.strip()]
        else:
            if current:
                current.append(line.strip())

    if current:
        steps.append(" ".join(current).strip())

    if not steps:
        steps = _split_paragraphs(content)

    return steps
