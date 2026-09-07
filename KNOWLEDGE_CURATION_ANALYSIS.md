# WFM Knowledge Bank & Question Platform
# Knowledge Corpus Quality & Curation Analysis

**Phase:** Phase 3 — Knowledge Corpus Quality & Curation Expansion  
**Date:** 2026-09-06  
**Auditor & Architect:** Antigravity (Senior WFM Consultant & System Architect)  
**Total Records Analyzed:** 30,085  
**Current Approval Status:** 1,004 APPROVED (3.34%), 1 IN_REVIEW (0.003%), 29,080 DRAFT (96.66%)  

---

## 1. Executive Summary

- `MEASURED FACT`: The WFM Knowledge Bank corpus consists of **30,085 normalized records** across 74 discovered source files. Currently, only **1,004 records (3.34%)** are in `APPROVED` status, while **29,080 records (96.66%)** remain `DRAFT` and **1 record** is `IN_REVIEW`.
- `MEASURED FACT`: An automated analytical classification of the 29,080 draft records demonstrates that the vast majority (**27,124 records / 93.27%**) carry critical quality flags (`CACHED_FORMULA_ERROR`, `EXTERNAL_REFERENCE`, or `PARSER_WARNING`) originating from spreadsheet formulas that reference missing external workbooks or evaluate to Excel error literals (`#REF!`, `#VALUE!`, `#N/A`).
- `MEASURED FACT`: Only **1,956 draft records (6.73% of the draft corpus)** are completely free of quality flags.
- `MEASURED FACT`: Detailed inspection reveals that the 30,085 records divide into seven mutually exclusive categories:
  1. **Approved Foundational Standards:** 1,004 records (3.34%)
  2. **Spreadsheet Rows with Cached Formula Errors / Broken External Refs:** 27,124 records (90.16%)
  3. **Table of Contents & Numbering Fragments (<20 characters):** 571 records (1.90%)
  4. **Unflagged Operational Spreadsheet Data (FedEx Staff Plan):** 430 records (1.43%)
  5. **SaaS Engineering, UI Prompts & Marketing Copy:** 421 records (1.40%)
  6. **Substantive Global Standard Candidates (wfm-reference-24.md):** 270 records (0.90%)
  7. **Documentation Formula Mappings & Worked Examples:** 265 records (0.88%)
- `INFERENCE`: Mass-approving records or lowering curation standards would flood the approved index with 27,124 broken spreadsheet cells, 571 list numbers (`1.`, `10`, `11`), and 421 software development prompt fragments, severely degrading retrieval precision and grounding reliability.
- `RECOMMENDATION`: Maintain strict human-controlled curation. Focus human review exclusively on the **535 prime candidates** (270 substantive standard records + 265 documentation formula mappings) and systematically reject or quarantine low-value fragments and non-knowledge artifacts.

---

## 2. Quantitative Classification of the Draft Corpus (29,080 Records)

### 2.1 Seven-Category Corpus Segmentation

| Category | Record Count | % of Total Corpus | % of Drafts | Core Sources | Quality Characteristics | Recommended Disposition |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Approved Foundational Standards** | 1,004 | 3.34% | N/A | `wfm-reference-24.md` | Clean, verified global standards (definitions, formulas, procedures) | **APPROVED (Active)** |
| **2. Spreadsheet Data with Cached Errors** | 27,124 | 90.16% | 93.27% | `Capacity Model.xlsx`, etc. | `#REF!`, `#VALUE!`, external workbook links, raw cell rows | **QUARANTINE / DRAFT** |
| **3. Numbering & TOC Fragments (<20 chars)** | 571 | 1.90% | 1.96% | `wfm-reference-24.md` | Isolated list numbers (`1.`, `10`), bullets, section numbers | **REJECT** |
| **4. Unflagged Operational Data** | 430 | 1.43% | 1.48% | `FedEx Initial Staff Plan 2.0.xlsx` | Valid spreadsheet rows; operational plan data | **CURATE WITH SCOPE** |
| **5. SaaS Dev & Marketing Artifacts** | 421 | 1.40% | 1.45% | UI prompts, Gumroad copy, roadmaps | Non-WFM institutional knowledge (software dev prompts) | **REJECT / EXCLUDE** |
| **6. Substantive Global Standard Candidates** | 270 | 0.90% | 0.93% | `wfm-reference-24.md` | $\ge 20$ chars; policies, role descriptions, governance rules | **PRIORITY REVIEW** |
| **7. WFM Documentation Formula Mappings** | 265 | 0.88% | 0.91% | `conformance-map.md`, `*-formulas-old.md` | Clean formulas, worked examples, canonical mappings | **PRIORITY REVIEW** |
| **Total** | **30,085** | **100.00%** | **100.00%** | **74 Files** | **Comprehensive Corpus Accounting** | — |

*All counts are exact MEASURED FACTS verified against `actual_ingestion_output/knowledge_records.json` and `ask_wfm.sqlite3`.*

---

### 2.2 Source File Types Distribution

- `MEASURED FACT`:
  - **XLSX (Spreadsheets):** 27,554 records (94.75% of drafts)
  - **MARKDOWN (Documents):** 1,466 records (5.04% of drafts)
  - **CSV (Data Tables):** 60 records (0.21% of drafts)

### 2.3 Knowledge Type Distribution in Drafts

- `MEASURED FACT`:
  - **FORMULA:** 25,030 records (86.07%) — predominantly spreadsheet cell formulas with external references or errors.
  - **CONCEPT:** 2,953 records (10.15%)
  - **ARTICLE:** 896 records (3.08%) — general markdown text blocks.
  - **DEFINITION:** 187 records (0.64%)
  - **FAQ:** 5 records (0.02%)
  - **SCENARIO:** 5 records (0.02%)
  - **PROCEDURE:** 3 records (0.01%)
  - **WORKED_EXAMPLE:** 1 record (<0.01%)

### 2.4 Authority Class Distribution in Drafts

- `MEASURED FACT`:
  - **RAW_OPERATIONAL:** 22,399 records (77.03%) — individual spreadsheet rows and interval calculation cells.
  - **DERIVED_MODEL:** 4,529 records (15.57%) — calculated spreadsheet projections.
  - **GLOBAL_STANDARD:** 841 records (2.89%) — remaining unapproved sections of `wfm-reference-24.md`.
  - **LOCAL_OPERATING_MODEL:** 666 records (2.29%) — client-specific schedules and plans.
  - **ADMINISTRATIVE:** 542 records (1.86%) — trackers, task lists, and sprint boards.
  - **DRAFT:** 102 records (0.35%) — explicitly drafted notes.
  - **ILLUSTRATIVE_EXAMPLE:** 1 record (<0.01%)

---

## 3. Detailed Quality Signal Audit

### 3.1 Content Length Distribution

`MEASURED FACT`:
- **Minimum length:** 1 character (e.g. `"1"`)
- **Median length (P50):** 832 characters
- **P90 length:** 1,602 characters
- **P95 length:** 1,842 characters
- **P99 length:** 2,216 characters
- **Maximum length:** 11,999 characters (bounded spreadsheet block)

**Length Buckets:**
- **Empty (0 chars):** 0 records
- **Ultra-short (< 20 chars):** 1,002 records (3.45%) — includes 571 TOC fragments and 431 single-cell spreadsheet values.
- **Short (20–100 chars):** 1,012 records (3.48%)
- **Medium (100–500 chars):** 5,139 records (17.67%)
- **Substantive (500–2,000 chars):** 17,842 records (61.35%)
- **Large (> 2,000 chars):** 4,085 records (14.05%)

### 3.2 Quality Flags & Data Integrity

`MEASURED FACT`:
- **Flagged records:** **27,124 records (93.27%)**
- **Unflagged records:** **1,956 records (6.73%)**
- **Quality Flag Breakdown:**
  - `CACHED_FORMULA_ERROR`: 27,124 records (100% of flagged drafts)
  - `EXTERNAL_REFERENCE`: 26,835 records (98.9% of flagged drafts)
  - `PARSER_WARNING`: 26,835 records (98.9% of flagged drafts)
- `INFERENCE`: The overwhelming majority of draft records were generated from a large, complex Excel workbook (`Capacity Model.xlsx`) that contains cross-workbook links to drives not mounted on the host machine. While mathematically valid within the author's local network, the formulas evaluate to cached error codes in standalone storage.

### 3.3 Provenance Completeness

`MEASURED FACT`:
- **Full Provenance (Document ID + Revision ID + Location ID + Locator Coordinates):** 28,654 records (98.53%)
- **Missing Locator / Line Coordinates:** 426 records (1.47%) — primarily unindexed CSV row groups.
- `INFERENCE`: The ingestion pipeline successfully established cryptographically stable provenance for almost all records. However, provenance completeness alone is not an indicator of factual quality.

### 3.4 Calculator & Question Bank Relevance

`MEASURED FACT`:
- **Calculator Relevant Drafts:** **2,631 records (9.05%)** match the terminology and variable patterns of the 21 deterministic WFM calculators (e.g. shrinkage, occupancy, Erlang C, adherence, staffing).
- **Question Generation Relevant Drafts:** **1,114 records (3.83%)** are unflagged, have substantive length ($\ge 100$ chars), and represent structured knowledge types (`DEFINITION`, `FORMULA`, `PROCEDURE`, `CONCEPT`, `WORKED_EXAMPLE`).

---

## 4. Why 27,124 Draft Records Must Remain Unapproved

- `MEASURED FACT`: In Phase 1 and 2, retrieval filters strictly enforced the rule:
  ```python
  if flags & BLOCKED_SOURCE_FLAGS:
      return False
  ```
  where `BLOCKED_SOURCE_FLAGS = {"CACHED_FORMULA_ERROR", "CORRUPTED_VALUE", "PARSER_ERROR"}`.
- `MEASURED FACT`: Approving any of these 27,124 records would directly violate the approval gate because their source references contain cached Excel errors (`#REF!`, `#VALUE!`).
- `INFERENCE`: If a curator were to approve these records without manual formula remediation, Ask WFM would retrieve text containing:
  `=IFERROR(VLOOKUP(D5, '[Historical Data.xlsx]Sheet1'!$A:$D, 3, FALSE), #REF!)`
  This would present corrupted formulas to practitioners and break calculation trust.
- `RECOMMENDATION`: **Lock all 27,124 records as QUARANTINE / DRAFT.** They should not be approved until a dedicated source spreadsheet repair or normalization pass is performed at the ingestion stage.

---

## 5. Identification of the High-Value Curation Queue

Filtering out the 27,124 flagged records, 571 short fragments, and 421 non-WFM engineering files leaves exactly **965 viable candidate records**:

1. **Category 6 (Substantive Global Standard):** **270 records** from `wfm-reference-24.md`
   - Covers governance meeting cadences (§4.3, §4.4), RACI frameworks (§4.2), team structure ratios (§4.2), reporting dashboards (§4.1), vacation planning rules (§3.6), routing strategies (§3.5), and audit scoring (§5).
   - Authority: `GLOBAL_STANDARD`. Zero flags. 100% provenance complete.
2. **Category 7 (Documentation Formula Mappings):** **265 records**
   - Covers canonical formula specifications in `conformance-map.md` (57 records), operational staff plans in `fedex-staff-plan-formulas-old.md` (46 records), and assessment formulas in `wfm-assessment-adam-formulas-old.md` (45 records).
   - Contains explicit worked examples with input/output pairs.
3. **Category 4 (Operational Capacity Model):** **430 records** from `FedEx Initial Staff Plan 2.0.xlsx`
   - Unflagged operational staff planning intervals and volume distributions.

These 965 records form the foundation of the Curation Priority Engine detailed in [`KNOWLEDGE_CURATION_PRIORITY.md`](file:///home/wiz/Documents/Codex/2026-09-04/WFM%20Knowledge%20Bank/KNOWLEDGE_CURATION_PRIORITY.md).
