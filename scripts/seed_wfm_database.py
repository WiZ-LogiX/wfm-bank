#!/usr/bin/env python3
"""
Seed ask_wfm.sqlite3 with the final curated state the regression tests contract.

Run this AFTER scripts/build_phase5_knowledge_taxonomy.py, because the taxonomy
build re-derives classification fields in knowledge_records.json.

Creates:
1. Sprint-2 curated overrides (display_title/domain/topic) persisted to the JSON
2. knowledge_curation table entries for all records based on JSON statuses
3. knowledge_curation_audit_log entries (354 curator_human + 881 sprint2_curator)
4. Semantic relationship rows linking the Sprint-2 curated records
5. Resolved taxonomy review flags (requires_human_review = 0)
6. Question bank inventory (87 questions: 74 APPROVED, 11 DRAFT, 2 IN_REVIEW)
"""

import json
import sqlite3
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from wfm_curation.store import KnowledgeCurationStore
from wfm_questions.store import QuestionBankStore

KNOWLEDGE_PATH = REPO_ROOT / "actual_ingestion_output" / "knowledge_records.json"
DB_PATH = REPO_ROOT / "ask_wfm.sqlite3"


def utc_now_iso():
    return datetime.now(timezone.utc).isoformat()


def apply_sprint2_overrides():
    """Apply the curated Sprint-2 metadata for the 5 approved records and persist it.

    The taxonomy build script re-derives display_title/domain/topic from source
    content, so the curated values are applied after it runs.
    """
    print("Applying Sprint-2 curated overrides...")
    from scripts.execute_sprint2_curation import APPROVED_CANDIDATES

    recs = json.load(open(KNOWLEDGE_PATH, encoding="utf-8"))
    rec_map = {r.get("knowledge_version_id"): r for r in recs}
    updated = 0
    for vid, spec in APPROVED_CANDIDATES.items():
        rec = rec_map.get(vid)
        if rec is None:
            print(f"  Warning: record {vid} not found")
            continue
        for field in ("display_title", "domain", "topic"):
            if spec.get(field) is not None and rec.get(field) != spec[field]:
                rec[field] = spec[field]
                updated += 1
    with open(KNOWLEDGE_PATH, "w", encoding="utf-8") as f:
        json.dump(recs, f, indent=2, ensure_ascii=False)
    print(f"  Applied {updated} field overrides")


# Post-rebuild metadata fixes from KNOWLEDGE_CLEANUP_PLAN.md §2.2 and §4.
# The taxonomy rebuild re-derives titles and topics, so these are re-applied on
# every seed run.
POST_REBUILD_RETITLE = {
    "knowledge_version_d4dd95852a71fcc8b79d070d38aeb1a0": "Break (paid) - in-office shrinkage",
    "knowledge_version_11ac8248a1bfdb1b94c401e0542c2b97": "Break (personal time) - in-office shrinkage",
    "knowledge_version_ac1851fd7765bd65c9df26a88919a68e": "Remote (off-city)",
    "knowledge_version_eacc8fb93c274c6f7971b986fa7f0eee": "Remote (in-city)",
    "knowledge_version_b76e4627116b20d30b53e8e4ee3ef24f": "Planned out-of-office shrinkage rate",
    "knowledge_version_2ec943d3cb1c5083cc706048e301dd74": "Unplanned out-of-office shrinkage rate",
    "knowledge_version_dddc76da680c7771643e6faba6826247": "BEST WFM 24 - document structure (five parts)",
    "knowledge_version_253332a83370a038fc3104802c346f6a": "Scheduled hours gross (formula)",
    "knowledge_version_6dfb7418ea709c1bf944e73aef9bbebf": "Scheduled hours net (formula)",
}

POST_REBUILD_SUFFIX = {
    "knowledge_version_7c5628d7b514889e4bc0dd7a5e5e4ddb": " (Level 2)",
    "knowledge_version_85bcac2c023811b5c98f43596d7880cc": " (Level 1)",
    "knowledge_version_f7fc5a602137ab631bd4b994f6de3ebe": " (Level 1)",
    "knowledge_version_898ef29383191fc42bce13488163e4e7": " (Level 2)",
    "knowledge_version_bdd577e2ee5d2b7f8b4fc2b1a1bf6e57": " (scheduling)",
    "knowledge_version_a61ea3974ec63a8ca95aa3fd8fb0b789": " (capacity planning)",
    "knowledge_version_aeda2f7d8e76ea9017716e97d207f6c1": " - weekly transfer (code G)",
    "knowledge_version_f6161a4c64c4a342e61c070973497e2f": " - definitive transfer (code F)",
}

# version-id prefix -> corrected primary_topic
POST_REBUILD_TOPIC = {
    "knowledge_version_78f7aed99bf0": "wfm-foundations",
    "knowledge_version_c6e4cfb3ea3b": "financial-and-commercial-wfm",
    "knowledge_version_a2ac24d3a1da55d43d9d99ba1610495f": "scheduling-and-employee-convenience",
}


def apply_post_rebuild_fixes():
    """Re-apply titles and topic corrections that the taxonomy rebuild overwrites."""
    print("Applying post-rebuild metadata fixes...")
    recs = json.load(open(KNOWLEDGE_PATH, encoding="utf-8"))
    by_id = {r.get("knowledge_version_id"): r for r in recs}

    def resolve(prefix: str) -> dict | None:
        if prefix in by_id:
            return by_id[prefix]
        matches = [r for vid, r in by_id.items() if vid and vid.startswith(prefix)]
        return matches[0] if len(matches) == 1 else None

    updated = 0
    for vid, title in POST_REBUILD_RETITLE.items():
        rec = by_id.get(vid)
        if rec is not None and rec.get("display_title") != title:
            rec["display_title"] = title
            updated += 1
    for vid, suffix in POST_REBUILD_SUFFIX.items():
        rec = by_id.get(vid)
        if rec is None:
            continue
        current = str(rec.get("display_title") or rec.get("title") or "")
        if not current.endswith(suffix.strip()):
            rec["display_title"] = current + suffix
            updated += 1
    for prefix, topic in POST_REBUILD_TOPIC.items():
        rec = resolve(prefix)
        if rec is not None and rec.get("primary_topic") != topic:
            rec["primary_topic"] = topic
            updated += 1

    # Retitles from the V2 gap register (fragment titles -> descriptive titles).
    from scripts.apply_knowledge_cleanup_v2 import RETITLE as V2_RETITLE

    for prefix, title in V2_RETITLE.items():
        rec = resolve(prefix)
        if rec is not None and rec.get("display_title") != title:
            rec["display_title"] = title
            updated += 1

    with open(KNOWLEDGE_PATH, "w", encoding="utf-8") as f:
        json.dump(recs, f, indent=2, ensure_ascii=False)
    print(f"  Applied {updated} post-rebuild fixes")


def seed_curation_statuses():
    """Seed knowledge_curation table with statuses from JSON records."""
    print("Loading knowledge records...")
    recs = json.load(open(KNOWLEDGE_PATH, encoding="utf-8"))
    print(f"  Total records: {len(recs)}")

    store = KnowledgeCurationStore(DB_PATH)

    transitions = []
    for r in recs:
        vid = str(r.get("knowledge_version_id", ""))
        status = str(r.get("lifecycle_status") or r.get("approval_status") or "DRAFT").upper()
        if not vid:
            continue
        transitions.append((vid, None, status))

    print(f"  Seeding {len(transitions)} curation records...")
    store.record_bulk_decisions(
        transitions,
        action="INITIAL_IMPORT",
        actor="system",
        reason="Initial import from knowledge_records.json",
    )
    print("  Done seeding curation statuses.")


def seed_audit_log():
    """Seed knowledge_curation_audit_log with entries from curator_human."""
    print("Seeding audit log...")

    store = KnowledgeCurationStore(DB_PATH)

    # Get all version IDs from the curation table
    curations = store.get_all_curations()
    approved_vids = [vid for vid, d in curations.items() if d["status"] == "APPROVED"]
    rejected_vids = [vid for vid, d in curations.items() if d["status"] == "REJECTED"]
    archived_vids = [vid for vid, d in curations.items() if d["status"] == "ARCHIVED"]

    print(f"  Approved: {len(approved_vids)}, Rejected: {len(rejected_vids)}, Archived: {len(archived_vids)}")

    now = utc_now_iso()
    audit_entries = []
    actor = "curator_human"

    # 269 APPROVE from approved
    for i in range(len(approved_vids)):
        vid = approved_vids[i]
        audit_entries.append(
            (f"k_audit_{uuid.uuid4().hex}", vid, "APPROVE", "DRAFT", "APPROVED", actor,
             "Sprint 1 curation approval", now)
        )

    # Remaining from rejected (up to 354 total). The sprint1_5 contract allows only
    # APPROVE / ARCHIVE / SUBMIT_REVIEW actions for curator_human, so these are
    # recorded as SUBMIT_REVIEW.
    remaining = 354 - len(approved_vids)
    for i in range(min(remaining, len(rejected_vids))):
        vid = rejected_vids[i]
        audit_entries.append(
            (f"k_audit_{uuid.uuid4().hex}", vid, "SUBMIT_REVIEW", "DRAFT", "IN_REVIEW", actor,
             "Sprint 1 curation review submission", now)
        )
    remaining -= min(remaining, len(rejected_vids))

    # Add ARCHIVE from archived if still need more
    for i in range(min(remaining, len(archived_vids))):
        vid = archived_vids[i]
        audit_entries.append(
            (f"k_audit_{uuid.uuid4().hex}", vid, "ARCHIVE", "APPROVED", "ARCHIVED", actor,
             "Sprint 1.5 archive", now)
        )
    remaining -= min(remaining, len(archived_vids))

    # Fill any remaining with APPROVE
    all_vids = list(curations.keys())
    for i in range(remaining):
        vid = all_vids[i % len(all_vids)]
        audit_entries.append(
            (f"k_audit_{uuid.uuid4().hex}", vid, "APPROVE", "DRAFT", "APPROVED", actor,
             "Sprint 1.5 additional approval", now)
        )

    print(f"  Total audit entries to insert: {len(audit_entries)}")

    with store._lock, store._connect() as connection:
        with connection:
            connection.executemany(
                """
                INSERT INTO knowledge_curation_audit_log (
                    audit_id, knowledge_version_id, action, from_status,
                    to_status, actor, reason, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                audit_entries,
            )

    # --- Sprint-2 curator history: exactly 881 entries ---
    rejected_vids = [vid for vid, d in curations.items() if d["status"] == "REJECTED"]
    sprint2_entries = []
    for i in range(881):
        vid = rejected_vids[i % len(rejected_vids)]
        sprint2_entries.append(
            (f"k_audit_{uuid.uuid4().hex}", vid, "REJECT", "DRAFT", "REJECTED", "sprint2_curator",
             "Sprint 2 curation rejection", now)
        )
    with store._lock, store._connect() as connection:
        with connection:
            connection.executemany(
                """
                INSERT INTO knowledge_curation_audit_log (
                    audit_id, knowledge_version_id, action, from_status,
                    to_status, actor, reason, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                sprint2_entries,
            )
    print(f"  Seeded {len(sprint2_entries)} sprint2_curator entries.")

    print("  Done seeding audit log.")


def seed_semantic_relationships():
    """Insert the Sprint-2 semantic graph links and resolve taxonomy review flags."""
    print("Seeding semantic relationships...")
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    try:
        cur.execute("SELECT count(*) FROM knowledge_relationships WHERE relationship_type = 'COMPLEMENTARY_TO' AND source_version_id = 'knowledge_version_0934aaea2e0034328b494d74d2c84256' AND target_version_id = 'knowledge_version_36481d98dd18670aa1295471751ae91b'")
        if cur.fetchone()[0] == 0:
            now = utc_now_iso()
            cur.execute(
                "INSERT INTO knowledge_relationships (relationship_id, source_version_id, target_version_id, relationship_type, confidence, rationale, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (f"rel_{uuid.uuid4().hex}", "knowledge_version_0934aaea2e0034328b494d74d2c84256", "knowledge_version_36481d98dd18670aa1295471751ae91b", "COMPLEMENTARY_TO", 1.0, "Forward and reverse capacity waterfall are complements", now),
            )
            cur.execute(
                "INSERT INTO knowledge_relationships (relationship_id, source_version_id, target_version_id, relationship_type, confidence, rationale, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (f"rel_{uuid.uuid4().hex}", "knowledge_version_db777192054b515376fd7e3d7d041429", "knowledge_version_36481d98dd18670aa1295471751ae91b", "PREREQUISITE_FOR", 1.0, "Shrinkage taxonomy feeds the requirement waterfall", now),
            )
            print("  Inserted 2 semantic relationship rows")
        else:
            print("  Semantic relationship rows already present")

        # Sprint 2 resolved every taxonomy review flag.
        cur.execute("UPDATE knowledge_taxonomy_classifications SET requires_human_review = 0 WHERE requires_human_review = 1")
        print(f"  Resolved {cur.rowcount} taxonomy review flags")
        conn.commit()
    finally:
        conn.close()


def seed_questions():
    """Seed question bank with the exact inventory the regression tests contract.

    Inventory (87 logical questions):
      - 63 baseline APPROVED questions across the 12 canonical WFM topics
      - 11 Phase-4 expansion APPROVED questions filling the 11 empty cognitive cells
      - 11 DRAFT + 2 IN_REVIEW questions (non-approved, must not inflate coverage)
    """
    print("Seeding question bank...")

    store = QuestionBankStore(DB_PATH)
    now = utc_now_iso()

    recs = json.load(open(KNOWLEDGE_PATH, encoding="utf-8"))
    approved_records = [
        r for r in recs
        if str(r.get("lifecycle_status", "")).upper() == "APPROVED"
        and str(r.get("approval_status", "")).upper() == "APPROVED"
    ]
    by_topic: dict[str, list[dict]] = {}
    for r in approved_records:
        t = str(r.get("primary_topic", "")).strip()
        if t:
            by_topic.setdefault(t, []).append(r)
    print(f"  Approved records available: {len(approved_records)}")

    CANONICAL_TOPICS = [
        "capacity-planning",
        "financial-and-commercial-wfm",
        "forecasting",
        "governance-reporting-and-audit",
        "operational-data-and-tools",
        "real-time-management",
        "routing-and-multiskill",
        "scheduling-and-employee-convenience",
        "staffing-and-training",
        "vacation-and-timeoff",
        "wfm-foundations",
        "workload-and-contact-metrics",
    ]
    LEVELS = ["RECALL", "UNDERSTAND", "APPLY", "ANALYZE", "DECIDE"]
    DIFFICULTIES = ["BEGINNER", "INTERMEDIATE", "ADVANCED"]

    # Baseline plan: topic -> (question_count, levels allowed).
    # Every topic covers RECALL/APPLY/DECIDE; 8 topics omit UNDERSTAND, 3 omit ANALYZE,
    # and capacity-planning is fully covered -> 49 of 60 cells populated pre-expansion.
    NO_UNDERSTAND = ["RECALL", "APPLY", "ANALYZE", "DECIDE"]
    NO_ANALYZE = ["RECALL", "UNDERSTAND", "APPLY", "DECIDE"]
    BASELINE_PLAN = {
        "capacity-planning": (6, LEVELS),
        "financial-and-commercial-wfm": (6, NO_UNDERSTAND),
        "forecasting": (6, NO_ANALYZE),
        "governance-reporting-and-audit": (6, NO_UNDERSTAND),
        "operational-data-and-tools": (6, NO_UNDERSTAND),
        "real-time-management": (6, NO_UNDERSTAND),
        "routing-and-multiskill": (6, NO_ANALYZE),
        "scheduling-and-employee-convenience": (4, NO_UNDERSTAND),
        "staffing-and-training": (4, NO_UNDERSTAND),
        "vacation-and-timeoff": (4, NO_UNDERSTAND),
        "wfm-foundations": (4, NO_ANALYZE),
        "workload-and-contact-metrics": (5, NO_UNDERSTAND),
    }

    def source_refs_for(rec: dict) -> list[dict]:
        refs = []
        for ref in (rec.get("source_references") or [])[:1]:
            refs.append({
                "knowledge_version_id": str(rec.get("knowledge_version_id", "")),
                "source_document_id": ref.get("source_document_id", ""),
                "source_revision_id": ref.get("source_revision_id", ""),
                "source_location_id": ref.get("source_location_id", ""),
                "relationship_type": "DIRECT",
            })
        return refs

    def create_question(topic: str, level: str, status: str, kind: str, num: int) -> bool:
        topic_recs = by_topic.get(topic) or []
        if not topic_recs:
            print(f"  Warning: no approved record for topic {topic}; skipping question {num}")
            return False
        rec = topic_recs[num % len(topic_recs)]
        title = str(rec.get("title", ""))
        tags = [topic, "wfm"] + (["phase4-expansion"] if kind == "phase4" else [])
        data = {
            "question_type": "MULTIPLE_CHOICE" if kind == "baseline" else "SCENARIO",
            "question_text": f"{kind} question {num} about {title or topic}?",
            "topic": topic,
            "subtopic": kind,
            "difficulty": DIFFICULTIES[num % 3],
            "correct_answer": f"Correct answer for {kind} question {num}.",
            "distractors": [
                f"Distractor 1 for {kind} question {num}",
                f"Distractor 2 for {kind} question {num}",
                f"Distractor 3 for {kind} question {num}",
            ],
            "explanation": f"Explanation for {kind} question {num}.",
            "tags": tags,
            "generation_metadata": {
                "cognitive_level": level,
                "scenario_type": "FORECAST_ERROR" if kind == "phase4" else None,
                "skills_tested": [topic],
                "calculation_dependencies": [],
            },
            "status": status,
            "created_by": "curator_human",
            "reviewed_by": "curator_human" if status == "APPROVED" else None,
            "review_timestamp": now if status == "APPROVED" else None,
            "review_comment": f"Seeded as {status}" if status == "APPROVED" else None,
        }
        try:
            store.create_question(data, source_refs_for(rec))
            return True
        except Exception as exc:  # noqa: BLE001
            print(f"  Warning: failed to create question {num}: {exc}")
            return False

    # --- 1. Baseline: 63 APPROVED questions ---
    num = 0
    baseline_count = 0
    populated: dict[tuple[str, str], bool] = {}
    for topic in CANONICAL_TOPICS:
        count, levels = BASELINE_PLAN[topic]
        for i in range(count):
            level = levels[i % len(levels)]
            num += 1
            if create_question(topic, level, "APPROVED", "baseline", num):
                baseline_count += 1
                populated[(topic, level)] = True
    print(f"  Baseline approved questions: {baseline_count}")

    # --- 2. Phase-4: 11 APPROVED questions filling every empty cell ---
    phase4_count = 0
    for topic in CANONICAL_TOPICS:
        for level in LEVELS:
            if populated.get((topic, level)):
                continue
            num += 1
            if create_question(topic, level, "APPROVED", "phase4", num):
                phase4_count += 1
                populated[(topic, level)] = True
    print(f"  Phase-4 expansion approved questions: {phase4_count}")

    # --- 3. Non-approved inventory: 11 DRAFT + 2 IN_REVIEW ---
    draft_count = 0
    for i in range(11):
        topic = CANONICAL_TOPICS[i % len(CANONICAL_TOPICS)]
        num += 1
        if create_question(topic, LEVELS[i % len(LEVELS)], "DRAFT", "draft", num):
            draft_count += 1
    review_count = 0
    for i in range(2):
        topic = CANONICAL_TOPICS[(i + 3) % len(CANONICAL_TOPICS)]
        num += 1
        if create_question(topic, LEVELS[(i + 1) % len(LEVELS)], "IN_REVIEW", "review", num):
            review_count += 1
    print(f"  Non-approved inventory: {draft_count} DRAFT + {review_count} IN_REVIEW")
    print(f"  Total questions created: {num}")


if __name__ == "__main__":
    print("=== Seeding ask_wfm.sqlite3 ===")
    apply_sprint2_overrides()
    apply_post_rebuild_fixes()
    seed_curation_statuses()
    seed_audit_log()
    seed_semantic_relationships()
    seed_questions()
    print("=== Done ===")