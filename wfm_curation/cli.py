from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Sequence

from .models import CurationError
from .service import KnowledgeCurationService
from .store import KnowledgeCurationStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wfm_curation",
        description="CLI utility for WFM Knowledge curation, approval, and audit management",
    )
    parser.add_argument(
        "--knowledge-json",
        default=os.environ.get("WFM_KNOWLEDGE_JSON", "actual_ingestion_output/knowledge_records.json"),
        help="Path to normalized knowledge JSON",
    )
    parser.add_argument(
        "--database",
        default=os.environ.get("WFM_ASK_DB", "ask_wfm.sqlite3"),
        help="Path to SQLite database",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # stats
    subparsers.add_parser("stats", help="Display knowledge base curation statistics")

    # list
    list_p = subparsers.add_parser("list", help="List knowledge records awaiting or under review")
    list_p.add_argument("--status", default="DRAFT", help="Filter by status (DRAFT, IN_REVIEW, APPROVED, REJECTED, ARCHIVED, ALL)")
    list_p.add_argument("--topic", default=None, help="Filter by primary topic")
    list_p.add_argument("--source", default=None, help="Filter by source file substring")
    list_p.add_argument("--type", default=None, help="Filter by knowledge type (DEFINITION, FORMULA, etc.)")
    list_p.add_argument("--query", "-q", default=None, help="Search text query")
    list_p.add_argument("--page", type=int, default=1, help="Page number")
    list_p.add_argument("--page-size", type=int, default=20, help="Page size (default 20)")

    # show
    show_p = subparsers.add_parser("show", help="Inspect a specific knowledge record in detail")
    show_p.add_argument("version_id", help="Knowledge version ID to inspect")

    # approve
    app_p = subparsers.add_parser("approve", help="Approve a knowledge record")
    app_p.add_argument("version_id", help="Knowledge version ID")
    app_p.add_argument("--actor", required=True, help="Curator username or email")
    app_p.add_argument("--reason", "--notes", dest="reason", default=None, help="Approval justification")

    # reject
    rej_p = subparsers.add_parser("reject", help="Reject a knowledge record")
    rej_p.add_argument("version_id", help="Knowledge version ID")
    rej_p.add_argument("--actor", required=True, help="Curator username or email")
    rej_p.add_argument("--reason", "--notes", dest="reason", default=None, help="Rejection reason")

    # archive
    arc_p = subparsers.add_parser("archive", help="Archive a knowledge record")
    arc_p.add_argument("version_id", help="Knowledge version ID")
    arc_p.add_argument("--actor", required=True, help="Curator username or email")
    arc_p.add_argument("--reason", "--notes", dest="reason", default=None, help="Archive reason")

    # submit
    subm_p = subparsers.add_parser("submit", help="Submit a draft record for review")
    subm_p.add_argument("version_id", help="Knowledge version ID")
    subm_p.add_argument("--actor", required=True, help="Curator username or email")
    subm_p.add_argument("--reason", "--notes", dest="reason", default=None, help="Submission note")

    # bulk-approve
    bulk_p = subparsers.add_parser("bulk-approve", help="Safely bulk-approve records matching filters")
    bulk_p.add_argument("--source", default=None, help="Filter by source file substring")
    bulk_p.add_argument("--topic", default=None, help="Filter by primary topic")
    bulk_p.add_argument("--type", default=None, help="Filter by knowledge type")
    bulk_p.add_argument("--authority", default=None, help="Filter by authority class")
    bulk_p.add_argument("--exclude-flags", action="store_true", help="Exclude records with quality flags")
    bulk_p.add_argument("--actor", default="wfm_admin", help="Curator username or email")
    bulk_p.add_argument("--reason", "--notes", dest="reason", default=None, help="Bulk approval justification")
    bulk_p.add_argument("--confirm", action="store_true", help="Explicit confirmation to commit bulk approval")

    # bootstrap
    boot_p = subparsers.add_parser("bootstrap", help="Seed/bootstrap verified foundational WFM global standard records")
    boot_p.add_argument("--actor", default="system_bootstrap", help="Actor name")
    boot_p.add_argument("--reason", "--notes", dest="reason", default=None, help="Bootstrap note")
    boot_p.add_argument("--confirm", action="store_true", help="Explicit confirmation to execute bootstrap")

    # audit
    aud_p = subparsers.add_parser("audit", help="Show curation audit history")
    aud_p.add_argument("--version-id", default=None, help="Filter by knowledge version ID")
    aud_p.add_argument("--limit", type=int, default=50, help="Max entries to show")

    # queue
    queue_p = subparsers.add_parser("queue", help="Display prioritized curation work queue")
    queue_p.add_argument("--tier", default=None, help="Filter by tier (TIER_1, TIER_2, TIER_3, TIER_4, TIER_5)")
    queue_p.add_argument("--state", default=None, help="Filter by state (READY_FOR_REVIEW, BLOCKED_NEEDS_CLEANUP, CANDIDATE_FOR_REJECTION)")
    queue_p.add_argument("--topic", default=None, help="Filter by primary topic")
    queue_p.add_argument("--source", default=None, help="Filter by source file substring")
    queue_p.add_argument("--status", default="DRAFT", help="Filter by record status (default: DRAFT)")
    queue_p.add_argument("--limit", type=int, default=20, help="Max items to show (default 20)")
    queue_p.add_argument("--offset", type=int, default=0, help="Offset for pagination (default 0)")

    return parser


def load_service(knowledge_path_str: str, db_path_str: str) -> KnowledgeCurationService:
    k_path = Path(knowledge_path_str).expanduser().resolve()
    if not k_path.exists():
        print(f"Error: Knowledge file not found: {k_path}", file=sys.stderr)
        sys.exit(1)

    print(f"Loading knowledge records from {k_path.name}...")
    payload = json.loads(k_path.read_text(encoding="utf-8"))
    records = payload if isinstance(payload, list) else payload.get("knowledge_records", [])
    store = KnowledgeCurationStore(db_path_str)
    service = KnowledgeCurationService(records, store)
    return service


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        service = load_service(args.knowledge_json, args.database)

        if args.command == "stats":
            stats = service.get_statistics()
            print("\n=== WFM Knowledge Base Statistics ===")
            print(f"Total Records:       {stats['total_records']:,}")
            print(f"Approval Percentage: {stats['approval_percentage']}%\n")
            print("Status Breakdown:")
            for status, count in sorted(stats["status_counts"].items()):
                print(f"  {status:<12}: {count:,}")
            print("\nTop Topics:")
            for topic, count in list(stats["records_by_topic"].items())[:10]:
                print(f"  {topic:<35}: {count:,}")
            print("\nTop Sources:")
            for src, count in list(stats["records_by_source"].items())[:8]:
                print(f"  {src:<45}: {count:,}")
            print()
            return 0

        elif args.command == "list":
            res = service.list_records({
                "status": args.status,
                "topic": args.topic,
                "source": args.source,
                "type": args.type,
                "q": args.query,
                "page": args.page,
                "page_size": args.page_size,
            })
            print(f"\nShowing {len(res['items'])} of {res['total']} records (Page {res['page']} of {res['total_pages']}):")
            print("-" * 90)
            for item in res["items"]:
                v_id = item["knowledge_version_id"]
                title = item["title"] or "Untitled"
                ktype = item["knowledge_type"]
                status = item["status"]
                topic = item["primary_topic"]
                print(f"[{status}] {v_id} | {ktype:<10} | {topic} | {title}")
                if item["content_preview"]:
                    print(f"    Preview: {item['content_preview'][:100]}")
            print("-" * 90)
            return 0

        elif args.command == "show":
            rec = service.get_record(args.version_id)
            if not rec:
                print(f"Error: Record not found: {args.version_id}", file=sys.stderr)
                return 1
            print(f"\n=== Knowledge Record {rec['knowledge_version_id']} ===")
            print(f"Title:           {rec['title']}")
            print(f"Canonical Key:   {rec['canonical_key']}")
            print(f"Type:            {rec['knowledge_type']}")
            print(f"Status:          {rec['status']}")
            print(f"Topic:           {rec['primary_topic']}")
            print(f"Authority:       {rec['authority_class']}")
            print(f"Sensitivity:     {rec['sensitivity']}")
            print("\nNormalized Content:")
            print(f"  {rec['normalized_content']}")
            print("\nProvenance:")
            for prov in rec["provenance"]:
                if prov["source_type"] == "XLSX":
                    loc = f"Sheet: {prov['sheet_name']}"
                    if prov.get("range_reference"):
                        loc += f", Range: {prov['range_reference']}"
                    elif prov.get("cell_reference"):
                        loc += f", Cell: {prov['cell_reference']}"
                    print(f"  - [Excel] {prov['source_file']} ({loc})")
                else:
                    lines = f"Lines: {prov.get('line_start')}-{prov.get('line_end')}"
                    sec = f"Section: {prov.get('section_path')}" if prov.get("section_path") else ""
                    print(f"  - [Markdown] {prov['source_file']} ({sec} {lines})")
            if rec["audit_trail"]:
                print("\nAudit Trail:")
                for log in rec["audit_trail"]:
                    print(f"  - {log['created_at']} | {log['action']} by {log['actor']} ({log['from_status']} -> {log['to_status']}) {log.get('reason') or ''}")
            print()
            return 0

        elif args.command == "approve":
            res = service.approve(args.version_id, args.actor, args.reason)
            print(f"✓ Approved record {res['knowledge_version_id']}: status is now {res['status']}")
            return 0

        elif args.command == "reject":
            res = service.reject(args.version_id, args.actor, args.reason)
            print(f"✓ Rejected record {res['knowledge_version_id']}: status is now {res['status']}")
            return 0

        elif args.command == "archive":
            res = service.archive(args.version_id, args.actor, args.reason)
            print(f"✓ Archived record {res['knowledge_version_id']}: status is now {res['status']}")
            return 0

        elif args.command == "submit":
            res = service.submit_review(args.version_id, args.actor, args.reason)
            print(f"✓ Submitted record {res['knowledge_version_id']} for review: status is now {res['status']}")
            return 0

        elif args.command == "bulk-approve":
            filters = {
                "source": args.source,
                "topic": args.topic,
                "type": args.type,
                "authority": args.authority,
                "exclude_quality_flags": args.exclude_flags,
            }
            if not args.confirm:
                preview = service.preview_bulk_approve(filters)
                print("\n=== BULK APPROVAL PREVIEW (Dry-Run) ===")
                print(f"Eligible unapproved records: {preview['eligible_count']}")
                print(f"Records with quality flags:   {preview['records_with_quality_flags']}")
                print(f"Current status breakdown:    {preview['status_distribution']}")
                print(f"Filters applied:             {preview['filters_applied']}")
                print("\nSample records:")
                for s in preview["sample_records"][:5]:
                    print(f"  - {s['knowledge_version_id']} | {s['knowledge_type']} | {s['title']}")
                print("\n⚠ To execute this approval, re-run with --confirm.")
                return 0
            else:
                res = service.bulk_approve(filters, args.actor, args.reason, confirmed=True)
                print(f"\n✓ Successfully bulk-approved {res['approved_count']} records by {res['actor']}.")
                return 0

        elif args.command == "bootstrap":
            if not args.confirm:
                print("\n=== FOUNDATIONAL WFM BOOTSTRAP PREVIEW ===")
                print("Target Source:     wfm-reference-24.md (Global Procedure v24.0.0)")
                print("Authority Class:   GLOBAL_STANDARD")
                print("Sensitivity:       NORMAL_USER")
                print("Quality Flags:     NONE")
                print("Knowledge Types:   DEFINITION, FORMULA, PROCEDURE, CONCEPT, WORKED_EXAMPLE")
                print("\n⚠ Run with --confirm to approve foundational WFM records.")
                return 0
            res = service.seed_foundational_wfm(args.actor, confirmed=True)
            print(f"\n✓ {res['message']}")
            return 0

        elif args.command == "audit":
            logs = service.get_audit_trail(args.version_id, args.limit)
            print(f"\nShowing {len(logs)} audit entries:")
            print("-" * 85)
            for log in logs:
                print(f"{log['created_at']} | {log['knowledge_version_id']} | {log['action']:<14} by {log['actor']:<15} ({log['from_status']} -> {log['to_status']})")
                if log.get("reason"):
                    print(f"    Reason: {log['reason']}")
            print("-" * 85)
            return 0

        elif args.command == "queue":
            res = service.get_curation_queue({
                "tier": args.tier,
                "state": args.state,
                "topic": args.topic,
                "source": args.source,
                "status": args.status,
            }, limit=args.limit, offset=args.offset)
            print(f"\n=== Prioritized Curation Queue (Total Matched: {res['total']:,}) ===")
            print("Tier Breakdown: " + " | ".join(f"{k}: {v:,}" for k, v in res['tier_counts'].items()))
            print("Queue States:   " + " | ".join(f"{k}: {v:,}" for k, v in res['queue_state_counts'].items()))
            print("-" * 96)
            print(f"{'Version ID':<22} | {'Score':<6} | {'Tier':<7} | {'Topic':<28} | {'Title':<25}")
            print("-" * 96)
            for item in res["items"]:
                v_id = (item["knowledge_version_id"] or "")[:21]
                score = f"{item['score']:+.1f}"
                tier = item["tier"]
                topic = (item["primary_topic"] or "")[:27]
                title = (item["title"] or "Untitled")[:24]
                print(f"{v_id:<22} | {score:<6} | {tier:<7} | {topic:<28} | {title:<25}")
            print("-" * 96)
            print(f"Showing {len(res['items'])} items (Offset: {res['offset']}, Limit: {res['limit']})\n")
            return 0

    except CurationError as exc:
        print(f"Curation error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"Unexpected error: {exc}", file=sys.stderr)
        return 3

    return 0


if __name__ == "__main__":
    sys.exit(main())
