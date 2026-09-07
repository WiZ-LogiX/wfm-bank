# WFM Knowledge Quality & Corpus Audit Report

## 1. Executive Summary

This comprehensive audit analyzes the complete ingested corpus of **30,085 normalized knowledge records** and the associated formula inventory (526,517 expressions) supporting the WFM Knowledge Bank platform.

### Corpus Key Metrics
- **Total Ingested Records**: 30,085
- **Curated / Approved Records**: 1,004 (foundational ground truth)
- **In-Review Records**: 1
- **Draft / Staged Records**: 29,080 (retained in draft, inaccessible to Ask WFM until approved)
- **Source Provenance Integrity**: 100.00% (0 records missing source references)
- **Exact Duplicate Records**: 177 hash collisions detected across 952 records
- **Formula Quality**: 526,416 valid expressions (99.98%), with 101 containing raw workbook errors (`#REF!`, `#VALUE!`, etc.)

---

## 2. Knowledge Type & Lifecycle Distribution

The corpus spans diverse knowledge types extracted from Markdown reference manuals and complex BPO capacity planning workbooks:

| Knowledge Type | Record Count | Percentage | Description |
| :--- | :---: | :---: | :--- |
| `FORMULA` | 25,171 | 83.7% | Automated extraction from source documents |
| `CONCEPT` | 3,394 | 11.3% | Automated extraction from source documents |
| `ARTICLE` | 897 | 3.0% | Automated extraction from source documents |
| `DEFINITION` | 408 | 1.4% | Automated extraction from source documents |
| `PROCEDURE` | 118 | 0.4% | Automated extraction from source documents |
| `WORKED_EXAMPLE` | 87 | 0.3% | Automated extraction from source documents |
| `FAQ` | 5 | 0.0% | Automated extraction from source documents |
| `SCENARIO` | 5 | 0.0% | Automated extraction from source documents |

### Lifecycle & Curation Status
- **APPROVED**: 1,004 records (3.34%) — Verified, production-ready knowledge searchable by Ask WFM.
- **IN_REVIEW**: 1 records — Staged for SME review.
- **DRAFT**: 29,080 records (96.66%) — Preserved in storage, blocked from Ask WFM retrieval.

---

## 3. Operational Domain / Topic Distribution

Distribution of records across operational workforce management topics:

| Primary Topic | Ingested Records | Approved Foundational | Draft Volume |
| :--- | :---: | :---: | :---: |
| `operational-data-and-tools` | 22,450 | Filtered by Curation | 22,450 |
| `staffing-and-training` | 1,969 | Filtered by Curation | 1,969 |
| `wfm-foundations` | 1,580 | Filtered by Curation | 1,580 |
| `financial-and-commercial-wfm` | 1,437 | Filtered by Curation | 1,437 |
| `capacity-planning` | 1,240 | Filtered by Curation | 1,240 |
| `scheduling-and-employee-convenience` | 541 | Filtered by Curation | 541 |
| `vacation-and-timeoff` | 245 | Filtered by Curation | 245 |
| `forecasting` | 204 | Filtered by Curation | 204 |
| `workload-and-contact-metrics` | 154 | Filtered by Curation | 154 |
| `real-time-management` | 114 | Filtered by Curation | 114 |
| `routing-and-multiskill` | 90 | Filtered by Curation | 90 |
| `governance-reporting-and-audit` | 61 | Filtered by Curation | 61 |

---

## 4. Content Quality & Size Analysis

- **Minimum Length**: 1 characters
- **Median Length**: 1031 characters
- **Average Length**: 2277.7 characters
- **Maximum Length**: 187,694 characters
- **Short Records (< 30 characters)**: 1,514 records

### Short Records Sample (< 30 chars)
Short records generally represent table header cell stubs, row labels, or isolated index terms:
- `knowledge_version_32b7f40524fa44968650b67612a9206d` (ARTICLE / wfm-foundations): "1."
- `knowledge_version_a6e7bd113fcb1d6b16595e16c8ed746e` (ARTICLE / wfm-foundations): "1"
- `knowledge_version_c19d991d6d99804f4387623ce1504d45` (ARTICLE / wfm-foundations): "10"
- `knowledge_version_2ece7c74f383a22deb3cc8da46d840a7` (ARTICLE / wfm-foundations): "11"
- `knowledge_version_e529dd63ddb89b7cda1bf89aa0541a4c` (ARTICLE / wfm-foundations): "12"
- `knowledge_version_cff01a5d7ff4c07ab6fd0da05af08906` (ARTICLE / wfm-foundations): "13"
- `knowledge_version_f8d6b768aa66a497f51f41cd0d82c171` (ARTICLE / wfm-foundations): "14"
- `knowledge_version_3230a1c85c15e5123026d1b09e18d171` (ARTICLE / wfm-foundations): "15"
- `knowledge_version_6c4247aeb044cbf7d15657cae78b4391` (ARTICLE / wfm-foundations): "16"
- `knowledge_version_5727abaaaa178db7a18c6529d64cff45` (ARTICLE / wfm-foundations): "17"

---

## 5. Duplicate & Collision Analysis

- **Unique Content Hashes**: 29,310
- **Hash Collisions**: 177
- **Findings**: Identical cell values across repeated calendar sheets (e.g., standard column headers `Sum of Hours`, `Prod. Hours`, `Sun`, `Mon`) naturally generate identical content hashes. The ingestion engine preserves these independently to retain sheet-level and cell-range provenance.

---

## 6. Formula Inventory & Workbook Error Audit

Total Formula Expressions Extracted: **526,517**

| Formula Quality Category | Count | Percentage | Action Required |
| :--- | :---: | :---: | :--- |
| **Syntactically Valid Formulas** | 526,416 | 99.98% | Available for automated deterministic execution |
| **Cached Workbook Errors** | 101 | 0.02% | Excluded from approval; flagged for SME review |

### Error Code Breakdown in Source Workbooks
- **`#REF!`**: 101 occurrences in un-evaluated Excel ranges

> [!IMPORTANT]
> All records containing cached Excel errors (`#REF!`, `#VALUE!`) or blocking parser flags are strictly excluded from automated approval and cannot be queried in Ask WFM or used in quiz generation until manually repaired and approved by a WFM Admin.

---

## 7. Quality Findings & Recommendations

1. **Approved Ground Truth Integrity**: The 1,004 approved records represent high-fidelity, verified text and deterministic definitions with zero workbook errors.
2. **Draft Isolation**: 29,081 draft records remain strictly isolated in storage, preventing hallucination or propagation of unverified workbook cell errors.
3. **De-duplication in Curation**: When promoting draft records to approved status, curators should merge identical headers and isolate substantive formula logic.
4. **Zero Knowledge Without Provenance**: 100% of all 30,085 records maintain valid source file and locator provenance.
