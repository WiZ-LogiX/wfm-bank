# WFM Knowledge Ingestion

## Implemented scope

`wfm_ingestion/` provides deterministic, repeatable ingestion for supported Markdown, Excel,
and CSV files. It does not modify source files.

The pipeline performs:

1. recursive source discovery;
2. source hashing and stable source IDs;
3. Markdown heading, section, table, formula, procedure, example, scenario, and FAQ parsing;
4. Excel workbook, sheet, visibility, table, range, cell, defined-name, and formula parsing;
5. CSV table parsing;
6. normalized knowledge records;
7. provenance references back to source revision and location;
8. duplicate and conflict candidate detection;
9. source-quality and validation checks; and
10. deterministic JSON, Markdown, and compressed JSONL reports.

## Usage

```text
python3 -m wfm_ingestion /path/to/source-directory --output-dir /path/to/ingestion-output
```

Use `--no-write` for a report returned in memory without output artifacts. Use
`--fail-on-errors` when a calling job should return a non-zero exit code for parser errors.

## Output artifacts

- `ingestion_report.json`: complete run, source, validation, duplicate, and conflict report;
- `knowledge_records.json`: normalized records consumed by retrieval and later approval tooling;
- `ingestion_report.md`: human-readable report;
- `formula_inventory.jsonl.gz`: complete workbook formula inventory;
- `source_locations.jsonl.gz`: detailed source location inventory.

The input source hash and deterministic run ID make a repeat run comparable. Re-ingestion creates
new derived output for changed content while preserving the original source identity and
revision chain.

## Actual source-corpus run

The project’s actual source directory was processed into `actual_ingestion_output/`. The latest
completed run reported:

| Metric | Result |
|---|---:|
| Supported source files | 74 |
| Markdown files | 66 |
| Excel workbooks | 6 |
| CSV files | 2 |
| Source-like unsupported files | 1 PDF |
| Workbook sheets | 68 |
| Workbook tables | 123 |
| Formula occurrences | 526,517 |
| Extraction candidates | 32,415 |
| Normalized knowledge records | 30,085 |
| Duplicate findings | 1,282 |
| Conflict candidates | 636 |
| Parser errors | 0 |
| Validation status | `REVIEW_REQUIRED` |

The unsupported PDF is reported rather than silently ignored. Formula cached-error and other
source-quality findings are also retained for review. The original source files were not
changed.

## Approval boundary

Successful extraction is not approval. Extracted records default to `DRAFT` lifecycle and
`NOT_STARTED` approval. This keeps normal retrieval closed until a reviewer confirms the
meaning, authority, scope, sensitivity, effective status, and provenance of each record.

Records from administrative/project documents, hidden or raw workbook areas, historical sheets,
and flagged documents are intentionally not treated as normal-user knowledge merely because the
parser could read them.

## Known limitations

- PDF and legacy binary XLS are reported as unsupported in this implementation.
- Formula values are read from cached workbook values when present; formulas are not recalculated.
- Source quality flags require human review before publication.
- The current normalization is deterministic extraction, not semantic editorial curation.
- Normal retrieval and the future approval workflow must keep draft/admin-only records out of
  the normal user index.
