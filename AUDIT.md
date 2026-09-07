# WFM Knowledge Bank and Question Platform
# Discovery and Knowledge-Source Audit

**Audit date:** 2026-09-04  
**Scope:** repository plus the five locally referenced workbooks and the referenced WFM procedure PDF  
**Status:** discovery complete; implementation intentionally not started

## Executive Summary

The repository currently contains only workspace scaffolding and no user-authored WFM Markdown, CSV, or workbook sources. The usable knowledge corpus is therefore the five files supplied outside the repository under `/home/wiz/Desktop/ss`; the PDF is a 108-page released procedure document, and the workbooks range from a single definition table to large operational capacity, staffing, reporting, and export models.

The strongest candidate for a controlled Knowledge Bank is the stable WFM terminology, hourly-breakdown model, requirement/capacity waterfall, forecasting, scheduling, real-time management, routing, vacation, governance, and gross-margin guidance in the procedure document, supplemented by the definition table. The workbooks contain valuable formula and scenario evidence, but much of their content is operational, historical, raw, hidden, externally linked, or account-specific and should not be exposed directly to normal users.

The corpus is not yet safe to ingest as a single canonical truth. The definition workbook is an exact duplicate of the visible `Definitions` sheet in the large capacity workbook; the capacity workbook contains broken `#REF!`, `#N/A`, and external-reference structures; the account-specific capacity workbook contains `#VALUE!` filename formulas and a duplicated `Aug-2026` header; the staffing prototype contains local assumptions that differ from the global procedure; and the PDF's detailed audit KPI table is image-based and not text-extractable. These items require explicit owner review before they become production answers or calculator logic.

## 1. Request Boundary and Document-Instruction Separation

### 1.1 Instructions that control this project

The user request is the controlling project instruction. It requires:

- complete discovery and audit before implementation;
- repository and source-file inspection;
- workbook and Markdown/PDF content classification;
- explicit flagging of duplication, conflict, ambiguity, outdated information, and internal-only content;
- creation of this `AUDIT.md`;
- no modification of source files;
- no application code or platform implementation yet.

No application code, schema, ingestion pipeline, or source-workbook repair was created. Only this audit and temporary read-only extraction artifacts under `work/` were produced.

### 1.2 Instructions and guidance found inside the supplied documents

The supplied documents are evidence and domain content, not project-management instructions. Their statements must be distinguished as follows:

| Embedded content | Audit treatment |
|---|---|
| The procedure PDF's definitions, formulas, processes, role guidance, and governance guidance | Candidate normative WFM knowledge, subject to ownership/version validation. |
| The PDF's `Standard requirement`, `Recommended practice`, and `AI/RPA` labels | WFM-domain classifications, not authorization to build a feature or deploy automation. |
| Workbook labels such as `Manual input`, `Actual`, `Forecast`, `Locked`, and `Assumption` | Model semantics or data-entry conventions that require mapping; they are not automatically project requirements. |
| Workbook hidden/visible state | Authoring and presentation metadata. Hidden does not mean safe to expose, and visible does not mean approved for normal users. |
| Changelog rows | Historical change records, not current acceptance criteria. |
| The PDF classification `Internal Use Only` | A handling restriction that must be preserved and strengthened with access control; it is not permission to publish the content to all employees. |
| Names, e-mail addresses, internal URLs, internal tool names, and audit controls | Potentially restricted administrative content; keep out of normal-user answers unless a role-based policy explicitly allows it. |

The supplied files contain account-specific and historical names. They are retained in the source inventory for traceability, but no external web or vendor citations are used in this audit.

## 2. Repository Overview

### 2.1 Repository scan

The repository at `/home/wiz/Documents/Codex/2026-09-04/you-are-the-lead-software-architect` was inspected recursively before creating this audit. It contained only workspace scaffolding:

- `.agents/`
- `.codex/`
- `.git/`
- `outputs/`
- `work/`

No user-authored WFM workbook, CSV, Markdown, or PDF was present in the repository. The five workbooks and one PDF named in the request are in `/home/wiz/Desktop/ss`, outside the repository. This location boundary is material: a future ingestion process must either copy approved snapshots into a governed source area or explicitly support external source locations and their permissions.

### 2.2 File-type result

| Category | Found in repository before audit | Found in supplied external folder | Treatment |
|---|---:|---:|---|
| XLSX/XLS workbooks | 0 | 4 | In scope; source files were not modified. |
| CSV files | 0 | 0 | Missing from expected corpus. |
| User-authored Markdown/MD files | 0 | 0 | Missing from expected corpus. |
| PDF procedure documents | 0 | 1 | In scope because explicitly supplied. |
| Audit-generated Markdown | 1, this file | 0 | Deliverable, not an input source. |
| Temporary extraction artifacts | Under `work/` only | 0 | Scratch evidence; not product knowledge. |

### 2.3 Source locations and fingerprints

The following fingerprints were captured for the workbooks so that an approved source snapshot can later be distinguished from an amended copy.

| File | Size | SHA-256 |
|---|---:|---|
| `202508 FedEx Capacity Plan - Locked CAP 1.xlsx` | 139,418 bytes | `d0e07cd4096d9766067d654196496a7a6577de332ba6fe47081869c0aace2a66` |
| `CAP Booking TTT.xlsx` | 14,308,097 bytes | `4ece51684a13126b8f13e901182448ad9eaf674f75f3b4816d367877fbc64466` |
| `Definations Sheet BCOM WFM.xlsx` | 33,911 bytes | `d632ef078b63d1d6d9fcf6191f9173e4a1c4092e8ae0c88f55e349c8364a2ea2` |
| `FedEx Initial Staff Plan 2.0.xlsx` | 109,937 bytes | `39c9b237205bf11cf4d3ec988f4561e7d972c13f808895ab0a24eb8540b98362` |

The PDF was inspected as a 108-page document. Its page-2 metadata identifies version `24.0.0`, date `15/11/2024`, status `Released`, type `Procedure`, owner `Global Standards & Process Office`, and classification `Teleperformance Internal Use Only`.

## 3. Audit Method and Limitations

The audit used a read-only structural extraction of the XLSX package XML and stored formula/cached-value pairs, plus text extraction and visual inspection of the PDF pages. The review covered sheet names and states, dimensions, non-empty ranges, formulas, formula patterns, tables, defined names, data validations, row labels, representative values, PDF headings, procedures, definitions, examples, and embedded graphics.

Important limitations:

1. XLSX formulas were catalogued, not recalculated. Cached values can be stale or can reflect an earlier environment.
2. External workbook links and formula names were not resolved. A formula that looks structurally valid is not evidence that the model currently calculates correctly.
3. The PDF audit grid is partially image-based. Pages 102–104 were visually inspected; page 105's detailed KPI list was not reliably extractable as text and must be verified against the original document before ingestion.
4. No source was silently normalized. “Actual”, “forecast”, “projection”, “capacity”, “requirement”, “net”, “gross”, “productive”, “present”, and “scheduled” are reported as used by each source, even where they differ.
5. No external web sources were used. This avoids introducing an unrequested vendor or public-source authority into an internal-source audit.

## 4. Source-File Inventory

### 4.1 Source roles

| Source | Primary role | Authority assessment | Initial audience boundary |
|---|---|---|---|
| `BEST WFM reference document 24.0.0.pdf` | Global WFM procedure, terminology, process, governance, formulas, and examples | Highest apparent policy authority in this corpus; verify current owner and applicability | Curated Knowledge Bank; restricted governance/admin material separated. |
| `Definations Sheet BCOM WFM.xlsx` | Compact definition table for the Booking.com WFM model | Operational/account-specific interpretation; exact duplicate of another sheet | WFM users after canonicalization; formulas require validation. |
| `CAP Booking TTT.xlsx` | Multi-year account capacity plan, requirement/staffing models, training, exports, dashboards, raw/history, and PBI backing | Operational model and data; many hidden/admin and historical sections | Restricted WFM/admin dataset; expose derived concepts only. |
| `202508 FedEx Capacity Plan - Locked CAP 1.xlsx` | Three queue/LOB capacity plans plus an FTE distributor | Account-specific capacity model | Restricted WFM planning view; do not publish raw headcount or capacity results by default. |
| `FedEx Initial Staff Plan 2.0.xlsx` | Staffing prototype with global assumptions, daily interval allocations, and support ratios | Prototype/local planning model; not a policy source | Restricted planning artifact; use only after owner validation. |

### 4.2 High-level content mix

The corpus combines five different knowledge classes:

1. **Normative procedure:** the PDF's global WFM standard.
2. **Definitions and formula descriptions:** the two identical definition tables.
3. **Operational calculation model:** capacity, requirement, staffing, shrinkage, training, and gap sheets.
4. **Raw and reporting data:** historical records, EPS exports, query tables, transformation sheets, and dashboard backing.
5. **Local examples/prototypes:** account-specific capacity and initial staffing models.

These classes must not be ingested with the same authority, visibility, or update policy.

## 5. Excel Workbook and Worksheet Inventory

### 5.1 Workbook summary

| Workbook | Sheets | Visible / hidden | Non-empty cells | Formula cells | Tables |
|---|---:|---:|---:|---:|---:|
| `202508 FedEx Capacity Plan - Locked CAP 1.xlsx` | 4 | 4 / 0 | 12,170 | 572 | 0 |
| `CAP Booking TTT.xlsx` | 37 | 23 / 14 | 1,125,011 | 264,593 | 9 |
| `Definations Sheet BCOM WFM.xlsx` | 1 | 1 / 0 | 582 | 0 | 0 |
| `FedEx Initial Staff Plan 2.0.xlsx` | 11 | 11 / 0 | 7,738 | 1,011 | 0 |
| **Total** | **53** | **39 / 14** | **1,145,501** | **266,176** | **9** |

Formula counts are structural counts from the stored XLSX formulas. They are not a claim that every formula currently returns a valid result.

### 5.2 `202508 FedEx Capacity Plan - Locked CAP 1.xlsx`

This workbook has four visible sheets and no formal Excel tables.

| Sheet | Range / populated range | Formula cells | Meaningful content |
|---|---|---:|---|
| `FedEx Shipper ALX` | `A1:CS75`; non-empty approximately `B2:CS75` | 238 | Monthly capacity plan for required FTE, gross/net FTE, productive hours, capacity coverage, attrition/transfers, new-hire training, in-office and out-of-office shrinkage, scheduling efficiency, extra resources, seating, above-agent ratios, assets, nesting, and in-office hours. |
| `FedEx GPRT ALX` | `A1:CR75`; non-empty approximately `B2:CR75` | 156 | Same model structure for a second queue/LOB. |
| `FedEx Digital ALX` | `A1:CR75`; non-empty approximately `B2:CR75` | 159 | Same model structure for a third queue/LOB. |
| `FTE Distributor` | `C1:AB124` | 19 | Month/FTE/production-hour assumptions, calendar dates, day and week grouping, daily hours, and pivot-like weekly totals. Sunday is represented as off/zero in the visible daily pattern. |

#### Main labels and calculations

The three capacity sheets repeat the same sections:

- `FTE Summary`: Required FTE, Required Gross FTE, Actual Gross FTE, Expected Net FTE, Gross FTE over/under, Required Productive Hours, Projected CAP Productive Hours, Coverage Rate.
- `Leavers and Transfers`: projected gross HC, negative attrition and percentage, positive attrition, transfers out, transfers in.
- `New Hires`: requested numbers, training weeks 1–4, training graduates.
- `In-Office Shrinkage`: projected and actual queue-level in-office shrinkage.
- `Out of Office Shrinkage`: projected and actual unplanned absenteeism (`SK`, `NS`, `CL`) and planned leave (`AN`).
- `Scheduling Efficiency %`, extra resources/OT/above-agent support, seating capacity, above-agent ratios, asset/Yubi-key requirements, nesting staff, and the in-office-hours calculator.

Representative formula families are:

- `AVERAGEIF` monthly aggregation from weekly/date columns.
- `SUMIF` weekly and training totals.
- gross requirement expansion by dividing by `(1 - scheduling efficiency)`, `(1 - in-office shrinkage)`, `(1 - unplanned absenteeism)`, and `(1 - planned leave)`.
- projected net FTE and projected capacity productive hours from actual gross FTE after shrinkage assumptions.
- coverage rate as projected capacity productive hours divided by required productive hours.
- `MAXIFS`-style resource/seat and asset requirements.

#### Observed values and assumptions

- The first queue has required FTE values that ramp from approximately 30 in September 2025 to 100–115 in later periods, with coverage values both below and above 100% depending on month.
- The second queue has a smaller ramp, with approximately 12–14 required FTE and modeled 6% unplanned absenteeism, approximately 5.747% planned leave, 10% scheduling efficiency, and 5% in-office shrinkage after ramp.
- The third queue shows a material modeled capacity decline: approximately 40 required FTE in later months, actual gross FTE declining from roughly 34.6 to 24 in the visible period, and coverage dropping from about 0.75 to about 0.45 in the last visible months.
- `FTE Distributor` uses `D3*40/6` for one visible production-hours value. The meaning of `40/6` and whether the result is weekly, monthly, or another planning basis is not documented in the workbook; it must not be converted into a universal FTE rule.

#### Data-quality and ambiguity findings

- `B2` in all three capacity sheets uses a `CELL("filename",B2)`/`RIGHT`/`SEARCH` formula and has a cached `#VALUE!` result in the extracted file. This may depend on the file being saved in a spreadsheet application, but it is an ingestion error until verified.
- The monthly headers contain two `Aug-2026` labels and then continue through later months. This is a likely duplicated/shifted period header and must be checked before using monthly results.
- The three sheets are formula copies with different input values. They are useful as examples of a reusable model, but not as a single global calculation standard.
- No formal tables or explicit source lineage were found in this workbook.

### 5.3 `CAP Booking TTT.xlsx`

This is the largest and most heterogeneous source. It has 37 sheets, 23 visible and 14 hidden, 1,125,011 non-empty cells, and 264,593 formula cells. Large portions of its dimensions are inflated by formatting; for example, several hidden PEGA sheets report a row limit near 1,048,560 even though their populated content ends near row 222–233.

#### Raw, hidden, and support sheets

| Sheet | State | Range / populated size | Formulas | Tables / role |
|---|---|---|---:|---|
| `Summary Old` | Hidden | `A1:BL22` | 29 | Historical January–December 2020 summary; stored `#REF!` results occur in indirect formulas. |
| `OpsDashSheet RU` | Hidden | `A1:L58` | 334 | Daily/weekly actual-vs-client dashboard for a site/LOB; includes manual week and site/LOB inputs. |
| `Query1` | Hidden | `A1:H18440` | 0 | Table `Query1`; long-form raw plan rows with `Version Date`, `Version`, `Type`, `LOB`, `Language`, `Site`, `Date`, `FTE`. |
| `Global cap plan` | Hidden | `A1:L15705`; table `C1:I15705` | 31,408 | Table `CleanedData_2`; normalized/raw capacity data for reporting, with structured-reference keys and transformations. |
| `NH Original Commitment` | Hidden | `A1:N57` | 17 | New-hire commitments by operational segment, training attrition, dates/weeks, and links into reporting cells. |
| `Historical Data` | Hidden | `A1:R4711` | 0 | Historical operational dataset: site, LOB, month/year/week, budget and actual FTE, productive hours, head/productive FTE ratio, turnover, training, graduation, attrition, and in-/out-of-office shrinkage. |
| `Reference` | Hidden | `A1:A3` | 0 | Dropdown helper values `DropDown`, `Yes`, `No`. |
| `Aspect scheduled hours` | Hidden | `A1` | 0 | Empty placeholder. |

#### Training sheets

| Sheet | State | Populated range | Formulas | Table |
|---|---|---|---:|---|
| `PEGA CSP Trainings_1-DAY` | Hidden | approximately `A21:FD233` | 609 | `PEGA_CSP_Trainings_1_DAY` |
| `PEGA Senior CS Trainings_7-DAYs` | Hidden | approximately `A21:FD233` | 598 | `PEGA_Senior_CSG_Trainings_7_DAYs` |
| `PEGA Senior AS Trainings_1-DAY` | Hidden | approximately `A21:FD233` | 602 | `PEGA_Senior_CSP_Trainings_1_DAY` |
| `PEGA CSG Trainings` | Hidden | approximately `A21:FD222` | 572 | `PEGA_CSG_Trainings` |
| `PEGA CSG Trainings_7-DAYS` | Hidden | approximately `A21:FD222` | 572 | `PEGA_CSG_Trainings_7_DAYs` |
| `CSG Trainings` | Visible | `A1:LN500` | 2,108 | `CSG_Trainings`; training calendar/weekly overview. |
| `CSP Trainings` | Visible | `A1:LD500` | 981 | `CSP_Trainings`; training calendar/weekly overview. |

The training sheets generate weekly keys, cohort/ramp views, and training calculations. Some extracted formula results contain `#N/A` in weekly key construction where the source data does not provide the expected weekly match. Training attrition, graduation, nesting, and time off are important candidate entities, but raw trainee-level or schedule-level data should not be normal-user knowledge.

#### Model and dashboard sheets

| Sheet | State | Range | Formulas | Meaningful content |
|---|---|---|---:|---|
| `Changelog` | Visible | `B2:E18` | 0 | Table `Table1` with date, change description, affected sheet, and modifier. Dates span 2020-10-02 through 2022-01-16. The entries record additions to summaries, annual columns, support headcount, training tabs, ramp-down attrition, PBI/EPS rows, and FC attrition. |
| `Monthly` | Hidden | `A1:M20` | 11 | Small monthly helper/calculation area. |
| `Assumptions` | Visible | `D1:AA32` | 18 | Monthly attrition/shrinkage assumption area for segments, with `GETPIVOTDATA`-style summary/pivot logic and comments such as `Actual`. |
| `Gap` | Visible | `A1:NM426` | 28,251 | Multi-year monthly/weekly historical and forecast gap model. It begins with `Reference`, `Gap`, and `Requirement` sections and uses `INDIRECT`, `VLOOKUP`, `SUMIFS`, and date-series formulas. |
| `Summary` | Visible | `A1:NM81` | 11,420 | Aggregated capacity, requirement, staffing, and client-forecast summary across the model's operational segments; includes a channel dropdown. |
| `PBI` | Visible | `A1:CY1771` | 161,825 | Large report/transformation sheet feeding business-intelligence views; highly formula-dense and admin-oriented. |
| `OpsDashSheet` | Visible | `A1:L944` | 6,277 | Daily operations dashboard with actual-versus-plan formulas and period/LOB controls. |
| `Definitions` | Visible | `A1:C196` | 0 | 193 non-empty definition rows, exact content duplicate of the standalone definitions workbook. |
| `EPS Financial Export ` | Visible | `A1:BF755` | 9,078 | Export/aggregation model with index, year, site, language, status, and periods 1–53. Status categories include production, finalization, picklist, training, meeting, project, technical problem, other unproductive time, breaks, lunch, and new-hire training. |
| `EPS2024` | Visible | `A1:BL354` | 27 | Pivot/export-style data keyed by site/language/LOB/workload group/BPE code/year and periods 1–52; classification formulas map segments into `TR`, `CS`, and `AS` categories. |

#### Requirement and staffing pairs

There are six requirement sheets and six staffing sheets:

| Segment | Requirement sheet | Range | Formulas | Staffing sheet | Range | Formulas |
|---|---|---|---:|---|---|---:|
| DE_CS | `Requirement TBS3_DE_CS` | `A1:NL117` | 508 | `Staffing TBS3_DE_CS` | `A1:NL108` | 2,263 |
| RU_CS | `Requirement TBS3_RU_CS` | `A1:NL117` | 438 | `Staffing TBS3_RU_CS` | `A1:NM106` | 1,085 |
| RU_AS | `Requirement TBS3_RU_AS` | `A1:NM117` | 424 | `Staffing TBS3_RU_AS` | `A1:NM107` | 1,125 |
| TR | `Requirement TBS3_TR` | `A1:NL117` | 431 | `Staffing TBS3_TR` | `A1:NM110` | 1,036 |
| TR_AS | `Requirement TBS3_TR_AS` | `A1:NL117` | 503 | `Staffing TBS3_TR_AS` | `A1:NL108` | 1,050 |
| KYPTR_AS | `Requirement TBS3_KYPTR_AS` | `A1:NL117` | 316 | `Staffing TBS3_KYPTR_AS` | `A1:NL106` | 677 |

The requirement sheets are horizontal, period-based models. Their meaningful rows include:

- client locked forecast in Booking FTE;
- contractual productive hours per FTE and contractual downtime per FTE;
- global target hours, productive hours, downtime hours;
- in-office shrinkage with/without breaks;
- training, meetings, projects, technical problems, other unproductive time, and extra rows;
- planned and unplanned out-of-office shrinkage;
- attendance/scheduled hours with and without breaks;
- required scheduled FTE, net FTE, and gross hours/FTE.

The staffing sheets use the requirement output to calculate:

- productive and downtime hours versus target;
- gaps and requirement coverage rates;
- contractual hours/week with and without breaks;
- gross, exempt, net, and scheduled FTE;
- leavers, transfers, promotions, training waves, training attrition, and heads on floor;
- unplanned and in-office shrinkage;
- expected scheduled, attendance, and production hours;
- coverage, over/under capacity, annualization, overtime, and recommended selected hours.

The standalone definitions table describes these rows in detail; the definitions and implementations are not always textually or mathematically identical and must be reconciled through owner review.

### 5.4 `Definations Sheet BCOM WFM.xlsx`

This workbook contains one visible sheet, `Definitions`, at `A1:C196`, with 582 non-empty cells and no formulas. Its header is `Indication | Formula | Description`. It contains 193 non-empty definition rows.

An exact cell-by-cell comparison against `CAP Booking TTT.xlsx` / `Definitions` found the same values in all populated rows and columns. This is a confirmed duplicate, not merely a similar glossary. The duplicate should be assigned one canonical source owner and one supersession policy; both copies should not be ingested independently.

The content is organized into:

- `Gap` definitions: forecast/target, budget productive hours and downtime, overtime, actual versus forecast hours, delivered productive/downtime hours, capped hours, booking extra hours, shrinkage, absenteeism, assigned production heads, attrition, and training headcount.
- `Requirement` definitions: client locked forecast, contractual productive/downtime hours, global target, shrinkage categories, planned/unplanned absenteeism, attendance and scheduled hours, net/gross FTE, and the requirement waterfall.
- `Staffing` definitions: target and gap comparisons, contract hours, gross/exempt/net FTE, movements, training waves, heads on floor, shrinkage, expected hours, coverage, over/under capacity, annualization, overtime, selected hours, and support staffing assumptions.

No formulas are executed in this workbook. The `Formula` column mixes actual formula-like text, explanatory prose, and manual-input labels, so a future knowledge model must classify formula expressions separately from descriptions.

### 5.5 `FedEx Initial Staff Plan 2.0.xlsx`

This workbook has 11 visible sheets, 7,738 non-empty cells, and 1,011 formula cells.

| Sheet | Range | Formulas | Meaningful content |
|---|---|---:|---|
| `Amin` | `C2:C8` | 0 | Likely misspelled `Admin`; labels include Billing Models, Seat, HC, Production Hours, Attendance Hours, Transaction, and Transaction Hours. |
| `Assumptions` | `A1:Z35` | 18 | Philippine team schedule pattern; intraday fractions and Sunday–Saturday intraweek distribution, normalized to totals. |
| `Analysis Draft` | `B1:AF37` | 56 | Production-hours staffing model, projected HC, working days/hours, shrinkage, efficiency, daily pattern volume, required FTE, scheduled FTE, and support-role ratios. |
| `Monday` through `Friday` | `A8:AL44` | 69 each | Daily MTS/AS/RTS summary, interval coverage, and role allocations. |
| `Saturday` | `A8:AL44` | 69 | Same daily model; one fewer non-empty cell than weekday sheets. |
| `Sunday` | `A8:AL44` | 69 | Same daily model; all visible AS/MTS/RTS data is zero in the current file. |
| `Schedule` | `A1:T37` | 454 | Summary of actual Cairo staffing, present/required values, daily/time allocations, and comparisons. |

#### Key formulas and assumptions

- Projected headcount uses `=115/(1-0.28)`, yielding approximately 159.72; the 28% adjustment is not documented in the sheet as a global standard.
- Employee working days are 5, present hours are 9, and one daily FTE is 8 hours.
- In-office shrinkage is 5%; unplanned out-of-office absenteeism uses `NS+SK+CL` at 6.52%; planned vacation is 6.12%; schedule efficiency is 10% in the initial assumption.
- Projected production hours use `C2*5*8*(1-C6)*(1-C7)*(1-C8)`, yielding approximately 5,326.49 for the visible inputs.
- Intraday volume is distributed across time rows, then converted into required FTE and required scheduled staff by interval.
- Support ratios shown include Supervisor 1:15, Quality 1:40, ACM 1:105, CCM 1:300, RTM 1:120, and Scheduler 1:250.

This is a useful worked example for question generation and calculator test cases, but it is clearly a local draft: it contains `Analysis Draft`, a misspelled `Amin`, hard-coded assumptions, a named location in the sheet, and daily patterns that do not match the global procedure automatically.

## 6. Markdown and PDF Inventory

### 6.1 Markdown files

No user-authored Markdown files were present in the repository or the supplied source folder. The temporary files `work/pdf_text.md` and `work/xlsx_dump.md` were generated during this audit; they are extraction records, not authoritative WFM sources and should not be ingested as independent knowledge.

This is a material gap against the stated platform premise that the project contains WFM knowledge in Excel and Markdown. A future source intake should include the expected Markdown corpus or revise the source-of-truth statement.

### 6.2 Procedure PDF structure

The PDF contains the following chapters and sections:

1. **Introduction to BEST WFM**: mission, purpose, responsibilities, organization, and points of contact.
2. **WFM Essentials**: terminology, hourly breakdown model, billing models, financial model, and operational efficiency.
3. **WFM Responsibilities**: forecasting, capacity planning, scheduling, real-time management, routing, vacation planning, and optimized gross margin.
4. **WFM Governance**: reports and analysis, WFM team setup, meetings cadence, and governance diagram.
5. **Audit**: audit introduction, grid, and KPIs.
6. **Next Versions Highlights**: forward-looking roadmap, not operational guidance.

The PDF contains no dedicated FAQ chapter. It does contain definitions, formulas, worked examples, process steps, rules, role guidance, and decision matrices from which controlled questions and quizzes can be generated.

### 6.3 Extracted concepts, definitions, procedures, examples, formulas, rules, and FAQ candidates

#### Terminology and hourly model

- Core concepts: pricing model, contractual assumptions, SOW/MSA, billing model, invoicing, sizing, paid, billed/billable, FTE, standardized FTE, and new-hire training.
- Productivity is handled volume divided by the selected level of hours; utilization is production hours divided by present hours excluding NHT; efficiency is transaction hours divided by present hours excluding NHT. The procedure explicitly distinguishes utilization from occupancy.
- Leavers include all movements that reduce project FTE/HC; attrition is the subset requiring replacement, with monthly attrition calculated against beginning-of-month headcount and annualized by multiplying monthly attrition by 12.
- The hourly breakdown proceeds from offered volume to abandoned, handled, single AHT, concurrency, AHT, transaction hours, available hours, production hours, in-office shrinkage, present hours excluding NHT, unplanned out-of-office shrinkage, scheduled net, planned out-of-office shrinkage, and scheduled gross.
- Definitions include paid production hours/PPH, paid hours, handled rate, abandon rate, availability, occupancy, in-office shrinkage, unplanned and planned out-of-office shrinkage, and efficiency.
- Alternative calculations include production from transaction hours and availability/occupancy, present from production and in-office shrinkage, scheduled net from present and unplanned shrinkage, and scheduled gross from net and planned shrinkage.

#### Billing, financial model, and operational efficiency

- Billing models include per transaction, transaction hour/minute, production hour/minute, present hour, employed FTE, sale, amount collected, workstation, project, portfolio, and blended.
- Revenue and cost sensitivity depends on billing model. AHT, availability, in-office shrinkage, and out-of-office shrinkage do not have the same revenue/cost effect across models.
- A worked pricing example shows a transaction-minute cap where time above the cap costs without revenue.
- The financial section covers revenue, intercompany costs, net revenue, direct costs, gross margin, SG&A, EBITDA, D&A, EBIT, financial items, EBT, tax, and after-tax earnings.
- The practical WFM metric is Direct Cost/PPH, defined as total direct cost divided by Agent present hours, with a worked cost-per-present-hour example and an AHT sensitivity example.
- OEI is a flexible monitoring and diagnostic toolkit comparing revenue/hour and cost/hour against pricing, commitment, or reforecast assumptions.

#### Forecasting

- Forecasts cover transactions, AHT, availability, in-office shrinkage, out-of-office shrinkage, and leavers.
- Forecast types include long-term (four or more months), guidance, locked, internally agreed, advisory/current month, and finance forecast. A rolling six-month view is recommended.
- Locked forecasts are binding and should not be rewritten; actuals and projections should retain the accuracy trail.
- Internal forecasting should use historical data, recent weighting, trend, seasonality, holidays/events, anomaly normalization, and allocations by year/month/week/day/interval.
- AHT learning curves, availability by Erlang C/simulation/historical methods, shrinkage forecasting, and leaver forecasting are described with examples and limitations.

#### Capacity planning

- Capacity planning is a weekly plan with at least six months of visibility, involving WFM, HR, Recruitment, Training, Operations, and Account Management.
- A capacity file should have correct dimensions by skill, LOB, language, channel, and site; include support roles and company resources; and be signed off.
- Requirement waterfall: offered forecast → volume to handle → transaction hours → production hours → present hours excluding NHT → scheduled net → scheduled gross.
- Capacity waterfall is the reverse direction from gross FTE and uses the same assumptions.
- Coverage is capacity divided by requirement, measured at least at production hours, with an objective of 100% unless the business model requires another anchor.
- Recruitment must distinguish production FTE need from the number of people to hire because of training attrition, pass rates, buffers, and timing.

#### Scheduling

- Schedules consider interval requirements, skills, availability, preferences, legal restrictions, shrinkage, planned absence, location, and employee convenience.
- Recommended scheduling intervals are 15 minutes and no more than 30 minutes.
- Schedules should be published through the locked horizon, lock at least a full week, and avoid material changes to the immediately following week.
- Methods are preference-based, rotating, fixed, and shift bidding; a mixed preference/rotation model is recommended.
- Scheduling metrics include scheduling efficiency, over/under, availability/preference fulfillment, change/swap approval rate, weekly schedule-change rate, and average shift variance.
- New hires should be spread across intervals, paired with support, and kept away from critical intervals where their lower efficiency would harm results.

#### Real-time management

- RTM monitors plan versus actual, adherence, queue volumes, AHT, attendance, skills, outages, and deviations.
- The RTM cycle is prior-week plan, start-of-day refresh, remaining-day updates, and end-of-day review.
- The communication scheme distinguishes RTA, Supervisor, and Agent routes and may be constrained by local legal/labor rules.
- The White/Green/Amber/Red action matrix uses service-level thresholds as an example and maps results to VTO, OT, queue priority, shrinkage movement, and escalation.
- Outage records should include start/end/duration, affected Agents, lost hours/minutes, type/source, and KPI/billing impact.

#### Routing, vacation, governance, and audit

- Routing covers queue grouping, skill-based routing, multi-skilling, blended versus multi-skilled behavior, first-contact resolution, and queue/skill review.
- Vacation planning derives daily slots from capacity, follows legal and fairness rules, and supports rolling periods and prioritization models.
- Governance covers capacity, short-term, schedules-convenience, RTM plan-versus-actual, gaps monitoring, and adherence dashboards; dashboards should reconcile across adjacent stages.
- WFM team sizing is ratio-based on active Agent headcount, not FTEs, and includes RACI, game plan, scorecards, competencies, and learning plans.
- Meeting cadence includes forecast review, weekly capacity planning, weekly schedules review, daily/recommended RTM, monthly operations performance review, and weekly financial projections review.
- The audit chapter says the audit evaluates internal WFM process efficiency, not Client KPI attainment. It contains 11 main items and 50 sub-items, and “N/A” requires evidence.

#### Audit graphic limitation

Visual inspection confirmed the following audit grid groupings on pages 102–104: WFM essentials; forecasting; capacity planning; scheduling; real-time management; routing; vacation planning; optimized GM; reports and analysis; WFM team structure; and meetings cadence/communication. Individual items include terminology, billing models, forecast preparation/rolling periods, capacity sign-off, schedule requirement/coverage/legal compliance/fairness, RTM skills/adherence/outages, routing strategy/optimization/review, vacation compliance/slots, GM estimation/optimization, dashboard coverage, team sizing/skills/RACI/learning, and meeting cadence.

The exact page-105 KPI list is not text-extractable from the supplied PDF. It must be obtained from the original graphic or an accessible text source before building audit-KPI questions or compliance scoring.

## 7. WFM Topic Taxonomy

The following taxonomy is suitable as a first controlled vocabulary. Each concept must carry source, authority, effective date, scope, unit, audience, sensitivity, and validation status.

1. **WFM foundations and terminology**
   - FTE, headcount, NHT, paid/billed, billable, sizing, contractual assumption, SOW/MSA, location type, role, CE, Supervisor, OAM, OM, WFM Analyst, RTA.
2. **Hourly breakdown and performance rates**
   - Offered, abandoned, handled, single AHT, concurrency, AHT, transaction hours, available hours, production hours, in-office shrinkage, present hours excluding NHT, unplanned out-of-office shrinkage, scheduled net, planned out-of-office shrinkage, scheduled gross.
   - Handled rate, abandon rate, availability, occupancy, utilization, efficiency, shrinkage rates, PPH.
3. **Forecasting**
   - Transaction forecast, AHT forecast, availability forecast, shrinkage forecast, leaver forecast, forecast types, rolling horizon, locked forecast, internally agreed forecast, actuals, projections, event/seasonality adjustment, learning curve, forecast accuracy.
4. **Capacity and requirement planning**
   - Requirement waterfall, capacity waterfall, contractual threshold, productive/downtime hours, coverage rate, gap, over/under capacity, FTE movements, multi-skill allocation, resource/seat/IT planning.
5. **Staffing, attrition, hiring, and training**
   - Gross/net/exempt/scheduled FTE, leavers, attrition, transfers, promotions, requested hires, training waves, graduation/pass rate, training attrition, nesting, heads on floor, support ratios.
6. **Scheduling**
   - Interval requirement, shifts, days off, lunch, shrinkage placement, availability versus preference, schedule lock, publish horizon, fairness, scheduling efficiency, over/under, schedule changes, swaps, shift variance.
7. **Real-time management**
   - Plan versus actual, adherence, queue volume, AHT, attendance, skills, outages, action matrix, White/Green/Amber/Red, OT, VTO, communication routes, action tracking.
8. **Routing and multi-skill**
   - Queue groups, skill-based routing, blended routing, multi-skilled Agents, priority, first-contact resolution, queue review.
9. **Vacation and time-off planning**
   - Accrual, slots, rolling vacation periods, legal restrictions, prioritization, booking approval, peak periods.
10. **Billing, financial model, and GM**
    - Billing model types, pricing assumptions, revenue/cost sensitivity, Direct Cost/PPH, gross margin, EBITDA, OEI, AHT-cap risk, bonus/malus.
11. **Governance, reporting, and audit**
    - Dashboards, reconciliation, reporting stages, team structure, ratios, RACI, scorecards, meeting cadence, process audit, audit evidence.
12. **Operational data and platform artifacts**
    - EPS statuses, period exports, raw plan rows, PBI transformations, historical tables, dashboard inputs, external links, hidden/admin sheets, source/version lineage.

## 8. Knowledge Relationships

### 8.1 End-to-end relationship map

```text
Global WFM procedure
        │ terminology, hourly model, process, governance, formulas
        ▼
Canonical glossary + formula specifications
        │
        ├── requirement waterfall ──► requirement sheets
        ├── capacity waterfall ─────► staffing/capacity sheets
        ├── forecast assumptions ───► gap, summary, dashboards
        ├── scheduling rules ────────► schedules / convenience metrics
        ├── RTM rules ───────────────► plan-vs-actual / action tracking
        └── financial rules ─────────► GM and OEI calculations

Raw/history/EPS/training data ─► transformations ─► dashboards and exports
Local capacity plan ──────────► FTE / shrinkage / coverage examples
Local staffing prototype ─────► intraday schedule and support-ratio examples
```

### 8.2 Key conceptual relationships

| Source concept | Downstream concept | Relationship |
|---|---|---|
| Offered volume, contractual threshold, abandon rate | Volume to handle | Forecasted offered demand is adjusted before AHT/queue math. |
| AHT and concurrency | Transaction hours | Handled volume is converted into workload. |
| Availability or occupancy | Production hours | Transaction workload is expanded to include unavailable time. |
| In-office shrinkage | Present hours | Production requirement is expanded for meetings, breaks, training, and other in-office time. |
| Unplanned out-of-office shrinkage | Scheduled net hours | Present-hour need is expanded for absence/no-show/sickness/lateness. |
| Planned out-of-office shrinkage | Scheduled gross hours | Scheduled-net need is expanded for planned leave. |
| Gross FTE and contractual hours | Capacity hours | Capacity waterfall reverses the requirement waterfall. |
| Capacity / requirement | Coverage rate | The central capacity-planning KPI; usually measured at production hours. |
| Capacity plan | Scheduling | Weekly capacity becomes interval-level requirements and schedules. |
| Schedule | RTM | RTM explains actuals versus the schedule and acts on remaining-day gaps. |
| Capacity coverage | Vacation slots | Time-off availability is derived from capacity and legal/fairness constraints. |
| Billing model | Financial effect of assumptions | The same AHT/shrinkage change can affect revenue, cost, both, or neither depending on contract model. |
| Forecast → capacity → schedule → actuals | Governance reporting | Gaps monitoring should compare every stage and preserve locked versus actual/projection history. |
| Training commitments and attrition | Staffing/headcount on floor | New-hire pipeline affects when requested hires become productive capacity. |
| Raw EPS/history data | Gap/Summary/PBI/Ops dashboards | Operational results are transformed into reporting views; lineage is currently implicit and partly external. |

### 8.3 Relationship risks

- “Availability”, “utilization”, “occupancy”, and “efficiency” are close-sounding but distinct in the procedure and may be relabeled in workbooks.
- A sheet named `Actual` or a comment `Actual` is not enough to establish whether the value is a past actual, a refreshed expectation, or an actual assumption used for a forecast.
- A “gross FTE” value can be a headcount equivalent, scheduled FTE, or a derived capacity amount depending on workbook section.
- Requirement and staffing sheets use local labels such as “with breaks”, “without breaks”, “exempt”, and “annualization” that do not have one explicit cross-workbook data dictionary.
- The same segment codes and export labels are transformed across `Global cap plan`, `EPS Financial Export `, `EPS2024`, `PBI`, `Summary`, and the requirement/staffing pairs; exact lineage must be documented before AI answers use them.

## 9. Duplicates, Conflicts, and Ambiguities

No conflict is silently resolved below. Each item requires an owner decision or a formal source-priority rule.

### 9.1 Confirmed duplicates

| Finding | Evidence | Required decision |
|---|---|---|
| Definitions duplicate | The standalone `Definitions` sheet and `CAP Booking TTT.xlsx` / `Definitions` are identical across all 193 populated rows/cells. | Pick one canonical owner; retain the other as a linked snapshot or archive. |
| Repeated account capacity layout | The three capacity sheets share the same section layout and formula families. | Treat as a reusable model template with account inputs, not as three independent standards. |
| Repeated requirement/staffing structure | Six requirement/staffing pairs repeat the same conceptual rows with segment-specific values/formula counts. | Create a canonical concept model with segment attributes and preserve local overrides. |

### 9.2 Global procedure versus local workbook differences

| Topic | Procedure baseline | Workbook behavior observed | Status |
|---|---|---|---|
| Full-time hours | Standardized FTE is described at 40 weekly, 173 monthly, and 2,080 yearly hours. | Requirement sheets use 38 productive + 2 downtime hours; the staffing prototype uses 5 days × 8 daily FTE hours and 9 present hours; `FTE Distributor` uses `40/6`. | Conflicting/local anchors; do not choose one globally. |
| Shrinkage | Procedure separates in-office, unplanned out-of-office, and planned out-of-office shrinkage. | Workbooks add with/without breaks, training/meeting, technical problems, exempt absenteeism, `AN`, `SK`, `NS`, `CL`, and local status rows. | Mapping required. |
| NHT | Procedure defines present hours excluding NHT and treats training separately in the waterfall. | Staffing and export sheets contain NHT/training rows and training waves, but their inclusion/exclusion at each level varies by row. | Reconcile before calculators. |
| Forecast / actual / projection | Locked forecast remains unchanged; actuals and projection preserve the trail. | Workbooks use `Actual`, `Forecast`, `Client Forecast`, `Projected`, and `Commitment` labels in different contexts; the distinction is not globally enforced. | Governance rule required. |
| Coverage anchor | Procedure recommends production-hours coverage as the minimum comparable level. | Capacity sheets and requirement/staffing models compute coverage across several hour/FTE levels; local labels may imply different anchors. | Each calculator must declare its anchor. |
| Formula authority | Procedure provides conceptual formulas and assumptions. | Workbook descriptions may be prose, manual inputs, references to other sheets, or formulas with broken/external references. | Formula registry and test cases required. |
| Training and attrition | Procedure recommends recruitment buffers and training pass/attrition assumptions. | Workbooks contain training weeks, graduation, training attrition, nesting, and local percentages, sometimes with historical/actual comments. | Source/date/status must be modeled. |
| Team-sizing ratios | Procedure ratio example uses active Agent headcount and is a benchmark. | Staffing prototype embeds local support ratios such as Supervisor 1:15 and RTM 1:120. | Mark local benchmark versus global reference. |

### 9.3 Terminology and labeling ambiguity

- `Definations` is misspelled in a filename; `Amin` is likely a misspelled `Admin` tab; `EPS` and `ESP` appear in different labels; `PBI` and business-intelligence references are used together.
- `CSG`, `CSP`, `CS`, `AS`, and `TR` are used as segment/LOB/skill codes in multiple sheets; the canonical meaning of each code is not declared in one data dictionary.
- `Actuals`, `Actual`, `Forecast`, `Client Forecast`, `Locked`, `Commitment`, `Projection`, and `Expected` are not consistently separated as data states.
- “Global In-Office Shrinkage” may include or exclude breaks depending on the row or description; “with breaks” and “without breaks” are not consistently reflected in labels and descriptions.
- The definitions table has at least one apparent row-description inversion around maternity/predicted departures and several descriptions whose wording does not exactly match the row labels.
- Some formula descriptions appear to omit parentheses or multiplication context; they may be explanatory shorthand rather than executable formulas.

### 9.4 Potentially outdated information

- The procedure is version 24.0.0 released in November 2024; the workbook changelog records changes from October 2020 through January 2022; the account-specific plan filename indicates 2025 data and contains periods extending into 2026.
- `Summary Old` is explicitly a 2020 summary and includes broken results; it is historical evidence, not current operating truth.
- The `Next Versions Highlights` chapter is roadmap content and should not be treated as a current policy.
- The local staffing prototype is named `Analysis Draft`, which strongly indicates non-final status.
- The current date is 2026-09-04, so any 2025 plan values and any periods already elapsed require an explicit “historical snapshot” label before being shown to users.

## 10. Candidate Knowledge Entities

### 10.1 Recommended entity types

| Entity | Examples | Required metadata |
|---|---|---|
| Concept / term | FTE, occupancy, scheduled gross | Canonical name, synonyms, definition, unit, scope, authority, source location, effective date, sensitivity. |
| Formula specification | Requirement waterfall step, coverage rate | Inputs, output, formula, units, assumptions, valid ranges, billing/contract anchor, source, test cases, version. |
| Procedure | Forecast review, capacity review, schedule build, outage process | Trigger, actor, steps, inputs, outputs, exception rules, cadence, source, role access. |
| Rule / policy | Locked forecast must not be overwritten; 100% coverage objective | Rule text, applicability, exceptions, authority, effective period, evidence requirement. |
| Assumption | AHT, availability, shrinkage, training attrition, ratio | Value, unit, scope, date, source, owner, confidence, override status, sensitivity. |
| Worked example | AHT learning curve, Direct Cost/PPH, support ratios | Inputs, intermediate values, outputs, purpose, source, clearly marked illustrative status. |
| Metric / KPI | Coverage, schedule efficiency, adherence, gap | Definition, numerator, denominator, frequency, granularity, target, owner, data source. |
| Role / responsibility | WFM Analyst, RTA, Supervisor | Responsibilities, decision rights, role scope, source, user exposure. |
| Dashboard / report | Capacity dashboard, short-term plan, gaps monitoring | Audience, metrics, cadence, reconciliation dependencies, source systems, sensitivity. |
| Data field / status | `Ready or Talking`, `Training`, `AN`, `SK`, `NS`, `CL` | Canonical label, code, category, included/excluded waterfall rung, source, owner. |
| Conflict record | 38+2 versus 40-hour standard | Statements, sources, scope, impact, owner, decision status, effective resolution. |
| Source snapshot | Workbook/PDF/version | File fingerprint, location, extraction date, source authority, license/access, supersession. |

### 10.2 Candidate canonical knowledge groups

1. Global glossary and terms.
2. Hourly breakdown and rate formulas.
3. Requirement and capacity waterfalls.
4. Forecast types and forecasting process.
5. Staffing movement and training pipeline.
6. Scheduling process and scheduling metrics.
7. RTM actions, communications, and outage handling.
8. Routing, queue, and multi-skill concepts.
9. Vacation planning rules.
10. Billing model and GM/OEI guidance.
11. Governance, reporting, roles, meeting cadence, and audit evidence.
12. Account-specific model profiles and local overrides, segregated from global policy.

## 11. Candidate Question Entities

### 11.1 Question record design

Each generated or curated question should include:

- stable question ID and version;
- question text and answer type;
- canonical answer or calculation expression;
- domain and learning objective;
- difficulty and prerequisite concepts;
- source authority and internal traceability reference;
- assumptions and valid scope;
- distractors/rationale for multiple choice;
- expected intermediate steps for calculation questions;
- audience and sensitivity classification;
- conflict/data-quality caveat if applicable;
- reviewer, review date, and approval status.

### 11.2 Suitable question families

| Family | Examples of question intent | Suitability |
|---|---|---|
| Definition | Distinguish occupancy, utilization, efficiency, and availability. | High; stable and broadly reusable. |
| Formula | Walk from offered volume to scheduled gross through the requirement waterfall. | High after formula registry approval. |
| Reverse calculation | Convert gross FTE to capacity production hours using the capacity waterfall. | High with explicit contractual hours/shrinkage. |
| Scenario | Calculate coverage from capacity and requirement and diagnose over/under capacity. | High; use synthetic or sanitized values. |
| Forecast governance | Explain why locked forecast and projection must remain separate. | High. |
| Scheduling | Select the appropriate response to an interval gap or identify an in-band schedule. | High. |
| RTM | Choose the action-matrix response to sustained under-delivery. | High, but local thresholds must be labeled as examples. |
| Routing | Explain blended versus multi-skilled routing and its availability effect. | High. |
| Financial | Identify which assumptions affect revenue/cost under a billing model. | Medium/high for WFM users; restrict contract-specific rates. |
| Data diagnosis | Identify a broken reference, duplicate period header, or stale cached value. | High for WFM/admin training; not a normal-user quiz by default. |
| Audit/compliance | Identify evidence needed for a process audit item. | Medium; page-105 KPI wording is incomplete. |
| Local-model interpretation | Interpret training and staffing sheets. | Restricted; account-specific, versioned, and possibly stale. |

Questions should not be generated directly from raw employee-level data, contact directories, internal URLs, hidden report logic, or unapproved account results.

## 12. Candidate Calculator Functions

These are candidate specifications only; no calculator was implemented.

| Function | Core formula / behavior | Required guardrails |
|---|---|---|
| `requirement_waterfall` | Offered forecast × threshold × (1−abandon) → transaction hours → production → present → scheduled net → scheduled gross. | Require explicit contract threshold, AHT/concurrency, availability/occupancy, and three shrinkage categories; reject rates ≥100% or missing scope. |
| `capacity_waterfall` | Gross FTE × contractual hours → net → present → production → transaction → handled → offered capacity. | Use the same assumptions as requirement; declare weekly/monthly basis and full-time hours. |
| `coverage_rate` | Capacity ÷ requirement, normally at production hours. | Denominator non-zero; expose selected rung and period. |
| `gross_fte_from_contract_hours` | Sum contracted weekly hours ÷ full-time weekly hours. | Full-time hours are configurable, not assumed globally; preserve part-time detail. |
| `shrinkage_expansion` | Expand the preceding waterfall rung by `1/(1−rate)` or calculate capacity by multiplying by `(1−rate)`. | Separate in-office, unplanned out-of-office, planned out-of-office, and NHT treatment. |
| `aht_transaction_hours` | Handled volume × single AHT ÷ concurrency, with units normalized. | Clarify phone/chat/concurrency and whether ring time is included. |
| `availability_occupancy_conversion` | Production = transaction ÷ (1−availability) or transaction ÷ occupancy, as applicable. | Do not mix availability and occupancy definitions. |
| `schedule_efficiency` | Intervals inside an accepted coverage band ÷ total intervals. | Require band, interval length, requirement and schedule units. |
| `schedule_over_under` | Sum over-hours or under-hours ÷ requirement hours. | Report over and under separately; do not allow cancellation to hide both. |
| `attrition_annualization` | Monthly attrition × 12, only when monthly rate definition and period basis are valid. | Beginning-of-month denominator; distinguish leavers from replacement attrition. |
| `training_ramp` | Cohort starts → training weeks → graduation/pass rate → nesting → productive floor date. | Require cohort dates, attrition, pass rate, and productivity assumptions. |
| `in_office_hours` | FTE × configured work-hour basis, with calendar/day allocation. | Do not universalize the local `40/6` formula; verify whether it is weekly, monthly, or planning-specific. |
| `staffing_ratio` | Active Agent headcount ÷ configured ratio. | Distinguish headcount from FTE and global benchmark from local contract requirement. |
| `direct_cost_pph` | Total direct cost ÷ Agent present hours. | Financial Controlling approval; currency/period match; direct-cost scope declared. |
| `gm_sensitivity` | Recalculate revenue/direct cost under one changed assumption while holding all others constant. | Identify billing model first; preserve baseline and scenario; show intermediate waterfall. |
| `forecast_allocation` | Allocate volume/AHT/shrinkage across year/month/week/day/interval with seasonal/event adjustments. | Needs historical source, event calendar, normalization rules, and confidence. |

The account-specific workbooks can supply sanitized worked examples and test fixtures, but their inputs must be labeled as examples rather than current operational recommendations.

## 13. Content Suitability and Exposure

### 13.1 Suitability matrix

| Content | Knowledge Bank | AI Q&A | Question generation | Quizzes | Calculators |
|---|---|---|---|---|---|
| Procedure definitions and formulas | Yes, canonicalized | Yes | Yes | Yes | Yes after validation |
| Procedure processes and governance | Yes, role-filtered | Yes, role-filtered | Yes | Yes for WFM users | Usually no |
| Definition workbook descriptions | Yes after duplicate consolidation | Yes with account scope | Yes | Yes | Only formula rows after testing |
| Requirement/staffing formula patterns | Yes as formula specifications | WFM/admin only | Yes for WFM/admin | WFM/admin only | Yes after external references are removed/validated |
| Raw historical/EPS/export rows | Restricted data catalog only | No direct raw answers | No | No | No; use approved aggregates |
| PBI/ops dashboard implementation cells | Admin documentation only | No direct exposure | No | No | No |
| Account capacity plan results | Restricted WFM planning view | Role-based, time/version filtered | Synthetic examples only | No by default | Only approved snapshots |
| Draft staffing prototype | Example/test fixture after owner approval | No current-policy answer | Synthetic example only | No by default | Only after validation |
| Contacts, internal links, audit controls | Restricted admin knowledge | No normal-user exposure | No | No | No |

### 13.2 Content that should not be exposed to normal users

The following should be restricted or excluded from ordinary Knowledge Bank and Q&A responses:

- named contacts, e-mail addresses, internal URLs, and SharePoint paths in the PDF/changelog;
- raw `Historical Data`, `EPS Financial Export `, `EPS2024`, `Query1`, `Global cap plan`, and PBI backing data;
- employee-level, trainee-level, attendance, absence, or schedule records;
- workbook formulas that reveal internal data sources, external file names, or report architecture;
- hidden sheets and admin-only dashboard controls merely because the XLSX package contains them;
- contract rates, financial assumptions, billing thresholds, bonus/malus logic, and account-specific capacity results unless a role and account scope authorize them;
- internal audit scoring controls and evidence requirements for users who are not responsible for audit administration;
- raw training/attrition/availability assumptions that could be interpreted as current policy without date and owner context;
- personal names in changelogs and other author metadata;
- source strings that expose broken or external references.

The PDF's “Internal Use Only” classification should be preserved as source metadata. A platform should implement least privilege, account/role scope, document-level and entity-level sensitivity, and a safe response policy that refuses to disclose restricted raw data.

## 14. Data-Quality Issues

### 14.1 Critical issues

1. **Broken references in the large capacity workbook.** Defined names include `#REF!` and `#N/A`; formula samples in `EPS Financial Export `, `Summary Old`, and at least one requirement sheet return `#REF!`; PEGA formula samples include `#N/A`. The source must not be treated as fully calculable.
2. **Unresolved external references.** Many defined names point to external workbook indexes such as `[1]` through `[9]`, including EPS-related ranges. The referenced workbooks are not in the supplied corpus.
3. **Potentially broken filename formulas.** The three account capacity sheets have cached `#VALUE!` results in the workbook-name formula.
4. **Duplicate month header.** The three account capacity sheets show `Aug-2026` twice before later month columns. Confirm whether one is an accidental duplicate or an intentional overlapping period.
5. **Stale cached results risk.** The audit did not recalculate formulas. Any stored number may reflect a previous source version or missing external link.

### 14.2 Structural and semantic issues

- Inflated worksheet dimensions create false impressions of data volume and may harm ingestion performance.
- The standalone definitions workbook and embedded definition sheet duplicate content and may diverge in future.
- Formula-description cells mix executable-looking formulas, prose, manual inputs, and checker notes.
- Hidden and visible sheets mix raw data, report logic, manual controls, and end-user dashboards without a formal data classification.
- File/sheet labels contain spelling inconsistencies and legacy names.
- No central dictionary defines segment codes, status codes, units, or period conventions.
- No central source lineage connects every dashboard/output cell to its raw input and source version.
- Local ratios and percentages are not consistently marked as global, local, actual, forecast, or draft.
- The PDF's page-105 audit KPI content is not machine-readable enough for safe extraction.
- The changelog includes an internal URL and author names; the URL is malformed/repeated in the visible text and should not be treated as a current source location.

### 14.3 Formula and model risks

- `INDIRECT`, `ADDRESS`, and string-built sheet references are difficult to validate statically and fail silently or opaquely when sheet names change.
- Full-column references and large horizontal period ranges make recalculation and lineage expensive.
- Named ranges duplicated at local-sheet scope can resolve differently depending on the formula's sheet.
- Error wrapping with `IFERROR` may hide missing source data and convert a broken calculation into a plausible-looking zero or fallback.
- `GETPIVOTDATA` and structured references depend on workbook pivot/table state not represented as a simple formula specification.
- A formula's cached value can be numeric while its source input or external link is unavailable.

## 15. Missing Information

The following gaps block a reliable first implementation:

1. The expected WFM Markdown corpus is absent from the repository.
2. No current source registry identifies authoritative owner, effective date, supersession, or approval status for each workbook/sheet.
3. No contractual/SOW data identifies which billing model, contractual threshold, productive hours, downtime, AHT cap, or billable statuses apply to each account/segment.
4. No canonical dictionary maps `CSG`, `CSP`, `CS`, `AS`, `TR`, `DE_CS`, `RU_CS`, `RU_AS`, `TR_AS`, `KYPTR_AS`, EPS statuses, BPE codes, and site/language fields.
5. External workbooks referenced by `[1]` through `[9]` are missing.
6. No approved recalculation baseline, formula test suite, expected outputs, or reconciliation checks are supplied.
7. No current version of local legal rules, labor constraints, vacation rules, or schedule-notice requirements is provided.
8. No definitive mapping says whether each training, break, meeting, project, technical-problem, or NHT status belongs in each waterfall rung.
9. The exact audit KPI table on PDF page 105 is missing as machine-readable content.
10. No access-control matrix identifies which roles may see raw staffing, financial, contact, contract, account, or audit information.
11. No question-writing standard, learning objectives, difficulty model, or human-review workflow is provided.
12. No target answer policy explains how the platform should respond when the global standard and local account model differ.
13. No decision is recorded on whether historical workbook outputs should be searchable, calculator inputs, or strictly archived evidence.

## 16. Risks and Assumptions

### Risks

- **Policy risk:** treating a local workbook assumption as global policy could produce incorrect staffing or financial answers.
- **Calculation risk:** broken/external references and stale caches can produce plausible but invalid results.
- **Security risk:** hidden sheets and PDF contacts/URLs may leak internal operational, personal, financial, or administrative data.
- **Version risk:** older workbook data may be presented as current because the file lacks a formal effective/superseded state.
- **Consistency risk:** duplicate definitions may diverge and create contradictory Q&A answers.
- **Legal/employee risk:** exposing individual schedules, attendance, absence, vacation, or training data can create privacy and labor-relations issues.
- **Financial risk:** applying a GM lever without first identifying the billing model can make a correct calculation economically misleading.
- **Trust risk:** using machine-generated answers from a partially image-based audit table or unresolved formula can create false compliance confidence.
- **Performance risk:** ingesting raw PBI/export/history cells and inflated worksheet ranges will create a large, noisy search index with low answer quality.

### Assumptions made for this audit

- The five local files explicitly supplied by the user are the complete in-scope corpus available for this task.
- The global procedure PDF is the highest-authority WFM reference in the supplied set, but it does not automatically override a contractual or account-specific rule.
- Workbook formulas and stored cached values are evidence of model intent, not proof of current correctness.
- A local/draft/actual value remains local/draft/actual until an owner assigns it global authority and an effective date.
- The platform will eventually need separate roles for normal users, WFM practitioners, WFM administrators, account/financial stakeholders, and source owners.
- No source changes are authorized by the audit request, so all repair and normalization actions remain recommendations.

## 17. Recommended Next Steps

1. **Appoint source owners and authority levels.** Confirm the owner of the global procedure, the definition table, each account-specific model, and the raw/reporting data. Define effective dates and supersession.
2. **Choose the canonical Definitions source.** Mark the other copy as duplicate/archive and keep a file fingerprint relationship.
3. **Create a source classification and access matrix.** Separate public-to-company WFM learning, WFM-practitioner content, admin/reporting content, financial/contract content, and personal/raw data.
4. **Collect the missing Markdown corpus and referenced external workbooks.** Add them only through a governed snapshot process with fingerprints and provenance.
5. **Run a formula validation workshop.** Recalculate controlled copies in the original spreadsheet environment, resolve broken/external references, test the duplicate month header, and produce expected outputs for the requirement/capacity waterfalls.
6. **Approve a canonical metric dictionary.** Resolve productive/downtime hours, 38+2 versus 40-hour conventions, availability/occupancy/utilization, NHT, breaks, planned/unplanned shrinkage, and net/gross FTE semantics.
7. **Build a formula specification and test pack before calculators.** Include units, guardrails, billing-model anchor, invalid-input behavior, intermediate results, and synthetic examples.
8. **Extract and verify the PDF audit graphics.** Obtain the exact page-105 KPI list and retain a human-reviewed transcription with page references.
9. **Define entity-level lineage.** For every approved term/formula/KPI, store source file, sheet, cell/range, version, owner, scope, and confidence.
10. **Create a gold question set.** Start with stable terminology, waterfall formulas, forecasting governance, scheduling metrics, RTM decisions, and routing concepts. Exclude raw values and unresolved conflicts.
11. **Define conflict-aware Q&A behavior.** When global and local sources differ, show both scopes, state the conflict, ask for the account/context if needed, and never silently pick one.
12. **Only after these controls are approved, design implementation architecture.** The architecture should include ingestion, provenance, versioning, formulas/calculators, retrieval, RBAC, audit logs, human review, and answer safety boundaries.

## 18. Final Audit Conclusion

Discovery is complete for the repository and the supplied local corpus. The project is ready for a source-governance and canonicalization phase, not yet for application implementation. The next deliverable should be an approved source register plus a validated glossary/formula registry; only then should the team begin platform design or question generation.

## 19. Executive Summary (Concise)

- The repository has no user-authored WFM Markdown or CSV sources; the in-scope corpus is the supplied procedure PDF and four workbooks outside the repository.
- The procedure document is the best foundation for curated WFM knowledge, while workbook content should be split into validated formulas, sanitized examples, restricted operational data, and admin-only implementation artifacts.
- Do not begin implementation until duplicate definitions, broken/external references, conflicting hour/shrinkage conventions, stale/draft content, access controls, and the image-based audit KPI table are resolved or explicitly governed.
