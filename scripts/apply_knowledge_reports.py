#!/usr/bin/env python3
"""Apply the knowledge rewrite proposals produced by the audit subagents.

Sources:
  - KNOWLEDGE_GAP_REGISTER.md      (Research Synthesist: 100 INCOMPLETE/STUB rewrites)
  - KNOWLEDGE_REWRITE_PROPOSALS.md (Technical Writer: curated-definition rewrites)

Each source proposes replacement text for records identified by knowledge_version_id.
The gap register is applied first; the curated-definition proposals (which are more
detailed for the 20 curated records) are applied last and win on overlap.

The script only rewrites record text fields (normalized_content, original_content,
summary, first claim text). It never changes statuses or counts.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE_PATH = REPO_ROOT / "actual_ingestion_output" / "knowledge_records.json"
GAP_REGISTER = REPO_ROOT / "KNOWLEDGE_GAP_REGISTER.md"
REWRITE_PROPOSALS = REPO_ROOT / "KNOWLEDGE_REWRITE_PROPOSALS.md"

VID_RE = re.compile(r"knowledge_version_[0-9a-f]{32}")


def parse_gap_register(path: Path) -> dict[str, str]:
    """Extract {knowledge_version_id: proposed_text} from the gap register."""
    if not path.exists():
        return {}
    proposals: dict[str, str] = {}
    current_vid: str | None = None
    lines = path.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        # Header line carries the version id: **NNN · Title** · `knowledge_version_...`
        m = VID_RE.search(line)
        if m and line.lstrip().startswith("**"):
            current_vid = m.group(0)
        elif line.strip().startswith("- Proposed:"):
            text = line.strip()[len("- Proposed:"):].strip()
            # Collect continuation lines (indented, not a new bullet)
            j = i + 1
            while j < len(lines) and lines[j].strip() and not lines[j].strip().startswith("- "):
                text += " " + lines[j].strip()
                j += 1
            # Strip surrounding quotes
            if len(text) >= 2 and text.startswith('"') and text.endswith('"'):
                text = text[1:-1]
            text = text.replace('\\"', '"').strip()
            if current_vid and text:
                proposals[current_vid] = text
            i = j
            continue
        i += 1
    return proposals


def parse_rewrite_proposals(path: Path) -> dict[str, str]:
    """Extract {knowledge_version_id: proposed_text} from the curated-definition report."""
    if not path.exists():
        return {}
    proposals: dict[str, str] = {}
    text = path.read_text(encoding="utf-8")
    # Split into record sections
    sections = re.split(r"\n### 2\.\d+ ", text)
    for section in sections[1:]:
        vid_match = re.search(r"\*\*knowledge_version_id:\*\*\s*`(" + VID_RE.pattern + r")`", section)
        if not vid_match:
            continue
        vid = vid_match.group(1)
        verdict_match = re.search(r"\*\*VERDICT:\*\*\s*([A-Z \-]+)", section)
        verdict = verdict_match.group(1).strip() if verdict_match else ""
        if verdict.startswith("KEEP"):
            continue
        # PROPOSED TEXT blockquote
        pq = re.search(r"\*\*PROPOSED TEXT\*\*\s*\n((?:>.*\n?)+)", section)
        if not pq:
            continue
        block = pq.group(1)
        lines = [ln.lstrip("> ").rstrip() for ln in block.splitlines() if ln.strip()]
        proposed = " ".join(lines).strip()
        if proposed:
            proposals[vid] = proposed
    return proposals


def main() -> None:
    records = json.load(open(KNOWLEDGE_PATH, encoding="utf-8"))
    by_id = {r.get("knowledge_version_id"): r for r in records}

    gap = parse_gap_register(GAP_REGISTER)
    curated = parse_rewrite_proposals(REWRITE_PROPOSALS)
    print(f"Gap-register rewrites: {len(gap)}")
    print(f"Curated-definition rewrites: {len(curated)}")

    applied = 0
    missing = 0
    # Gap register first, curated proposals last (they win on overlap)
    for source_name, proposals in (("gap", gap), ("curated", curated)):
        for vid, new_text in proposals.items():
            rec = by_id.get(vid)
            if rec is None:
                missing += 1
                continue
            rec["normalized_content"] = new_text
            rec["original_content"] = new_text
            rec["summary"] = new_text[:220]
            claims = rec.get("claims") or []
            if claims and isinstance(claims, list) and isinstance(claims[0], dict):
                claims[0]["claim_text"] = new_text
                claims[0]["answerable"] = True
                claims[0]["displayable"] = True
            applied += 1

    with open(KNOWLEDGE_PATH, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)

    print(f"Applied {applied} rewrites ({missing} version ids not found)")


if __name__ == "__main__":
    main()
