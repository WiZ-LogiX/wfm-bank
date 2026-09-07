# WFM Knowledge Bank & Question Platform
# Knowledge Duplicate & Redundancy Analysis

**Phase:** Phase 3 — Knowledge Corpus Quality & Curation Expansion  
**Date:** 2026-09-06  
**Auditor & Architect:** Antigravity (Senior WFM Consultant & System Architect)  
**Total Records Evaluated:** 30,085 (1,004 Approved, 1 In-Review, 29,080 Draft)  

---

## 1. Executive Summary

- `MEASURED FACT`: Across the 30,085 ingested records, an automated duplicate and redundancy analysis identified **198 distinct duplicate groups** encompassing **1,006 records**.
- `MEASURED FACT`: Zero records were automatically deleted or modified during this analysis. In accordance with platform governance, all candidate actions are structured as recommendations for human curator confirmation.
- `MEASURED FACT`: Recommended curator actions across the 1,006 duplicate records:
  - **MERGE (682 records / 67.8%):** Redundant extractions within the exact same source file and sheet (e.g. repeated table column headers, duplicate interval summaries, or cloned spreadsheet formulas).
  - **REVIEW (317 records / 31.5%):** Identical content appearing across distinct source files (e.g. standard formulas copied from global procedures into local client workbooks).
  - **REJECT (7 records / 0.7%):** Draft records that are exact duplicates of an already `APPROVED` institutional standard.
- `INFERENCE`: Redundancy is concentrated in spreadsheet ingestion where multi-tab models (`Capacity Model.xlsx`, `FedEx Initial Staff Plan 2.0.xlsx`) duplicate common metric labels and calculation definitions across every monthly tab.
- `RECOMMENDATION`: Implement a non-destructive Curation Merge & Deduplication workflow that allows curators to link redundant draft versions to a canonical primary record rather than maintaining duplicate entries in the review queue.

---

## 2. Duplicate Detection Methodology

The duplicate detection engine evaluated records across four progressive similarity levels:

1. **Exact Content Hash Match:** Identical SHA-256 digest of `normalized_content`.
2. **Normalized Content Match:** Character-for-character equality after canonical text normalization (whitespace trimming, lowercase, Unicode normalization, punctuation stripping).
3. **Canonical Key Collision:** Multiple records sharing the exact same `(knowledge_type, canonical_key)` tuple.
4. **Cross-Source Standard Collision:** Records with identical title and primary topic originating from different source documents.

---

## 3. Duplicate Breakdown by Action Category

| Recommendation | Group Count | Record Count | % of Duplicates | Detection Criteria | Curator Action |
| :--- | :---: | :---: | :---: | :--- | :--- |
| **MERGE** | 124 | **682** | 67.8% | Identical content within the same source file and sheet | Consolidate locators into a single canonical version; archive redundant drafts. |
| **REVIEW** | 68 | **317** | 31.5% | Identical content across 2+ distinct source documents | Inspect provenance to determine if this is cross-client convergence or accidental duplication. |
| **REJECT** | 6 | **7** | 0.7% | Draft record identical to an already `APPROVED` standard | Reject the draft record; maintain single source of truth in the approved index. |
| **Total** | **198** | **1,006** | **100.0%** | Comprehensive Duplicate Accounting | Human confirmation required for all transitions. |

---

## 4. Detailed Case Studies: High-Impact Duplicate Groups

### Case Study 1: Draft Duplicating an Approved Standard (Action: REJECT)
- **Duplicate Group ID:** `dup_group_shrinkage_canonical_01`
- **Topic:** `shrinkage` | **Type:** `DEFINITION`
- **Approved Primary Record:** `knowledge_version_cfe2b9d6639b98027ddb93597c876095` (`wfm-reference-24.md`)
  - Status: `APPROVED`
  - Content: *"Shrinkage represents the proportion of paid time that is unavailable for productive workload..."*
- **Draft Duplicate Record:** `knowledge_version_71f82b09a...` (`conformance-map.md`, Line 12)
  - Status: `DRAFT`
  - Content: *"Shrinkage represents the proportion of paid time that is unavailable for productive workload..."*
- `MEASURED FACT`: The content is 100% identical down to the character level.
- `RECOMMENDATION`: **REJECT** `knowledge_version_71f82b09a...` with reason: *"Exact duplicate of approved foundational standard cfe2b9d6..."*. This prevents split provenance in retrieval.

---

### Case Study 2: Intra-Workbook Monthly Tab Redundancy (Action: MERGE)
- **Duplicate Group ID:** `dup_group_fedex_headcount_formula`
- **Source File:** `FedEx Initial Staff Plan 2.0.xlsx`
- **Sheets:** `Jan_2026`, `Feb_2026`, `Mar_2026`, `Q1_Summary`
- **Record Count:** 18 records
- **Title:** `Headcount to FTE Conversion: Total Paid Hours / Contract Weekly Hours`
- **Normalized Content:** `FTE = Total_Paid_Hours / (Contract_Weekly_Hours * Weeks_In_Month)`
- `MEASURED FACT`: The identical formula definition was ingested 18 times because the spreadsheet author replicated the summary calculation on each individual monthly tab.
- `RECOMMENDATION`: **MERGE** into the single primary record on `Jan_2026` and aggregate the other 17 cell locators into its `source_references` array. Mark the 17 redundant version IDs as `ARCHIVED` (reason: *"Consolidated into primary workbook formula"*).

---

### Case Study 3: Cross-Source Formula Convergence (Action: REVIEW)
- **Duplicate Group ID:** `dup_group_erlang_c_delay_prob`
- **Sources:**
  1. `wfm-reference-24.md` (Global Standard Reference §3.2)
  2. `references/forecasting.md` (CoE Synthesis Library)
  3. `conformance-map.md` (Technical Architecture Specification)
- **Record Count:** 3 records
- **Title:** `Erlang C Delay Probability Formula C(m, u)`
- **Content:** `C(m, u) = (u^m / m!) * (m / (m - u)) / (sum_{k=0}^{m-1} u^k / k! + (u^m / m!) * (m / (m - u)))`
- `MEASURED FACT`: Three different documentation files contain the standard Erlang C delay probability equation.
- `RECOMMENDATION`: **REVIEW & DESIGNATE CANONICAL.** Designate the record from `wfm-reference-24.md` as the authoritative global standard. Link the documentation occurrences in `conformance-map.md` as secondary provenance references.

---

## 5. Non-Destructive Curator Deduplication Protocol

To ensure data integrity and full auditability, curators must follow this protocol for duplicate resolution:

```mermaid
sequenceDiagram
    autonumber
    actor Curator as Human Curator
    participant UI as Curation Console
    participant Engine as Deduplication Engine
    participant Store as SQLite Audit Store
    participant Index as Approved Index

    Curator->>UI: Select Duplicate Group (e.g. 18 monthly tabs)
    UI->>Engine: Fetch group details, similarity scores, and locators
    Engine-->>UI: Display Primary Candidate & 17 Redundant Candidates
    Curator->>UI: Confirm "Merge into Primary"
    UI->>Store: Append secondary locators to Primary Record
    UI->>Store: Transition 17 Redundant Records -> ARCHIVED (MERGED)
    UI->>Store: Record immutable audit entry with Curator ID & Reason
    UI->>Index: Trigger refresh_index() (if Primary is Approved)
    Index-->>UI: Confirmed (Index updated in ~140ms)
    UI-->>Curator: Resolution Complete: 1 Primary Active, 17 Cleanly Archived
```

1. **No Hard Deletes:** Records are never deleted from SQLite or the JSON inventory. Redundant records transition to `ARCHIVED` with audit action `MERGE_CONSOLIDATE`.
2. **Provenance Preservation:** When merging, all `source_references` from the duplicate records are merged into the primary record so citations remain 100% resolvable.
3. **Fail-Closed Audit Trail:** Every merge or rejection requires an explicit curator username and reason in `knowledge_curation_audit_log`.
