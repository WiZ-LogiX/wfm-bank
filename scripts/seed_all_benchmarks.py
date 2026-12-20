"""
Generate and Seed Complete Evaluation Benchmark Set (~50 Questions)
===================================================================
Produces 48 high-fidelity questions (4 per topic across all 12 approved WFM topics)
spanning all 5 cognitive levels: RECALL, UNDERSTAND, APPLY, ANALYZE, DECIDE.

Grounded in 1,004 approved knowledge records with verified source locations,
diagnostic distractors, and deterministic math calculations.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Mapping

from wfm_curation.store import KnowledgeCurationStore
from wfm_calculations import execute_calculation
from wfm_questions.catalog import KnowledgeSourceCatalog
from wfm_questions.service import QuestionBankService
from wfm_questions.store import QuestionBankStore
from wfm_questions.validation import QuestionDuplicateDetector, QuestionQualityValidator


def load_catalog_and_records():
    cache_path = Path("actual_ingestion_output/approved_records_sample.json")
    if not cache_path.exists():
        raise FileNotFoundError("approved_records_sample.json not found")
    with open(cache_path) as f:
        records = json.load(f)

    c_store = KnowledgeCurationStore("ask_wfm.sqlite3")
    records = c_store.apply_to_records(records)
    catalog = KnowledgeSourceCatalog(records)
    return catalog, records


def get_topic_map(records: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    by_topic: dict[str, list[dict[str, Any]]] = {}
    for r in records:
        if str(r.get("approval_status", "")).upper() == "APPROVED":
            t = str(r.get("primary_topic", "")).strip()
            if t:
                by_topic.setdefault(t, []).append(r)
    return by_topic


def ref_for(record: dict[str, Any]) -> list[dict[str, str]]:
    kv_id = record.get("knowledge_version_id")
    for s in record.get("source_references", []):
        loc_id = s.get("source_location_id")
        if kv_id and loc_id:
            return [{"knowledge_version_id": kv_id, "source_location_id": loc_id}]
    loc_id = record.get("source_location_id")
    if kv_id and loc_id:
        return [{"knowledge_version_id": kv_id, "source_location_id": loc_id}]
    raise ValueError(f"No source location found for {kv_id}")
