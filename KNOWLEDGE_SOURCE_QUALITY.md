# WFM Knowledge Bank & Question Platform
# Source Document Quality & Provenance Analysis

**Phase:** Phase 3 — Knowledge Corpus Quality & Curation Expansion  
**Date:** 2026-09-06  
**Auditor & Architect:** Antigravity (Senior WFM Consultant & System Architect)  
**Total Sources Evaluated:** 74 Discovered Ingestion Files  

---

## 1. Executive Summary

- `MEASURED FACT`: The 30,085 records in the WFM Knowledge Bank originate from **74 source files** across three primary formats: 58 Markdown files (`.md`), 14 Excel workbooks (`.xlsx`), and 2 Comma-Separated Values files (`.csv`).
- `MEASURED FACT`: A crucial architectural finding of this audit is the need to strictly decouple:
  $$\text{SOURCE INTRINSIC QUALITY} \quad \neq \quad \text{CURRENT CURATION STATUS}$$
- `MEASURED FACT`: For example, `wfm-reference-24.md` has 1,004 approved records and 841 draft records. The 841 draft records do not reflect poor source quality; rather, 571 are formatting artifacts (list numbers `1.`, `10`) generated during markdown heading parsing, while 270 are high-value substantive policies awaiting review.
- `MEASURED FACT`: Conversely, `Capacity Model.xlsx` generated **26,835 records (89.2% of the entire repository)**, every single one of which carries quality flags (`CACHED_FORMULA_ERROR`, `EXTERNAL_REFERENCE`). This is caused by formulas referencing external local files (e.g. `[Historical Data.xlsx]`) not available on the server.
- `RECOMMENDATION`: Establish three source governance tiers:
  - **Tier I: Authoritative Standards (Green):** Source documents with zero formula errors and verified institutional authority.
  - **Tier II: Operational Production Models (Amber):** Clean operational models suitable for scoped practitioner retrieval.
  - **Tier III: Quarantined Sources (Red):** Files with broken external dependencies or non-knowledge software engineering artifacts.

---

## 2. Source Classification by Operational Role

| Source Category | File Count | Record Count | Approved | Draft | Intrinsic Quality | Operational Role in Knowledge Bank |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Global Standards Reference** | 1 | 1,845 | 1,004 | 841 | **High (Verified)** | Foundational institutional playbook (v24.0.0) |
| **Technical Formula Mappings** | 3 | 148 | 0 | 148 | **High (Verified)** | Canonical formula definitions (`conformance-map.md`, etc.) |
| **Unflagged Operational Models** | 1 | 430 | 0 | 430 | **Moderate (Clean)** | Client staffing plans (`FedEx Initial Staff Plan 2.0.xlsx`) |
| **Corrupted / External Ref Workbooks** | 13 | 27,124 | 0 | 27,124 | **Low (Broken Refs)** | Complex spreadsheets with unresolvable external links |
| **SaaS Product & Engineering Notes** | 38 | 421 | 0 | 421 | **Non-Knowledge** | UI redesign prompts, Gumroad copy, feature backlogs |
| **CSV Task / Metric Trackers** | 2 | 60 | 0 | 60 | **Administrative** | Project management task rows |
| **Uncategorized Notes & Dumps** | 16 | 57 | 0 | 57 | **Low** | Scratchpad notes and text excerpts |
| **Total** | **74** | **30,085** | **1,004** | **29,080** | — | Comprehensive Ingestion Accounting |

---

## 3. Deep Source Quality Profiles

### 3.1 `wfm-reference-24.md` (Global WFM Procedure Standard v24.0.0)
- **Format:** Markdown (108-page core document)
- **Total Records Ingested:** 1,845
- **Approved Records:** 1,004 (54.4%)
- **Draft Records:** 841 (45.6%)
- **Quality Flags:** **0 (100% clean)**
- **Formula Errors:** **0**
- **Provenance Completeness:** **100.0%** (every record maps to exact markdown line numbers and heading breadcrumbs)
- **Intra-Source Duplication Rate:** **0.0%**
- **Analysis:** This is the highest-quality asset in the enterprise repository. The 841 draft records consist of:
  - 571 ultra-short numbering fragments (`1.`, `2.`, `10`, `11`) resulting from parser heading extraction.
  - 270 substantive, authoritative paragraphs covering governance meetings, RACI, and vacation planning.
- **Action:** Approve the 270 substantive records; reject the 571 numbering fragments.

---

### 3.2 `conformance-map.md` (Technical Formula Mapping Specification)
- **Format:** Markdown (Technical specification)
- **Total Records Ingested:** 57
- **Approved Records:** 0 (0.0%)
- **Draft Records:** 57 (100.0%)
- **Quality Flags:** **0 (100% clean)**
- **Formula Errors:** **0**
- **Provenance Completeness:** **100.0%**
- **Duplication Rate:** **0.0%**
- **Analysis:** Contains precise mathematical mappings between enterprise canonical WFM formulas and deterministic implementation functions (e.g. AHT components, Availability, Occupancy, Service Level, and Forward Waterfall rows 31–35).
- **Action:** **High priority for human curation approval.** Directly enhances the deterministic calculator documentation.

---

### 3.3 `FedEx Initial Staff Plan 2.0.xlsx` (Operational Staff Planning Model)
- **Format:** Excel Workbook (`.xlsx`, 12 monthly sheets)
- **Total Records Ingested:** 430
- **Approved Records:** 0 (0.0%)
- **Draft Records:** 430 (100.0%)
- **Quality Flags:** **0 (100% clean)**
- **Formula Errors:** **0**
- **Provenance Completeness:** **100.0%** (exact sheet name, cell, and range references)
- **Intra-Source Duplication Rate:** **34.2%** (due to identical summary formula definitions repeated across monthly tabs)
- **Analysis:** Highly clean operational spreadsheet. Unlike `Capacity Model.xlsx`, this workbook has no external cross-workbook links and all formulas evaluate correctly.
- **Action:** Merge monthly formula duplicates into canonical definitions; approve with operational scope tag (`CLIENT_FEDEX`).

---

### 3.4 `Capacity Model.xlsx` (Multi-Tab Master Capacity Model)
- **Format:** Excel Workbook (`.xlsx`, 34 sheets)
- **Total Records Ingested:** 26,835
- **Approved Records:** 0 (0.0%)
- **Draft Records:** 26,835 (100.0%)
- **Quality Flags:** **26,835 (100.0% flagged)**
  - `CACHED_FORMULA_ERROR`: 26,835
  - `EXTERNAL_REFERENCE`: 26,835
  - `PARSER_WARNING`: 26,835
- **Formula Errors:** Thousands of cells evaluate to `#REF!` or `#VALUE!` because links point to network paths like `\\bpo-shared\wfm\2025\actuals.xlsx`.
- **Analysis:** Although this is a real-world enterprise workbook, its extraction resulted in 26,835 raw data cells containing broken formulas.
- **Action:** **Quarantine entirely.** Do not present to curators in the standard queue. Requires an automated pre-ingestion cleaning script before any records can be considered for review.

---

### 3.5 SaaS Product Engineering & Marketing Artifacts (38 Files)
- **Sample Files:**
  - `Minova Command Center — UI UX Overhaul Prompts (Gr 91fb6fef963f41ffa9d42bc546d3acd3.md`
  - `Landing & Gumroad Copy 840a7ce748d9421cad0ad9eb9c99c74e.md`
  - `Build Roadmap 4cd7b5b138bb42ac86cd35173dfdc4de.md`
  - `Flagship Differentiators — Beyond Verint 12b13655caa0416da8e5f7a633a6412a.md`
- **Total Records:** 421
- **Quality Flags:** 0 (Syntactically valid markdown)
- **Operational Relevance:** **Zero WFM Institutional Authority.** These are developer prompt templates for UI mockups, copy for marketing pages, and feature backlog notes.
- **Analysis:** Ingestion scanned all markdown files in the workspace directory. These files represent software engineering scratchpad artifacts, not WFM operational doctrine.
- **Action:** **Bulk Reject or Exclude from Curation.** Curators should not spend time reviewing prompts like *"In my Next.js + TypeScript app..."* as institutional knowledge.

---

## 4. Source Governance & Ingestion Filtering Rules

To prevent future corpus contamination, the ingestion engine should incorporate source filtering rules:

```mermaid
graph TD
    A["Raw Ingested File"] --> B{"File Type & Content"}
    B -->|"wfm-reference-24.md"| C["Tier I: Core Global Standard<br/>(Foundational Curation Queue)"]
    B -->|"conformance-map.md"| C
    B -->|"Clean XLSX (FedEx Plan)"| D["Tier II: Operational Model<br/>(Scoped Curation Queue)"]
    B -->|"Flagged XLSX (Cached Errors)"| E["Tier III: Quarantined<br/>(Excluded from Curator View)"]
    B -->|"Dev Prompts / Gumroad Copy"| F["Tier IV: Non-Knowledge<br/>(Excluded from Ingestion)"]
```

1. **Rule 1 (Quarantine on Critical Flags):** Any record with `CACHED_FORMULA_ERROR` is automatically segregated into a `QUARANTINE` storage partition and hidden from the standard curation work queue.
2. **Rule 2 (Non-Knowledge Path Exclusion):** Source paths matching `*prompt*`, `*vibe*`, `*roadmap*`, `*gumroad*`, or `*spec*` must be tagged as `ENGINEERING_ARTIFACT` during ingestion and excluded from the knowledge base.
3. **Rule 3 (Fragment Length Threshold):** Text records under 20 characters with zero mathematical formula expressions must be automatically tagged as `PARSER_FRAGMENT` rather than standalone knowledge records.
