# Knowledge Rewrite Proposals

**Date:** 2026-12-20
**Corpus:** `actual_ingestion_output/knowledge_records.json` (30,105 records total)
**Scope:** the 20 curated definition records (`canonical_key` starts with `definition.`, `version_label = curated-1.0`). The other 408 `definition.*` records are `extracted-1.0` ingestion fragments (`definition.effort`, `definition.notes`, `definition.source`, …) and are not curated definitions, so they are out of scope.
**Ground truth:** the synthesized WFM standard at `~/.agents/skills/wfm-consultant/references/` (17 markdown files). Citations use those file names and section headings.
**Status of proposals:** none of the records was modified. This report only proposes rewrites.

---

## 0. Pinned terminology

These definitions are used throughout this report exactly as the standard states them. They are the source of most of the overlap/contradiction findings in §3.

| Metric | Canonical formula | Answers the question |
|---|---|---|
| **Utilization** | Production Hours ÷ Present Hours (excl. NHT) | How much of paid present time is production time? |
| **Occupancy** | Transaction Hours ÷ Production Hours | How busy are Agents while on production? |
| **Availability rate** | Available Hours ÷ Production Hours (= 1 − Occupancy) | How much production time is ready-but-idle? |
| **Efficiency** | Transaction Hours ÷ Present Hours (excl. NHT) | How much paid present time is handle time? (= Utilization × Occupancy) |
| **PPH** | Paid present hours (excl. NHT) — *despite the name "Paid Production Hours"* | The denominator for Direct Cost/PPH |

The hourly breakdown chain the records refer to (A→O, from `hourly-breakdown-model.md`): A offered volume → B abandoned → C handled volume → D single AHT → E concurrency → F AHT → G transaction hours → H available hours → I production hours → J in-office shrinkage → K present hours (excl. NHT) → L unplanned out-of-office shrinkage → M scheduled hours net → N planned out-of-office shrinkage → O scheduled hours gross.

---

## 1. Summary of verdicts

| # | canonical_key | Current title | Verdict |
|---|---|---|---|
| 1 | `definition.fte` | FTE (Full-Time Equivalent) Definition & Standardized FTE | PARAPHRASE |
| 2 | `definition.occupancy` | Occupancy Definition (vs. Utilization) | PARAPHRASE |
| 3 | `definition.utilization` | Utilization Definition (vs. Occupancy) | PARAPHRASE |
| 4 | `definition.aht` | AHT (Average Handling Time) Definition & Concurrency | KEEP AS-IS |
| 5 | `definition.shrinkage` | Shrinkage (In-Office, Unplanned Out-of-Office, Planned Out-of-Office) Definition & Rates | PARAPHRASE |
| 6 | `definition.adherence` | Schedule Adherence Definition & Measurement | PARAPHRASE |
| 7 | `definition.conformance` | Conformance Definition (vs. Adherence) | KEEP AS-IS |
| 8 | `definition.asa` | ASA (Average Speed of Answer) Definition | PARAPHRASE |
| 9 | `definition.service_level` | Service Level Definition (vs. ASA and Abandonment) | EXPAND |
| 10 | `definition.coverage_rate` | Requirement Coverage Rate Definition (Capacity / Requirement) | EXPAND |
| 11 | `definition.workload` | Workload / Traffic Intensity (Erlangs) Definition | PARAPHRASE |
| 12 | `definition.availability_rate` | Availability Rate Definition | PARAPHRASE |
| 13 | `definition.financial_model` | Financial Model: P&L Simplified Model & WFM Accountability Zone | KEEP AS-IS |
| 14 | `definition.gm_ebitda_mechanisms` | GM & EBITDA Optimization Mechanisms (4 Scenarios) | KEEP AS-IS |
| 15 | `definition.operational_efficiency_improvement` | Operational Efficiency Improvement (OEI) Toolkit | PARAPHRASE |
| 16 | `definition.optimized_gm` | Estimating the Optimized GM & Direct Cost/PPH | PARAPHRASE |
| 17 | `definition.reports_and_analysis` | Standard WFM Reports & Analysis Dashboards | PARAPHRASE |
| 18 | `definition.meetings_cadence` | WFM Meetings Cadence & Communication Standard | PARAPHRASE |
| 19 | `definition.governance_diagram` | WFM Governance Structure (BEST WFM 24) | PARAPHRASE |
| 20 | `definition.audit_grid` | BEST WFM Audit Grid & Audit KPIs | PARAPHRASE |

---

## 2. Record-by-record proposals

### 2.1 `definition.fte`

- **knowledge_version_id:** `knowledge_version_5c9a02def7db81535f4c4a10692e4614`
- **Current title:** FTE (Full-Time Equivalent) Definition & Standardized FTE
- **VERDICT:** PARAPHRASE

**PROPOSED TEXT**
> Full-Time Equivalent (FTE) is a workload unit where one FTE equals one employee working full-time, counted in paid hours only; two half-time employees equal one FTE, and "full-time" is defined locally by labor law or regulation. Convert headcount to FTE by summing every employee's contracted weekly hours and dividing by the employer-recognized full-time week (e.g. 8 employees × 40 h + 2 × 20 h = 360 h ÷ 40 = 9 FTE). Standardized FTE (the benchmark unit) = Σ scheduled hours gross ÷ 40 (weekly), ÷ 173 (monthly) or ÷ 2,080 (yearly), so sites and contracts can be compared on a common basis. Because FTE can be calculated at every rung of the hourly breakdown chain, always use the qualified name (Transaction FTEs, Production FTEs, Present FTEs, Scheduled FTEs Net, Scheduled FTEs Gross) rather than a bare "FTE".

**SECTION CITATION**
`terminology.md` § General Terms (FTE, Standardized FTE); `capacity-planning.md` § Headcount → Gross FTE conversion (worked example and contractual hours/week); `hourly-breakdown-model.md` § FTE naming discipline.

**QUALITY NOTES**
- The current headcount formula `FTE = Headcount × (contract hours per week / full-time weekly hours)` is only correct when every employee has the same contract hours. The standard's method is a sum over employees (the 360 h ÷ 40 = 9 FTE example), so the formula should be replaced.
- Inherited tension (not introduced by the record): FTE is defined on *paid* hours, but standardized FTE uses *scheduled hours gross* (chain item O, which can include unpaid time per the paid/unpaid dimension). Worth raising with the standard owner rather than silently resolving.
- Locator provenance looks unreliable (see §4.1).

---

### 2.2 `definition.occupancy`

- **knowledge_version_id:** `knowledge_version_583e1b8aaffd4f6473e5896b1654f5b7`
- **Current title:** Occupancy Definition (vs. Utilization)
- **VERDICT:** PARAPHRASE

**PROPOSED TEXT**
> Occupancy = Transaction Hours ÷ Production Hours (hourly breakdown G ÷ I): how much of the time Agents are on production is spent actually handling transactions. It is the complement of availability rate (Occupancy = 1 − Availability rate). It is not Utilization: Occupancy measures busy-ness while on production, while Utilization measures how much of paid present time becomes production at all. Some tools label Transaction Hours ÷ Production Hours as "Utilization" — per the WFM standard that formula is Occupancy, so flag it whenever a tool export is interpreted.

**SECTION CITATION**
`hourly-breakdown-model.md` § The Hourly Breakdown Model (rows G, H, I) and § Rates Calculated From the Chain (row D, Occupancy); `terminology.md` § General Terms (Utilization note).

**QUALITY NOTES**
- The formula and the tool-mislabel warning are correct and match the standard.
- "how much of the time agents are available for work" collides with the chain's defined term *available hours* (ready between transactions). "On production" is the precise wording; the rewrite fixes this.
- This record should *own* the tool-mislabel warning; `definition.utilization` repeats it today (see §3.1).

---

### 2.3 `definition.utilization`

- **knowledge_version_id:** `knowledge_version_ecbee25814d0ee7c284a181491c7d41e`
- **Current title:** Utilization Definition (vs. Occupancy)
- **VERDICT:** PARAPHRASE

**PROPOSED TEXT**
> Utilization = Production Hours ÷ Present Hours (excl. NHT), the share of paid present time that is production time (handling transactions or ready to accept one); equivalently Utilization = 1 − In-office shrinkage rate. It sits above Occupancy in the chain: Utilization = Production ÷ Present, Occupancy = Transaction ÷ Production, and Efficiency = Transaction ÷ Present = Utilization × Occupancy. It is not a busy-ness measure: available (idle) time still counts as utilized because it is production time. Some tools export Transaction Hours ÷ Production Hours under the name "Utilization"; per the WFM standard that is Occupancy, so flag the discrepancy whenever a tool export is interpreted (see `definition.occupancy`).

**SECTION CITATION**
`terminology.md` § General Terms (Utilization, Efficiency); `hourly-breakdown-model.md` § Rates Calculated From the Chain (rows E, H) and the Occupancy ≠ Utilization reminder.

**QUALITY NOTES**
- Accurate and aligned with the standard. The only wording risk is "logged in and available for contacts", which can be misread as *available hours only*; "production time (handling or ready)" is exact.
- The `= 1 − In-office shrinkage rate` identity holds only because present hours = production hours + in-office shrinkage hours in the chain; worth stating the dependency in one clause.
- Repeats the tool-mislabel sentence that `definition.occupancy` also carries; keep one owner and cross-link.

---

### 2.4 `definition.aht`

- **knowledge_version_id:** `knowledge_version_06871bbe5a02280e8ef9a3e67f315674`
- **Current title:** AHT (Average Handling Time) Definition & Concurrency
- **VERDICT:** KEEP AS-IS

**PROPOSED TEXT**
> AHT (Average Handling Time) = Single AHT / Concurrency rate, where Single AHT = talk time + hold time + ACW (auto + manual) for one transaction. For chat/messaging, concurrency > 1 reduces effective AHT per agent; for voice, concurrency = 1. Ring time is excluded by default (it may be included per ACD setup or Client request; if included, remove it from other statuses to avoid double counting). Transaction hours = handled volume x AHT.

**SECTION CITATION**
`hourly-breakdown-model.md` § The Hourly Breakdown Model (rows D single AHT, E concurrency, F AHT, G transaction hours).

**QUALITY NOTES**
- Complete and correct against the standard. Optional cosmetic addition only: name it chain item F, whose output feeds G.
- Could cross-link `definition.workload`, which restates transaction hours (see §3.6).

---

### 2.5 `definition.shrinkage`

- **knowledge_version_id:** `knowledge_version_c727f9f27f177552025a5373907af9ef`
- **Current title:** Shrinkage (In-Office, Unplanned Out-of-Office, Planned Out-of-Office) Definition & Rates
- **VERDICT:** PARAPHRASE

**PROPOSED TEXT**
> Shrinkage is the share of scheduled or paid time that is not available for productive work, split into three buckets that map onto the hourly breakdown chain. In-office shrinkage rate = in-office shrinkage hours ÷ present hours (excl. NHT), covering paid and personal breaks, meetings, coaching, production training, technical issues, administrative tasks and lost time. Unplanned out-of-office shrinkage rate = unplanned out-of-office hours ÷ scheduled hours net, covering sickness, no-call-no-show, lateness and early leavers, lost leaver hours, unplanned personal leave and unplanned vacation; planned out-of-office shrinkage rate = planned out-of-office hours ÷ scheduled hours gross, covering planned vacation and other planned time off. The planned/unplanned split hinges on timing relative to schedule publication, not on the absence type. Net-to-gross staffing solves the chain upward with the matching rate at each rung: present = production ÷ (1 − in-office rate), scheduled net = present ÷ (1 − unplanned rate), scheduled gross = net ÷ (1 − planned rate).

**SECTION CITATION**
`hourly-breakdown-model.md` § The Hourly Breakdown Model (J–O), § Rates Calculated From the Chain (E–G), § Alternative Useful Formulas (B–D), § In-Office and Out-of-Office Shrinkage Categories.

**QUALITY NOTES**
- Categories and rates match the standard.
- The current sentence "Gross = Net / (1 - shrinkage rate)" is ambiguous: three different shrinkage rates apply at three different rungs. The rewrite names the rate per rung.
- "the portion of paid/scheduled time" mixes two bases (paid hours vs scheduled hours); the three rates each use a different base (present / scheduled net / scheduled gross).
- This record is the complement source for `definition.utilization` (in-office rate = 1 − Utilization); cross-link both ways.

---

### 2.6 `definition.adherence`

- **knowledge_version_id:** `knowledge_version_2f0a3657f070518d2f8f866fe3cfcbbe`
- **Current title:** Schedule Adherence Definition & Measurement
- **VERDICT:** PARAPHRASE

**PROPOSED TEXT**
> Schedule adherence is the degree to which an Agent follows the published schedule in time: start/stop times, breaks, lunch and off-phone activities, i.e. being in the right state at the right moment [General WFM expertise]. It is measured against a defined infraction threshold (e.g. 5 minutes) and reported in hours, %, and event count, split by infraction reason and adjustment explanation, rolled up by Supervisor/Client/OM/OAM, and paired with an on-time adjustment rate for time-keeping corrections. Adherence is a timing measure; it is distinct from conformance, which compares state-time totals regardless of when they occurred. The WFM standard defines the Adherence Dashboard's reporting specifications but not the adherence formula itself, so pin the formula (e.g. adhered time ÷ scheduled time) in the project glossary [General WFM expertise].

**SECTION CITATION**
`reports-and-analysis.md` § 6. Adherence Dashboard (reporting specifications); `real-time-management.md` § Responsibility Checklist (adherence monitoring).

**QUALITY NOTES**
- The standard does not define adherence; most of this record is general expertise, and the rewrite says so explicitly.
- The current phrasing "weighs time in the right state regardless of schedule timing" is a loose description of conformance; the rewrite tightens it.
- The record's locator (`wfm-reference-24.md` line 4562, section "of workstations") is implausible for a definition of adherence and looks like a bad ingest match (see §4.1).
- The repo's own `TERMINOLOGY.md` uses `(In-Adherence Time) / (Scheduled Time)`; recommend pinning that as the house formula to remove ambiguity.

---

### 2.7 `definition.conformance`

- **knowledge_version_id:** `knowledge_version_f84a58f8b1eba8c47740721f845b1c1f`
- **Current title:** Conformance Definition (vs. Adherence)
- **VERDICT:** KEEP AS-IS

**PROPOSED TEXT**
> Conformance: the degree to which time spent in the correct states matches the scheduled requirement, independent of whether it happened at the scheduled time. Adherence measures timing against the schedule; conformance measures state-time totals. [General WFM expertise: not explicitly defined in the internal reference document.]

**SECTION CITATION**
No reference section defines conformance. Nearest: `reports-and-analysis.md` § 6. Adherence Dashboard (time-keeping-based infraction reporting).

**QUALITY NOTES**
- Honestly labeled as general expertise; consistent with the repo `TERMINOLOGY.md` (`Total Delivered Hours / Total Scheduled Hours`).
- Keep it short and cross-link `definition.adherence`; do not pad it with invented detail.

---

### 2.8 `definition.asa`

- **knowledge_version_id:** `knowledge_version_4fa39ec9a1914121612e618c13f40ee8`
- **Current title:** ASA (Average Speed of Answer) Definition
- **VERDICT:** PARAPHRASE

**PROPOSED TEXT**
> ASA (Average Speed of Answer) is the average time a contact waits in queue before being answered, computed over answered contacts: ASA = Σ wait time of answered contacts ÷ answered contacts [General WFM expertise]. As an arithmetic mean it hides tail latency, and because abandonments remove the longest waits from the answered sample it can look healthy while service level fails; always read it alongside service level and abandonment rate (abandoned ÷ offered). The WFM standard mentions ASA only as a live routing indicator that queue prioritization can react to, not as a defined metric, so the formula and threshold conventions must be set locally [General WFM expertise].

**SECTION CITATION**
`routing-queues-skills.md` § Queue-based prioritization (intelligent queue prioritization names ASA); `hourly-breakdown-model.md` § Rates Calculated From the Chain (row B, abandon rate).

**QUALITY NOTES**
- The standard does not define ASA; the formula and caveats are general expertise and are labeled.
- Denominator convention (answered only vs all offered) should be pinned in the project glossary; tools differ.

---

### 2.9 `definition.service_level`

- **knowledge_version_id:** `knowledge_version_047c5eb6291204d52f7219344b7ff365`
- **Current title:** Service Level Definition (vs. ASA and Abandonment)
- **VERDICT:** EXPAND

**PROPOSED TEXT**
> Service level is the percentage of contacts answered within a defined time threshold, written as threshold/time (e.g. 80/20 = 80% of contacts answered within 20 seconds) [General WFM expertise]. Pin the denominator in the contract: answered-within-threshold ÷ offered contacts includes abandonments, while ÷ answered contacts does not [General WFM expertise]. It is distinct from ASA (average wait) and abandonment rate (abandoned ÷ offered), and the contractual target is typically daily. Real-time management runs a White/Green/Amber/Red action matrix against it: for an 80% daily target, White > 85% (release VTO), Green 80–85%, Amber 75–80% (protect the queue, refuse additional shrinkage), Red < 75% (redistribute breaks and quality activities, collect overtime).

**SECTION CITATION**
`real-time-management.md` § C. RTM Action Matrix (worked example, 80% daily contractual target); `hourly-breakdown-model.md` § Rates Calculated From the Chain (row B, abandon rate); `terminology.md` § General Terms (contractual assumptions/SLAs).

**QUALITY NOTES**
- The current record has no formula and does not state the denominator ambiguity; that is the main gap.
- "Typically daily" comes from the RTM worked example, not from an explicit rule; the standard also uses interval-level bands for actioning. Keep both levels visible.
- Overlaps `definition.asa`; see §3.7.

---

### 2.10 `definition.coverage_rate`

- **knowledge_version_id:** `knowledge_version_48637d7e7f0de8a209fb3fc3ad8143be`
- **Current title:** Requirement Coverage Rate Definition (Capacity / Requirement)
- **VERDICT:** EXPAND

**PROPOSED TEXT**
> Requirement coverage rate = Capacity ÷ Requirement (CAP/REQ), measured at minimum at the Production Hours level (other levels tracked per business model); the internal objective is 100% every week. It is the KPI the capacity planning review is centered on, inside a weekly-granularity, 6+ month rolling capacity plan for people, IT and facilities. Because the requirement waterfall (A→G) and capacity waterfall (A→G) are mirror images, gaps at any rung are directly comparable. Over-capacity (coverage > 100%) triggers levers such as extra PTO, more in-office shrinkage, bank-hour reduction, contract management or floaters reallocated out; under-capacity (< 100%) triggers AHT reduction, less in-office shrinkage, shifted vacations, overtime, more scheduled hours, new-hire recruitment, floaters in, or local flexibility mechanisms.

**SECTION CITATION**
`capacity-planning.md` § Requirement Coverage Rate, § Definition & Purpose, § Decision Playbook (Under-capacity / Over-capacity).

**QUALITY NOTES**
- The current record is accurate; the expansion adds the plan context and the actionable lever lists, which is what makes the metric useful in retrieval.
- The same formula is audit KPI #2 (`definition.audit_grid`); the audit record should cite this record instead of re-deriving it (see §3.5).

---

### 2.11 `definition.workload`

- **knowledge_version_id:** `knowledge_version_eafe8d1f1778322dc34c86cf46efd8f4`
- **Current title:** Workload / Traffic Intensity (Erlangs) Definition
- **VERDICT:** PARAPHRASE

**PROPOSED TEXT**
> Workload (traffic intensity, in Erlangs) is the average number of concurrent transactions being worked: workload (Erlangs) = (offered or handled volume × AHT) ÷ interval seconds [General WFM expertise]. Workload hours = volume × AHT ÷ 3,600, which is exactly Transaction Hours (hourly breakdown item G) for the same volume. One Erlang means one hour of continuous work per hour of time; use offered volume for staffing/Erlang-C sizing and handled volume for workload actually performed [General WFM expertise]. The WFM standard uses Erlang C as an availability-rate sizing method but does not define traffic intensity, so keep the formula's unit convention explicit (AHT and interval in the same unit, normally seconds) [General WFM expertise].

**SECTION CITATION**
`hourly-breakdown-model.md` § The Hourly Breakdown Model (row G, transaction hours = handled volume × AHT); `forecasting.md` § Forecasting Availability Rate — Erlang C vs. Simulation.

**QUALITY NOTES**
- The Erlang definition is not in the ground truth; every ungrounded sentence is labeled.
- "offered or handled" is correct but unexplained in the current record; the rewrite says when each is used.
- Overlaps `definition.aht` on transaction hours; the workload record should reference chain G rather than re-derive AHT (§3.6).

---

### 2.12 `definition.availability_rate`

- **knowledge_version_id:** `knowledge_version_6db3b1cb770d419566eebd3d615f17ad`
- **Current title:** Availability Rate Definition
- **VERDICT:** PARAPHRASE

**PROPOSED TEXT**
> Availability rate = Available Hours ÷ Production Hours, where available hours are the time between transactions when an Agent is ready to accept the next contact. It is the fraction of production time that is ready-but-idle, so Availability rate = 1 − Occupancy. It is the assumption that converts transaction hours into required production hours in the requirement waterfall: Production hours = Transaction hours ÷ (1 − availability rate) = Transaction hours ÷ Occupancy. It is also the main routing/multi-skilling lever: better queue grouping and skills design raise achievable availability without over- or under-staffing.

**SECTION CITATION**
`hourly-breakdown-model.md` § Rates Calculated From the Chain (row C, availability rate), § Alternative Useful Formulas (row A); `routing-queues-skills.md` § Definition & Purpose.

**QUALITY NOTES**
- Formula correct. "idle/ready" should be "ready to accept the next contact" to avoid ambiguity with idle-agent statuses.
- Terminology collision worth flagging in the corpus: *availability rate* (this capacity metric) vs *work availability* (`scheduling.md` § Two Inputs From Employees — an employee's contractual shift limits). They are unrelated and should never be merged.
- Complements `definition.occupancy`; see §3.1.

---

### 2.13 `definition.financial_model`

- **knowledge_version_id:** `knowledge_version_bd0f49429a8ae158d3af2c4899af13d4`
- **Current title:** Financial Model: P&L Simplified Model & WFM Accountability Zone
- **VERDICT:** KEEP AS-IS

**PROPOSED TEXT**
> P&L chain: Total net revenue = total revenue - intercompany costs of revenue. Gross margin (GM) = total net revenue - direct costs. EBITDA = GM - total SG&A - other operating income/expenses. EBIT = EBITDA - depreciation and amortization. EBT = EBIT - financial items and associates. Direct costs cover 7 employee categories (Customer Experts, Supervisors, dedicated employees, recruiters & selectors, Client IT support, others such as trainers and WFM analysts). WFM is primarily accountable up to GM; SG&A matters because it contains company-resource costs driven by WFM planning.

**SECTION CITATION**
`financial-model.md` § P&L Simplified Model (including the WFM accountability note); `billing-models.md` § How this feeds other calculations.

**QUALITY NOTES**
- Accurate and complete for WFM's scope. The standard's table continues below EBT (non-recurring items, tax, after-tax earnings); WFM does not need them, but a one-line pointer would be defensible.
- "7 employee categories" follows the standard, whose list names six explicitly plus an "others" bucket; keep as-is rather than inventing a seventh name.
- No rewrite needed.

---

### 2.14 `definition.gm_ebitda_mechanisms`

- **knowledge_version_id:** `knowledge_version_faaaa62890dd03d7157de9ea4a3e8e6d`
- **Current title:** GM & EBITDA Optimization Mechanisms (4 Scenarios)
- **VERDICT:** KEEP AS-IS

**PROPOSED TEXT**
> Four operational mechanisms move the financials: (1) decrease employee non-billable hours while holding revenue -> GM increases; (2) hold total hours constant while converting non-billable hours into billable ones -> revenue increases, hence GM increases; (3) decrease other direct costs (e.g. recruiting) while holding revenue -> GM increases; (4) decrease SG&A costs (e.g. company resources) while holding GM -> EBITDA increases. Always cross-check the billing model first: a lever only helps if it moves revenue and/or cost in the desired direction under that model.

**SECTION CITATION**
`financial-model.md` § GM & EBITDA Optimization Mechanisms (table + billing-model reading note); `billing-models.md` § Which assumptions move Revenue / § Which assumptions move Cost.

**QUALITY NOTES**
- Accurate, concise, and already carries the billing-model gate. No rewrite needed.
- Overlaps the other financial records at the concept level; see §3.4 for differentiation.

---

### 2.15 `definition.operational_efficiency_improvement`

- **knowledge_version_id:** `knowledge_version_9e42994890ede732ec86567257e16e04`
- **Current title:** Operational Efficiency Improvement (OEI) Toolkit
- **VERDICT:** PARAPHRASE

**PROPOSED TEXT**
> OEI (Operational Efficiency Improvement) is a flexible, non-mandatory toolkit for diagnosing operational inefficiency and identifying the levers behind a profitability gap, run in collaboration with Operations, Financial Controlling and Client Management. It compares actual hourly-breakdown economics (Revenue/hour and Cost/hour) against the projections from Pricing, Commitment or Re-forecast, surfaces discrepancies, breaks the gap into individual contributing items, and drives corrective action with a standardized calculation method that stays comparable from a single service line to a whole account. The toolkit has two components: a BI dashboard/reporting layer (the regional/global baseline view, replicated for broader Operations and Client Services access) and a process document (concept definitions, formulas, participants, calendar, meeting structure). It is the monitoring/diagnosis layer that pairs with optimized-GM estimation, the forward-looking modeling layer: use OEI to ask where the actual-vs-projection gap comes from and who must act, and GM estimation to ask what a specific assumption change would do to GM.

**SECTION CITATION**
`operational-efficiency.md` § What it is, § Mission, § Purpose, § Toolkit components; `optimized-gm.md` § Definition & Purpose (modeling vs monitoring split).

**QUALITY NOTES**
- The tool brand names in the current record (Jedox web app, Power BI reporting, "OEI dashboard") are not in the ground-truth reference, which lists only a BI dashboard/reporting layer plus a process document. Either verify them against the source PDF or leave them out of the canonical record.
- The mission sentence ("achieve and surpass operational objectives by understanding the gap versus Pricing/Budget/Reforecast assumptions and driving corrective actions") is missing and worth adding.

---

### 2.16 `definition.optimized_gm`

- **knowledge_version_id:** `knowledge_version_6009a5d5c2c9646d53f371de76af158f`
- **Current title:** Estimating the Optimized GM & Direct Cost/PPH
- **VERDICT:** PARAPHRASE

**PROPOSED TEXT**
> Estimating the optimized GM means computing the margin that should be achieved if all WFM assumptions are met, and quantifying how a deviation in any single assumption moves it. The fast-estimation metric is Direct Cost/PPH = total direct cost ÷ total Customer Expert present hours, where PPH means paid present hours (excl. NHT) despite the name. Process: identify the billing model; read the contract's WFM clauses (Invoicing/Pricing sections, but the whole contract) to model revenue and direct-cost mechanisms; model each assumption's impact using the billing model's revenue/cost tables; calculate the GM estimate; compare GM and assumptions across pricing → commitment → re-forecast → capacity planning → scheduling → actuals and propose corrective actions; communicate the insight to decision-makers. Save the assumptions used at every stage for gap tracking. Worked example: a 30-second AHT reduction on a per-transaction model raised revenue by €4,681 and GM by 1.91 points, with the whole capacity chain held constant except AHT.

**SECTION CITATION**
`optimized-gm.md` § Direct Cost / PPH, § Process, § Worked example (30-second AHT improvement); `hourly-breakdown-model.md` § PPH and Paid Hours naming trap.

**QUALITY NOTES**
- Content accurate; the current version runs to 8+ sentences, so this is a compression rather than a correction.
- "Customer Expert" is this organization's Agent title (`terminology.md` § Operations track); fine to keep, but the record could say so once.
- Overlaps `definition.gm_ebitda_mechanisms` and `definition.operational_efficiency_improvement`; see §3.4.

---

### 2.17 `definition.reports_and_analysis`

- **knowledge_version_id:** `knowledge_version_3f5262c781f980c6ab0e26b8da97a508`
- **Current title:** Standard WFM Reports & Analysis Dashboards
- **VERDICT:** PARAPHRASE

**PROPOSED TEXT**
> The standard WFM reporting set has six dashboards, and every KPI in them needs a defined target with variance measured and analyzed. The Capacity Planning Dashboard shows requirement/capacity calculation, coverage on production hours and company resources across estimation/locked/actuals/updated-estimation stages (weekly, 6+ months); the Short-Term Plan shows requirement vs schedules vs actuals with gaps in % and absolute numbers (interval/daily). The Schedules Convenience report covers preference/availability fulfilment, fairness, vacation accrued vs slots, change/swap approval rate, weekly changes rate and average shift variance; the RTM Plan vs Actual shows every forecasting/capacity/scheduling assumption and project KPI per interval and cumulative day. WFM Gaps Monitoring carries the full hourly-breakdown assumptions across stages plus GM estimation and Bill-to-Pay (B2P); the Adherence Dashboard reports initial vs adjusted infractions in hours, % and events, by reason and by Supervisor/Client/OM/OAM, plus on-time adjustment rate. The operational dashboards must reconcile with the adjacent stage's tool (Adherence and Schedules Convenience excepted), and WFM Gaps Monitoring is the executive-level view.

**SECTION CITATION**
`reports-and-analysis.md` § 1–6 and § Cross-cutting notes.

**QUALITY NOTES**
- Accurate; the only issue is density. If retrieval tests show questions about a single dashboard (e.g. "what's in the RTM Plan vs Actual?") are poorly served, split this into a parent record plus six child records, one per dashboard.
- "stages estimation/locked/actuals/updated estimation" matches the standard; keep the exact stage names.

---

### 2.18 `definition.meetings_cadence`

- **knowledge_version_id:** `knowledge_version_59614a8b4b452762bc7ac2a65a9235b6`
- **Current title:** WFM Meetings Cadence & Communication Standard
- **VERDICT:** PARAPHRASE

**PROPOSED TEXT**
> WFM runs four core meeting cadences plus two governance-level meetings. (1) Volume/Hours Forecast Review — minimum monthly or whenever a forecast arrives: forecast trends vs the previous one, capacity implications, forecast accuracy, whether to challenge the Client, and whether the internally agreed forecast should equal the locked one. (2) Capacity Planning Review — weekly, centered on the 100% weekly requirement coverage objective: all assumptions, recruitment tracker, quality/training plan, support ratios, company resources, and gap analysis across stages. (3) Schedules Review — weekly: past-week required vs actual, upcoming-week required vs scheduled, over/under alignment with capacity projections, and the schedules convenience report. (4) RTM Routine — recommended daily: critical moments of the day, environment events, priorities and RTM guidelines. Above these sit the monthly cross-functional Operations Performance Review (M3) and the weekly Financial Projections Review owned by Financial Controlling. Minutes must record actions, owners and timelines and go out promptly.

**SECTION CITATION**
`meetings-cadence.md` § 1–4 and § Additional governance-level meetings; `governance-diagram.md` § Monthly Operations Performance Review.

**QUALITY NOTES**
- Accurate. The name "Monthly Management Meeting (M3)" does not appear in the ground truth, which calls it the Monthly Operations Performance Review; keep M3 only as a local alias.
- Overlaps `definition.governance_diagram` almost word-for-word on the cadence list (see §3.3).

---

### 2.19 `definition.governance_diagram`

- **knowledge_version_id:** `knowledge_version_26ff8d4de0a1929b6d147d467ad1787b`
- **Current title:** WFM Governance Structure (BEST WFM 24)
- **VERDICT:** PARAPHRASE

**PROPOSED TEXT**
> WFM governance connects the WFM analysts and WFM lead to the Operations lead (OM/OAM), the Account Manager/Financial Controller, and the Recruitment/Quality/Training leads on monthly, weekly and daily rhythms. Meeting initiation depends on the routine: WFM leads the forecast, capacity planning, schedules and RTM cadences, Financial Controlling owns the weekly financial projections review, and the monthly cross-functional Operations Performance Review aligns the site/account on operational excellence. The background processes feeding this rhythm are forecasting, capacity planning, scheduling, RTM, vacation planning, routing, the game plan, WFM gaps monitoring, and estimating the optimized GM. RACI is defined for every WFM-touching task so cross-department ownership is explicit, and this governance view ties together the meeting cadence, the dashboards and the WFM team structure.

**SECTION CITATION**
`governance-diagram.md` § Monthly Operations Performance Review, § Financial Projections Review, § How this fits the rest of the governance structure; `wfm-team-structure.md` § 4. Game Plan and RACI; `meetings-cadence.md`.

**QUALITY NOTES**
- The current record duplicates the cadence list and background-process list already carried by `definition.meetings_cadence`. Rewrite so this record owns *who owns what* (roles, initiation, RACI) and defers agenda detail to the meetings record (§3.3).
- "Meetings are initiated by the WFM team or by another department depending on the routine" is correct but vague; the rewrite names the owners the standard actually identifies.

---

### 2.20 `definition.audit_grid`

- **knowledge_version_id:** `knowledge_version_47eb7e572d45b4e1b94146c85d556080`
- **Current title:** BEST WFM Audit Grid & Audit KPIs
- **VERDICT:** PARAPHRASE

**PROPOSED TEXT**
> The BEST WFM audit grid evaluates the internal efficiency of WFM processes, not Client KPI achievement: a project can hit every Client SLA and still score poorly on process discipline, and vice versa. It has 11 main items and 50 sub-items, each carrying a defined description of compliance evidence and rolling up from sub-item to main item; every item must be evaluated on every project, and "not applicable" is valid only with evidence that compliance is genuinely impossible. The exact 50 sub-item wordings and the specific KPI list live in embedded graphic tables in the source document (pages 102–105), so pull the authoritative wording from the source PDF rather than a reconstruction; the 11 main items most plausibly map to the core WFM responsibility areas plus the governance areas, but that mapping is an inference to verify. The audit KPIs focus on WFM process efficiency and are mandatory unless the source's remarks column says otherwise; those corroborated by the reporting standard are cap-plan coverage = capacity production hours ÷ requirement production hours, schedules compliance = scheduled hours net (scheduling tool) ÷ scheduled hours net (cap-plan capacity), and pricing productivity variance = (present hours recalculated on pricing assumptions − actual present hours) ÷ present hours recalculated on pricing assumptions (target 0%). The other KPIs in the current record (volume FCA, production-hours completion, Client requirement completion, service-level completion, cap-plan GM completion) should be verified against the PDF before being treated as authoritative.

**SECTION CITATION**
`audit.md` § What the Audit Covers, § Audit Grid — Structure, § Audit KPIs, § How to use this file in practice; `reports-and-analysis.md` § 5 (coverage, schedules compliance, pricing productivity variance definitions).

**QUALITY NOTES**
- The current record presents the 11-item list as fact, but `audit.md` explicitly says that list is "a reasonable inference, not a confirmed list" and that the exact sub-item/KPI wording must be pulled from the PDF. That is the main quality issue.
- KPI 4 in the current record is "production hours completion = actual / expected production hours", while `reports-and-analysis.md` names "Cap plan capacity production-hours completion = Production hours (achieved) ÷ Production hours (cap plan capacity)"; align the denominator naming. KPI 3 similarly says "(scheduling tool)" where the standard says "(scheduling expectation)".
- KPI 2 duplicates `definition.coverage_rate`; cross-link instead of re-deriving (§3.5).

---

## 3. Overlap and contradiction flags

No record pair outright contradicts another on a formula. The following pairs overlap (some almost duplicate each other) and need differentiation.

### 3.1 Utilization ↔ Occupancy ↔ Availability rate ↔ Efficiency (highest priority)

**Problem.** `definition.occupancy` and `definition.utilization` have mirror titles ("X Definition (vs. Y)") and both repeat the same "some tools mislabel …" warning. Availability rate is the mathematical complement of occupancy but has no link to either. Efficiency exists in the standard and in the repo glossary but has no curated record at all.

**Differentiation proposal.**
- Use one canonical four-row table (see §0) verbatim in all records.
- Occupancy = busy-ness of production time (agent-level, queue pressure, Erlang trade-offs).
- Utilization = conversion of paid present time into production (shrinkage, absence, seat efficiency).
- Availability rate = ready-but-idle share of production; it is the *assumption* used in the requirement waterfall, while occupancy is the *result* measured on the floor.
- Efficiency = the product of the two (Transaction ÷ Present); add a curated `definition.efficiency` record or fold it into the Utilization record.
- `definition.occupancy` owns the tool-mislabel warning; the other records cross-reference it in one clause. Never title a pair of records as mutual "(vs. X)" variants.

### 3.2 Adherence ↔ Conformance

**Problem.** Both records describe the same time-keeping comparison and lean on each other to define themselves ("distinct from …").

**Differentiation proposal.** Adherence owns the *timing* formula and the Adherence Dashboard reporting specs; conformance owns the *aggregate state-time totals* formula. Each record states the one-line test ("right state at the right time" vs "right total per state") and links the other, without repeating the dashboard detail. Pin both formulas in the glossary since the standard defines neither.

### 3.3 Meetings cadence ↔ Governance diagram

**Problem.** The current governance record repeats the cadence list and background-process list that the meetings record already carries.

**Differentiation proposal.** Meetings record = calendar layer (cadence, topics, participants, minutes discipline). Governance record = structure layer (roles, ownership, who initiates which routine, RACI, and the two governance-level meetings that sit above the WFM cadence). Remove agenda detail from the governance record and link to the meetings record.

### 3.4 Financial cluster: Financial model ↔ GM & EBITDA mechanisms ↔ Optimized GM ↔ OEI

**Problem.** All four records restate GM/EBITDA relationships and can retrieve against the same question ("how does X affect margin?").

**Differentiation proposal.** Financial model = *structure* (the P&L ladder and WFM's accountability zone). GM & EBITDA mechanisms = *levers* (the four directional mechanisms). Optimized GM = *estimation* (Direct Cost/PPH, the six-step process, stage comparison). OEI = *monitoring* (actual vs projection gap, who acts). Cross-link rather than repeating the P&L formula in OEI/optimized GM; the OEI record's last sentence does this correctly and can be the model.

### 3.5 Coverage rate ↔ Audit grid

**Problem.** Audit KPI #2 is the coverage-rate formula, restated inside the audit record.

**Differentiation proposal.** Keep the full formula and the decision playbook in `definition.coverage_rate`; in the audit record, reference the coverage record by name and keep only the KPI's target and its role inside the audit.

### 3.6 AHT ↔ Workload

**Problem.** Both records define Transaction Hours = handled volume × AHT.

**Differentiation proposal.** AHT record owns the handle-time decomposition (single AHT, concurrency, ring time). Workload record owns traffic intensity (Erlangs) and should cite hourly-breakdown item G instead of re-deriving it.

### 3.7 Service level ↔ ASA

**Problem.** Both describe queue outcomes and share the abandonment caveat.

**Differentiation proposal.** Service level = threshold-based percentage (shape of the tail); ASA = mean wait (center of the distribution). State in both that they must be read together with abandonment rate (abandoned ÷ offered), and keep the RTM action-matrix bands in the service-level record only.

### 3.8 Shrinkage ↔ Utilization

**Problem.** Utilization = 1 − in-office shrinkage rate, so the two records define the same number from opposite ends.

**Differentiation proposal.** Shrinkage record owns the three rates and their bases (present / scheduled net / scheduled gross); utilization record states the complement identity once and links. Do not let the shrinkage record redefine utilization.

---

## 4. Cross-cutting quality findings

### 4.1 Source locators look unreliable
Seven different curated records (`occupancy`, `utilization`, `aht`, `shrinkage`, `service_level`, `workload`, `availability_rate`) all carry the same locator: `wfm-reference-24.md` lines 1426–1430. `adherence` and `conformance` both point to line 4562 with section "of workstations". Identical provenance for unrelated definitions is almost certainly a bad ingest match rather than genuine page references, so locators should not be used for citation until re-verified against the source document.

### 4.2 Ungrounded content is not always labeled
`conformance`, `asa` and `adherence` already acknowledge that the standard doesn't define them; `workload` and `service_level` do not, even though their formulas are also general expertise. Use one consistent label ("[General WFM expertise]") across all records so consumers know which sentences are organizational standard and which are industry practice.

### 4.3 Source-specific detail presented as standard
`audit_grid` (11-item list), `operational_efficiency_improvement` (tool brand names) and `adherence` (dashboard detail presented as a definition) mix PDF-specific detail into canonical definitions. Either verify against the source or label as source-specific.

### 4.4 Terminology collisions inside the corpus
- *Availability rate* (capacity metric) vs *work availability* (employee contractual shift limits, `scheduling.md`).
- *Utilization* (standard) vs "Utilization" as exported by some tools (= Occupancy).
- *PPH* = paid present hours, not paid production hours.
- *FTE* unqualified (always use the chain-qualified name).

### 4.5 Records missing from the curated set
The standard defines **Efficiency** (Transaction ÷ Present) and **Productivity** (handled volume ÷ chosen hours base) but there is no curated record for either. Efficiency is especially important because it is the identity that binds Utilization and Occupancy.

---

## 5. Terminology check used for every proposal

- Utilization = Production Hours / Present Hours (excl. NHT) ✓ (`terminology.md`, `hourly-breakdown-model.md` rates E)
- Occupancy = Transaction Hours / Production Hours ✓ (`hourly-breakdown-model.md` rates D)
- Efficiency = Transaction Hours / Present Hours (excl. NHT) ✓ (`terminology.md`, `hourly-breakdown-model.md` rates H)
- PPH = paid present hours (excl. NHT), despite the name ✓ (`hourly-breakdown-model.md` § PPH and Paid Hours)
