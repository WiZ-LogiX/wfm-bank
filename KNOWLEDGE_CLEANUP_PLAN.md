# KNOWLEDGE CLEANUP PLAN

- **Corpus:** `actual_ingestion_output/knowledge_records.json`
- **State at analysis time:** 30,131 records total, **315 APPROVED** (`lifecycle_status = APPROVED` AND `approval_status = APPROVED`).
- **Inputs compared:** `KNOWLEDGE_GAP_REGISTER.md` (94 `Proposed:` entries), `KNOWLEDGE_REWRITE_PROPOSALS.md` (16 applied rewrites), `scripts/apply_knowledge_reports.py` (the parser that applied them).
- **Ground truth:** `~/.agents/skills/wfm-consultant/references/` (BEST WFM Reference Document 24.0.0).

> **Count note:** the brief cited 30,121 records / 305 approved. The corpus was rebuilt while this analysis ran (the Phase-5 taxonomy/seed pipeline rewrote `knowledge_records.json` at 11:55), and the current file holds 30,131 / 315. Every count below is relative to **315**, and every count-changing step is marked so the arithmetic can be re-based if the corpus moves again.
>
> **Do not run `scripts/build_phase5_knowledge_taxonomy.py` or `scripts/seed_wfm_database.py` while editing:** both open `knowledge_records.json` for writing (lines 698 and 59 respectively). A concurrent run truncated the JSON mid-read during this analysis.

---

## 1. UNAPPLIED REWRITES

**Method:** every `- Proposed:` line in the gap register was parsed exactly as `apply_knowledge_reports.py` does (header line sets the current `knowledge_version_id`; the proposed text is the quoted remainder), then searched - whitespace/case-normalized, and also exact - in the target record's `normalized_content` / `original_content`.

**Result: 2 of 94 Proposed entries are not in their record.**

### 1.1 `knowledge_version_b96ad873a685ad7f81538cb4e7d447ef`

- **Title (record):** All types of Customer Expert movements that result in a decrease in
- **Register entry:** 030 · Leavers and Attrition
- **Why it was skipped (formatting):** the *next* entry, 078, has a malformed header at register line 987:
  `**078 · Critical leavers periods** · `knowledge_version_e043e82e``
  The id is truncated to 8 hex characters, and the parser's regex requires `knowledge_version_[0-9a-f]{32}`. No header match means `current_vid` stayed on **030**, so both proposals were stored under the same id and the parser's dict kept the **last** one (078's). 030's own text was never written, and 030 now contains 078's text.
- **Current content (wrong):** "Consider critical leavers periods in the forecast: understand contract end dates, legal notice minimums, …"
- **Exact proposed text (verbatim from the register):**

> Leavers: all Customer Expert movements that reduce project FTE/headcount - voluntary or involuntary contract termination, end of contract (temporary/fixed-term), promotion to another position, and definitive or temporary transfer out of the project. Attrition: among leavers, only those who require replacement, divided by total Agent headcount at the start of the month; annualized attrition = monthly attrition x 12.

### 1.2 `knowledge_version_3294710e8ee292d0f6e5a45c9a8b7d61`

- **Title (register):** 079 · Excel monthly-to-interval template
- **Why it was skipped:** **unknown version id** - no record with this id exists in the corpus. The register's own classification table (line 111) maps 079 to `knowledge_version_aaffdf9a9e98a1b7510660e83294710e` ("2. Excel", truncated at "found"); the Section 3 header carries a different, non-existent id. Apply the text to `aaffdf9a…` instead.
- **Exact proposed text (verbatim from the register):**

> Excel monthly-to-interval volume breakdown template: the file supporting the breakdown of the monthly volume forecast into intervals. When a weekly (or monthly) forecast is broken into intervals, verify that the summed intervals equal the weekly (monthly) total before publishing.

> Note: the second sentence overlaps `knowledge_version_1b5149bead21` ("If a weekly forecast is broken down into intervals, verify that the cumulative sum of the intervals equals the weekly total"). Keep the template sentence in the Excel record and cross-reference the reconciliation rule rather than repeating it.

### 1.3 Collateral fix - `knowledge_version_4c380d938d7b4a3432982363e043e82e`

- **Title:** 2. Consider critical leavers periods in the forecast
- **Problem:** its proposal was applied to 030 (see 1.1); 078 itself still holds the truncated original: "2. Consider critical leavers periods in the forecast: understand what the contract end dates are, and".
- **Exact proposed text (verbatim from the register):**

> Consider critical leavers periods in the forecast: understand contract end dates, legal notice minimums, and any rule that leavers always land on the last day of the week. Involuntary leavers are planned actions, not a trend to project; also watch for leaver spikes tied to high recruitment volume, student populations returning to school, or contract-end clustering.

### 1.4 Records with no Proposed entry at all

8 records classified INCOMPLETE/STUB have no `Proposed:` line of their own in the register, so nothing could ever be applied to them (they are untouched, not "skipped"): `f9bee2be…`, `736b8869…`, `8ba25bb6…`, `05b2e587…`, `f987713c…`, `39964bba…`, `5a7b85c9…`, `aaffdf9a…`. All but `5a7b85c9…` (ring-time fragment) and `aaffdf9a…` (Excel) are the team-sizing cells in Section 3.

---

## 2. CONSOLIDATION

**Method:** pairwise `difflib.SequenceMatcher` ratio over case/whitespace/punctuation-normalized content of all 315 approved records. 18 pairs score ≥ 0.75. Pairs that are complementary by design (planned/unplanned, gross/net, paid/unpaid, Level 1/Level 2, in-city/off-city, capacity-planning/scheduling tool, movement code F/G) are excluded and listed in 2.2. **5 groups remain actionable.**

### 2.1 Actionable near-duplicate groups

| # | Members (version_id → title) | Canonical record to keep | Action for the others |
|---|---|---|---|
| G1 | `6ce0dd5e084b92d7cdffea8c7e195fcf` → WFM ESSENTIALS … TOC<br>`f9794cbd238590f2d25897eb255f3e5d` → WFM GOVERNANCE … TOC<br>`28e506d944461c8f4ed1a3a37e8c2677` → WFM RESPONSIBILITIES … TOC | `dddc76da680c7771643e6faba6826247` → INTRODUCTION TO BEST WFM … (holds the consolidated five-part structure) | **Reject all three.** Their content is the placeholder "same consolidated 'BEST WFM document structure' record as 040; superseded." Retitle the canonical to "BEST WFM 24 - document structure (five parts)". |
| G2 | `d0c1cb157f680d3640ca7e6d7b48cccf` → Source ("capacity planning tool, scheduling tool, source of actual data")<br>`3ee18341952717fcec3cca7480e7b2c4` → Source ("capacity planning tool")<br>`40f6afeb2d1c501fa84a9a0cf8b6e801` → Source ("scheduling tool") | `25528e5d4328f313980a713cd84a98d3` → Source ("forecasting, capacity planning, and scheduling tools, source of actual data" - the fullest) | **Merge text into the canonical, reject the other three.** Canonical text: "Source: forecasting, capacity planning and scheduling tools, plus the source of actual data." If a dashboard needs its own source list, put it inside that dashboard record - not as a separate approved micro-record. |
| G3 | `cce6741205645d4c6c06c891b5163f03` → Comparison of assumptions and results between all the stages<br>`b2d7ef437a6ea312b74e51910e2a0d44` → Stages | `b2d7ef437a6ea312b74e51910e2a0d44` → Stages (the clean list) | **Reject `cce67412…`** after folding its label into the canonical: "Stages (used to compare assumptions and results): capacity planning requirement, capacity plan capacity, scheduling expectations, achieved outcomes, pricing assumptions (re-calculated based on achieved outcomes)." |
| G4 | `253332a83370a038fc3104802c346f6a` → "= scheduled hours net + planned out-office shrinkage hours"<br>`fe7f7f0c0457ad4958702abbede1fd27` → "= scheduled hours net / (1 - planned out-office shrinkage rate)" | `253332a83370a038fc3104802c346f6a` | **Reject `fe7f7f0c…`.** Both are the same rung (scheduled hours gross), one algebraic form apart. Merge into the canonical: "Scheduled hours gross = scheduled hours net + planned out-of-office shrinkage hours = scheduled hours net / (1 − planned out-of-office shrinkage rate)." Also fold the second form into `8583583d…` (the named definition) and retitle the canonical. |
| G5 | `6dfb7418ea709c1bf944e73aef9bbebf` → "= present hours (excl. NHT) + unplanned outoffice shrinkage hours"<br>`1bf8971cecf416c94a3d2e114a121447` → "= present hours (excl. NHT) / (1 - unplanned out-office shrinkage rate)" | `6dfb7418ea709c1bf944e73aef9bbebf` | **Reject `1bf8971c…`.** Same rung (scheduled hours net), two forms: "Scheduled hours net = present hours (excl. NHT) + unplanned out-of-office shrinkage hours = present hours (excl. NHT) / (1 − unplanned out-of-office shrinkage rate)." Fold the second form into `55128f45…` and retitle. |

### 2.2 Near-duplicate pairs reviewed and excluded (complementary - keep both, retitle)

| Ratio | Pair | Why keep | Retitle to |
|---|---|---|---|
| 0.962 | `d4dd95852a71fcc8b79d070d38aeb1a0` / `11ac8248a1bfdb1b94c401e0542c2b97` | paid vs unpaid break (standard categories 1 and 2) | "Break (paid) - in-office shrinkage" / "Break (personal time) - in-office shrinkage" |
| 0.949 | `ac1851fd7765bd65c9df26a88919a68e` / `eacc8fb93c274c6f7971b986fa7f0eee` | remote off-city vs in-city | "Remote (off-city)" / "Remote (in-city)" |
| 0.911 | `b76e4627116b20d30b53e8e4ee3ef24f` / `2ec943d3cb1c5083cc706048e301dd74` | planned vs unplanned shrinkage rate | "Planned out-of-office shrinkage rate" / "Unplanned out-of-office shrinkage rate" |
| 0.867 | `7c5628d7b514889e4bc0dd7a5e5e4ddb` / `85bcac2c023811b5c98f43596d7880cc` | Level 2 (schedules vs actuals) vs Level 1 (requirement vs schedules) | append "(Level 2)" / "(Level 1)" |
| 0.864 | `bdd577e2ee5d2b7f8b4fc2b1a1bf6e57` / `a61ea3974ec63a8ca95aa3fd8fb0b789` | scheduling vs capacity-planning tool context | "Project breakdown (scheduling)" / "Project breakdown (capacity planning)" |
| 0.864 | `aeda2f7d8e76ea9017716e97d207f6c1` / `f6161a4c64c4a342e61c070973497e2f` | Gross-FTE movement G (weekly transfer) vs F (definitive transfer) | "The Customer Expert - weekly transfer (code G)" / "The Customer Expert - definitive transfer (code F)" |
| 0.856 | `b93c5b1252a37890565e72836846a361` / `5be29bbbbf15397a6f29fe627c5ef480` | concept + rate vs hours | "Unplanned out-of-office shrinkage (concept & rate)" / "Unplanned out-of-office shrinkage hours" |
| 0.817 / 0.804 | `1bf8971c…` vs `fe7f7f0c…`; `6dfb7418…` vs `253332a8…` | different rungs (present→net vs net→gross) | covered by G4/G5 |
| 0.806 | `f7fc5a602137ab631bd4b994f6de3ebe` / `898ef29383191fc42bce13488163e4e7` | Level 1 vs Level 2 | append "(Level 1)" / "(Level 2)" |
| 0.762 | `dfc3f9fcd321294296878553dc2c6526` / `86fbd62bfbe1ef422ceb5b084c139d50` | unplanned vs planned vacation (approval after/before publication) | already descriptive titles - no action |

### 2.3 Semantic duplicates below the 0.75 lexical threshold (manual review)

The lexical ratio understates duplication when one side is a long synthesized definition and the other a source fragment. Review these by hand before the next synthesis pass:

| Records | Overlap | Recommendation |
|---|---|---|
| `2edc3dec326639bfade49899b0aefa24` Present Hours excl. NHT (Line K) ↔ `09674e807bd20f949f9096f3e7c0667c` The sum of the hours worked on… (0.46) | Same definition; the old record also carries an unplanned-shrinkage sentence that belongs to scheduled hours net | Keep the new one; strip the foreign sentence from the old and reject it |
| `3155678dcfddd08f042c90f0a2514fc1` Handled Volume (Line C) ↔ `a6fa91b17c4dd227054df71d88fc2f6b` Transactions answered by a… (0.33) | Handled volume + AHT merged in the old record | Keep the new handled-volume record; move AHT to the AHT records and reject the old |
| `72f896566f23970a1281ed8f8c71fdb4` Paid Hours (PH) ↔ `b61b6c777320b893ee4f2862d9b0d32e` FTE calculation… (0.19) | Both define PPH/PH | Keep the new PH record; fold PPH naming into `fe1871c3…` |
| `57cab61c7e1fbb99c7025f0df982af45` Productivity ↔ `1df818ec124249fbabd16928d6b2d467` Refers to the amount of work… (0.30) | Same metric | Keep the new one; reject the old after confirming the Utilization sentence is removed |
| `6c02d33c0367928111f2156d53f797fa` Contractual Assumptions / SOW / MSA ↔ `d3acdc220ca730f06d2115029c0af921` Contractual (0.28) | Same concept | Keep the new one; reject the fragment |
| `f9e57be54f39c86304277104f613f0a4` WFM Career Ladder & Team-Sizing Ratios ↔ `32281a3c801b19a52cef9b5c80c43d0d` WFM Team Leader (0.08) | Management ladder + 22% ratio | Merge the benchmark sentence, then reject the old |
| `ba7b1d5e09a886f80cd9cbfc5a27a715` Leavers Definition ↔ `b96ad873a685ad7f81538cb4e7d447ef` (after the 1.1 fix) | Same definition | Keep one; if the synthesized record wins, copy 030's `source_references` first |

---

## 3. RETIRE LIST

Records approved but carrying no standalone knowledge. All are APPROVED today, so each rejection reduces the approved count by one.

| version_id | Title | Reason | Action |
|---|---|---|---|
| `6ce0dd5e084b92d7cdffea8c7e195fcf` | WFM ESSENTIALS … TOC | Navigation noise: placeholder text pointing at 040; mis-tagged `financial-and-commercial-wfm` | Reject (G1) |
| `f9794cbd238590f2d25897eb255f3e5d` | WFM GOVERNANCE … TOC | Navigation noise: placeholder text | Reject (G1) |
| `28e506d944461c8f4ed1a3a37e8c2677` | WFM RESPONSIBILITIES … TOC | Navigation noise: placeholder text; mis-tagged `vacation-and-timeoff` | Reject (G1) |
| `469357b8a04e0f2910edf6d2b2b70001` | In-office | Content is "same definition as 257 above (…)" - a pointer, not a definition; duplicate of `3b460e91…` | Reject |
| `f9bee2be72cddfdd4b7ab316d407bf0f` | Customer Expert headcounts (only | Table cell: "WFM analysts / Job profile name" | Reject after merge (below) |
| `736b8869a2495951d3dcab5a897f0ae3` | Customer Expert headcounts (only | Header cell: "Job profile name" | Reject |
| `8ba25bb6b3afc42c62ad0dd9b71e85ab` | Customer Expert headcounts (only | Role-list cell; mis-tagged `real-time-management` | Reject |
| `05b2e5875379683141ae25bd2eaa8a28` | Customer Expert headcounts (only | Cell: "(based on the current TP benchmark)" | Reject |
| `f987713c12f5c079ea4eec08d7bcabe3` | Customer Expert headcounts (only | Header cell: "Target # resources" | Reject |
| `39964bba27101296e89ed9c64effc82d` | Customer Expert headcounts (only | Cell: "Proportion of managers HC in the whole WFM team" | Reject |
| `b6462c9bfa573eb83542a63bccab8f32` | Customer Expert headcounts (only | Data fragment: "RTA ratio 1:120 … at 7,000 active Agents" - a worked example, not a standard | Merge the "7,000 active Agents" scale into `f9e57be5…`, then reject |
| `5a7b85c98a4dd913f972dcdb65847fd0` | included based on ACD setup or | Truncated ring-time fragment ending in a dangling "E." | Merge into `ac16dbd85a16f3b753c282b3db241b80` (ring time), then reject |

**Not retired (kept deliberately):**
- `dddc76da680c7771643e6faba6826247` (040, INTRODUCTION TO BEST WFM TOC) - it is the only TOC record with real content (the five-part structure). **Retitle** to "BEST WFM 24 - document structure (five parts)".
- Break paid/unpaid, Source rows that stay, Level 1/2, formula fragments - see Section 2; they carry a real distinction and are retitled, not retired.
- `d3876a352802` (WFM team ratio) - carries a rule ("ratio uses active headcount, not FTE; green = standard, yellow = indicative").

---

## 4. RETAG LIST

Records that still present worked-example constants as standards. The four entries flagged by the gap register (`095` AHT cap, `109` billing model, `113` channel, `175` price per transaction minute) **were retagged by the rewrite pass** and now say explicitly that the values are examples - verify, then drop them from the list.

| version_id | Title | Constant presented as standard | Suggested retag / rewrite opening |
|---|---|---|---|
| `e49b5bc1672b226c61f363ef2228dd5c` | B. Historical trend shows that Client Locked Forecast Accuracy … | "always lower than 100% between 64%-90%" | "Worked example (one project): Client Locked Forecast Accuracy historically ran between 64% and 90% - never assume 100%. Track FCA per forecast source and apply the documented bias correction (see Forecast Accuracy & Bias Correction)." |
| `b6462c9bfa573eb83542a63bccab8f32` | Customer Expert headcounts (only | "RTA ratio 1:120 and total WFM analyst ratio 1:81 at 7,000 active Agents" | "Worked example at 7,000 active Agents: RTA ratio 1:120, total WFM analyst ratio 1:81. The full ratio table is in WFM Career Ladder & Team-Sizing Ratios; ratios are recalculated per project." (then merge/reject) |
| `32281a3c801b19a52cef9b5c80c43d0d` | WFM Team Leader | "Management should sit at about 22% of total WFM headcount per the benchmark" | "Benchmark example: WFM management is about 22% of total WFM headcount - recalculate per project." |
| `b9a7731a5169367c00ca553bad680830` | VTO / OT (Voluntary Time Off / Overtime) | "White: e.g. service level > 85% … Red: < 75% in one interval" (the Red threshold is stated flat) | "Example thresholds for an 80% service-level target (from the RTM action matrix): White > 85% for 2 intervals → collect VTO; Red < 75% in one interval → collect OT, cancel quality activities, redistribute breaks." |
| `a2ac24d3a1da55d43d9d99ba1610495f` | 3. Scheduling | "aligns Supervisor schedules to their Agents (target ≥ 80%)" | "…aligns Supervisor schedules to their Agents (recommended target ≥ 80% - a TP benchmark, validate against the project contract)." Also **retag** `primary_topic`: currently `financial-and-commercial-wfm`, should be `scheduling-and-employee-convenience`. |
| `75e5088ebe0de344091641266487343b` | The following scheduling periods are identified … | "~2-6 weeks" publish horizon, "minimum one full week" lock | "Recommended practice (validate per project): publish at least through the locked-forecast horizon (typically 2-6 weeks) and lock at least one full week." |

**Also retag topics** (mis-tagged, content is fine): `78f7aed99bf0` "1.1 Mission Statement" is tagged `scheduling-and-employee-convenience` → `wfm-foundations`; `c6e4cfb3ea3b` "The exercise of calculating for the pricing team the FTE requirement" is tagged `vacation-and-timeoff` → `financial-and-commercial-wfm` (or capacity planning).

---

## 5. ORDER OF OPERATIONS

Run in this order; each step states its effect on the approved count.

**Step 0 - Freeze and back up (no count change).**
Confirm nothing is running `build_phase5_knowledge_taxonomy.py` or `seed_wfm_database.py`. Copy `knowledge_records.json` to a timestamped `.bak` before any edit.

**Step 1 - Content-only JSON edits (no count change: 315 → 315).**
Apply 1.1, 1.2 (to `aaffdf9a…`), 1.3; merge the G2-G5 texts; apply the Section 4 rewrite openings; retitle the canonical records and the complementary pairs from 2.2. Do not touch any `lifecycle_status` / `approval_status`.

**Step 2 - Consolidation and retirement status changes (the only count-changing step: 315 → 297).**
Reject the 18 unique records in the reject set below (set `lifecycle_status` and `approval_status` to `REJECTED`; keep `review_comment` explaining the reason and the canonical record). Cross-section overlaps (`b6462c9b…`, `5a7b85c9…`) are counted once.

**Reject set (18):**
`knowledge_version_6ce0dd5e084b92d7cdffea8c7e195fcf`, `knowledge_version_f9794cbd238590f2d25897eb255f3e5d`, `knowledge_version_28e506d944461c8f4ed1a3a37e8c2677`, `knowledge_version_d0c1cb157f680d3640ca7e6d7b48cccf`, `knowledge_version_3ee18341952717fcec3cca7480e7b2c4`, `knowledge_version_40f6afeb2d1c501fa84a9a0cf8b6e801`, `knowledge_version_cce6741205645d4c6c06c891b5163f03`, `knowledge_version_fe7f7f0c0457ad4958702abbede1fd27`, `knowledge_version_1bf8971cecf416c94a3d2e114a121447`, `knowledge_version_469357b8a04e0f2910edf6d2b2b70001`, `knowledge_version_f9bee2be72cddfdd4b7ab316d407bf0f`, `knowledge_version_736b8869a2495951d3dcab5a897f0ae3`, `knowledge_version_8ba25bb6b3afc42c62ad0dd9b71e85ab`, `knowledge_version_05b2e5875379683141ae25bd2eaa8a28`, `knowledge_version_f987713c12f5c079ea4eec08d7bcabe3`, `knowledge_version_39964bba27101296e89ed9c64effc82d`, `knowledge_version_b6462c9bfa573eb83542a63bccab8f32`, `knowledge_version_5a7b85c98a4dd913f972dcdb65847fd0`

**Result:** 315 − 18 = **297 approved**. (Re-based to the brief's 305 baseline: 305 − 18 = 287.)

**Step 3 - Taxonomy rebuild (no status change; verify 297 afterwards).**
`python3 scripts/build_phase5_knowledge_taxonomy.py`
This re-derives `domain/topic/subtopic/display_title/summary/tags` from content and rewrites `knowledge_records.json`. It must run **after** Step 1 (it classifies the new content) and **after** Step 2 (it preserves statuses but must see them). Verify after it: approved count is still 297 and no rejected record came back as approved.

**Step 4 - Post-rebuild metadata fixes (no count change).**
The rebuild re-derives titles/topics, so the retitles and topic corrections from Sections 2-4 must be re-applied now - or added to the Sprint-2 override list that `seed_wfm_database.py` re-applies (`apply_sprint2_overrides`).

**Step 5 - DB reseed (no count change in JSON; DB must match 297).**
`rm -f ask_wfm.sqlite3 ask_wfm.sqlite3-wal ask_wfm.sqlite3-shm`
`python3 scripts/seed_wfm_database.py`
The seed imports curation statuses from the JSON; if it runs before Step 2 the DB will still show the 18 records as APPROVED.

**Step 6 - Update test fixtures (no count change).**
The count assertions were just set to 30,131 / 315 (`tests/test_performance_phase2a.py`, `test_phase5_taxonomy_and_relationships.py`, `test_sprint1_5_consolidation.py`, `test_sprint1_curation.py`, `test_sprint2_curation.py`). After the rejects they must read **30,131 / 297** (record total unchanged - rejects are not deletions).

**Step 7 - Verify.**
- Re-run the Section 1 comparison: 0 unapplied Proposed entries (030 and aaffdf9a hold their text; 078 holds its own).
- Assert no approved content contains "same consolidated" / "same definition as".
- Assert the 2.1 canonical records each carry the merged text exactly once.
- `pytest` on the curation/taxonomy/performance suites.

### Count ledger

| Step | Records | Approved |
|---|---|---|
| Now | 30,131 | 315 |
| Step 1 content edits | 30,131 | 315 |
| Step 2 rejects (18) | 30,131 | **297** |
| Step 3 taxonomy rebuild | 30,131 (verify) | 297 (verify) |
| Step 5 DB seed | 30,131 | 297 |
