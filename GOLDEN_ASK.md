# Golden Ask Set

`POST /v1/ask` answers from approved records only, returns a citation on every
answer, uses the same bearer-token auth and per-token rate limit as the other
`/v1/*` POST routes, and attaches a `model_status` read from `MODELS.md`.

## Files

- `tests/golden_ask_questions.json` — 20 planner questions, each with the
  expected record ID(s) and the expected citation (`knowledge_version_id`,
  `source_file`, `source_location_id`).
- `tests/fixtures/golden_approved_records.json` — the exact 20 approved records
  those questions need. 51 KB, committed; no LFS blob and no download step.
- `tests/test_golden_ask.py` — boots the HTTP server and asserts the golden set
  plus auth and model-status behavior.

Run: `python3 -m unittest tests.test_golden_ask -v`

## Approved-record subset (20 records)

All 20 are from `actual_ingestion_output/approved_records_sample.json` (1,004
records) and are approved in the curation database (`knowledge_curation.status
= APPROVED`); the fixture sets `approval_status`/`lifecycle_status` to
`APPROVED` to represent that curated state. All cite `wfm-reference-24.md`.

| ID | Question | Record | Citation | Record title / type |
|---|---|---|---|---|
| q01 | What is Erlang C used for? | `knowledge_version_538f1de7523ea44373f09720460b7f58` | `source_location_ca4484dcca29f27881617acc4df396a6` | Erlang C — DEFINITION |
| q02 | What are the in-office and out-office shrinkage categories? | `knowledge_version_7c0a374a20ea1ab31f6e2598250d2e66` | `source_location_f883df84460c4309d86481b68685ace0` | 2.2.4 In-office and Out-office Shrinkage Categories — CONCEPT |
| q03 | Is transaction hours divided by production hours occupancy or utilization? | `knowledge_version_182b2ee21a11e762d413eda6be6c68ea` | `source_location_c136d44f78ecd8f46193b10e9912c3fb` | Note — DEFINITION |
| q04 | How is single AHT adjusted by the concurrency rate? | `knowledge_version_11d07e30dc2494ad1068e23a63a955b0` | `source_location_6ec06135075e2bc34ff333ae1b6d956b` | Like the "Single AHT" definition — CONCEPT |
| q05 | When should simulation or historical data analysis be used to determine the availability rate? | `knowledge_version_7def944552f8b77d39345c456c1326a7` | `source_location_8158e2a69bbb7e0949af19f20591f4d2` | Simulation / historical data analysis — DEFINITION |
| q06 | What is geographical routing? | `knowledge_version_ecc8a3724693854c3c27df617a71da0a` | `source_location_03de9222ec068df00ea8a3c643d0b86e` | Geographical routing — DEFINITION |
| q07 | What is issue severity-based routing? | `knowledge_version_e79d7e1f5c50369a5a7c298cb8b1e84d` | `source_location_e6869caa7d34f954baf40aeb55b33dca` | Issue severity-based routing — DEFINITION |
| q08 | How should vacation planning be organized to provide a fair and transparent process? | `knowledge_version_2bbff386304fd430333f0be80c8871cc` | `source_location_7ebe49c10e76680c97a16567796a0eb7` | Vacation planning — PROCEDURE |
| q09 | What does real-time management do to optimize cost and revenue? | `knowledge_version_f1e38a2285a49180e3b860ad6cc876d5` | `source_location_d6300692f600fe441c9ec4c6fa1bca3d` | 4. Real-time management — DEFINITION |
| q10 | How does effective routing with multi-skilling affect service? | `knowledge_version_4bcbe862c9b083a36b0af5f4ec68700d` | `source_location_c4e79cda8ff19e21ee8ae5264c0ed07c` | 5. Effective routing (queues and skills management) — DEFINITION |
| q11 | Why estimate the optimized gross margin in capacity planning? | `knowledge_version_ecd44274e9e25ee15393d3d928b8a000` | `source_location_d2f595e0593c07846db07346c5d2be53` | 7. Estimating the optimized gross margin (GM) — DEFINITION |
| q12 | Which scheduling tool is the global WFM standard at Teleperformance? | `knowledge_version_a732d74c42c8c53aa188401e544c0127` | `source_location_385164ee828f522baff38754559235ab` | 1. NICE IEX — DEFINITION |
| q13 | What does New Hire Training mean? | `knowledge_version_c9a5016ee41e340f06f20805437a7749` | `source_location_0559307cb18bb58b7590588cc246dfbf` | New Hire Training — DEFINITION |
| q14 | What are Paid Hours (PH)? | `knowledge_version_ca19f2ba380d13eb2998947036a1fc9a` | `source_location_d0aa0102f30744e8c16845fc796f16d1` | Paid Hours (PH) — CONCEPT |
| q15 | What is the acceptable interval threshold? | `knowledge_version_f1c561ddbf0b7765615443293c0c27ba` | `source_location_e05578bf217de34b5a2de1011e75cc06` | Acceptable interval threshold — DEFINITION |
| q16 | What metric represents the capacity/requirement ratio? | `knowledge_version_84b9ed8bbb8b92c864f05d8943c31568` | `source_location_59a3f43d9b7f0940194457d909bc4dae` | Requirement coverage rate — FORMULA |
| q17 | What does benchmarking facilitate? | `knowledge_version_a0d73c255dc1902c94c718cb435310d1` | `source_location_caf9eceaab61999685a53e0436a22eaa` | Benchmarking — DEFINITION |
| q18 | Which forecasting method reveals trends and patterns over time from historical data? | `knowledge_version_8db2398c0c98c28831b46807f3cf8629` | `source_location_9a358488707400aa9f68b9f08d7e6df9` | Adaptability — DEFINITION |
| q19 | What should be considered in the forecast for critical leavers periods? | `knowledge_version_4c380d938d7b4a3432982363e043e82e` | `source_location_b5550daf9d314929a0ae6f7db26ce553` | 2. Consider critical leavers periods in the forecast — DEFINITION |
| q20 | When is the yearly commitment budget prepared? | `knowledge_version_e41c7b4c50ef2d61959837ad9f2d8229` | `source_location_3f513806c3c41a0f3fe5ff6a26d7cc56` | Yearly commitment (budget) — DEFINITION |

All source files are `wfm-reference-24.md`.

## Model status on answers

`wfm_ask/model_status.py` parses the per-key status table in `MODELS.md` at
request time (`WFM_MODELS_MD` overrides the path; missing/unlisted keys fail
closed as provisional). Every `/v1/ask` response has:

- `model_status`: `verified`, `internally consistent only`, `provisional`, or
  `not_applicable` (no deterministic model used — extractive record answer).
- `model`: `{key, status, reason, source}` or `null`.
- `provisional`: boolean; `warning`: caveat string when provisional.

For provisional models the caveat is written into `answer`, `explanation` and
`key_points` so any downstream text consumer sees it and cannot repeat the
result as fact. Approved formula records with a `calculation_key` matching a
`wfm_calculations.REGISTRY` key are executed through that model.

## Result at time of writing

`GOLDEN ASK PASS RATE: 20/20 (100%)` — `GOLDEN ASK FAILURES: none`.
