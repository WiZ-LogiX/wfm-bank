# KNOWLEDGE GAP REGISTER V2 — DELTA AUDIT

**Corpus:** `actual_ingestion_output/knowledge_records.json` — 30,121 records total; **305 APPROVED** (`lifecycle_status = APPROVED` AND `approval_status = APPROVED`).

**Ground truth for gap analysis:** the 18 synthesized reference files at `~/.agents/skills/wfm-consultant/references/` (from BEST WFM Reference Document 24.0.0).

**Generated:** 2026-12-20 · by Research Synthesist (subagent). This register is the only file written; no other file in the repository was modified.

**Delta baseline:** `KNOWLEDGE_GAP_REGISTER.md` (v1: 289 approved → 189 COMPLETE / 81 INCOMPLETE / 19 STUB / 0 DUPLICATE). v1 items that are now fixed are **not** re-reported here.

## What changed since v1 (context for reading this register)

- The corpus was rebuilt: 30,105 → 30,121 records; **289 → 305 approved**. No approved record was removed; **16 new `curated-1.0` definitions** were added (all COMPLETE).
- **108 approved records were rewritten** (`normalized_content` changed): 72 that were INCOMPLETE, 19 that were STUB, 17 that were COMPLETE in v1.
- 9 records that were INCOMPLETE in v1 are unchanged (still defective).
- This audit applies the v1 class rules strictly to all 305 records, so **25 records that v1 called COMPLETE are now classified non-complete** († below) and 1 v1 INCOMPLETE is refined to STUB (‡). That is a classification correction, not a regression of the corpus.
- Net: non-complete records **100 → 42**.

## Terminology discipline (applied throughout)

| Rate | Canonical formula |
|---|---|
| **Utilization** | Production Hours / Present Hours (excl. NHT) (= 1 − in-office shrinkage rate) |
| **Occupancy** | Transaction Hours / Production Hours |
| **Efficiency** | Transaction Hours / Present Hours (excl. NHT) |

> Tool exports sometimes label Transaction Hours / Production Hours as "Utilization" — per the standard that formula is **Occupancy**. The only record that still repeats the mislabel does so inside a curation note (record 036 below); `definition.utilization` and `definition.occupancy` both state the correct formulas.

## Class rules (same as v1)

- **COMPLETE** — self-contained, substantive definition: content stands alone without surrounding document context (term + full definition, full formula with unit, or complete rule/statement). "Thin but self-contained" records count as COMPLETE.
- **INCOMPLETE** — truncated sentence, table fragment (merged columns, header cell, dangling list marker), missing formula/unit, or worked-example constant presented as a definition; also pointer records and records whose content does not deliver the titled definition.
- **STUB** — content is only a term name or a role/tool/metric name list, with no definition.
- **DUPLICATE** — same content as another approved record (checked by `content_hash` and by whitespace/case-normalized content equality).

**Delta marks:** † = v1 classified this COMPLETE. ‡ = v1 classified this INCOMPLETE (class refined).

---

## 1. CURRENT QUALITY

Counts over all 305 approved records: **COMPLETE 263 · INCOMPLETE 36 · STUB 3 · DUPLICATE 3**.
The 263 COMPLETE records are not listed, per the delta-only rule.

### 1.1 INCOMPLETE (36)

| # | knowledge_version_id | Title (display) | Class | Defect |
|---|---|---|---|---|
| 001 | `knowledge_version_f9bee2be72cddfdd4b7ab316d407bf0f` | Customer Expert headcounts (only | INCOMPLETE | Team-sizing table cell ("WFM analysts / Job profile name") — no ratio, no definition. |
| 002 | `knowledge_version_736b8869a2495951d3dcab5a897f0ae3` | Customer Expert headcounts (only | INCOMPLETE | Header cell only ("Job profile name"). |
| 003 | `knowledge_version_05b2e5875379683141ae25bd2eaa8a28` | Customer Expert headcounts (only | INCOMPLETE | Table cell only ("(based on the current TP benchmark)"). |
| 004 | `knowledge_version_f987713c12f5c079ea4eec08d7bcabe3` | Customer Expert headcounts (only | INCOMPLETE | Header cell only ("Target # resources"). |
| 005 | `knowledge_version_39964bba27101296e89ed9c64effc82d` | Customer Expert headcounts (only | INCOMPLETE | Table cell only ("Proportion of managers HC in the whole WFM team") — no ratio or benchmark value. |
| 006 | `knowledge_version_4c380d938d7b4a3432982363e043e82e` | 2. Consider critical leavers periods in the forecast | INCOMPLETE | Truncated at "and" — the instruction never completes. |
| 007 | `knowledge_version_aaffdf9a9e98a1b7510660e83294710e` | 2. Excel | INCOMPLETE | Truncated at "found" — where the file is and what it contains is missing. |
| 008 | `knowledge_version_5a7b85c98a4dd913f972dcdb65847fd0` | included based on ACD setup or | INCOMPLETE | Ring-time table cell ending in a dangling "E." — no term, no definition. |
| 009 | `knowledge_version_e90e7840854b9f12ce2dbbdf0c22b21b` | = single AHT / | INCOMPLETE † | Formula fragment with no subject term and no unit ("= single AHT / concurrency"). |
| 010 | `knowledge_version_ddff0b95ef1d7317d7f51ba20540e3e1` | = production hours / (1 | INCOMPLETE † | Formula fragment, no subject: "= production hours / (1 - in-office shrinkage rate)". |
| 011 | `knowledge_version_253332a83370a038fc3104802c346f6a` | = scheduled hours net + | INCOMPLETE † | Formula fragment, no subject: "= scheduled hours net + planned out-office shrinkage hours". |
| 012 | `knowledge_version_2ec943d3cb1c5083cc706048e301dd74` | = unplanned out-office shrinkage hours / scheduled | INCOMPLETE † | Formula fragment, no subject: "= unplanned OOS hours / scheduled hours net". |
| 013 | `knowledge_version_b76e4627116b20d30b53e8e4ee3ef24f` | = planned out-office shrinkage hours / scheduled hours | INCOMPLETE † | Formula fragment, no subject: "= planned OOS hours / scheduled hours gross". |
| 014 | `knowledge_version_fe7f7f0c0457ad4958702abbede1fd27` | = scheduled hours net / (1 | INCOMPLETE † | Formula fragment, no subject: "= scheduled hours net / (1 - planned OOS rate)". |
| 015 | `knowledge_version_6dfb7418ea709c1bf944e73aef9bbebf` | = present hours (excl. | INCOMPLETE † | Formula fragment, no subject: "= present hours (excl. NHT) + unplanned OOS hours". |
| 016 | `knowledge_version_1bf8971cecf416c94a3d2e114a121447` | = present hours (excl. NHT) / (1 | INCOMPLETE † | Formula fragment, no subject: "= present hours (excl. NHT) / (1 - unplanned OOS rate)". |
| 017 | `knowledge_version_7efb733fa818cdd2d462055d414f9ece` | Over/under scheduling | INCOMPLETE † | Truncated predicate ("Over/under scheduling is optimized") — no method, target or threshold. |
| 018 | `knowledge_version_dc79725cfd64f211809f0e54187db687` | Consistency of shifts on consecutive days | INCOMPLETE † | Truncated predicate ("… is maximized") — no rule or measure. |
| 019 | `knowledge_version_f6161a4c64c4a342e61c070973497e2f` | The Customer Expert | INCOMPLETE † | Truncated: "The Customer Expert is transferred from or to the project" — no duration or rule. |
| 020 | `knowledge_version_aeda2f7d8e76ea9017716e97d207f6c1` | The Customer Expert | INCOMPLETE † | Same CE-transfer fragment "for one week only" — still no rule context (weekly transfer movement G). |
| 021 | `knowledge_version_7def944552f8b77d39345c456c1326a7` | Simulation / historical data analysis | INCOMPLETE † | Ends in a dangling list marker "o" — the pros/cons table is lost. |
| 022 | `knowledge_version_40f6afeb2d1c501fa84a9a0cf8b6e801` | Source | INCOMPLETE † | Source-column cell only ("Source: scheduling tool") — no knowledge content. |
| 023 | `knowledge_version_3ee18341952717fcec3cca7480e7b2c4` | Source | INCOMPLETE † | Source-column cell only ("Source: capacity planning tool"). |
| 024 | `knowledge_version_d0c1cb157f680d3640ca7e6d7b48cccf` | Source | INCOMPLETE † | Source-column cell only ("Source: capacity planning tool, scheduling tool, source of actual data"). |
| 025 | `knowledge_version_6923d4800e7fc282a9db15782b9bb4c7` | Pricing | INCOMPLETE † | Stage label only ("Pricing – initial, contractual plan") — no definition of the pricing phase. |
| 026 | `knowledge_version_b37103e3224d268910858fc74d83dd3f` | Dimensions | INCOMPLETE † | Dimension-name list only ("by Customer Expert, by LOB, by project") — no definitions. |
| 027 | `knowledge_version_ddbdfed818cfae6a27c1af6dfa0ce3e8` | With the correct dimension | INCOMPLETE † | Dimension-name list only ("per skill, LOB, language, channel, site"). |
| 028 | `knowledge_version_ba2c18e7f526b6e29fe032d34cfd81b9` | Scheduling fairness analys | INCOMPLETE † | Label + topic list ("morning shifts, evening shifts, night shifts") — no metric or method. |
| 029 | `knowledge_version_83950d5736266499b407e88f85cbfdac` | KP | INCOMPLETE † | Title fragment "KP" + list of KPI subtopics, no definitions. |
| 030 | `knowledge_version_7d2d49ba8788ad66448a0e2d6531b47d` | The time between transactions | INCOMPLETE † | Two table columns interleaved (available-hours definition + "Occupancy hours = production hours − available hours") — unreadable. |
| 031 | `knowledge_version_cfbfb81ebfde9de0d662c9ce1b4fabd4` | 1.5.4 WFM POCs per Country and Client | INCOMPLETE † | Points to an attachment ("BEST WFM_1.5 TP WFM POCs") not present in the corpus — no POC data. |
| 032 | `knowledge_version_469357b8a04e0f2910edf6d2b2b70001` | In-office | INCOMPLETE | Pointer record: "same definition as 257 above" — not self-contained; in-office shrinkage is owned by `knowledge_version_3b460e911a2f89799e6a4161fbc23bc7`. |
| 033 | `knowledge_version_b96ad873a685ad7f81538cb4e7d447ef` | All types of Customer Expert movements that result in a decrease in | INCOMPLETE | Title promises the leavers/attrition definition; content is forecast guidance on leaver periods (already carried by record 006). |
| 034 | `knowledge_version_b6462c9bfa573eb83542a63bccab8f32` | Customer Expert headcounts (only | INCOMPLETE | Data fragment ("RTA ratio 1:120 … 1:81") plus a merge instruction pointing at a "WFM Team Sizing Ratios" record that does not exist. |
| 035 | `knowledge_version_369518a038bc6259bc293e069893bb27` | Metrics | INCOMPLETE | Metric-name list ("requirement calculation, capacity calculation, coverage rate, company-resources projection") with no definitions. |
| 036 | `knowledge_version_1df818ec124249fbabd16928d6b2d467` | Refers to the amount of work you can complete in a certain amount of | INCOMPLETE | Inline curation note left in the content ("belongs to the Utilization record (271) and must be removed here") — not a clean definition. |

### 1.2 STUB (3)

| # | knowledge_version_id | Title (display) | Class | Defect |
|---|---|---|---|---|
| 037 | `knowledge_version_8ba25bb6b3afc42c62ad0dd9b71e85ab` | Customer Expert headcounts (only | STUB ‡ | Role-name list (WFM Analyst I&II, RTA, Software Admin…) with no definition. |
| 038 | `knowledge_version_fda28aaba044dac565a381548b257f5c` | WFM Software Expert and Admin (scheduling tool, time | STUB † | Role name + tool list, no definition. |
| 039 | `knowledge_version_beece1c49779cccedba885788ae6d7ca` | 1. Forecasting | STUB † | Numbered list of the 7 responsibility names only. |

### 1.3 DUPLICATE (3)

| # | knowledge_version_id | Title (display) | Class | Defect |
|---|---|---|---|---|
| 040 | `knowledge_version_6ce0dd5e084b92d7cdffea8c7e195fcf` | WFM ESSENTIALS … | DUPLICATE | Pointer: "same consolidated 'BEST WFM document structure' record as 040; superseded". |
| 041 | `knowledge_version_f9794cbd238590f2d25897eb255f3e5d` | WFM GOVERNANCE … | DUPLICATE | Same pointer; normalized content identical to 042. |
| 042 | `knowledge_version_28e506d944461c8f4ed1a3a37e8c2677` | WFM RESPONSIBILITIES … | DUPLICATE | Same pointer; normalized content identical to 041. |

> The canonical record these three point to is `knowledge_version_dddc76da680c7771643e6faba6826247` (COMPLETE). No `content_hash` duplicates exist anywhere in the 305.

---

## 2. STILL-MISSING TERMS

Each reference section is checked against the **current** corpus (all 305 approved records), not against the v1 register. "No usable record" means no approved record defines the term in a form a reader could use standalone; records that merely mention the word do not count. Terms already filled by the 16 new curated records or by the 108 rewrites are marked **covered** and not listed.

### 2.1 `terminology.md` (Core Terminology)

| Missing term | What the standard says (one line) | Corpus evidence |
|---|---|---|
| Pricing (the phase) | The project phase in which price is calculated (RFI, RFP, contract renewal). | Only the stage-label fragment "Pricing – initial, contractual plan." (025). |
| Invoicing process | The end-to-end process of building the Client invoice, including all components. | No record (0 matches). |
| WFM Analyst | Any mix of forecasting, capacity planning, scheduling and/or reporting. | Only a role list inside `operations_roles` and headcount table cells (001-004, 037). |
| WFM Scheduling Analyst | Scheduling only. | Only the same role list. |
| WFM Real-Time Analyst (RTA) | The analyst responsible for real-time management. | Mentioned in 23 records; never defined. |
| WFM Software Administrator | WFM software expert/admin (scheduling tool, time-tracking tool…). | Only STUB 038. |
| Globally defined fields | Centrally set option lists: Client/Holding attributes (Industry, Report Group Industry, Sub-Industry) and LOB attributes (Line of Business, Shore, Channel). | No record; only "locally defined fields" exists. |

*Covered:* FTE, Standardized FTE, NHT, Productivity, Utilization, Efficiency, Leavers, Attrition, all 5 location types (B&M, remote off-city, remote in-city, temporary BCP, hybrid), Operations-track roles, WFM Team Leader/Assistant Manager/Manager, WFM Director/VP.

### 2.2 `hourly-breakdown-model.md` (the master hours chain)

| Missing term | What the standard says (one line) | Corpus evidence |
|---|---|---|
| Available hours (line H) | Time between transactions where the Agent is ready to accept the next one. | Only a clause inside `definition.availability_rate`; the dedicated record (030) is a garbled two-column merge. |
| Occupancy hours | "Occupancy hours" = production hours − available hours (≈ transaction hours). | Only inside the same garbled record (030). |

*Covered:* chain items A, B, C, D, E, F, G, I, J, K, L, M, N, O (A, C, G, K, L/N, M/O via the new curated records); all 8 chain rates (handled volume rate, abandon rate, availability, occupancy, in-office, unplanned OOS, planned OOS, efficiency); the three dimension families (paid/unpaid, billable/non-billable, forecasted/required/planned/scheduled/actual); all 16 shrinkage categories; PPH and Paid Hours; the reverse-chain formulas (as formula fragments only, see 009-016).

### 2.3 `introduction-and-role.md`

| Missing term | What the standard says (one line) | Corpus evidence |
|---|---|---|
| AI/RPA tier "Future evolution" | Best practice intended for future tooling support, not yet built. | Only mentioned in one record; the two other tiers have records. |

*Covered:* mission statement, documentation purpose and its four objectives, the 7-responsibility lifecycle, governance layer, WFM's economic role, organizational structure (1.5–1.5.4 apart from the POC list).

### 2.4 `billing-models.md`

| Missing term | What the standard says (one line) | Corpus evidence |
|---|---|---|
| Revenue/cost sensitivity by billing model | The two tables (which assumptions move Revenue; which move Cost, incl. "IF PAID" shrinkage) are the core diagnostic before recommending any lever. | Per-model notes exist in some records, but no record carries the mapping. |

*Covered:* all 11 models A-K at catalog level (`definition.billing_model_catalog`); AHT-cap worked example. Note: models G-K have catalog-level one-liners only, no dedicated records.

### 2.5 `financial-model.md`

No gaps at term level: the full P&L chain and the four GM/EBITDA mechanisms are covered by `definition.financial_model` and `definition.gm_ebitda_mechanisms`.

### 2.6 `operational-efficiency.md`

No gaps: definition, mission, purpose, the two toolkit components and the OEI-vs-optimized-GM distinction are covered by `definition.operational_efficiency_improvement`.

### 2.7 `forecasting.md`

| Missing term | What the standard says (one line) | Corpus evidence |
|---|---|---|
| The five forecast types | Long-term (indicative), Guidance (indicative), Locked (binding, +1 month), Internally Agreed (used for capacity + scheduling), Advisory (non-binding, current month), with horizon and bindingness. | Only "locked" and "internally agreed" appear as fragments; advisory and long-term/guidance have no record. |
| Finance calendar | Yearly commitment (budget) Sep/Oct for the next year; quarterly re-forecast in Dec, Mar, Jun, Sep. | No record. |
| Process situations A/B/C | A: Client shares a complete forecast; B: incomplete; C: none — who prepares what and how each is compared. | No record. |
| Moving-average forecast method | 7 steps: gather 2+ years, identify and quantify distorting events, normalize, compute YoY/month/week/day/interval allocations, rebuild, re-apply dated events, review. | No record. |
| AHT learning curve & cohort matrix | Weekly learning curve by tenure, blended across the FTE cohort mix into a weighted-average AHT. | Only mentioned in the "3. Excel" tool record. |
| Forecast granularity checklist | Transaction type, contractual cadence, forecast type, required breakdown, skillset/queue grouping. | No record. |
| Accountability split | WFM calculates and recommends; Operations owns the final decision on assumptions and forecasts. | No record. |

*Covered:* forecast accuracy / bias correction, leavers forecasting (partly), Erlang C, simulation/historical data analysis (except 021), six forecast assumptions named individually.

### 2.8 `capacity-planning.md`

| Missing term | What the standard says (one line) | Corpus evidence |
|---|---|---|
| Gross FTE movements (codes A-H) | Voluntary/involuntary termination, end of contract, promotion out, contractual hours change, definitive transfer, weekly transfer, new hires entering production. | No record. |
| Recruitment plan / tracker | WFM owns the new-hire number from the coverage gap; tracker refreshed weekly; Recruitment adds buffer for training/recruitment leavers and pass rate. | Only named in `definition.meetings_cadence`. |
| Contractual hours/week | The employer-recognized full-time week (denominator of headcount→FTE and of the capacity waterfall). | Only inside the capacity-calculation table formula. |

*Covered:* requirement waterfall, capacity waterfall, headcount→FTE conversion, three data layers (forecast/actuals/projection), coverage rate, under/over-capacity playbooks, company-resource optimization, TPS tool.

### 2.9 `scheduling.md`

| Missing term | What the standard says (one line) | Corpus evidence |
|---|---|---|
| Work availability | Contractual/legal shift-and-day-off limits agreed with HR/Recruitment/Supervisor; each carries an end date. | Mentioned only. |
| Work preference | An Agent's shift/day-off wish list; communicate the requirement pattern before collecting. | Mentioned only. |
| Shift bidding | WFM builds shift shells; assignment follows a ranking (performance scorecard/seniority). | No record. |
| Availability/preference fulfilment rate | Met requests ÷ total requests received. | Named only. |
| Average shift variance | Σ |start-time deltas| between consecutive shifts ÷ number of gaps measured. | Named only. |
| Weekly schedule changes rate | Change requests received in a week ÷ total shifts scheduled that week. | Named only. |
| 15-minute interval rule | Scheduling interval should be 15 min, max 30 min. | No record. |
| HOOPS (hours of operation) | Operating hours drive the coverage-shift headcount needed. | Mentioned only. |
| Nesting period | Project-specific rules for new-hire nesting | Mentioned only. |

*Covered:* publish and lock periods, on-time schedule release KPI, preference-based / rotating / fixed methods, scheduling efficiency, scheduling over/under, change/swap approval rate (qualitative).

### 2.10 `real-time-management.md`

| Missing term | What the standard says (one line) | Corpus evidence |
|---|---|---|
| Outage tracker | Fields: start/end, duration, # Agents affected, hours/minutes lost, outage type, source (Client vs internal), KPI-impact estimate tied to billing/bonus-malus. | Only the single field "KPI affected and estimated impact" exists. |
| Action-tracking log | Channel / LOB / interval / indicator / interval & cumulative result / action / improved? / comment. | Only mentioned inside `definition.vto_ot`. |

*Covered:* RTM definition, rolling periods, communication scheme (5 routes + scenario routing), action matrix, VTO/OT, over/under projection, legal data-protection requirement, individual vs mass outage handling.

### 2.11 `routing-queues-skills.md`

| Missing term | What the standard says (one line) | Corpus evidence |
|---|---|---|
| Customer value-based routing | High-value customers (e.g. platinum tier) routed to the most experienced Agents or a dedicated team. | No record. |
| Blended vs multi-skilled | Blended: switching transaction types needs no manual setting change. Multi-skilled: switching requires a manual change — a hidden switching-cost tax on availability. | No record. |

*Covered:* issue-severity routing, intelligent queue prioritization, interaction-history routing, preferred-Agent routing, geographical routing, language-preference routing, scheduled callbacks.

### 2.12 `vacation-planning.md`

| Missing term | What the standard says (one line) | Corpus evidence |
|---|---|---|
| Vacation slots per day | Calculated from the capacity plan's requirement coverage rate for the agreed rolling periods. | Named only in "6. Vacation planning". |
| Vacation accrual | Accrual rules plus projected future accrual monitored against remaining slots. | Named only in the reports record. |
| First come, first served | Approved in the order received. | No record. |
| Rotational system | Employees randomly grouped; each group has an assigned approval-priority tier. | No record. |
| Recommended prioritization order | 1) local regulations → 2) family situation → 3) absenteeism → 4) further local criteria. | No record. |

*Covered:* seniority/performance-based, complete randomization, point-based system, real-time approval principle, future new-hires planning, tooling status.

### 2.13 `optimized-gm.md`

No gaps at term level: `definition.optimized_gm` covers the definition, process, Direct Cost/PPH and stage comparison; "Stages", "Actuals" and "Projection" records exist.

### 2.14 `reports-and-analysis.md`

| Missing term | What the standard says (one line) | Corpus evidence |
|---|---|---|
| Bill-to-Pay (B2P) | Financial metric with its components, reported in WFM Gaps Monitoring. | Named only. |

*Covered:* the six dashboards by name and role (`definition.reports_and_analysis`, which summarizes each including RTM Plan vs. Actual), Short-Term Plan Level 1/Level 2, Adherence Dashboard specifications, WFM Gaps Monitoring KPI formulas (in `definition.audit_grid`), Capacity Planning Dashboard stages.

### 2.15 `wfm-team-structure.md`

| Missing term | What the standard says (one line) | Corpus evidence |
|---|---|---|
| Functional / dotted reporting line | Reports to a functional manager for expertise/specialization — governs how tasks get done. | No record. |
| Solid reporting line | Direct, formal reporting for accountability/oversight — governs what tasks get done. | No record. |
| WFM team sizing ratios | Per active Agent headcount: Analyst 1:250, RTA 1:120, total analysts 1:81, management ≈22% of WFM headcount, grand total 1:63 for 7,000 Agents. | Only table-cell fragments (001-005, 034, 037). |
| Skills & competencies matrix | Which areas are a pre-requisite vs trainable (Excel, language, contact-center experience, WFM experience/process/system/management). | No record. |
| RACI | Responsible/Accountable/Consulted/Informed for every WFM-touching task. | Named only in `definition.governance_diagram`. |
| Game Plan | Daily/weekly/monthly task scheduler: frequency, approximate time, deadline, owner, creation date. | Thin record that defers to "a dedicated chapter". |

*Covered:* legal reporting line, learning/training plan, team principles, organizational scope questions.

### 2.16 `meetings-cadence.md`

No gaps: the four core meetings, their cadence, topics and mandated participants are covered by `definition.meetings_cadence` plus individual objective records.

### 2.17 `governance-diagram.md`

No gaps: both governance-level meetings are covered by `definition.governance_diagram` and the individual objective records.

### 2.18 `audit.md`

No gaps at term level (`definition.audit_grid`). The exact 11 main items and 50 sub-item wordings are an inherent source limitation (embedded graphic tables), not a corpus gap.

---

## 3. CONSOLIDATION CANDIDATES

Near-duplicate clusters still present in the 305. ("Consolidate" = merge into one record and retire the rest; complementary pairs are flagged as such and should *not* be merged.)

| # | Cluster | Records | Recommendation |
|---|---|---|---|
| 3.1 | BEST WFM document structure (TOC) | `dddc76da` (canonical, COMPLETE) + `6ce0dd5e`, `f9794cbd`, `28e506d9` (DUPLICATE) | Keep `dddc76da`; retire the three pointers. |
| 3.2 | WFM team-sizing ratios | `f9bee2be`, `736b8869`, `05b2e587`, `f987713c`, `39964bba`, `8ba25bb6`, `b6462c9b` + `e0b1fdae` ("The WFM team ratio is based on active headcount…") | Merge into one "WFM Team Sizing Ratios" record (ratios, benchmark note, manager %, RTA 1:120, total 1:81, grand total 1:63). |
| 3.3 | Shrinkage categories | `db777192` (table) + `7c0a374a` (2.2.4 prose) + `a1678941` (PLANNED) + `b93c5b12` (UNPLANNED) + `315e2a58` + `5be29bbb` + `469357b8` (pointer) + `845509c0`/`1e86eece` (single categories) | Keep one category table + the single-category definitions; retire `469357b8` (pointer) and fold PLANNED/UNPLANNED umbrella fragments into the table record. |
| 3.4 | Scheduled hours | `definition.scheduled_hours` (curated, M+O) + `96052558` (gross only) + `45540fcc` (net only) + `55128f45` (net + unplanned merged) | The curated record already owns both lines; the three extracted records are partial duplicates → retire or fold. |
| 3.5 | Present hours | `definition.present_hours` (curated) + `09674e80` (present + unplanned merged) + `7d2d49ba` (available/occupancy merge) | Keep the curated record; split out available/occupancy hours from `7d2d49ba` before retiring the rest. |
| 3.6 | AHT components | `definition.aht` (curated) + `06871bbe` (AHT) + `11d07e30` (AHT) + `a6fa91b1` (handled volume + single AHT) + `e90e7840` (formula fragment) | Merge into the curated AHT record; keep handled volume in its own curated record. |
| 3.7 | Leavers guidance | `b96ad873` + `4c380d93` (both the "critical leavers periods" guidance; the latter truncated) | Merge into one forecast-guidance record; `definition.leavers` already owns the definition. |
| 3.8 | Short-Term Plan dashboard | `f7fc5a60` (Level 1), `898ef293` (Level 2), `8ce20c83` / `b2d7ef43` (Stages), `81f8cab2` (Projection), `675bcb98` (Actuals), `7c5628d7` / `85bcac2c` (coverage reports pair) | Consolidate `7c5628d7`/`85bcac2c` (near-identical, one says actual, one says scheduled) and keep the stage records under one dashboard parent. |
| 3.9 | Source-column cells | `40f6afeb`, `3ee18341`, `d0c1cb15`, `25528e5d` | Merge each into the dashboard record it belongs to; no standalone value. |
| 3.10 | Location types | `ac1851fd` (100% remote, off-city) + `eacc8fb9` (100% remote, in-city) | **Complementary** (differ by commutable distance) — keep both, but consider one "Remote location types" record with two rows. |
| 3.11 | Break paid / not paid | `11ac8248` + `d4dd9585` | **Complementary** (paid vs unpaid) — keep both. |

---

## 4. NOISE TO RETIRE

Records that are navigation artifacts or mis-tagged rather than knowledge. (Retiring means removing from the approved set, not deleting history.)

### 4.1 Retire / redirect

| Record | Title | Why |
|---|---|---|
| `6ce0dd5e084b92d7cdffea8c7e195fcf` | WFM ESSENTIALS … | TOC pointer ("superseded"). |
| `f9794cbd238590f2d25897eb255f3e5d` | WFM GOVERNANCE … | TOC pointer. |
| `28e506d944461c8f4ed1a3a37e8c2677` | WFM RESPONSIBILITIES … | TOC pointer. |
| `469357b8a04e0f2910edf6d2b2b70001` | In-office | Pointer ("same definition as 257 above"). |
| `b6462c9bfa573eb83542a63bccab8f32` | Customer Expert headcounts (only | Data fragment + merge instruction. |
| `40f6afeb2d1c501fa84a9a0cf8b6e801`, `3ee18341952717fcec3cca7480e7b2c4`, `d0c1cb157f680d3640ca7e6d7b48cccf` | Source | Source-column cells only. |
| `7d2d49ba8788ad66448a0e2d6531b47d` | The time between transactions | Two-column merge; extract and retire. |
| `1df818ec124249fbabd16928d6b2d467` | Refers to the amount of work … | Contains a curation instruction; strip the note and keep the first sentence. |
| `b96ad873a685ad7f81538cb4e7d447ef` | All types of Customer Expert movements … | Mis-titled: content is leaver-period forecast guidance. Retitle or merge with `4c380d93`. |

### 4.2 Retitle (content is COMPLETE; the title makes the record undiscoverable)

These records are not counted as defective in §1 because their content is complete, but their titles are truncated heading fragments. A retrieval system keyed on title will never surface them.

| Bad title | Count | Records (id fragment) |
|---|---|---|
| `of workstations` | 8 | `c6616e5c`, `f0af5a8d`, `13068c78`, `3c9077c3`, `ed6ef39d`, `9b2bea73`, `747d0f1d`, `ebfed9c4` |
| `Th` | 6 | `d1867056`, `1bbe164b`, `00c47ae6`, `5aa434be`, `6b09fb45`, `cbe2e437` |
| `Scheduled hours` | 2 | `96052558`, `45540fcc` |
| `100% remote. The employee works 100% remotely from home. The` | 2 | `ac1851fd`, `eacc8fb9` |
| `Project breakdown` | 2 | `bdd577e2`, `a61ea397` |
| `Scheduling tool coverage reports and/or short-term plan` | 2 | `7c5628d7`, `85bcac2c` |
| `Stages` | 2 | `b2d7ef43`, `3c1a15af` |
| `Once historical performance` | 2 | `e1c7a905`, `4c46f176` |
| `Objective` | 2 | `6a73be4f`, `268c99a4` |
| `Handled` | 2 | `10640d0f`, `f34093e1` |
| `It` | 2 | `0b9d725f`, `5e18c669` |
| `Metrics` | 1 | `f2339335` |
| `Source` | 1 | `25528e5d` |
| `direct`, `Below`, `KP` | 1 each | `d9e5728f`, `7e1470b9`, `83950d57` |

Also: 7 records share the title `Customer Expert headcounts (only` (6 INCOMPLETE, 1 STUB) and 8 share formula-fragment titles starting with `=` (all INCOMPLETE) — these are handled in §1/§3.

---

## 5. SUMMARY

### 5.1 Counts per class

| Class | v2 (305 approved) | v1 (289 approved) | Change |
|---|---|---|---|
| COMPLETE | **263** (86.2%) | 189 (65.4%) | +74 |
| INCOMPLETE | **36** (11.8%) | 81 (28.0%) | −45 |
| STUB | **3** (1.0%) | 19 (6.6%) | −16 |
| DUPLICATE | **3** (1.0%) | 0 | +3 |
| **Total non-complete** | **42** | **100** | **−58** |

Reconciliation: 83 of the 100 v1 non-complete records are now usable; 17 remain non-complete (9 unchanged + 8 rewritten but still defective). 25 records that v1 called COMPLETE are reclassified non-complete (†), and 1 v1 INCOMPLETE is refined to STUB (‡). 16 new curated records are all COMPLETE.

Caveat on the 263 COMPLETE: roughly 50 of them are thin one-liners (under 120 characters) or complete-content records with truncated titles (§4.2). They are self-contained but low-value; "COMPLETE" here means usable, not high-quality.

### 5.2 The 10 highest-value remaining fixes

1. **Write the forecasting method records** (2.7): five forecast types, finance calendar, situations A/B/C, moving-average method, AHT learning curve/cohort matrix. Forecasting is a core WFM responsibility and currently has almost no method-level approved record.
2. **Consolidate the WFM team-sizing fragments** (3.2) into one ratio record — 7 non-complete records and their ratios currently cannot answer "how many RTAs for 7,000 Agents".
3. **Give the 8 subject-less formula records their term and unit** (009-016), or fold them into the hourly-breakdown chain record — they are currently unretrievable algebra.
4. **Define available hours and occupancy hours** (2.2) and replace the garbled two-column merge (030).
5. **WFM-track role definitions** (Analyst, Scheduling Analyst, RTA, Software Admin) and **globally defined fields** (2.1).
6. **Scheduling inputs and metrics** (2.9): work availability, work preference, shift bidding, fulfilment rate, average shift variance, weekly changes rate, HOOPS.
7. **Vacation planning** (2.12): accrual, slots per day, first-come-first-served and rotational models, recommended prioritization order.
8. **RTM operational artifacts** (2.10): outage tracker and action-tracking log.
9. **Routing** (2.11): customer value-based routing and the blended vs multi-skilled distinction.
10. **Clean the corpus** (§4): retire the 3 TOC duplicates + pointer + data fragment, strip the curation note from `1df818ec`, and retitle the truncated-title records (`of workstations` ×8, `Th` ×6, remote ×2, …).

### 5.3 Coverage verdict

The corpus is now substantially better than v1: every previously STUB tool/role record has a definition, and the hours chain, the 8 chain rates, the billing-model catalog and the 16 shrinkage categories are represented. The remaining weaknesses are concentrated in three places: (a) **method-level content** for forecasting and scheduling (the "how", not the "what"), (b) **fragmented table cells** that were never consolidated (team sizing, source columns, formula-only records), and (c) **title/metadata defects** that make otherwise-complete records undiscoverable. None of the 42 non-complete records contradicts the standard's terminology; the only contaminated record is `1df818ec` (curation note left inline).
