from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def isolated_database_path(test_case: unittest.TestCase) -> Path:
    """Return a temp copy of the repo database so tests never write to the tracked file."""
    tempdir = tempfile.TemporaryDirectory(prefix="wfm-bank-test-db-")
    test_case.addClassCleanup(tempdir.cleanup)
    target = Path(tempdir.name) / "ask_wfm.sqlite3"
    source = REPO_ROOT / "ask_wfm.sqlite3"
    if source.exists():
        shutil.copy2(source, target)
    return target
