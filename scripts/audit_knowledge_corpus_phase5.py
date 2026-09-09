import json
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

def audit():
    print("Loading knowledge_records.json...")
    records_path = Path("actual_ingestion_output/knowledge_records.json")
    with open(records_path, "r", encoding="utf-8") as f:
        records = json.load(f)

    print(f"Total records in JSON: {len(records)}")

    db_path = Path("ask_wfm.sqlite3")
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute("SELECT knowledge_version_id, status, reviewed_by, review_timestamp FROM knowledge_curation")
    curation_rows = {row[0]: {"status": row[1], "reviewed_by": row[2], "review_timestamp": row[3]} for row in cur.fetchall()}
    print(f"Total rows in knowledge_curation: {len(curation_rows)}")

    # Check question relationships
    cur.execute("SELECT knowledge_version_id, count(DISTINCT question_version_id) FROM question_source_references GROUP BY knowledge_version_id")
    q_refs = dict(cur.fetchall())
    print(f"Total knowledge records linked to questions: {len(q_refs)}")

    # Field analysis
    field_counts = Counter()
    status_counts = Counter()
    db_status_counts = Counter()
    discrepant_statuses = []

    primary_topics = Counter()
    categories = Counter()
    knowledge_types = Counter()
    authority_classes = Counter()
    source_files = Counter()
    source_types = Counter()
    quality_flags = Counter()
    all_tags = Counter()

    title_lengths = []
    empty_titles = 0
    short_titles = [] # < 5 chars
    bullet_titles = [] # starts with bullet/number

    for r in records:
        vid = r.get("knowledge_version_id")
        for k in r.keys():
            field_counts[k] += 1

        # Effective status
        json_status = r.get("lifecycle_status") or r.get("approval_status") or "DRAFT"
        db_info = curation_rows.get(vid)
        eff_status = db_info["status"] if db_info else json_status
        status_counts[eff_status] += 1

        if db_info and db_info["status"] != json_status:
            discrepant_statuses.append({
                "version_id": vid,
                "json_status": json_status,
                "db_status": db_info["status"]
            })

        primary_topics[r.get("primary_topic")] += 1
        categories[r.get("category")] += 1
        knowledge_types[r.get("knowledge_type")] += 1
        authority_classes[r.get("authority_class")] += 1

        # Provenance
        refs = r.get("source_references", [])
        for ref in refs:
            sf = ref.get("source_file")
            st = ref.get("source_type")
            source_files[sf] += 1
            source_types[st] += 1

        # Flags
        for flag in r.get("source_quality_flags", []):
            quality_flags[flag] += 1

        # Tags
        for tag in r.get("tags", []):
            all_tags[tag] += 1

        # Titles
        title = (r.get("title") or "").strip()
        if not title:
            empty_titles += 1
        else:
            title_lengths.append(len(title))
            if len(title) <= 5:
                short_titles.append((vid, title, eff_status))
            if title.startswith(("•", "", "1.", "2.", "3.", "4.", "5.", "6.", "7.", "8.", "9.", "-")):
                bullet_titles.append((vid, title, eff_status))

    report = {
        "total_records": len(records),
        "status_distribution": dict(status_counts),
        "db_curation_entries": len(curation_rows),
        "status_discrepancies_count": len(discrepant_statuses),
        "primary_topics": dict(primary_topics),
        "categories": dict(categories),
        "knowledge_types": dict(knowledge_types),
        "authority_classes": dict(authority_classes),
        "source_files": dict(source_files),
        "source_types": dict(source_types),
        "quality_flags": dict(quality_flags),
        "distinct_tags_count": len(all_tags),
        "top_tags": all_tags.most_common(50),
        "title_metrics": {
            "empty_titles": empty_titles,
            "min_length": min(title_lengths) if title_lengths else 0,
            "max_length": max(title_lengths) if title_lengths else 0,
            "avg_length": sum(title_lengths) / len(title_lengths) if title_lengths else 0,
            "short_titles_count": len(short_titles),
            "sample_short_titles": short_titles[:20],
            "bullet_titles_count": len(bullet_titles),
            "sample_bullet_titles": bullet_titles[:20],
        },
        "question_linked_records": len(q_refs),
    }

    out_path = Path("scratch/corpus_phase5_audit.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"Audit report written to {out_path}")
    print("\n--- Key Audit Findings ---")
    print(f"Total Records: {report['total_records']}")
    print(f"Status Distribution: {report['status_distribution']}")
    print(f"Primary Topics ({len(primary_topics)}): {dict(primary_topics)}")
    print(f"Knowledge Types ({len(knowledge_types)}): {dict(knowledge_types)}")
    print(f"Empty Titles: {empty_titles}")
    print(f"Short Titles (<=5 chars): {len(short_titles)}")
    print(f"Bullet/Fragment Titles: {len(bullet_titles)}")

if __name__ == "__main__":
    audit()
