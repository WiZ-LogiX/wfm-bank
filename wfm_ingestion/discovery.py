from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable

from .utils import (
    SOURCE_LIKE_UNSUPPORTED_EXTENSIONS,
    SUPPORTED_EXTENSIONS,
    iso_mtime,
    sha256_file,
    stable_id,
)


IGNORED_DIRECTORIES = {
    ".git",
    ".codex",
    ".agents",
    "__pycache__",
    ".pytest_cache",
    "node_modules",
}


def _iter_files(root: Path) -> Iterable[Path]:
    if root.is_file():
        yield root
        return
    if not root.is_dir():
        return
    for current, directories, filenames in os.walk(root, topdown=True, followlinks=False):
        directories[:] = sorted(
            directory for directory in directories if directory not in IGNORED_DIRECTORIES
        )
        for filename in sorted(filenames):
            yield Path(current) / filename


def _source_key(path: Path) -> str:
    return str(path.resolve())


def discover_sources(roots: Iterable[str | Path]) -> dict:
    """Discover supported files deterministically without touching their contents."""

    supported: list[dict] = []
    unsupported: list[dict] = []
    ignored_count = 0
    seen: set[str] = set()

    for raw_root in roots:
        root = Path(raw_root).expanduser().resolve()
        for candidate in _iter_files(root):
            path = candidate.resolve()
            key = str(path)
            if key in seen:
                continue
            seen.add(key)
            extension = path.suffix.casefold()
            if extension in SUPPORTED_EXTENSIONS:
                source_type = SUPPORTED_EXTENSIONS[extension]
                source_document_id = stable_id("source_document", source_type, key)
                content_hash = sha256_file(path)
                revision_id = stable_id("source_revision", source_document_id, content_hash)
                supported.append(
                    {
                        "path": str(path),
                        "filename": path.name,
                        "extension": extension,
                        "source_type": source_type,
                        "source_document_id": source_document_id,
                        "source_revision_id": revision_id,
                        "content_hash": content_hash,
                        "size_bytes": path.stat().st_size,
                        "modified_at": iso_mtime(path),
                    }
                )
            elif extension in SOURCE_LIKE_UNSUPPORTED_EXTENSIONS:
                unsupported.append(
                    {
                        "path": str(path),
                        "filename": path.name,
                        "extension": extension,
                        "reason": SOURCE_LIKE_UNSUPPORTED_EXTENSIONS[extension],
                    }
                )
            else:
                ignored_count += 1

    supported.sort(key=lambda item: item["path"])
    unsupported.sort(key=lambda item: item["path"])
    return {
        "supported": supported,
        "unsupported": unsupported,
        "ignored_file_count": ignored_count,
        "ignored_directories": sorted(IGNORED_DIRECTORIES),
    }
