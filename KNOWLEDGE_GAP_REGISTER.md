# KNOWLEDGE GAP REGISTER

**Corpus:** `actual_ingestion_output/knowledge_records.json` - 30,105 records total; **289 APPROVED** records (`lifecycle_status = APPROVED` AND `approval_status = APPROVED`).

**Ground truth for gap analysis:** the 17 synthesized reference files at `~/.agents/skills/wfm-consultant/references/` (from BEST WFM Reference Document 24.0.0).

**Generated:** 2026-12-20 · by Research Synthesist (subagent). This register is the only file written; no other file in the repository was modified.

## Terminology discipline (applied throughout)

| Rate | Canonical formula |
|---|---|
| **Utilization** | Production Hours / Present Hours (excl. NHT)  (= 1 − in-office shrinkage rate) |
| **Occupancy** | Transaction Hours / Production Hours |
| **Efficiency** | Transaction Hours / Present Hours (excl. NHT) |

> Some tools export Transaction Hours / Production Hours under the label "Utilization" - per the standard that formula is **Occupancy**. Any record that repeats the mislabel is flagged in this register (see record 243).

## Method and class rules

- **COMPLETE** - self-contained, substantive definition: the content stands alone without surrounding document context (a term + full definition, a full formula with its unit, or a complete rule/statement). "Thin but self-contained" records are marked as thin in the note column.
- **INCOMPLETE** - truncated sentence, table fragment (merged columns, header cell, dangling list marker), missing formula/unit, or a worked-example constant presented as a definition.
- **STUB** - content is only a term name or role/tool name list, with no definition.
- **DUPLICATE** - same content as another approved record. Checked two ways: `content_hash` equality and whitespace/case-normalized content equality; both returned **zero** exact duplicate groups. A difflib similarity scan (≥ 0.75) found only complementary pairs (planned vs unplanned, gross vs net, paid vs unpaid, over vs under, Level 1 vs Level 2, in-city vs off-city) plus a handful of near-duplicate template records - listed in Section 4.

## 1. QUALITY CLASSIFICATION - all 289 approved records

Counts: **COMPLETE 189 · INCOMPLETE 81 · STUB 19 · DUPLICATE 0**.

| # | knowledge_version_id | Title (display) | Class | Note |
|---|---|---|---|---|
| 000 | `knowledge_version_b0fbd28f960d81fe99875b6a9b5e3b5f` | Minimum Guarantee Billing & Non-Handled Transactions | **INCOMPLETE** | Billing table cell fragment - two rules, no billing-model label. |
| 001 | `knowledge_version_ad42c28e9f3bcbb53a28890e7b8c150e` | All the deliverables listed above apply to all clients. The compl... | **COMPLETE** | Complete paragraph. |
| 002 | `knowledge_version_1e86eece80e8b563dad6a9a6c344bfbe` | Other Planned Time Off Category Definition | **COMPLETE** | Thin but self-contained. |
| 003 | `knowledge_version_c60cc9c14eb88503983fb86a139baf6b` | Concurrency Rate Definition & Multi-Channel Contact Handling | **COMPLETE** | Self-contained. |
| 004 | `knowledge_version_d9e5728fbaf3dbf45dc7f133d7fc5547` | Short-Term Plan & Intraday Interval Analysis | **COMPLETE** | Thin but self-contained. |
| 005 | `knowledge_version_845509c0b573c5d3d9586629922a4fc2` | Unplanned Personal Leave Category Definition | **COMPLETE** | Thin but self-contained. |
| 006 | `knowledge_version_75cbc4cb6fd844a09396d99eb866cba2` | Per Sale Billing Model & Approved Sale Qualification | **INCOMPLETE** | Per Sale table cell fragment - model name missing. |
| 007 | `knowledge_version_c6616e5cc3e067c6272eb2d9b01bb3aa` | Work-at-Home (Cloud Campus) Peak Season Allocation | **COMPLETE** | Self-contained. |
| 008 | `knowledge_version_f0af5a8db7c55a58eeb5d602bd1b7859` | Decreasing the amount of employee non-billable hours (mainly Cust... | **COMPLETE** | Self-contained. |
| 009 | `knowledge_version_3be851ade5c05ea0bdc988c047ddb45e` | Real-Time Management Daily Plan Review and Re-Updating Cadence | **COMPLETE** | Self-contained. |
| 010 | `knowledge_version_79e6744370ab36ec025be76fb3351342` | Training Logistics & Trainee Class Batch Sizing Constraints | **COMPLETE** | Self-contained. |
| 011 | `knowledge_version_13068c78b9baf779614d65d8ce6f776c` | Project Geographic Distribution & Multi-Site Operational Scope | **COMPLETE** | Thin but self-contained. |
| 012 | `knowledge_version_3c9077c3a17924b9345bca32aed3def5` | Premium Salary Rate Interval Scheduling Constraint | **COMPLETE** | Thin but self-contained. |
| 013 | `knowledge_version_747d0f1dba881bb7e82c386a1cf4b65c` | Keeping the same amount of employee total hours while converting... | **COMPLETE** | Self-contained. |
| 014 | `knowledge_version_977ee34b9d8399db0f5f6e3fbf65f272` | Schedule Adherence Infractions Reporting Specifications | **COMPLETE** | Self-contained. |
| 015 | `knowledge_version_ed6ef39d1741772e708bd82b7da77f43` | Fair Shift Distribution & Shift Equality Policy | **COMPLETE** | Thin but self-contained. |
| 016 | `knowledge_version_9b2bea73555ef6852d0f997b1fcffb82` | To meet project objectives consistently throughout the day by pro... | **COMPLETE** | Self-contained. |
| 017 | `knowledge_version_aa96171225176e9f0558e519891eb2d5` | Customer Experts Satisfaction and Shift Preference Optimization Standard | **COMPLETE** | Self-contained. |
| 018 | `knowledge_version_7939ecea2eae95ebce9c43257c2fdfe7` | Customer Expert (CE) Job Profile & Role Definition | **COMPLETE** | Thin but self-contained. |
| 019 | `knowledge_version_934abf4213d272c61044530380bad804` | Paid or unpaid | **INCOMPLETE** | Paid/unpaid dimension: only an example, no definition of the dimension. |
| 020 | `knowledge_version_fe1871c31d4527a7ae6ead2a222dc0b3` | Paid Production Hours (PPH) represent the paid portion of the present hours (excl. NHT). | **COMPLETE** | Complete - key PPH definition (name-is-misleading note included). |
| 021 | `knowledge_version_3783f9ebd25ff0014873d878a6e67a54` | WAHA Temporary BCP (Work-at-Home Business Continuity Plan) Definition | **COMPLETE** | Thin but self-contained. |
| 022 | `knowledge_version_a0ec332400cfbf45bc49ca9c5113b244` | Documentation Purpose | **INCOMPLETE** | Truncated at '●' - promised objective list absent. |
| 023 | `knowledge_version_d182d91715aa5262352ef1aa65b27d9d` | Responsibilities | **INCOMPLETE** | Promises the 'activities and deliverables' list - list absent. |
| 024 | `knowledge_version_8a47cb780a6d7dd95b2dcba98ae49447` | Best WFM Reference Document Steering Team | **COMPLETE** | Thin but self-contained. |
| 025 | `knowledge_version_cfe2b9d6639b98027ddb93597c876095` | TP WFM Community | **INCOMPLETE** | Ends mid-table at 'Name' - contact table absent. |
| 026 | `knowledge_version_cfbfb81ebfde9de0d662c9ce1b4fabd4` | WFM POCs per Country and Client | **COMPLETE** | Self-contained. |
| 027 | `knowledge_version_39c17779f465a8bf0ff8aa931ee98a41` | WFM Organizations at TP and POCs | **INCOMPLETE** | Section 1.5 intro - covers only 1.5.1, rest absent. |
| 028 | `knowledge_version_7c0a374a20ea1ab31f6e2598250d2e66` | In-office and Out-office Shrinkage Categories | **INCOMPLETE** | Promises standardized categories - categories not included. |
| 029 | `knowledge_version_1149a96dcd443de50f4c9387d65221cd` | Billing Models | **INCOMPLETE** | Table header fragment ('Billing models list / Billing Model'). |
| 030 | `knowledge_version_b96ad873a685ad7f81538cb4e7d447ef` | All types of Customer Expert movements that result in a decrease in | **INCOMPLETE** | Leavers definition merged with an Attrition fragment. |
| 031 | `knowledge_version_f9bee2be72cddfdd4b7ab316d407bf0f` | Customer Expert headcounts (only | **INCOMPLETE** | Team-sizing table cell ('WFM analysts / Job profile name'). |
| 032 | `knowledge_version_736b8869a2495951d3dcab5a897f0ae3` | Customer Expert headcounts (only | **INCOMPLETE** | Header cell only ('Job profile name'). |
| 033 | `knowledge_version_8ba25bb6b3afc42c62ad0dd9b71e85ab` | Customer Expert headcounts (only | **INCOMPLETE** | Role-list cell. |
| 034 | `knowledge_version_05b2e5875379683141ae25bd2eaa8a28` | Customer Expert headcounts (only | **INCOMPLETE** | Benchmark note cell. |
| 035 | `knowledge_version_f987713c12f5c079ea4eec08d7bcabe3` | Customer Expert headcounts (only | **INCOMPLETE** | Header cell ('Target # resources'). |
| 036 | `knowledge_version_39964bba27101296e89ed9c64effc82d` | Customer Expert headcounts (only | **INCOMPLETE** | Ratio-note cell. |
| 037 | `knowledge_version_f01c62199988e29d9058f1a3081d4c7e` | Forecasted (e.g. Client forecast in hours), required (in the cap plan requirement), planned ... | **INCOMPLETE** | Dimension list fragment (no definitions). |
| 038 | `knowledge_version_3b89363aee93a0c4834e047117c3afcf` | If responsible for forecasting and capacity planning | **INCOMPLETE** | Sentence fragment (role condition). |
| 039 | `knowledge_version_469357b8a04e0f2910edf6d2b2b70001` | In-office | **STUB** | Term only. |
| 040 | `knowledge_version_dddc76da680c7771643e6faba6826247` | INTRODUCTION TO BEST WFM....................................................................... | **INCOMPLETE** | Table of contents, not a definition. |
| 041 | `knowledge_version_4ed77a1b20de2eee49c254ac08e91497` | Lateness and early | **STUB** | Term only. |
| 042 | `knowledge_version_11d07e30dc2494ad1068e23a63a955b0` | Like the “Single AHT” definition | **INCOMPLETE** | Merged AHT definition columns. |
| 043 | `knowledge_version_d8594210065e7ad957e01882cbca9753` | overstaffing (high labor costs) and understaffing (poor service, revenue lost, and expensive | **INCOMPLETE** | Sentence fragment on over/understaffing. |
| 044 | `knowledge_version_a09a96554eba4f541f4fe1087788fcdf` | Per Employed | **STUB** | Term only. |
| 045 | `knowledge_version_a167894145861131aa51dae64e6fc5bd` | PLANNED | **STUB** | Term only. |
| 046 | `knowledge_version_315e2a587c02ba9037833e2f878000a0` | Planned outoffice shrinkage | **STUB** | Term only. |
| 047 | `knowledge_version_dd2e5c1f20c9f43b0e0524d648f8184e` | Represents the sum of Abandoned | **INCOMPLETE** | Two-column merge - abandoned-transaction definition interleaved. |
| 048 | `knowledge_version_960525589a624604df8c3ed1338e208c` | Scheduled hours | **STUB** | Term only. |
| 049 | `knowledge_version_45540fcc59c8e1ac45bf36dd0dbdfb2c` | Scheduled hours | **STUB** | Term only. |
| 050 | `knowledge_version_d4dd95852a71fcc8b79d070d38aeb1a0` | Scheduled or unscheduled breaks not paid by the | **COMPLETE** | Thin but self-contained. |
| 051 | `knowledge_version_11ac8248a1bfdb1b94c401e0542c2b97` | Scheduled or unscheduled breaks paid by the | **COMPLETE** | Thin but self-contained. |
| 052 | `knowledge_version_99defdd5b0742a183d1aa2ee099fb0a0` | WFM Mission, Value & Organization Operational Standard | **STUB** | Term only. |
| 053 | `knowledge_version_fa3abf1da4fe773bef107ad55385a45a` | The BEST WFM reference document sets the global standards and procedures | **COMPLETE** | Thin but self-contained. |
| 054 | `knowledge_version_2149ff7397668aca5880c6e4cfb3ea3b` | The exercise of calculating for the pricing team the FTE requirement of the | **COMPLETE** | Self-contained. |
| 055 | `knowledge_version_75778d90dec4d1038c037cfbb99a7bc0` | The list of all the WFM assumptions (like AHT, optimized availability, inoffice, and out-off... | **COMPLETE** | Self-contained. |
| 056 | `knowledge_version_8583583d4bab4a3d322556ed919a944e` | The sum of all the hours | **INCOMPLETE** | Garbled ('See the PH remark' inline). |
| 057 | `knowledge_version_dfc3f9fcd321294296878553dc2c6526` | The sum of approved vacation after schedules are | **INCOMPLETE** | Ends at 'published' - 'hours' and category missing. |
| 058 | `knowledge_version_86fbd62bfbe1ef422ceb5b084c139d50` | The sum of approved vacation before schedules are | **INCOMPLETE** | Ends at 'published' - 'hours' and category missing. |
| 059 | `knowledge_version_e5fd8943102d6dcb4e512983f4bf54c1` | Training conducted for Customer Experts in | **COMPLETE** | Thin but self-contained. |
| 060 | `knowledge_version_a6fa91b17c4dd227054df71d88fc2f6b` | Transactions answered by a | **INCOMPLETE** | Handled volume and AHT columns merged. |
| 061 | `knowledge_version_b93c5b1252a37890565e72836846a361` | UNPLANNED | **STUB** | Term only. |
| 062 | `knowledge_version_f9e5e5efd9ad107e671d06449c4d7918` | Unplanned out-office shrinkage | **STUB** | Term only. |
| 063 | `knowledge_version_5be29bbbbf15397a6f29fe627c5ef480` | Unplanned outoffice shrinkage | **STUB** | Term only. |
| 064 | `knowledge_version_23d6d6c343871547334d96b283e9e473` | Used for benchmark purposes. To calculate the standardized TP FTE, | **COMPLETE** | Self-contained. |
| 065 | `knowledge_version_6ce0dd5e084b92d7cdffea8c7e195fcf` | WFM ESSENTIALS ................................................................................ | **INCOMPLETE** | Table of contents. |
| 066 | `knowledge_version_f9794cbd238590f2d25897eb255f3e5d` | WFM GOVERNANCE................................................................................. | **INCOMPLETE** | Table of contents. |
| 067 | `knowledge_version_28e506d944461c8f4ed1a3a37e8c2677` | WFM RESPONSIBILITIES .......................................................................... | **INCOMPLETE** | Table of contents. |
| 068 | `knowledge_version_fda28aaba044dac565a381548b257f5c` | WFM Software Expert and Admin (scheduling tool, time | **COMPLETE** | Thin but self-contained. |
| 069 | `knowledge_version_32281a3c801b19a52cef9b5c80c43d0d` | WFM Team Leader | **STUB** | Term only. |
| 070 | `knowledge_version_e32c7118e39c2a7b18975f8d4a3c3771` | When a global Client needs global WFM coordination | **INCOMPLETE** | Sentence fragment (GSDM condition). |
| 071 | `knowledge_version_563d931fbd6e5328003bed4d3887138d` | Role Definition & Standard | **COMPLETE** | Self-contained. |
| 072 | `knowledge_version_b6f99c6cac95e1cd8c9db2f480c6fa71` | Global WFM capacity planning tool – TPS. | **STUB** | Term only. |
| 073 | `knowledge_version_86e4b7d160cf06d7dc99be208e2c8f8c` | Global WFM Tool – NICE IEX. | **STUB** | Term only. |
| 074 | `knowledge_version_a732d74c42c8c53aa188401e544c0127` | NICE IEX Definition & Standard | **COMPLETE** | Thin but self-contained. |
| 075 | `knowledge_version_80e8b72e50f57eb614a50e8aa235d75b` | NICE IEX built-in module Time-off Management is available and rea... | **INCOMPLETE** | Truncated at 'even'. |
| 076 | `knowledge_version_b09e616c37565707b58c31b4b8e417eb` | Trustworthy forecasting Definition & Standard | **INCOMPLETE** | Truncated at 'reducing'. |
| 077 | `knowledge_version_e28c0a28da21cf7565508f4dc1b3990f` | A more complete Global Vacation Planning Tool is under developmen... | **COMPLETE** | Thin but self-contained. |
| 078 | `knowledge_version_4c380d938d7b4a3432982363e043e82e` | Consider critical leavers periods in the forecast: unde | **INCOMPLETE** | Truncated at 'and'. |
| 079 | `knowledge_version_aaffdf9a9e98a1b7510660e83294710e` | Excel Definition & Standard | **INCOMPLETE** | Truncated at 'found'. |
| 080 | `knowledge_version_12851e4280a15eafc89b29f9df937b72` | Future new hires Definition & Standard | **INCOMPLETE** | Truncated at 'plan'. |
| 081 | `knowledge_version_21fa2b95830b655d9997f15aa8d3a9ea` | NICE IEX Definition & Standard | **STUB** | Term only. |
| 082 | `knowledge_version_53977645fdfaed990df85cd99f8ddbdd` | Excel Definition & Standard | **STUB** | Term only. |
| 083 | `knowledge_version_3d7c15a59ad3882a92d6468d95f2417a` | NICE IEX Definition & Standard | **STUB** | Term only. |
| 084 | `knowledge_version_a2ac24d3a1da55d43d9d99ba1610495f` | Scheduling Definition & Standard | **INCOMPLETE** | Truncated at 'managing'. |
| 085 | `knowledge_version_f1e38a2285a49180e3b860ad6cc876d5` | Real-time management Definition & Standard | **INCOMPLETE** | Truncated at 'corrective'. |
| 086 | `knowledge_version_4bcbe862c9b083a36b0af5f4ec68700d` | Effective routing (queues and skills management): combi | **INCOMPLETE** | Truncated at 'ensures'. |
| 087 | `knowledge_version_90b1e11276d81b198775800ef14577d4` | Vacation planning Definition & Standard | **INCOMPLETE** | Truncated at 'and'. |
| 088 | `knowledge_version_ecd44274e9e25ee15393d3d928b8a000` | Estimating the optimized gross margin (GM) Definition & Standard | **INCOMPLETE** | Truncated at 'different'. |
| 089 | `knowledge_version_1138f6f63c63afa17b7f28cd477e0014` | a. Location type model (Cloud Campus, B&M, etc...) for WFM RTAs | **COMPLETE** | Thin but self-contained. |
| 090 | `knowledge_version_18920ed882bc00d2365e059fc82aa058` | A manual describing the NIC IEX Webstation functionalities in regards to | **COMPLETE** | Self-contained. |
| 091 | `knowledge_version_2e1abb1c43f998360aa498ecd751c700` | A part of actual transaction hours is nonbillable/capped | **INCOMPLETE** | Billing table cell fragment (per transaction hour). |
| 092 | `knowledge_version_aea7c94fe6ffa0c841886f2eff17e352` | A part of handled transactions is nonbillable/capped | **INCOMPLETE** | Billing table cell fragment (per transaction). |
| 093 | `knowledge_version_f1c561ddbf0b7765615443293c0c27ba` | Acceptable interval threshold | **COMPLETE** | Self-contained. |
| 094 | `knowledge_version_675bcb980afde8ecf9ce96b574de0b20` | Actuals | **COMPLETE** | Self-contained. |
| 095 | `knowledge_version_b1893f10d73281e4434952d59bb12c2a` | AHT cap | **INCOMPLETE** | Worked-example constant presented as a standard ('AHT cap: 300 seconds'). |
| 096 | `knowledge_version_9d14f5f2ef95ea02c11566ac12bc26fb` | Alert WFM Manager if any new trend in actual data | **COMPLETE** | Thin but self-contained. |
| 097 | `knowledge_version_5d4fbc939b5abfd6e4948a8881ccdcda` | Allocating the volume | **INCOMPLETE** | Capability fragment ('is available') without explanation. |
| 098 | `knowledge_version_ec30d43eb9c26d351cece1dbf94e6cee` | Analyze project situation (e.g. objectives like | **COMPLETE** | Self-contained. |
| 099 | `knowledge_version_68a189d4f7f2cb17ae5173bcbfa3bd0c` | Analyze the coverage rate and take actions to ensure the weekly result | **COMPLETE** | Thin but self-contained. |
| 100 | `knowledge_version_6a4992b6d0e5ede3c9d38f705d70a814` | Any mix of the WFM processes | **COMPLETE** | Complete (thin). |
| 101 | `knowledge_version_1caaf6f19ca74759587a8998713ac41b` | Assess Vacation Days Usage | **COMPLETE** | Self-contained. |
| 102 | `knowledge_version_b7e0b3923c4ed70ebd6bcc595d15c60e` | Assigned for each Customer Expert location type | **COMPLETE** | Thin but self-contained. |
| 103 | `knowledge_version_39d3cffca051a911718368313311802a` | Assumptions | **INCOMPLETE** | Erlang C 'cons' fragment without its subject. |
| 104 | `knowledge_version_d711db1182c72f7e9fe667fe36c729ff` | Attached below | **COMPLETE** | Self-contained. |
| 105 | `knowledge_version_b905bed5312ccf20828dc6eb6ec020d1` | b. Customer Expert AHT (all its components) of the current transaction | **INCOMPLETE** | Checklist fragment ('b.'). |
| 106 | `knowledge_version_3f45f8e8e5542f254ff29be492cde9c6` | b. Customer Expert cannot connect to Teleperformance system [e.g. user | **INCOMPLETE** | Checklist fragment ('b.'). |
| 107 | `knowledge_version_e49b5bc1672b226c61f363ef2228dd5c` | B. Historical trend shows that Client Locked Forecast Accuracy | **COMPLETE** | Complete statement but context-free (worked-example FCA range). |
| 108 | `knowledge_version_7e1470b914db95825b4051e59780a4ee` | Below is a high-level summary of the meetings that are required f... | **INCOMPLETE** | Lead-in to a meeting table that is absent. |
| 109 | `knowledge_version_ddf13b15f05a627302b569aaa709bd7f` | Billing model | **INCOMPLETE** | Worked-example value presented as a definition. |
| 110 | `knowledge_version_89444095630cdb5eaa46e938af6c79b6` | c. Customer Expert | **INCOMPLETE** | Checklist fragment ('c.'). |
| 111 | `knowledge_version_ff517476eea0dbcb94966ce2e89a3ac6` | Capacity planning and scheduling | **COMPLETE** | Thin but self-contained. |
| 112 | `knowledge_version_183cf22e78e89b869e75d20cbc9ed249` | Changing skills \| priorities | **INCOMPLETE** | Capability fragment ('is available'). |
| 113 | `knowledge_version_1c957cd54119f9213fa80498ee263999` | Channel | **INCOMPLETE** | Worked-example value ('Channel: phone only'). |
| 114 | `knowledge_version_e7a7853b11a902a72e4d1340ba03b48a` | Company resources | **COMPLETE** | Thin but self-contained. |
| 115 | `knowledge_version_879be8f5ec3bd922c23a1c230b6fdfbf` | Company resources availability | **COMPLETE** | Thin but self-contained. |
| 116 | `knowledge_version_cce6741205645d4c6c06c891b5163f03` | Comparison of assumptions and results between all the stages | **COMPLETE** | Self-contained. |
| 117 | `knowledge_version_3e16fe72af84333ec23f8322dc794b98` | Comparison of the new forecast | **COMPLETE** | Thin but self-contained. |
| 118 | `knowledge_version_a185dbd24c08f76f5d4e2703a0fcc4a6` | Complete randomization | **COMPLETE** | Self-contained. |
| 119 | `knowledge_version_4537f0e8b3a955f7bd3cb23f969e2c7b` | Compliance with established standards | **COMPLETE** | Self-contained. |
| 120 | `knowledge_version_0f668a51e86d6d6fe38eb951b079c59d` | Compound Weekly AHT Growth Model | **COMPLETE** | Complete formula, but tagged draft / formula-untested. |
| 121 | `knowledge_version_dc79725cfd64f211809f0e54187db687` | Consistency of shifts on consecutive days | **COMPLETE** | Thin but self-contained. |
| 122 | `knowledge_version_96f48c3c37f3ea56f9c9a78caa84c76b` | Customer history of interactions | **COMPLETE** | Self-contained. |
| 123 | `knowledge_version_0e01052bfa831a6d848236304019a93b` | Develop a training plan (align with a Global WFM Academy | **COMPLETE** | Self-contained. |
| 124 | `knowledge_version_b37103e3224d268910858fc74d83dd3f` | Dimensions | **COMPLETE** | Thin but self-contained. |
| 125 | `knowledge_version_3262771689de00506ff0f443d6cf94a3` | Ensure that queue and skills setup | **COMPLETE** | Self-contained. |
| 126 | `knowledge_version_9ce22847dd9194f66f79c8387ece95da` | Ensure that the availability rate | **COMPLETE** | Thin but self-contained. |
| 127 | `knowledge_version_538f1de7523ea44373f09720460b7f58` | Erlang C | **COMPLETE** | Complete - Erlang C definition. |
| 128 | `knowledge_version_8cd23b0fd1ad53f493d6cc80f4ef7fb6` | Evaluate Change and Swap Request Approval Rate | **COMPLETE** | Self-contained. |
| 129 | `knowledge_version_684637fb5084983920f91d5abf27d8f6` | Factor in operating hours, as th | **COMPLETE** | Thin but self-contained. |
| 130 | `knowledge_version_b82e17c453f7d76d243ac531012b2f28` | Financial commitment and financial re-forecast phase | **COMPLETE** | Thin but self-contained. |
| 131 | `knowledge_version_c3b3708eed22e1dff7ce3ff7b0161d53` | Fixed schedules | **COMPLETE** | Thin but self-contained. |
| 132 | `knowledge_version_b42fa045a6ae2f89f8159b61a5e8e6a3` | Flexibility | **COMPLETE** | Thin but self-contained. |
| 133 | `knowledge_version_49c1fd424093e508419295b79b18132b` | Fostering a common mindset | **COMPLETE** | Self-contained. |
| 134 | `knowledge_version_b61b6c777320b893ee4f2862d9b0d32e` | FTE calculation can be performed at all levels. To prevent confusion, it | **INCOMPLETE** | Truncated at '●' - PPH/Paid Hours note incomplete. |
| 135 | `knowledge_version_012ca38be6f0df4ff2375b7391c10918` | g. A clear communication scheme (described in the following paragraph) | **INCOMPLETE** | Checklist fragment ending at 'i.'. |
| 136 | `knowledge_version_1ff1f27e41d098b6a285087acb084c9d` | Gap analys | **INCOMPLETE** | Truncated at 'o'. |
| 137 | `knowledge_version_ecc8a3724693854c3c27df617a71da0a` | Geographical routing | **COMPLETE** | Self-contained. |
| 138 | `knowledge_version_4fa5bfac0f3ee4ef23e5cff5c44352bd` | Global approach meeting local requirements | **COMPLETE** | Self-contained. |
| 139 | `knowledge_version_eb58c826f18cf34f7a22c8870680dae6` | Historical Data and Market Trends Analysis | **COMPLETE** | Self-contained. |
| 140 | `knowledge_version_7e33bf93a2f5c794fd5871cacdf600b5` | If a Customer Expert | **COMPLETE** | Self-contained. |
| 141 | `knowledge_version_ec7f1ece30bd9a2b34c11b5149bead21` | If a weekly forecast | **INCOMPLETE** | Truncated at 'cumulative'. |
| 142 | `knowledge_version_226667edc1c99b018afffc87ce355bf1` | If the meeting | **COMPLETE** | Thin but self-contained. |
| 143 | `knowledge_version_7383dc04b7cfa0ff97d2c145363d5b3a` | Increasing or decreasing the agreed forecast if the forecast accuracy | **COMPLETE** | Thin but self-contained. |
| 144 | `knowledge_version_c9bad315e798f68e362423e40d27e335` | Intelligent queue prioritization | **COMPLETE** | Self-contained. |
| 145 | `knowledge_version_e79d7e1f5c50369a5a7c298cb8b1e84d` | Issue severity-based routing | **COMPLETE** | Self-contained. |
| 146 | `knowledge_version_0b9d725fd36e36c358d3ef5207246367` | It is recommended to avoid scheduling NHs during critical interva... | **INCOMPLETE** | Ends at 'o'. |
| 147 | `knowledge_version_5e18c669d57f787bccf6c26571458b85` | It is recommended to use a mix of preference-based, and rotating... | **COMPLETE** | Thin but self-contained. |
| 148 | `knowledge_version_a65f488b49484fd06693719934d3ad02` | IT facilities | **COMPLETE** | Thin but self-contained. |
| 149 | `knowledge_version_83950d5736266499b407e88f85cbfdac` | KPIs definitions, objectives, business and financial consequences... | **COMPLETE** | Complete content, but title truncated ('KP'). |
| 150 | `knowledge_version_361c2f36489020ff6330c72a3f28411f` | KPI affected and estimated impact on KPI | **INCOMPLETE** | Truncated at 'Teleperformance'. |
| 151 | `knowledge_version_b01f67392ccfa8e59e6dd5c8defc37db` | Language preference routing | **COMPLETE** | Thin but self-contained. |
| 152 | `knowledge_version_5c5637b91fbfa9a845266f0bde67f699` | Legal data protection documentation | **COMPLETE** | Self-contained. |
| 153 | `knowledge_version_b5a282718caf442334f2af1f54d72c1d` | Legal reporting line | **COMPLETE** | Thin but self-contained. |
| 154 | `knowledge_version_f7fc5a602137ab631bd4b994f6de3ebe` | Level 1 | **COMPLETE** | Thin but self-contained. |
| 155 | `knowledge_version_898ef29383191fc42bce13488163e4e7` | Level 2 | **COMPLETE** | Thin but self-contained. |
| 156 | `knowledge_version_77eab84e306f7a5ab3ae0fb246205ee6` | Limited flexibility | **COMPLETE** | Self-contained. |
| 157 | `knowledge_version_1d9fe65e8f5db87728312fddbf46be3e` | Lock period | **COMPLETE** | Self-contained. |
| 158 | `knowledge_version_369518a038bc6259bc293e069893bb27` | Metrics | **INCOMPLETE** | Truncated at 'o'. |
| 159 | `knowledge_version_f2339335ceb3d4f63d1a8be27d86211c` | Metrics | **COMPLETE** | Complete (RTM metrics list). |
| 160 | `knowledge_version_c2010f6baa17acf8c6d50a1d3aa5edfc` | Monitoring all the channels | **INCOMPLETE** | Hollow capability statement. |
| 161 | `knowledge_version_1a4157b9370ce4dcb97f53c008756008` | Monitoring Customer Experts' status | **INCOMPLETE** | Hollow capability statement. |
| 162 | `knowledge_version_c9a5016ee41e340f06f20805437a7749` | New Hire Training. Th | **COMPLETE** | Complete - NHT definition. |
| 163 | `knowledge_version_0cf89d39a280f7bbc68090babec41e6c` | NHs generate significantly lower efficiency / it | **COMPLETE** | Self-contained. |
| 164 | `knowledge_version_6a73be4f616396e0b588c8c4971cadcc` | Objective | **INCOMPLETE** | Ends at 'for:' - gap list absent. |
| 165 | `knowledge_version_268c99a4ac85dc4ec46b7d7a15470f47` | Objective | **COMPLETE** | Self-contained. |
| 166 | `knowledge_version_6f9357b30a170edaa1595bd549b99d1a` | Office | **COMPLETE** | Thin but self-contained. |
| 167 | `knowledge_version_e1c7a9058c70c97107844d41e5cb9a2a` | Once historical performance | **COMPLETE** | Self-contained. |
| 168 | `knowledge_version_4c46f176a17abbf932d717e90478f10c` | Once historical performance | **COMPLETE** | Self-contained. |
| 169 | `knowledge_version_5d925c0ff5c9c78ccd2b60f375e75c2c` | Over-capacity | **INCOMPLETE** | Trailing 'o' - lever list absent. |
| 170 | `knowledge_version_7efb733fa818cdd2d462055d414e9ece` | Over/under scheduling | **COMPLETE** | Thin but self-contained. |
| 171 | `knowledge_version_a07399af6db55327c2efe4142e9baa62` | Point-based system | **COMPLETE** | Self-contained. |
| 172 | `knowledge_version_eb0fa853c89fa838e1fe37624f2d2f9c` | Preference-based | **COMPLETE** | Self-contained. |
| 173 | `knowledge_version_3c1a15afd60e60d22c2cee308153ea4e` | Preferred Customer Expert routing | **COMPLETE** | Thin but self-contained. |
| 174 | `knowledge_version_1bf8971cecf416c94a3d2e114a121447` | = present hours (excl. NHT) / (1 | **COMPLETE** | Thin but self-contained. |
| 175 | `knowledge_version_f62e21ce33469de76d8262140a85243e` | Price per transaction minute | **INCOMPLETE** | Worked-example value presented as a definition. |
| 176 | `knowledge_version_6923d4800e7fc282a9db15782b9bb4c7` | Pricing | **COMPLETE** | Thin but self-contained. |
| 177 | `knowledge_version_ddff0b95ef1d7317d7f51ba20540e3e1` | = production hours / (1 | **COMPLETE** | Thin but self-contained. |
| 178 | `knowledge_version_bdd577e2ee5d2b7f8b4fc2b1a1bf6e57` | Project breakdown | **COMPLETE** | Thin but self-contained. |
| 179 | `knowledge_version_a61ea3974ec63a8ca95aa3fd8fb0b789` | Project breakdown | **COMPLETE** | Thin but self-contained. |
| 180 | `knowledge_version_81f8cab254d9b6e52055875315eccc30` | Projection | **COMPLETE** | Thin but self-contained. |
| 181 | `knowledge_version_3f48a16c92ac9fb51475154596142288` | Publishing schedules | **COMPLETE** | Thin but self-contained. |
| 182 | `knowledge_version_dd54aae6de64dd99ef798d36b27de651` | Quality/training plan | **COMPLETE** | Thin but self-contained. |
| 183 | `knowledge_version_5f5ad12a2f2aee5e176ecd1a1b0202d4` | Real-time monitoring alerts | **COMPLETE** | Self-contained. |
| 184 | `knowledge_version_2bca36fb2931d7f8f07d4e3f4c92a047` | Recommended practice | **COMPLETE** | Self-contained. |
| 185 | `knowledge_version_9f22b0e03897cffd8bad2e85ecd1dea1` | Revenue calculation | **COMPLETE** | Thin but self-contained. |
| 186 | `knowledge_version_c2ac41e90533f565a5253b7b6c845aaa` | Scenario testing | **COMPLETE** | Thin but self-contained. |
| 187 | `knowledge_version_861a3ca6353826c9dca95536e5a9d616` | Scheduled callbacks | **COMPLETE** | Self-contained. |
| 188 | `knowledge_version_fe7f7f0c0457ad4958702abbede1fd27` | = scheduled hours net / (1 | **COMPLETE** | Thin but self-contained. |
| 189 | `knowledge_version_ba2c18e7f526b6e29fe032d34cfd81b9` | Scheduling fairness analys | **COMPLETE** | Thin but self-contained. |
| 190 | `knowledge_version_7c5628d7b514889e4bc0dd7a5e5e4ddb` | Scheduling tool coverage reports and/or short-term plan | **COMPLETE** | Complete; near-duplicate of 191 - disambiguate. |
| 191 | `knowledge_version_85bcac2c023811b5c98f43596d7880cc` | Scheduling tool coverage reports and/or short-term plan | **COMPLETE** | Complete; near-duplicate of 190 - disambiguate. |
| 192 | `knowledge_version_f3c708ab3360b649fbfa246e407e32aa` | Seniority or performance-based | **COMPLETE** | Thin but self-contained. |
| 193 | `knowledge_version_7def944552f8b77d39345c456c1326a7` | Simulation / historical data analysis | **COMPLETE** | Self-contained. |
| 194 | `knowledge_version_b9beae9cf09efa1bc49c9072f0892c11` | Situation | **INCOMPLETE** | Truncated table ('Past Past Current 1'). |
| 195 | `knowledge_version_86badbe60d889fae9dbdbc1ee6e5dfa8` | Situation 2 | **COMPLETE** | Self-contained. |
| 196 | `knowledge_version_d0c1cb157f680d3640ca7e6d7b48cccf` | Source | **COMPLETE** | Thin but self-contained. |
| 197 | `knowledge_version_3ee18341952717fcec3cca7480e7b2c4` | Source | **COMPLETE** | Thin but self-contained. |
| 198 | `knowledge_version_25528e5d4328f313980a713cd84a98d3` | Source | **COMPLETE** | Thin but self-contained. |
| 199 | `knowledge_version_40f6afeb2d1c501fa84a9a0cf8b6e801` | Source | **COMPLETE** | Thin but self-contained. |
| 200 | `knowledge_version_a374c6e114a71fefb4deceb40e74d890` | Source of revenue | **INCOMPLETE** | Ends at 'o'. |
| 201 | `knowledge_version_8ce20c8334c6850da87db5a103c04714` | Stages | **COMPLETE** | Thin but self-contained. |
| 202 | `knowledge_version_b2d7ef437a6ea312b74e51910e2a0d44` | Stages | **COMPLETE** | Self-contained. |
| 203 | `knowledge_version_38abeef69dec5eeb02c97ed17062ac74` | Standard requirement | **COMPLETE** | Thin but self-contained. |
| 204 | `knowledge_version_107028d70e89cb9208aff6f4d1d69d81` | Static nature | **COMPLETE** | Thin but self-contained. |
| 205 | `knowledge_version_f80fa7e5d22814665ce91646557b4f1d` | Supervisors | **COMPLETE** | Thin but self-contained. |
| 206 | `knowledge_version_e2e7c3c48e2ff6a63b34c0b74f6dc13e` | Take real-time actions when actual performance | **COMPLETE** | Thin but self-contained. |
| 207 | `knowledge_version_d186705699aa56f36cac749ee5c5be8b` | This section provides a comprehensive overview of the essential e... | **COMPLETE** | Self-contained. |
| 208 | `knowledge_version_1bbe164b53cf5a7da135b36fc72164f0` | This time, based on the trend, all the stakeholders agreed to go... | **COMPLETE** | Self-contained. |
| 209 | `knowledge_version_00c47ae6cfb09aaacac3c5f0750cb737` | This section aims to provide the essential knowledge necessary to... | **COMPLETE** | Self-contained. |
| 210 | `knowledge_version_5aa434be1e664aed15671010c35909a3` | This document also describes the WFM governance that ensures the... | **INCOMPLETE** | Truncated at '●'. |
| 211 | `knowledge_version_6b09fb4546f9bcbb1d6cefc4cf6f0d5b` | This section aims to offer a comprehensive overview of the WFM | **COMPLETE** | Self-contained. |
| 212 | `knowledge_version_cbe2e4379e30d65e80db0653e788e3f3` | This chapter lists the scheduling metrics. Objectives for each me... | **INCOMPLETE** | Truncated at 'o'. |
| 213 | `knowledge_version_aeda2f7d8e76ea9017716e97d207f6c1` | The Customer Expert | **COMPLETE** | Complete but thin - one gross-FTE movement code (G) only. |
| 214 | `knowledge_version_f6161a4c64c4a342e61c070973497e2f` | The Customer Expert | **COMPLETE** | Complete but thin - one gross-FTE movement code (F) only. |
| 215 | `knowledge_version_198a24ddd840f55e47d30af29bedfd99` | The final forecast that | **COMPLETE** | Self-contained. |
| 216 | `knowledge_version_75e5088ebe0de344091641266487343b` | The following scheduling periods are identified, and on-time schedule release KPI | **INCOMPLETE** | Truncated at 'o'. |
| 217 | `knowledge_version_c4ca1e10e02ffa7ebae0bd836729f55f` | The game plan (task assignments) | **COMPLETE** | Self-contained. |
| 218 | `knowledge_version_19a3d82dbb8d6b9c296c1e6c87448a60` | The goal | **COMPLETE** | Self-contained. |
| 219 | `knowledge_version_e9eda19dddc2f209fcf4e354bfc7e122` | The new forecast | **COMPLETE** | Thin but self-contained. |
| 220 | `knowledge_version_c7971ee0a7635c4255e065dad1d765ac` | The WFM RTA game plan | **COMPLETE** | Thin but self-contained. |
| 221 | `knowledge_version_e0b1fdae8344e2c6d796d3876a352802` | The WFM team ratio | **COMPLETE** | Self-contained. |
| 222 | `knowledge_version_78968dc19e7f0e44383f41b3d6b258bb` | Three other important elements are described in th | **INCOMPLETE** | Truncated at '●'. |
| 223 | `knowledge_version_4cd8e0f4db2f02fbf1a88c990c6c5e26` | To comply with local regulations, her legal oversight | **COMPLETE** | Thin but self-contained. |
| 224 | `knowledge_version_f6ea56c2951881cbfe486847c711bb0d` | To ensure that real-time adjustments are made if either staffing | **COMPLETE** | Thin but self-contained. |
| 225 | `knowledge_version_bd4b1747c11f530df1a441984a25267f` | Under-capacity | **INCOMPLETE** | Trailing 'o' - lever list absent. |
| 226 | `knowledge_version_8ac38486b4c36f4ca24430f8ac8f01e8` | Understand the vacation prioritization model and ensure the tools | **COMPLETE** | Thin but self-contained. |
| 227 | `knowledge_version_0f46a20390e16519993ff14b9d4388d4` | WFM RTAs should provide a list of affected Customer Experts to ensure their time | **COMPLETE** | Self-contained. |
| 228 | `knowledge_version_ddbdfed818cfae6a27c1af6dfa0ce3e8` | With the correct dimension | **COMPLETE** | Thin but self-contained. |
| 229 | `knowledge_version_fc659ad74dd1f7ed51a248c7404bcaeb` | With the requirement calculated based on the volume forecast, AHT, availability rate, inand out | **INCOMPLETE** | Sentence fragment. |
| 230 | `knowledge_version_ac1851fd7765bd65c9df26a88919a68e` | 100% remote. The employee works 100% remotely from home. The | **COMPLETE** | Complete - remote off-city (pair with 231). |
| 231 | `knowledge_version_eacc8fb93c274c6f7971b986fa7f0eee` | 100% remote. The employee works 100% remotely from home. The | **COMPLETE** | Complete - remote in-city (pair with 230). |
| 232 | `knowledge_version_5aff67cd2bac4662892778f7aed99bf0` | Mission Statement | **COMPLETE** | Self-contained. |
| 233 | `knowledge_version_85ed097f235161a9765dac5194fd3fa6` | All actual present hours are billable | **INCOMPLETE** | Billing table merged columns. |
| 234 | `knowledge_version_0934aaea2e0034328b494d74d2c84256` | Capacity Calculation (Headcount to Handled Volume Reverse Waterfall) | **COMPLETE** | Complete table - capacity waterfall. |
| 235 | `knowledge_version_d3acdc220ca730f06d2115029c0af921` | Contractual | **STUB** | Term only. |
| 236 | `knowledge_version_b6462c9bfa573eb83542a63bccab8f32` | Customer Expert headcounts (only | **INCOMPLETE** | Data fragment ('1/120 1/81'). |
| 237 | `knowledge_version_10640d0f5b28c06f2954a72504dff23f` | Handled | **INCOMPLETE** | Billing table merged columns. |
| 238 | `knowledge_version_f34093e1a37a35cb26c30923933ae105` | Handled | **COMPLETE** | Thin but self-contained. |
| 239 | `knowledge_version_7a3d7c3de1899a312431d6b59eabbc2b` | Key Agent Operational Rates (Availability, Occupancy, and Efficiency) | **COMPLETE** | Complete rate table (Availability, Occupancy, Efficiency). |
| 240 | `knowledge_version_b76e4627116b20d30b53e8e4ee3ef24f` | = planned out-office shrinkage hours / scheduled hours | **COMPLETE** | Thin but self-contained. |
| 241 | `knowledge_version_6dfb7418ea709c1bf944e73aef9bbebf` | = present hours (excl. | **COMPLETE** | Thin but self-contained. |
| 242 | `knowledge_version_86ae6fdcef60ced8f2b5f02dc3153bc3` | Refers to the ability to achieve an amount of work with the least amount | **COMPLETE** | Self-contained. |
| 243 | `knowledge_version_1df818ec124249fbabd16928d6b2d467` | Refers to the amount of work you can complete in a certain amount of | **INCOMPLETE** | Productivity definition merged with the Utilization formula (mislabeled). |
| 244 | `knowledge_version_36481d98dd18670aa1295471751ae91b` | Requirement Calculation (Volume to Gross Headcount Forward Waterfall) | **COMPLETE** | Complete table - requirement waterfall. |
| 245 | `knowledge_version_4ddec4a704f03129cae266cd95418a0d` | rooms, floors), transportation, etc. | **INCOMPLETE** | Footnote fragment. |
| 246 | `knowledge_version_253332a83370a038fc3104802c346f6a` | = scheduled hours net + | **COMPLETE** | Thin but self-contained. |
| 247 | `knowledge_version_db777192054b515376fd7e3d7d041429` | Shrinkage Category Taxonomy & Rate Definitions (In-Office, Unplanned, Planned) | **COMPLETE** | Complete shrinkage taxonomy table. |
| 248 | `knowledge_version_e90e7840854b9f12ce2dbbdf0c22b21b` | = single AHT / | **COMPLETE** | Thin but self-contained. |
| 249 | `knowledge_version_7d2d49ba8788ad66448a0e2d6531b47d` | The time between transactions | **COMPLETE** | Self-contained. |
| 250 | `knowledge_version_974237e3c2fad34e97a88f27f91e7c1a` | Production Hours Definition and Formula | **COMPLETE** | Complete - production hours formula. |
| 251 | `knowledge_version_2ec943d3cb1c5083cc706048e301dd74` | = unplanned out-office shrinkage hours / scheduled | **COMPLETE** | Thin but self-contained. |
| 252 | `knowledge_version_dcfde3249a7c0870d8c68b468ae36bdd` | WFM Director / WFM Senior Director | **STUB** | Term only. |
| 253 | `knowledge_version_beece1c49779cccedba885788ae6d7ca` | Forecasting | **COMPLETE** | Complete list of responsibilities (names only). |
| 254 | `knowledge_version_ac16dbd85a16f3b753c282b3db241b80` | Reference Document Core Terminology | **COMPLETE** | Complete chapter intro. |
| 255 | `knowledge_version_5a7b85c98a4dd913f972dcdb65847fd0` | included based on ACD setup or | **INCOMPLETE** | Table cell fragment (ring time). |
| 256 | `knowledge_version_898048f93670afd365db1fc40933664b` | Locally defined fields, allowing projects to create the breakdown in a way the client or TP ... | **COMPLETE** | Self-contained. |
| 257 | `knowledge_version_3b460e911a2f89799e6a4161fbc23bc7` | The remaining time in which the | **INCOMPLETE** | Table cell fragment (in-office shrinkage hours). |
| 258 | `knowledge_version_55128f454f81236159e8d1ad120a4ede` | The sum of the hours scheduled | **INCOMPLETE** | Two definitions merged (scheduled hours net + unplanned OOS hours). |
| 259 | `knowledge_version_09674e807bd20f949f9096f3e7c0667c` | The sum of the hours worked onSee the PPH remark below the | **INCOMPLETE** | Two definitions merged (present hours + unplanned OOS hours). |
| 260 | `knowledge_version_ebfed9c46b6e9b11a1e724f773c868de` | Forecast – calculated based on the available forecast for a recom... | **COMPLETE** | Self-contained. |
| 261 | `knowledge_version_8d2bc28258a80f1e4e5dafe951778f90` | Billable or non-billable | **COMPLETE** | Self-contained. |
| 262 | `knowledge_version_cd4a99feb10f3ba243981a6bd16634d3` | Billed to the Client by Teleperformance, for example: billed hours, and | **COMPLETE** | Thin but self-contained. |
| 263 | `knowledge_version_4d62dfbf1442d1ca50e6262a81c8d55c` | Full-time equivalent (FTE) is a unit of measure used to represent an | **COMPLETE** | Self-contained. |
| 264 | `knowledge_version_418f974a4040e39dd40eeba540bce7d1` | LOB Attributes (examples: Line of Business (like Customer Service/Care, sales, Technical | **COMPLETE** | Thin but self-contained. |
| 265 | `knowledge_version_ae96d47a52b8cccae449ee4032595007` | Paid by Teleperformance to the employees, for example: paid hours, and | **COMPLETE** | Thin but self-contained. |
| 266 | `knowledge_version_83ba0f16623be2737afd8961235d8c80` | That being said, optimizing Customer Experts’ hours also requires balancing employees’ conve... | **COMPLETE** | Self-contained. |
| 267 | `knowledge_version_1efdab18655b074f544a29e1b166019a` | The employee divides their work time between B&M and Cloud | **COMPLETE** | Self-contained. |
| 268 | `knowledge_version_ab53a7f4f11cbc55b8f0b639ab196703` | The list of WFM-related assumptions that can be found in the contract, is | **COMPLETE** | Self-contained. |
| 269 | `knowledge_version_5c9a02def7db81535f4c4a10692e4614` | FTE (Full-Time Equivalent) Definition & Standardized FTE | **COMPLETE** | Self-contained. |
| 270 | `knowledge_version_583e1b8aaffd4f6473e5896b1654f5b7` | Occupancy Definition (vs. Utilization) | **COMPLETE** | Complete - Occupancy. |
| 271 | `knowledge_version_ecbee25814d0ee7c284a181491c7d41e` | Utilization Definition (vs. Occupancy) | **COMPLETE** | Complete - Utilization. |
| 272 | `knowledge_version_06871bbe5a02280e8ef9a3e67f315674` | AHT (Average Handling Time) Definition & Concurrency | **COMPLETE** | Complete - AHT. |
| 273 | `knowledge_version_c727f9f27f177552025a5373907af9ef` | Shrinkage (In-Office, Unplanned Out-of-Office, Planned Out-of-Office) Definition & Rates | **COMPLETE** | Complete - Shrinkage. |
| 274 | `knowledge_version_2f0a3657f070518d2f8f866fe3cfcbbe` | Schedule Adherence Definition & Measurement | **COMPLETE** | Complete - Adherence. |
| 275 | `knowledge_version_f84a58f8b1eba8c47740721f845b1c1f` | Conformance Definition (vs. Adherence) | **COMPLETE** | Complete - Conformance (flagged general WFM expertise in source). |
| 276 | `knowledge_version_4fa39ec9a1914121612e618c13f40ee8` | ASA (Average Speed of Answer) Definition | **COMPLETE** | Complete - ASA (flagged general WFM expertise in source). |
| 277 | `knowledge_version_047c5eb6291204d52f7219344b7ff365` | Service Level Definition (vs. ASA and Abandonment) | **COMPLETE** | Complete - Service level. |
| 278 | `knowledge_version_48637d7e7f0de8a209fb3fc3ad8143be` | Requirement Coverage Rate Definition (Capacity / Requirement) | **COMPLETE** | Complete - Coverage rate. |
| 279 | `knowledge_version_eafe8d1f1778322dc34c86cf46efd8f4` | Workload / Traffic Intensity (Erlangs) Definition | **COMPLETE** | Complete - Workload/Erlangs. |
| 280 | `knowledge_version_6db3b1cb770d419566eebd3d615f17ad` | Availability Rate Definition | **COMPLETE** | Complete - Availability rate. |
| 281 | `knowledge_version_bd0f49429a8ae158d3af2c4899af13d4` | Financial Model: P&L Simplified Model & WFM Accountability Zone | **COMPLETE** | Complete - P&L model. |
| 282 | `knowledge_version_faaaa62890dd03d7157de9ea4a3e8e6d` | GM & EBITDA Optimization Mechanisms (4 Scenarios) | **COMPLETE** | Complete - GM mechanisms. |
| 283 | `knowledge_version_9e42994890ede732ec86567257e16e04` | Operational Efficiency Improvement (OEI) Toolkit | **COMPLETE** | Complete - OEI. |
| 284 | `knowledge_version_6009a5d5c2c9646d53f371de76af158f` | Estimating the Optimized GM & Direct Cost/PPH | **COMPLETE** | Complete - Optimized GM / Direct Cost PPH. |
| 285 | `knowledge_version_3f5262c781f980c6ab0e26b8da97a508` | Standard WFM Reports & Analysis Dashboards | **COMPLETE** | Complete - Reports set. |
| 286 | `knowledge_version_59614a8b4b452762bc7ac2a65a9235b6` | WFM Meetings Cadence & Communication Standard | **COMPLETE** | Complete - Meetings cadence. |
| 287 | `knowledge_version_26ff8d4de0a1929b6d147d467ad1787b` | WFM Governance Structure (BEST WFM 24) | **COMPLETE** | Complete - Governance. |
| 288 | `knowledge_version_47eb7e572d45b4e1b94146c85d556080` | BEST WFM Audit Grid & Audit KPIs | **COMPLETE** | Complete - Audit grid & KPIs. |

## 2. MISSING CORE DEFINITIONS

Every term below appears in the reference library (ground truth) but has **no usable approved record** in the 289-record corpus. Record numbers refer to Section 1. Status legend: ✅ covered · ◐ partial/only a fragment · ✗ missing.

### 2.1 terminology.md (Core Terminology)

| Term | In standard? | Approved record(s) | Status |
|---|---|---|---|
| Pricing (project phase) | Yes - §2.1 | 176 (rolling-period stage only, no definition of the phase) | ◐ |
| Pricing model | Yes | 055 (content complete but titled with a sentence, not the term) | ◐ |
| Contractual assumptions / SOW / MSA | Yes | 235 (STUB) · 268 (example only) | ✗ |
| Billing model | Yes | 029 (INCOMPLETE header) · 109 (fragment) | ✗ |
| Invoicing process | Yes | - | ✗ |
| Sizing | Yes | 054 ✅ | ✅ |
| Paid | Yes | 265 (thin example, no definition) | ◐ |
| Billed / Billable | Yes | 262 (thin) | ◐ |
| FTE | Yes | 269 · 263 ✅ | ✅ |
| Standardized FTE | Yes | 064 · 269 ✅ | ✅ |
| NHT | Yes | 162 ✅ | ✅ |
| Productivity | Yes | 243 (INCOMPLETE - merged with Utilization formula) | ✗ |
| Utilization | Yes | 271 ✅ | ✅ |
| Efficiency | Yes | 242 · 239 ✅ | ✅ |
| Leavers | Yes | 030 (INCOMPLETE - merged with Attrition) | ✗ |
| Attrition (monthly / annualized) | Yes | - (a fragment tail lives inside 030) | ✗ |
| Remote (off-city) | Yes | 230 ✅ | ✅ |
| Remote (in-city) | Yes | 231 ✅ | ✅ |
| Temporary remote (BCP) | Yes | 021 ✅ | ✅ |
| Hybrid | Yes | 267 ✅ | ✅ |
| B&M (Brick & Mortar) | Yes | - | ✗ |
| Agent → Customer Expert | Yes | 018 ✅ | ✅ |
| Supervisor | Yes | 205 (fragment of a scheduling note) | ✗ |
| Operations Assistant Manager (OAM) | Yes | - | ✗ |
| Operations Manager (OM) | Yes | - | ✗ |
| Subject Matter Expert (SME) | Yes | - | ✗ |
| Global Service Delivery Manager (GSDM) | Yes | 070 (INCOMPLETE fragment) | ✗ |
| WFM Analyst / Planning / Scheduling / RTA | Yes | 100 (definition of "any mix"), 068 (software admin only) | ◐ |
| WFM Software Administrator | Yes | 068 ✅ | ✅ |
| WFM Team Leader / Assistant Manager / Manager | Yes | 069 (STUB - names only) | ✗ |
| WFM Director / Senior Director / VP / SVP | Yes | 252 (STUB - names only) | ✗ |
| Globally defined fields | Yes | - (264 covers LOB attributes only) | ✗ |
| Locally defined fields | Yes | 256 ✅ | ✅ |

### 2.2 introduction-and-role.md (Introduction, Mission & Economic Role)

| Term | In standard? | Approved record(s) | Status |
|---|---|---|---|
| Mission statement | Yes - §1 | 232 ✅ | ✅ |
| Documentation purpose | Yes - §1.2 | 022 (INCOMPLETE) · 001 (partial) | ✗ |
| Responsibilities (full lifecycle) | Yes - §1.3 | 253 (list only) · 023 (INCOMPLETE) | ◐ |
| AI/RPA tier: Standard requirement | Yes | 203 ✅ | ✅ |
| AI/RPA tier: Recommended practice | Yes | 184 ✅ | ✅ |
| AI/RPA tier: Future evolution | Yes | - | ✗ |
| WFM role in the economic model | Yes - §1.4 | 071 ✅ | ✅ |
| Profitability mechanism per responsibility | Yes | 008 · 013 · 282 (GM mechanisms only) | ◐ |
| WFM organization layers (steering team, community, POCs) | Yes - §1.5 | 024 · 025 · 026 · 027 (all partial/INCOMPLETE) | ◐ |

### 2.3 hourly-breakdown-model.md (the master hours chain)

| Term | In standard? | Approved record(s) | Status |
|---|---|---|---|
| Offered volume | Yes - row A | - | ✗ |
| Abandoned transactions | Yes - row B | 047 (INCOMPLETE - column merge) | ✗ |
| Handled volume | Yes - row C | 060 (INCOMPLETE - merged with AHT) | ✗ |
| Single AHT | Yes - row D | 042 (INCOMPLETE) · 272 (AHT) | ◐ |
| Concurrency rate | Yes - row E | 003 ✅ | ✅ |
| AHT | Yes - row F | 272 ✅ | ✅ |
| Transaction hours | Yes - row G | - (250 defines Production Hours only) | ✗ |
| Available hours / occupancy hours | Yes - row H | 249 ✅ | ✅ |
| Production hours | Yes - row I | 250 ✅ | ✅ |
| In-office shrinkage hours | Yes - row J | 039 (STUB) | ✗ |
| Present hours (excl. NHT) | Yes - row K | 259 (INCOMPLETE) | ✗ |
| Unplanned out-of-office shrinkage hours | Yes - row L | 063 (STUB) | ✗ |
| Scheduled hours net | Yes - row M | 049 (STUB) · 258 (INCOMPLETE) | ✗ |
| Planned out-of-office shrinkage hours | Yes - row N | 046 (STUB) | ✗ |
| Scheduled hours gross | Yes - row O | 048 (STUB) · 056 (INCOMPLETE) | ✗ |
| Paid vs unpaid dimension | Yes | 019 (INCOMPLETE) | ✗ |
| Billable vs non-billable dimension | Yes | 261 · 262 (thin) | ◐ |
| Forecasted / required / planned / scheduled / actual dimension | Yes | 037 (INCOMPLETE) · 260 (forecast layer ✅) | ◐ |
| Qualified FTE names (Transaction/Production/Present/Scheduled FTEs) | Yes | 269 ✅ · 134 (INCOMPLETE) | ✅ |
| PPH (Paid Production Hours) | Yes | 020 ✅ | ✅ |
| Paid Hours (PH) | Yes | - (134 truncated before it) | ✗ |
| Handled volume rate | Yes - rates table A | - | ✗ |
| Abandon rate | Yes - rates table B | - | ✗ |
| Availability rate | Yes - rates table C | 280 ✅ | ✅ |
| Occupancy | Yes - rates table D | 270 · 239 ✅ | ✅ |
| In-office shrinkage rate | Yes - rates table E | 247 · 273 ✅ | ✅ |
| Unplanned OOS rate | Yes - rates table F | 247 · 251 ✅ | ✅ |
| Planned OOS rate | Yes - rates table G | 240 · 247 ✅ | ✅ |
| Efficiency | Yes - rates table H | 242 · 239 ✅ | ✅ |
| Reverse chain (production/present/net/gross from transaction hours) | Yes | 177 · 174 · 188 · 280 ✅ | ✅ |
| In-office shrinkage categories (8) | Yes - §2.2.4 | 247 · 273 ✅ (050/051 thin) | ✅ |
| Unplanned out-office categories (6) | Yes - §2.2.4 | 247 · 273 ✅ | ✅ |
| Planned out-office categories (2) | Yes - §2.2.4 | 247 · 273 ✅ | ✅ |

### 2.4 billing-models.md

| Term | In standard? | Approved record(s) | Status |
|---|---|---|---|
| Billing model - why it gates every calculation | Yes - §2.3 | - | ✗ |
| A. Per Transaction | Yes | 000 (INCOMPLETE) · 092 (INCOMPLETE) | ✗ |
| B. Per Transaction Hour / minute | Yes | 091 (INCOMPLETE) | ✗ |
| C. Per Production Hour / minute | Yes | - | ✗ |
| D. Per Present Hour | Yes | 233 (INCOMPLETE fragment) | ✗ |
| E. Per Employed FTE | Yes | 044 (STUB) | ✗ |
| F. Per Sale | Yes | 006 (INCOMPLETE) | ✗ |
| G. Per Amount Collected | Yes | - | ✗ |
| H. Per Workstation | Yes | - | ✗ |
| I. Per Project | Yes | - | ✗ |
| J. Per Portfolio | Yes | - | ✗ |
| K. Blended | Yes | - | ✗ |
| Which assumptions move **revenue** (matrix) | Yes | - | ✗ |
| Which assumptions move **cost** (matrix) | Yes | - (237 is a fragment) | ✗ |
| AHT cap | Yes | 095 (INCOMPLETE - example constant) | ◐ |

### 2.5 financial-model.md

| Term | In standard? | Approved record(s) | Status |
|---|---|---|---|
| P&L simplified model (revenue → after-tax) | Yes - §2.4 | 281 ✅ | ✅ |
| Gross Margin (WFM accountability zone) | Yes | 281 ✅ | ✅ |
| Direct cost categories (7 employee groups) | Yes | 281 ✅ | ✅ |
| SG&A / EBITDA / EBIT / EBT | Yes | 281 ✅ | ✅ |
| Four GM/EBITDA optimization mechanisms | Yes | 282 · 008 · 013 ✅ | ✅ |

### 2.6 operational-efficiency.md

| Term | In standard? | Approved record(s) | Status |
|---|---|---|---|
| OEI toolkit and purpose | Yes - §2.5 | 283 ✅ | ✅ |
| Revenue/hour and Cost/hour (hourly-breakdown economics) | Yes | - | ✗ |
| OEI gap decomposition vs Pricing/Commitment/Reforecast | Yes | - | ✗ |

### 2.7 forecasting.md

| Term | In standard? | Approved record(s) | Status |
|---|---|---|---|
| Forecasting definition & purpose | Yes - §3.1 | - | ✗ |
| Six forecasted assumptions | Yes | - | ✗ |
| Forecast types: long-term, guidance, locked, internally agreed, advisory | Yes | 215 (internally agreed only) | ◐ |
| FCA (forecast accuracy) | Yes - worked example + audit KPI | 107 (context-free statement) · 288 (formula inside audit KPI) | ✗ |
| Forecast accuracy / bias correction factor | Yes | - | ✗ |
| Finance calendar (budget, quarterly re-forecast) | Yes | - | ✗ |
| Situations A / B / C (Client forecast completeness) | Yes | - | ✗ |
| Granularity checklist and interval reconciliation | Yes | 141 (INCOMPLETE) | ✗ |
| Moving-average methodology (7 steps) | Yes | - | ✗ |
| Event / anomaly normalization | Yes | - | ✗ |
| Allocation percentages (YoY, month, week, day, interval) | Yes | - | ✗ |
| AHT learning curve and cohort matrix | Yes | 082 (STUB) | ✗ |
| Erlang C | Yes | 127 ✅ | ✅ |
| Simulation / historical data analysis | Yes | 193 ✅ | ✅ |
| In-office shrinkage forecasting | Yes | - | ✗ |
| Out-office shrinkage forecasting | Yes | - | ✗ |
| Leavers forecasting | Yes | 078 (INCOMPLETE) | ✗ |
| WAPE / MAPE | **No - not in the reference library** | - | GENERAL-WFM-EXPERTISE |

### 2.8 capacity-planning.md

| Term | In standard? | Approved record(s) | Status |
|---|---|---|---|
| Capacity planning definition & purpose | Yes - §3.2 | - | ✗ |
| Requirement coverage rate | Yes | 278 ✅ | ✅ |
| Requirement waterfall A→G | Yes | 244 ✅ | ✅ |
| Capacity waterfall A→G | Yes | 234 ✅ | ✅ |
| Contractual threshold | Yes | - | ✗ |
| Headcount → FTE conversion | Yes | 269 ✅ | ✅ |
| Gross FTE movement codes A-H | Yes | 213 (G only) · 214 (F only) | ◐ |
| Recruitment plan | Yes | - | ✗ |
| Forecast / Actuals / Projection layers | Yes | 260 · 094 · 180 ✅ | ✅ |
| Under-capacity decision levers | Yes | 225 (INCOMPLETE) | ✗ |
| Over-capacity decision levers | Yes | 169 (INCOMPLETE) | ✗ |
| Company resources | Yes | 114 · 115 ✅ | ✅ |
| Support-role headcount ratios | Yes | 221 ✅ · 205 (fragment) | ◐ |
| Multi-skilled FTE allocation across capacity files | Yes | 140 ✅ | ✅ |

### 2.9 scheduling.md

| Term | In standard? | Approved record(s) | Status |
|---|---|---|---|
| Scheduling definition & purpose | Yes - §3.3 | 084 (INCOMPLETE) | ✗ |
| Responsibility checklist | Yes | - | ✗ |
| Work availability | Yes | - | ✗ |
| Work preference | Yes | - | ✗ |
| Publish period | Yes | 181 ✅ | ✅ |
| Lock period | Yes | 157 ✅ | ✅ |
| Preference-based method | Yes | 172 ✅ | ✅ |
| Rotating method | Yes | - | ✗ |
| Fixed method | Yes | 131 ✅ | ✅ |
| Shift bidding | Yes | - | ✗ |
| Scheduling efficiency | Yes | 212 (INCOMPLETE) | ✗ |
| Scheduling over/under | Yes | 170 (thin) | ◐ |
| Availability/preference fulfilment rate | Yes | - | ✗ |
| Change/swap request approval rate | Yes | 128 (partial) | ◐ |
| Weekly schedule changes rate | Yes | - | ✗ |
| Average shift variance on consecutive days | Yes | - | ✗ |
| HOOPS | Yes | - | ✗ |
| 15-minute scheduling interval rule | Yes | - | ✗ |
| New-hire scheduling rules | Yes | 146 (INCOMPLETE) · 163 ✅ | ◐ |
| Supervisor / RTA scheduling | Yes | 205 · 217 (partial) | ◐ |
| Nesting period | Yes | - (only mentioned inside 146/182) | ✗ |

### 2.10 real-time-management.md

| Term | In standard? | Approved record(s) | Status |
|---|---|---|---|
| RTM definition & purpose | Yes - §3.4 | 016 · 165 (partial) | ◐ |
| RTM responsibility checklist | Yes | - | ✗ |
| RTM rolling periods | Yes | 009 ✅ | ✅ |
| RTM setup checklist | Yes | 135 (INCOMPLETE) | ✗ |
| Communication scheme / five message routes | Yes | 135 (INCOMPLETE) | ✗ |
| Action matrix White/Green/Amber/Red | Yes | - | ✗ |
| Service level | Yes | 277 ✅ | ✅ |
| ASA | Yes | 276 ✅ (flagged general WFM expertise) | ✅ |
| Abandonment rate | Yes | - (only named inside 277) | ✗ |
| VTO (voluntary time off) | Yes | - | ✗ |
| Overtime (OT) | Yes | - | ✗ |
| Backlog | Yes | - | ✗ |
| Outage management / outage tracker | Yes | 227 (partial) | ◐ |
| Game plan / RTA POC / Supervisor on duty | Yes | 217 · 220 ✅ | ✅ |

### 2.11 routing-queues-skills.md

| Term | In standard? | Approved record(s) | Status |
|---|---|---|---|
| Routing definition & purpose | Yes - §3.5 | 086 (INCOMPLETE) | ✗ |
| Blended vs multi-skilled (switching cost) | Yes | - | ✗ |
| Intelligent queue prioritization | Yes | 144 ✅ | ✅ |
| Customer value-based routing | Yes | - | ✗ |
| Issue severity-based routing | Yes | 145 ✅ | ✅ |
| Customer history routing | Yes | 122 ✅ | ✅ |
| Preferred-agent routing | Yes | 173 ✅ | ✅ |
| Geographical routing | Yes | 137 ✅ | ✅ |
| Language preference routing | Yes | 151 ✅ | ✅ |
| Scheduled callbacks | Yes | 187 ✅ | ✅ |
| Skill categorization | Yes | - | ✗ |
| Queue/skill linkage review | Yes | 125 ✅ | ✅ |

### 2.12 vacation-planning.md

| Term | In standard? | Approved record(s) | Status |
|---|---|---|---|
| Vacation planning definition & purpose | Yes - §3.6 | 087 (INCOMPLETE) | ✗ |
| Accrual rules | Yes | - | ✗ |
| Slots calculated from capacity plan | Yes | 101 ✅ | ✅ |
| First come, first served | Yes | - | ✗ |
| Seniority/performance-based | Yes | 192 ✅ | ✅ |
| Rotational system | Yes | - | ✗ |
| Complete randomization | Yes | 118 ✅ | ✅ |
| Point-based system | Yes | 171 ✅ | ✅ |
| Rolling periods | Yes | 111 ✅ | ✅ |
| Future new hires vacation forecast | Yes | 080 (INCOMPLETE) | ✗ |
| Cost/mechanism of unused vacation | Yes | - | ✗ |

### 2.13 optimized-gm.md

| Term | In standard? | Approved record(s) | Status |
|---|---|---|---|
| Optimized-GM estimation process | Yes - §3.7 | 284 ✅ | ✅ |
| Direct Cost / PPH | Yes | 284 ✅ · 020 | ✅ |
| Stage comparison (pricing → actuals) | Yes | 116 · 201 · 202 · 176 · 130 ✅ | ✅ |
| Optimization actions by stage | Yes | - | ✗ |
| 30-second AHT worked example | Yes | 195 (partial - the "Situation 2" setup only) | ◐ |

### 2.14 reports-and-analysis.md

| Term | In standard? | Approved record(s) | Status |
|---|---|---|---|
| Six standard dashboards | Yes - §4.1 | 285 ✅ | ✅ |
| Dashboard stages | Yes | 201 · 202 ✅ | ✅ |
| Adherence dashboard specifications | Yes | 014 ✅ | ✅ |
| Schedules convenience metrics | Yes | 189 · 128 (partial) | ◐ |
| WFM Gaps Monitoring KPI formulas | Yes | - (only 278 covers one of them) | ✗ |
| Bill-to-Pay (B2P) | Yes | - (named inside 285) | ✗ |
| KPI target/variance discipline | Yes | - | ✗ |

### 2.15 wfm-team-structure.md

| Term | In standard? | Approved record(s) | Status |
|---|---|---|---|
| Staffing ratios (analysts, RTA, management) | Yes - §4.2 | 221 ✅ · 236 (fragment) | ◐ |
| Reporting lines: functional / solid / legal | Yes | 153 (legal ✅) · 223 (legal example) | ◐ |
| RACI | Yes | - | ✗ |
| Game Plan | Yes | 217 ✅ | ✅ |
| Learning plan | Yes | 123 ✅ | ✅ |
| Competency matrix (pre-requisite vs trainable) | Yes | - | ✗ |
| Organizational scope considerations | Yes | 011 (geographic only) | ◐ |

### 2.16 meetings-cadence.md

| Term | In standard? | Approved record(s) | Status |
|---|---|---|---|
| Four core WFM meeting cadences | Yes - §4.3 | 286 ✅ | ✅ |
| Forecast review topics | Yes | 108 · 117 · 142 · 219 (partial) | ◐ |
| Capacity planning review topics | Yes | 116 · 099 · 225 (partial) | ◐ |
| Schedules review topics | Yes | 167 · 168 · 190 · 191 (partial) | ◐ |
| RTM routine topics | Yes | 009 · 098 ✅ | ✅ |
| Mandatory participants per meeting | Yes | - | ✗ |

### 2.17 governance-diagram.md

| Term | In standard? | Approved record(s) | Status |
|---|---|---|---|
| Monthly Operations Performance Review | Yes - §4.4 | 165 ✅ | ✅ |
| Financial Projections Review | Yes - §4.4 | 164 (INCOMPLETE) | ✗ |

### 2.18 audit.md

| Term | In standard? | Approved record(s) | Status |
|---|---|---|---|
| Audit grid structure (11 items, 50 sub-items) | Yes - §5 | 288 ✅ | ✅ |
| Audit KPIs (8) | Yes | 288 ✅ | ✅ |
| The 50 sub-item wording | Yes (embedded graphics in source) | - | ✗ |

### 2.19 Terms named in the brief that are absent from the reference library

These cannot be grounded from the standard. If the corpus needs them they must be authored by a WFM expert and explicitly labeled **GENERAL-WFM-EXPERTISE**, never presented as standard-derived:

| Term | Status |
|---|---|
| Short abandon | GENERAL-WFM-EXPERTISE - not in the reference library |
| WAPE | GENERAL-WFM-EXPERTISE - not in the reference library |
| MAPE | GENERAL-WFM-EXPERTISE - not in the reference library |
| Net staffing | GENERAL-WFM-EXPERTISE - not in the reference library |
| O2F / H2F | GENERAL-WFM-EXPERTISE - not in the reference library |
| Conformance | Covered by record 275, already flagged as general expertise in the source |
| ASA | Covered by record 276, already flagged as general expertise in the source |

## 3. INCOMPLETE RECORDS TO PARAPHRASE

All 100 records classified INCOMPLETE (81) or STUB (19), in record order. Each entry gives the defect, the corrected term, a proposed self-contained replacement grounded in the reference library, the formula/unit where applicable, and the reference file/section. Nothing below is invented: where the reference does not define the term it is marked **GENERAL-WFM-EXPERTISE**. Proposed text is written in the corpus's definition voice and can be pasted into `normalized_content`.

### 3.1 Hours chain, shrinkage and FTE (hourly-breakdown-model.md)

**000 · Minimum Guarantee Billing & Non-Handled Transactions** · `knowledge_version_b0fbd28f960d81fe99875b6a9b5e3b5f`
- Defect: billing table cell fragment; two bullets, no billing-model label.
- Corrected terms: Minimum guarantee; Case.
- Proposed: "Minimum guarantee (per-transaction billing): a contractual clause under which a minimum quantity of transactions is billable even if that quantity was not actually handled. In per-transaction billing, handled billable transactions are normally what is billed - all of them, a portion, or a capped portion - and the minimum guarantee is the exception that protects the provider when volume falls short. A transaction can also be defined as a 'case': a group of multiple transactions related to the same initial customer request, so a contract may count cases rather than individual contacts."
- Formula/unit: billable quantity = max(handled billable transactions, contractual minimum); unit = transactions (or cases).
- Source: billing-models.md §2.3, Billing Model Catalog row A.

**037 · Forecasted / required / planned / scheduled / actual** · `knowledge_version_f01c62199988e29d9058f1a3081d4c7e`
- Defect: bare dimension list, no definitions.
- Corrected term: Planning-stage dimensions of an hour-type.
- Proposed: "Every hour-type in the hourly breakdown chain can carry a planning-stage qualifier: forecasted (e.g. the Client forecast expressed in hours), required (the figure in the capacity plan requirement), planned (the figure in the capacity plan capacity), scheduled (the figure in the scheduling tool), and actual (realized). Two further dimensions can qualify any level: paid vs unpaid, and billable vs non-billable. Always state the qualifier - the same hour-type at two stages is not the same number."
- Formula/unit: n/a (qualifier taxonomy).
- Source: hourly-breakdown-model.md, "Dimensions that can qualify any level of this chain"; capacity-planning.md.

**047 · Abandoned transactions** · `knowledge_version_dd2e5c1f20c9f43b0e0524d648f8184e`
- Defect: two-column merge - the definition and the "interaction with an Agent or system" clause are interleaved.
- Corrected term: Abandoned transactions.
- Proposed: "Abandoned transactions: transactions that ended before any interaction with a Customer Expert or a system. The total is the sum of abandoned transactions, possibly split into sub-groups (e.g. abandoned during the IVR vs after it). Handled volume = offered volume − abandoned transactions."
- Formula/unit: abandoned = offered − handled; unit = transactions.
- Source: hourly-breakdown-model.md, row B.

**056 · Scheduled hours gross** · `knowledge_version_8583583d4bab4a3d322556ed919a944e`
- Defect: garbled - "See the PH remark" inline; the formula is missing.
- Corrected term: Scheduled hours gross.
- Proposed: "Scheduled hours gross = scheduled hours net + planned out-of-office shrinkage hours. It is the sum of all hours scheduled, working or absent, and the top of the hourly breakdown chain. Planned out-of-office shrinkage rate = planned out-of-office shrinkage hours / scheduled hours gross."
- Formula/unit: hours; rate in %.
- Source: hourly-breakdown-model.md, row O and rates table G.

**057 · Unplanned vacation hours** · `knowledge_version_dfc3f9fcd321294296878553dc2c6526`
- Defect: truncated at "published"; "hours" and category missing.
- Corrected term: Unplanned vacation hours.
- Proposed: "Unplanned vacation hours: the sum of approved vacation hours where the approval happened after schedules were published. They belong to unplanned out-of-office shrinkage, whose rate is unplanned out-of-office shrinkage hours / scheduled hours net. The same absence type can be planned or unplanned depending only on approval timing relative to schedule publication."
- Formula/unit: hours; rate in %.
- Source: hourly-breakdown-model.md §2.2.4 (unplanned out-of-office category 6).

**058 · Planned vacation hours** · `knowledge_version_86fbd62bfbe1ef422ceb5b084c139d50`
- Defect: truncated at "published"; "hours" and category missing.
- Corrected term: Planned vacation hours.
- Proposed: "Planned vacation hours: the sum of approved vacation hours where the approval happened before schedules were published. They belong to planned out-of-office shrinkage, whose rate is planned out-of-office shrinkage hours / scheduled hours gross."
- Formula/unit: hours; rate in %.
- Source: hourly-breakdown-model.md §2.2.4 (planned out-of-office category 1).

**060 · Handled volume and AHT (merged)** · `knowledge_version_a6fa91b17c4dd227054df71d88fc2f6b`
- Defect: two adjacent table columns merged - handled volume and single AHT.
- Corrected terms: Handled volume; Single AHT.
- Proposed: "Handled volume = offered volume − abandoned transactions: transactions answered by a Customer Expert or a system. Single AHT = average handling time of a single transaction: talk time + hold time + ACW time (auto + manual). For chats, single AHT is the AHT of one transaction and excludes concurrency; for inbound, ring time is excluded by default (it may be included per ACD setup or Client request - if so, remove it from other statuses to avoid double counting)."
- Formula/unit: handled = offered − abandoned (transactions); AHT in seconds or minutes.
- Source: hourly-breakdown-model.md, rows C-D.

**134 · FTE naming + PPH / Paid Hours** · `knowledge_version_b61b6c777320b893ee4f2862d9b0d32e`
- Defect: truncated at "●" - the PPH and Paid Hours note is cut off.
- Corrected terms: Qualified FTE names; PPH; Paid Hours (PH).
- Proposed: "FTE can be calculated at every level of the hourly breakdown chain, so always use the full qualified name - Transaction FTEs, Production FTEs, Present FTEs, Scheduled FTEs Net, Scheduled FTEs Gross - to avoid confusion in cross-team conversations. Two further notions exist, mainly used in Finance: Paid Production Hours (PPH), which is actually the paid portion of Present Hours (excl. NHT) despite the misleading name (a better name would be 'Paid Present Hours (excl. NHT)'), and Paid Hours (PH), the paid portion of Scheduled Hours Gross."
- Formula/unit: FTE (headcount-equivalent); PPH and PH in hours.
- Source: hourly-breakdown-model.md, FTE naming discipline + PPH/Paid Hours note.

**194 · Situation (Forecast/Actuals/Projection worked example)** · `knowledge_version_b9beae9cf09efa1bc49c9072f0892c11`
- Defect: truncated worked example ending in a table header "Past Past Current 1".
- Corrected term: Forecast / Actuals / Projection (capacity planning).
- Proposed: "Situation (worked example): one week later, five Customer Experts confirm they will leave in week 3, where the forecast was 3. Because week 3 is already locked, the Forecast line stays at 3, the Actuals line is updated to 5, and the Projection - the value actually driving the coverage-rate calculation - becomes 5. Rule: never overwrite a locked Forecast cell; route new intelligence through Actuals → Projection so the accuracy trail stays honest."
- Formula/unit: FTE; coverage rate = capacity / requirement.
- Source: capacity-planning.md, "Three Data Layers" worked example.

**255 · Ring time** · `knowledge_version_ac16dbd85a16f3b753c282b3db241b80`
- Defect: table cell fragment.
- Corrected term: Ring time in AHT.
- Proposed: "Ring time is excluded from AHT by default. It may be included based on ACD setup or Client request, and if it is included it must be removed from other statuses to avoid double counting. Unit: seconds (or minutes), consistent with the AHT unit."
- Source: hourly-breakdown-model.md, row D remarks.

**257 · In-office shrinkage hours** · `knowledge_version_3b460e911a2f89799e6a4161fbc23bc7`
- Defect: table cell fragment (merged with the next sub-chapter remark).
- Corrected term: In-office shrinkage hours.
- Proposed: "In-office shrinkage hours: the remaining time in which the Customer Expert is present but not handling transactions and not available for handling them - breaks, meetings, coaching, production training, technical issues, administrative tasks and lost time. In-office shrinkage rate = in-office shrinkage hours / present hours (excl. NHT)."
- Formula/unit: hours; rate in %.
- Source: hourly-breakdown-model.md, row J and rates table E.

**258 · Scheduled hours net** · `knowledge_version_55128f454f81236159e8d1ad120a4ede`
- Defect: two definitions merged (scheduled hours net + unplanned out-of-office hours).
- Corrected terms: Scheduled hours net; Unplanned out-of-office shrinkage hours.
- Proposed: "Scheduled hours net = present hours (excl. NHT) + unplanned out-of-office shrinkage hours: the hours scheduled including the buffer for unplanned out-of-office shrinkage. Separately, unplanned out-of-office shrinkage hours are the time missed from scheduled hours net that was not known before schedules were published."
- Formula/unit: hours.
- Source: hourly-breakdown-model.md, rows L-M.

**259 · Present hours** · `knowledge_version_09674e807bd20f949f9096f3e7c0667c`
- Defect: two definitions merged (present hours + unplanned OOS hours).
- Corrected terms: Present hours (excl. NHT); Unplanned out-of-office shrinkage hours.
- Proposed: "Present hours (excl. NHT) = production hours + in-office shrinkage hours: hours worked on site or at home, excluding new-hire training. Unplanned out-of-office shrinkage hours are the time missed from scheduled hours net that was not known before schedules were published."
- Formula/unit: hours.
- Source: hourly-breakdown-model.md, rows K-L.

**039 · In-office shrinkage hours (STUB)** · `knowledge_version_469357b8a04e0f2910edf6d2b2b70001`
- Defect: term name only.
- Proposed: same definition as 257 above ("In-office shrinkage hours: ... In-office shrinkage rate = in-office shrinkage hours / present hours (excl. NHT).")
- Formula/unit: hours; rate in %.
- Source: hourly-breakdown-model.md, row J.

**045 · Planned out-of-office shrinkage (STUB)** · `knowledge_version_a167894145861131aa51dae64e6fc5bd`
- Defect: term name only.
- Corrected term: Planned out-of-office shrinkage.
- Proposed: "Planned out-of-office shrinkage: time missed from scheduled hours gross that was known before schedules were published - planned vacation and other planned time off (planned unpaid time off, planned medical leave, etc.). Planned out-of-office shrinkage rate = planned out-of-office shrinkage hours / scheduled hours gross."
- Formula/unit: hours; rate in %.
- Source: hourly-breakdown-model.md §2.2.4, rates table G.

**046 · Planned out-of-office shrinkage hours (STUB)** · `knowledge_version_315e2a587c02ba9037833e2f878000a0`
- Defect: term name only.
- Proposed: "Planned out-of-office shrinkage hours: hours of planned vacation plus other planned time off (planned unpaid time off, planned medical leave...). Unit: hours. They sit between scheduled hours net and scheduled hours gross: scheduled hours gross = scheduled hours net + planned out-of-office shrinkage hours."
- Source: hourly-breakdown-model.md, row N.

**048 · Scheduled hours gross (STUB)** · `knowledge_version_960525589a624604df8c3ed1338e208c`
- Defect: term name only.
- Proposed: "Scheduled hours gross = scheduled hours net + planned out-of-office shrinkage hours: all hours scheduled, working or absent. It is the top of the hourly breakdown chain, the denominator of the planned out-of-office shrinkage rate, and the base of the standardized FTE (sum of scheduled hours gross / 40 weekly, / 173 monthly, / 2,080 yearly)."
- Formula/unit: hours.
- Source: hourly-breakdown-model.md, row O; terminology.md (standardized FTE).

**049 · Scheduled hours net (STUB)** · `knowledge_version_45540fcc59c8e1ac45bf36dd0dbdfb2c`
- Defect: term name only.
- Proposed: "Scheduled hours net = present hours (excl. NHT) + unplanned out-of-office shrinkage hours: hours scheduled including the buffer for unplanned out-of-office shrinkage. It is the denominator of the unplanned out-of-office shrinkage rate."
- Formula/unit: hours.
- Source: hourly-breakdown-model.md, row M.

**061 · Unplanned out-of-office shrinkage (STUB)** · `knowledge_version_b93c5b1252a37890565e72836846a361`
- Defect: term name only.
- Proposed: "Unplanned out-of-office shrinkage: time missed from scheduled hours net that was not known before schedules were published - sickness, no call no show, lateness and early leavers, lost leavers hours, unplanned personal leave, unplanned vacation. Rate = unplanned out-of-office shrinkage hours / scheduled hours net."
- Formula/unit: hours; rate in %.
- Source: hourly-breakdown-model.md §2.2.4, rates table F.

**062 · Unplanned out-of-office shrinkage rate (STUB)** · `knowledge_version_f9e5e5efd9ad107e671d06449c4d7918`
- Defect: term name only.
- Proposed: "Unplanned out-of-office shrinkage rate = unplanned out-of-office shrinkage hours / scheduled hours net. It is the rung used to solve from present hours up to scheduled hours net: scheduled hours net = present hours (excl. NHT) / (1 − unplanned out-of-office shrinkage rate)."
- Formula/unit: %.
- Source: hourly-breakdown-model.md, rates table F and alternative formulas.

**063 · Unplanned out-of-office shrinkage hours (STUB)** · `knowledge_version_5be29bbbbf15397a6f29fe627c5ef480`
- Defect: term name only.
- Proposed: "Unplanned out-of-office shrinkage hours: time missed from scheduled hours net that was not known before schedules were published (sickness, no call no show, lateness and early leavers, lost leavers hours, unplanned personal leave, unplanned vacation). Unit: hours."
- Source: hourly-breakdown-model.md, row L.

**028 · In-office and Out-office Shrinkage Categories** · `knowledge_version_7c0a374a20ea1ab31f6e2598250d2e66`
- Defect: intro sentence promises the standardized categories, which are absent.
- Corrected term: Shrinkage categories.
- Proposed: "In-office and out-of-office shrinkage statuses should be kept to a minimum but grouped consistently across the whole company into standardized categories. In-office shrinkage: break (paid), break (personal time), meeting, coaching, production training, technical issue, administrative task, lost time. Unplanned out-of-office shrinkage: sickness, no call no show, lateness and early leavers, lost leavers hours, unplanned personal leave, unplanned vacation. Planned out-of-office shrinkage: planned vacation, other planned time off. The planned/unplanned split depends on timing relative to schedule publication."
- Formula/unit: rates - in-office / present hours (excl. NHT); unplanned / scheduled hours net; planned / scheduled hours gross.
- Source: hourly-breakdown-model.md §2.2.4.

### 3.2 Billing and financial model (billing-models.md, financial-model.md)

**006 · Per Sale Billing Model & Approved Sale Qualification** · `knowledge_version_75cbc4cb6fd844a09396d99eb866cba2`
- Defect: Per Sale table cell fragment - model name missing.
- Corrected term: Per Sale billing.
- Proposed: "Per Sale billing: revenue = number of billable sales × price per sale. All transactions where a sale was conducted are billable, but only approved sales count, and multiple sales per contact are possible. Collections are billable when paid 'per the promise' (the amount the customer promised to pay)."
- Formula/unit: billable amount = approved billable sales × price per sale; unit = currency.
- Source: billing-models.md §2.3, row F.

**091 · Per Transaction Hour billing** · `knowledge_version_2e1abb1c43f998360aa498ecd751c700`
- Defect: billing table cell fragment.
- Corrected term: Per Transaction Hour (or minute) billing.
- Proposed: "Per Transaction Hour (or minute) billing: revenue = billable transaction hours × price per transaction hour. Components are handled transactions and AHT (talk + hold + ACW, auto + manual). Sub-types: all actual transaction hours billable; a portion non-billable or capped; non-billable because AHT is capped; or billable hours computed with a fixed AHT regardless of actual AHT."
- Formula/unit: billable transaction hours × price; unit = currency.
- Source: billing-models.md §2.3, row B.

**092 · Per Transaction billing (handled)** · `knowledge_version_aea7c94fe6ffa0c841886f2eff17e352`
- Defect: billing table cell fragment.
- Corrected term: Per Transaction billing.
- Proposed: "Per Transaction billing: billable quantity = handled billable transactions. A portion of handled transactions may be non-billable or capped, and a minimum-guarantee quantity may be billable even if it was not handled."
- Formula/unit: handled billable transactions × price per transaction; unit = currency.
- Source: billing-models.md §2.3, row A.

**095 · AHT cap** · `knowledge_version_b1893f10d73281e4434952d59bb12c2a`
- Defect: worked-example constant presented as a standard.
- Corrected term: AHT cap (contractual).
- Proposed: "AHT cap: a contractual ceiling on the AHT that is billable. In the standard's worked example (per transaction minute, phone only, $1 per minute) the cap is 300 seconds: handling time above the cap is cost without revenue, so every second past it erodes margin. The cap value is contract-specific - 300 seconds is the example, not a universal standard."
- Formula/unit: seconds (or minutes); billable transaction hours = handled volume × min(actual AHT, cap).
- Source: billing-models.md, worked example "AHT cap risk under a per-transaction-minute model".

**109 · Billing model (worked example)** · `knowledge_version_ddf13b15f05a627302b569aaa709bd7f`
- Defect: worked-example value presented as a definition.
- Corrected term: Billing model - worked example configuration.
- Proposed: "Billing model (worked example): per transaction minute, phone only, $1 per transaction minute, AHT cap 300 seconds. Revenue = billable transaction minutes × price per transaction minute. This is an example configuration used to illustrate cap risk - it is not a standard billing model."
- Formula/unit: $/transaction minute.
- Source: billing-models.md, worked example.

**113 · Channel (worked example)** · `knowledge_version_1c957cd54119f9213fa80498ee263999`
- Defect: worked-example value presented as a definition.
- Corrected term: Channel.
- Proposed: "Channel: the interaction medium (phone, chat, email...). It is one of the globally defined breakdown fields used to dimension forecasts, capacity plans and reports, alongside Line of Business, Shore and Site. In the billing worked example the configuration is phone only."
- Source: terminology.md, Project Breakdown Model; billing-models.md worked example.

**175 · Price per transaction minute (worked example)** · `knowledge_version_f62e21ce33469de76d8262140a85243e`
- Defect: worked-example value presented as a definition.
- Corrected term: Price per transaction minute.
- Proposed: "Price per transaction minute (worked example): $1 per transaction minute. It is the unit price applied in the per-transaction-minute model: revenue = billable transaction minutes × price per transaction minute."
- Formula/unit: $/minute.
- Source: billing-models.md, worked example.

**233 · Per Present Hour billing** · `knowledge_version_85ed097f235161a9765dac5194fd3fa6`
- Defect: billing table merged columns.
- Corrected term: Per Present Hour billing.
- Proposed: "Per Present Hour billing: all actual present hours are billable, or a portion is non-billable/capped. In-office shrinkage hours (breaks, internal training) are not included in billable hours. Components: handled transactions, AHT, available hours, in-office shrinkage."
- Formula/unit: billable present hours × price per present hour; unit = currency.
- Source: billing-models.md §2.3, row D.

**237 · Per Production Hour billing** · `knowledge_version_10640d0f5b28c06f2954a72504dff23f`
- Defect: billing table merged columns.
- Corrected term: Per Production Hour (or minute) billing.
- Proposed: "Per Production Hour billing: a part of actual production hours may be non-billable because AHT is capped. Billable hours are built from handled transactions, AHT and available hours, and a part of in-office shrinkage hours IS included in billable hours (e.g. Client-mandated training). Components: handled transactions, AHT, available hours."
- Formula/unit: billable production hours × price per production hour; unit = currency.
- Source: billing-models.md §2.3, row C.

**235 · Contractual assumptions / SOW / MSA (STUB)** · `knowledge_version_d3acdc220ca730f06d2115029c0af921`
- Defect: term name only.
- Corrected term: Contractual assumptions / SOW / MSA.
- Proposed: "Contractual assumptions / SOW / MSA: the WFM-related assumptions written into the contract - Statement of Work or Master Service Agreement - such as the AHT cap, the bonus/malus mechanism and SLAs. They are the contractual anchor for pricing; any later change to them requires updating the pricing model."
- Source: terminology.md, General Terms.

**044 · Per Employed FTE (STUB)** · `knowledge_version_a09a96554eba4f541f4fe1087788fcdf`
- Defect: term name only.
- Corrected term: Per Employed FTE billing.
- Proposed: "Per Employed FTE billing: billable = number of employed FTEs × price per employed FTE (all employed FTEs billable, or a portion non-billable/capped). Under this model AHT, availability rate and shrinkage do not move revenue, so the profitability levers are staffing efficiency and utilization rather than handle-time coaching."
- Formula/unit: employed FTE × price per FTE; unit = currency.
- Source: billing-models.md §2.3, row E and the revenue/cost tables.

**029 · Billing Models** · `knowledge_version_1149a96dcd443de50f4c9387d65221cd`
- Defect: table header fragment ("Billing models list / Billing Model").
- Corrected term: Billing model.
- Proposed: "Billing model: the Client billing concept that determines which WFM assumptions move revenue and which move cost - always identify it before any staffing, pricing or GM analysis. Catalog: A per transaction; B per transaction hour/minute; C per production hour/minute; D per present hour; E per employed FTE; F per sale; G per amount collected; H per workstation; I per project (flat fee); J per portfolio; K blended. Each model changes which levers (AHT, availability rate, in-office and out-of-office shrinkage) actually affect the P&L."
- Formula/unit: n/a (model catalog).
- Source: billing-models.md §2.3.

### 3.3 Roles, organization and governance (terminology.md, introduction-and-role.md, wfm-team-structure.md)

**031-036 · WFM team-sizing table fragments** · six records
- IDs: 031 `f9bee2be72cddfdd4b7ab316d407bf0f` · 032 `736b8869a2495951d3dcab5a897f0ae3` · 033 `8ba25bb6b3afc42c62ad0dd9b71e85ab` · 034 `05b2e5875379683141ae25bd2eaa8a28` · 035 `f987713c12f5c079ea4eec08d7bcabe3` · 036 `39964bba27101296e89ed9c64effc82d`
- Defect: all six are cells of the same table (header "Job profile name", "Target # resources", ratio note, benchmark note), each meaningless alone.
- Corrected term: WFM Team Sizing Ratios.
- Proposed (one consolidated record replacing all six): "WFM team sizing: ratios are based on the active Agent headcount (not FTE), counting only WFM roles - exclude other departments even if an employee is shared, include Client-paid WFM positions if the contract has them. Worked example at 7,000 active Agents: WFM Analyst (incl. Planning, Scheduling, Software Admin) 1:250 → 28.0; WFM Real-Time Analyst 1:120 → 58.3; total analysts 1:81 → 86.3. Management: Team Leader/Assistant Manager 1:377 → 18.6 (4.7 direct reports); WFM Manager 1:1,509 → 4.6 (4.0 reports); Director/Senior Director/VP/SVP 1:6,037 → 1.2 (4.0 reports); management ≈ 22% of WFM headcount. Grand total 1:63 → 110.7 resources. Green = standard target, yellow = indicative; treat as a benchmark, not a rigid rule."
- Formula/unit: ratio (Agents : WFM FTE); headcount-based.
- Source: wfm-team-structure.md §4.2.

**236 · Ratio data fragment** · `knowledge_version_b6462c9bfa573eb83542a63bccab8f32`
- Defect: data fragment "1/120 1/81" with no labels.
- Proposed: "Data fragment from the team-sizing table: RTA ratio 1:120 and total WFM analyst ratio 1:81 at 7,000 active Agents. Merge into the consolidated 'WFM Team Sizing Ratios' record (see 031)."
- Source: wfm-team-structure.md §4.2.

**069 · WFM management roles (STUB)** · `knowledge_version_32281a3c801b19a52cef9b5c80c43d0d`
- Defect: role-name list only.
- Corrected term: WFM management job profiles.
- Proposed: "WFM management job profiles: WFM Team Leader (first-line WFM leadership), WFM Assistant Manager (mid-level WFM leadership), and WFM Manager (WFM department head for the account/site). Management should sit at about 22% of total WFM headcount per the benchmark."
- Source: terminology.md (WFM track) + wfm-team-structure.md §4.2.

**252 · WFM senior leadership roles (STUB)** · `knowledge_version_dcfde3249a7c0870d8c68b468ae36bdd`
- Defect: role-name list only.
- Corrected term: WFM senior leadership job profiles.
- Proposed: "WFM senior leadership job profiles: WFM Director / Senior Director (senior WFM leadership, typically multi-site/multi-account or country-level), WFM Vice President / Senior VP (executive WFM leadership, typically regional or global scope), and WFM Global Client Manager (coordinates a global Client across geographies)."
- Source: terminology.md (WFM track).

**025 · TP WFM Community** · `knowledge_version_cfe2b9d6639b98027ddb93597c876095`
- Defect: ends mid-table at "Name"; contact table absent.
- Corrected term: TP WFM Community.
- Proposed: "The TP WFM Community is a group of selected WFM leaders who drive continuous-improvement priorities - triaging new ideas and requirements and proposing standard changes. It also connects the global teams to the regional organization. Current member names are maintained in the internal directory rather than in this record."
- Source: introduction-and-role.md §1.5.3.

**027 · WFM Organizations at TP and POCs** · `knowledge_version_39c17779f465a8bf0ff8aa931ee98a41`
- Defect: section intro truncated after 1.5.1.
- Corrected term: WFM organization layers.
- Proposed: "WFM organizations at Teleperformance are layered: Global WFM Standards & Tools (the Global WFM team in the 'Standards and Process office') owns this reference document and answers questions about it; the BEST WFM Reference Document Steering Team is the expert group that participated in creating it; the TP WFM Community drives continuous improvement; and WFM POCs per country and Client are the local contact points, with multi-country Client POCs identified where needed. Contact names and emails are deliberately not reproduced - pull them from the internal directory."
- Source: introduction-and-role.md §1.5.

**022 · Documentation Purpose** · `knowledge_version_a0ec332400cfbf45bc49ca9c5113b244`
- Defect: truncated at "●" - the objective list is absent.
- Corrected term: Documentation purpose.
- Proposed: "Documentation purpose: the BEST WFM reference document is the single reliable source of truth for any WFM-related question and the Teleperformance WFM standard. Its objectives are to foster a common mindset (shared understanding across departments and levels), standardize delivery (consistent process regardless of team or location), meet local needs within a global approach (flexible to regional requirements while compliant with the global standard), and build a sustainable business and structure. It is maintained by a steering team and a WFM community."
- Source: introduction-and-role.md §1.2.

**023 · Responsibilities** · `knowledge_version_d182d91715aa5262352ef1aa65b27d9d`
- Defect: promises an "activities and deliverables" list that is absent.
- Corrected term: WFM responsibilities.
- Proposed: "The WFM team is responsible for the full WFM lifecycle: forecasting, capacity planning, scheduling, real-time management, routing (queues & skills), vacation planning, and estimating the optimized gross margin (GM). It also owns the governance layer that keeps these running: reports & analysis, WFM team structure setup, and meetings cadence & communication. Deliverables apply to every Client, though complexity varies with the Client's configuration."
- Source: introduction-and-role.md §1.3.

**040 · Table of Contents (STUB-like)** · `knowledge_version_dddc76da680c7771643e6faba6826247`
- Defect: table of contents, not a definition.
- Corrected term: BEST WFM document structure.
- Proposed: "BEST WFM 24 has five parts: Introduction to BEST WFM (mission, documentation purpose, responsibilities, WFM's role in the economic model, WFM organizations at TP and POCs); WFM Essentials (core terminology, hourly breakdown model, billing models, financial model, Operational Efficiency Improvement); WFM Responsibilities (forecasting, capacity planning, scheduling, real-time management, routing, vacation planning, estimating the optimized GM); WFM Governance (reports & analysis, team structure setup, meetings cadence and communication, governance diagram); and Audit."
- Source: introduction-and-role.md / reports-and-analysis.md chapter map.

**065 · WFM Essentials TOC** · `knowledge_version_6ce0dd5e084b92d7cdffea8c7e195fcf`
- Defect: table of contents, not a definition.
- Proposed: same consolidated "BEST WFM document structure" record as 040; this fragment is superseded by it.
- Source: introduction-and-role.md.

**066 · WFM Governance TOC** · `knowledge_version_f9794cbd238590f2d25897eb255f3e5d`
- Defect: table of contents, not a definition.
- Proposed: same consolidated "BEST WFM document structure" record as 040; superseded.
- Source: reports-and-analysis.md.

**067 · WFM Responsibilities TOC** · `knowledge_version_28e506d944461c8f4ed1a3a37e8c2677`
- Defect: table of contents, not a definition.
- Proposed: same consolidated "BEST WFM document structure" record as 040; superseded.
- Source: introduction-and-role.md.

**070 · Global Service Delivery Manager** · `knowledge_version_e32c7118e39c2a7b18975f8d4a3c3771`
- Defect: sentence fragment.
- Corrected term: Global Service Delivery Manager (GSDM).
- Proposed: "Global Service Delivery Manager (GSDM): the Operations-track role that coordinates a global Client across several geographies when global WFM coordination is needed. It works with regional and site WFM teams to keep the approach consolidated and harmonized across regions."
- Source: terminology.md (Operations track) + introduction-and-role.md.

**164 · Financial Projections Review objective** · `knowledge_version_6a73be4f616396e0b588c8c4971cadcc`
- Defect: ends at "for:" - the gap list is absent.
- Corrected term: Financial Projections Review objective.
- Proposed: "Financial Projections Review objective: a weekly strategic meeting owned and led by Financial Controlling where WFM and Operations share insight to analyze gaps between current and previous projections and compare actual results with projections and objectives. The WFM lead helps Financial Controlling explain gaps for: current vs previous projection; and actual results vs projections vs objectives (financial commitment, re-forecast or pricing, depending on the cycle)."
- Source: governance-diagram.md + meetings-cadence.md.

**210 · WFM Governance intro** · `knowledge_version_5aa434be1e664aed15671010c35909a3`
- Defect: truncated at "●".
- Corrected term: WFM governance.
- Proposed: "WFM governance ensures efficient delivery of the WFM responsibilities: reports & analysis, WFM team structure setup, and meetings cadence and communication. It is documented through the standard dashboards, the meeting cadence, and the governance diagram."
- Source: reports-and-analysis.md / governance-diagram.md.

### 3.4 Forecasting, capacity planning, scheduling and responsibility definitions

**038 · Planning analyst role** · `knowledge_version_3b89363aee93a0c4834e047117c3afcf`
- Defect: sentence fragment.
- Corrected term: WFM Planning Analyst.
- Proposed: "WFM Planning Analyst: the WFM analyst role responsible for forecasting and capacity planning only (not scheduling, real-time management or reporting)."
- Source: terminology.md, WFM track job profiles.

**030 · Leavers and Attrition** · `knowledge_version_b96ad873a685ad7f81538cb4e7d447ef`
- Defect: Leavers definition merged with an Attrition fragment ("Among the leavers, only those who require replacement.").
- Corrected terms: Leavers; Attrition.
- Proposed: "Leavers: all Customer Expert movements that reduce project FTE/headcount - voluntary or involuntary contract termination, end of contract (temporary/fixed-term), promotion to another position, and definitive or temporary transfer out of the project. Attrition: among leavers, only those who require replacement, divided by total Agent headcount at the start of the month; annualized attrition = monthly attrition x 12."
- Formula/unit: % (monthly; annualized).
- Source: terminology.md, General Terms.

**078 · Critical leavers periods** · `knowledge_version_e043e82e`
- Defect: truncated at "and".
- Corrected term: Critical leavers periods.
- Proposed: "Consider critical leavers periods in the forecast: understand contract end dates, legal notice minimums, and any rule that leavers always land on the last day of the week. Involuntary leavers are planned actions, not a trend to project; also watch for leaver spikes tied to high recruitment volume, student populations returning to school, or contract-end clustering."
- Source: forecasting.md, Forecasting Leavers.

**079 · Excel monthly-to-interval template** · `knowledge_version_3294710e8ee292d0f6e5a45c9a8b7d61`
- Defect: truncated at "found".
- Corrected term: Excel monthly-to-interval volume breakdown template.
- Proposed: "Excel monthly-to-interval volume breakdown template: the file supporting the breakdown of the monthly volume forecast into intervals. When a weekly (or monthly) forecast is broken into intervals, verify that the summed intervals equal the weekly (monthly) total before publishing."
- Source: forecasting.md (Tools + granularity sanity check).

**080 · Future new hires vacation** · `knowledge_version_12851e4280a15eafc89b29f9df937b72`
- Defect: truncated at "plan".
- Corrected term: Future new hires vacation plan.
- Proposed: "Future new hires: quarterly vacation plans are forecast for new hires based on the vacation plan pattern of an existing team, plus the vacation allowance that applies to newly hired employees."
- Source: vacation-planning.md, Rolling Periods.

**082 · Excel AHT forecasting (STUB)** · `knowledge_version_53977645fdfaed990df85cd99f8ddbdd`
- Defect: tool name only.
- Corrected term: Excel AHT forecasting template.
- Proposed: "Excel AHT forecasting template: the Excel tool used to forecast AHT with the learning-curve / cohort method (weekly learning curve by tenure, blended across the FTE cohort mix)."
- Source: forecasting.md, Tools.

**084 · Scheduling purpose** · `knowledge_version_a2ac24d3a1da55d43d9d99ba1610495f`
- Defect: truncated at "managing".
- Corrected term: Scheduling.
- Proposed: "Scheduling: building schedules from interval requirement, work availability, skillset and legal restrictions so employees have clear visibility of their plan. It maximizes interval coverage of requirement, optimizes cost (premium night shifts only when truly needed, minimal transport cost), aligns Supervisor schedules to their Agents (target ≥ 80%), and balances internal efficiency and coverage against employee convenience."
- Source: scheduling.md, Definition & Purpose.

**108 · Meetings summary** · `knowledge_version_7e1470b914db95825b4051e59780a4ee`
- Defect: lead-in to a table that is absent.
- Corrected term: WFM meeting cadence.
- Proposed: "WFM meeting cadence: four core meetings - volume/hours forecast review (minimum monthly), capacity planning review (weekly), schedules review (weekly), RTM routine (recommended daily) - plus two governance meetings: the monthly Operations Performance Review and the weekly Financial Projections Review owned by Financial Controlling. Each meeting has mandatory participants and a defined agenda; minutes record actions, owners and timelines and are shared promptly."
- Source: meetings-cadence.md.

**141 · Weekly forecast interval reconciliation** · `knowledge_version_ec7f1ece30bd9a2b34c11b5149bead21`
- Defect: truncated at "cumulative".
- Corrected term: Interval reconciliation.
- Proposed: "If a weekly forecast is broken down into intervals, verify that the cumulative sum of the intervals equals the weekly total before publishing."
- Source: forecasting.md, granularity checklist sanity check.

**146 · New-hire scheduling** · `knowledge_version_0b9d725fd36e36c358d3ef5207246367`
- Defect: ends at "o".
- Corrected term: New-hire scheduling rules.
- Proposed: "Avoid scheduling new hires during critical intervals: NHs generate significantly lower efficiency and occupy non-production statuses (discussing first-transaction results/questions), which dents real-time SLA. Distribute NH schedules across the day to limit the impact on any one interval while keeping them with the core team for support, schedule them with their Supervisor/coach/trainer, and follow the project's nesting-period rules where defined."
- Source: scheduling.md, Scheduling New Hires & Support Roles.

**160 · Monitoring all channels** · `knowledge_version_c2010f6baa17acf8c6d50a1d3aa5edfc`
- Defect: hollow capability statement.
- Corrected term: Channel monitoring.
- Proposed: "Monitoring all the channels: tool access for the RTA to monitor every channel (phone, chat, email...) in real time, so volume and SLA shifts are visible across channels rather than one at a time."
- Source: real-time-management.md, Technical setup.

**161 · Monitoring CE status** · `knowledge_version_1a4157b9370ce4dcb97f53c008756008`
- Defect: hollow capability statement.
- Corrected term: Agent status monitoring.
- Proposed: "Monitoring Customer Experts' status: tool access for the RTA to see each Agent's live status (available, on call, break, training...) in order to detect adherence issues and act on them in the interval."
- Source: real-time-management.md, Technical setup.

**169 · Over-capacity** · `knowledge_version_5d925c0ff5c9c78ccd2b60f375e75c2c`
- Defect: trailing "o" - lever list absent.
- Corrected term: Over-capacity.
- Proposed: "Over-capacity: requirement coverage rate > 100% (capacity exceeds requirement). Levers: re-challenge assumptions to reduce capacity, add in-office shrinkage (more quality activities), approve more PTO, reduce bank hours, contract management, and reallocate floaters out to other projects."
- Source: capacity-planning.md, Decision Playbook.

**212 · Scheduling metrics intro + efficiency** · `knowledge_version_cbe2e4379e30d65e80db0653e788e3f3`
- Defect: truncated at "o".
- Corrected term: Scheduling efficiency.
- Proposed: "Scheduling metrics: objectives for each metric are defined from the project's nature, internal and Client goals and transaction type, aligned with the capacity-planning goal of 100% requirement coverage every week. Scheduling efficiency = percentage of intervals in which the scheduled-hours coverage result is within ±X% of the acceptable interval threshold, computed for day, week and month to ensure stability; set the under-delivery threshold from the Client's underperformance allowance and the over-delivery threshold to protect profitability."
- Formula/unit: % of intervals in band.
- Source: scheduling.md, Scheduling Metrics A.

**216 · Scheduling periods** · `knowledge_version_75e5088ebe0de344091641266487343b`
- Defect: truncated at "o".
- Corrected term: Scheduling periods (publish / lock).
- Proposed: "The following scheduling periods are identified and the on-time schedule release KPI is measured for each: the publish period (publish at least through the locked-forecast horizon, ~2-6 weeks) and the lock period (recommended minimum one full week, avoiding significant changes to the week immediately following)."
- Source: scheduling.md, Scheduling Rolling Periods.

**222 · Three other elements** · `knowledge_version_78968dc19e7f0e44383f41b3d6b258bb`
- Defect: truncated at "●".
- Corrected term: Cross-cutting elements.
- Proposed: "Three elements run through the WFM responsibilities rather than having their own chapters: the recommended tools per area, AI/RPA usage (classified in three maturity tiers: standard requirement, recommended practice, future evolution), and rolling periods per responsibility. Continuous improvement is not a chapter either, but is integral to daily WFM operations."
- Source: introduction-and-role.md.

**225 · Under-capacity** · `knowledge_version_bd4b1747c11f530df1a441984a25267f`
- Defect: trailing "o" - lever list absent.
- Corrected term: Under-capacity.
- Proposed: "Under-capacity: requirement coverage rate < 100%. Levers: shorten AHT, reduce in-office shrinkage, shift planned vacations (with employee agreement), collect overtime, schedule more hours, trigger new-hire recruitment, reallocate floaters in from other projects, and local flexibility mechanisms."
- Source: capacity-planning.md, Decision Playbook.

**229 · Requirement calculation inputs** · `knowledge_version_fc659ad74dd1f7ed51a248c7404bcaeb`
- Defect: sentence fragment.
- Corrected term: Requirement calculation inputs.
- Proposed: "The requirement is calculated from the volume forecast, AHT, availability rate, and the in-/out-of-office shrinkage plan - then walked down the requirement waterfall (offered → volume to handle → transaction hours → production hours → present hours → scheduled net → scheduled gross)."
- Source: capacity-planning.md, Responsibility Checklist + Requirement Waterfall.

**085 · Real-time management** · `knowledge_version_f1e38a2285a49180e3b860ad6cc876d5`
- Defect: truncated at "corrective".
- Corrected term: Real-time management (RTM).
- Proposed: "Real-time management (RTM): live, proactive intraday management - tracking actual KPI results against objectives and optimizing Agent work availability and organizational profitability while holding stable interval results. It meets objectives consistently by reacting to real-time shifts in demand and availability, keeps the plan honest (forecast achievement, service level, occupancy, utilization tracked live), and corrects in real time when staffing is misaligned or the forecast proves wrong."
- Source: real-time-management.md, Definition & Purpose.

**086 · Effective routing (queues and skills)** · `knowledge_version_4bcbe862c9b083a36b0af5f4ec68700d`
- Defect: truncated at "ensures".
- Corrected term: Routing (queues & skills).
- Proposed: "Routing (queues & skills): organizing customer interactions into the right queue groups and matching them to Agents with the right skills. It optimizes the availability rate through efficient queue grouping and multi-skilling, routes interactions to the right Agent to minimize transfers and maximize first-contact resolution, keeps queue/skill setup correct and continuously reviewed (all queues linked, all skills used) to avoid abandoned transactions, and reduces customer wait times. It is the main lever for hitting a target availability rate without over- or under-staffing."
- Source: routing-queues-skills.md, Definition & Purpose.

**087 · Vacation planning** · `knowledge_version_90b1e11276d81b198775800ef14577d4`
- Defect: truncated at "and".
- Corrected term: Vacation planning.
- Proposed: "Vacation planning: a fair, transparent and responsive way for employees to book vacation, supporting well-being and satisfaction while protecting operational stability. Slots per day are derived from the capacity plan's requirement coverage rate; agents book from available slots with online, real-time approval, wave by wave per the prioritization model. Predictable, fair vacation scheduling reduces leavers and unplanned absenteeism."
- Source: vacation-planning.md, Definition & Purpose.

**088 · Estimating the optimized gross margin** · `knowledge_version_ecd44274e9e25ee15393d3d928b8a000`
- Defect: truncated at "different".
- Corrected term: Estimating the optimized GM.
- Proposed: "Estimating the optimized GM: WFM is not accountable for the P&L (Financial Controlling owns it) but must estimate GM impact so forecasts, capacity plans, schedules and real-time actions are made with financial consequences in view. It estimates the GM that should be achieved if all assumptions are met, quantifies how a single-assumption deviation changes GM (e.g. cutting AHT by 20 seconds), and compares GM and assumptions across every stage (pricing, commitment, re-forecast, capacity planning, scheduling, actuals) to propose corrective actions."
- Source: optimized-gm.md, Definition & Purpose.

**076 · Trustworthy forecasting** · `knowledge_version_b09e616c37565707b58c31b4b8e417eb`
- Defect: truncated at "reducing".
- Corrected term: Trustworthy forecasting.
- Proposed: "Trustworthy forecasting ensures stability and predictability in both revenue and costs. With capacity and company-resource planning it aligns staffing to project need - reducing overstaffing (high labor cost) and understaffing (poor service, lost revenue, expensive overtime)."
- Source: introduction-and-role.md, profitability table.

### 3.5 Metrics, formulas and RTM

**019 · Paid or unpaid** · `knowledge_version_934abf4213d272c61044530380bad804`
- Defect: dimension label with only an example, no definition.
- Corrected term: Paid vs unpaid dimension.
- Proposed: "Paid vs unpaid is a qualifier that can apply to any level of the hourly breakdown chain. For example, unpaid present hours occur when a Customer Expert takes non-paid breaks (personal time in some countries). The distinction matters for the finance metrics: PPH is the paid portion of present hours (excl. NHT), and Paid Hours is the paid portion of scheduled hours gross."
- Source: hourly-breakdown-model.md, dimensions.

**042 · AHT fragment** · `knowledge_version_11d07e30dc2494ad1068e23a63a955b0`
- Defect: merged columns; no term label.
- Corrected term: AHT.
- Proposed: "AHT = single AHT ÷ concurrency rate, where single AHT = talk time + hold time + ACW (auto + manual) for one transaction. For chat, single AHT excludes concurrency; for voice, concurrency = 1. Ring time is excluded by default. Transaction hours = handled volume × AHT."
- Formula/unit: seconds/minutes.
- Source: hourly-breakdown-model.md rows D-F.
- Note: already covered completely by record 272 - this record should be retired as a duplicate-in-substance.

**043 · Over/understaffing** · `knowledge_version_d8594210065e7ad957e01882cbca9753`
- Defect: sentence fragment.
- Corrected term: Staffing alignment.
- Proposed: "Capacity and company-resource planning aligns staffing with project needs: it avoids overstaffing (high labor cost) and understaffing (poor service, lost revenue, expensive overtime), and it optimizes the use of company resources such as IT equipment and facilities."
- Source: introduction-and-role.md (profitability table) + capacity-planning.md.

**103 · Erlang C assumptions** · `knowledge_version_39d3cffca051a911718368313311802a`
- Defect: fragment without its subject.
- Corrected term: Erlang C assumptions.
- Proposed: "Erlang C assumes Poisson arrivals, exponentially distributed service times, and zero abandonment (infinite patience). These assumptions make it fast, deterministic and easy to benchmark, but less realistic for multi-queue/multi-skill environments, where simulation or historical data analysis is preferred."
- Source: forecasting.md (Erlang C vs Simulation) + routing-queues-skills.md.

**105 · Current-transaction AHT escalation** · `knowledge_version_b905bed5312ccf20828dc6eb6ec020d1`
- Defect: checklist fragment.
- Corrected term: RTM escalation - current AHT.
- Proposed: "When the AHT of the current transaction (all components) is extremely different from expected, the escalation route is RTA → Supervisor → Agent: the RTA informs the Supervisor, who handles the Agent."
- Source: real-time-management.md, Communication Scheme routing table.

**106 · Agent cannot connect to TP system** · `knowledge_version_3f45f8e8e5542f254ff29be492cde9c6`
- Defect: checklist fragment.
- Corrected term: Outage route - internal systems.
- Proposed: "When a Customer Expert cannot connect to Teleperformance systems (e.g. a blocked Windows user), the route is Agent → RTA [Supervisors informed]: the Agent reports to the RTA and the Supervisor stays in the loop. For individual outages the RTA logs the details while the Agent coordinates with IT/Supervisor for the ticket."
- Source: real-time-management.md, outage routes + Outage Management.

**110 · Wrong status, general pattern** · `knowledge_version_89444095630cdb5eaa46e938af6c79b6`
- Defect: checklist fragment.
- Corrected term: RTM escalation - wrong status pattern.
- Proposed: "When a Customer Expert is not using the correct status in general (a pattern rather than a one-off), the route is RTA → Supervisor → Agent."
- Source: real-time-management.md, routing table (Agent adherence).

**112 · Changing skills/priorities (STUB-like)** · `knowledge_version_183cf22e78e89b869e75d20cbc9ed249`
- Defect: capability fragment.
- Corrected term: Skill and priority changes.
- Proposed: "Changing skills and priorities: the tool access the RTA needs to modify Agent skills (e.g. phone → email) and queue priorities in real time during the day. It is part of the RTM technical setup and is a primary volume-management lever."
- Source: real-time-management.md, Technical setup + routing.md.

**135 · RTM setup list** · `knowledge_version_012ca38be6f0df4ff2375b7391c10918`
- Defect: ends at "i."; only two list items survive.
- Corrected term: RTM setup - communication and process documentation.
- Proposed: "RTM setup requires a clear communication scheme, defined as five message routes: RTA → Agent [Supervisor informed], RTA → Supervisor → Agent, Supervisor → RTA, Supervisor → Agent [RTA informed], Agent → RTA [Supervisor informed]. It also requires process documentation for requesting overtime/VTO, production escalation, alerts and outage management, and legal data-protection documentation for direct RTA↔Agent contact, especially in multi-country or multi-site configurations."
- Source: real-time-management.md, A. RTM Setup Checklist + B. Communication Scheme.

**136 · Gap analysis review** · `knowledge_version_1ff1f27e41d098b6a285087acb084c9d`
- Defect: truncated at "o".
- Corrected term: Gap analysis review.
- Proposed: "Gap analysis review: compare assumptions and results across every stage - capacity planning requirement, capacity plan capacity, scheduling expectations, achieved outcomes, and pricing assumptions recalculated on achieved outcomes - and identify the cause of each gap before deciding on actions."
- Source: capacity-planning.md / reports-and-analysis.md (WFM Gaps Monitoring).

**150 · KPI impact** · `knowledge_version_361c2f36489020ff6330c72a3f28411f`
- Defect: truncated at "Teleperformance".
- Corrected term: KPI impact estimate.
- Proposed: "KPI affected and estimated impact on KPI: a quantified estimate of the impact on KPIs related to the billing model, the bonus/malus system, the Client, or Teleperformance - recorded in the outage tracker so each outage's financial exposure is visible."
- Source: real-time-management.md, Outage Management.

**158 · Capacity dashboard metrics** · `knowledge_version_369518a038bc6259bc293e069893bb27`
- Defect: truncated at "o".
- Corrected term: Capacity Planning Dashboard metrics.
- Proposed: "Metrics: requirement calculation, capacity calculation, requirement coverage rate at the production-hours level, and company-resources projection - detailed in capacity-planning.md."
- Source: reports-and-analysis.md §1.

**200 · Source of revenue** · `knowledge_version_a374c6e114a71fefb4deceb40e74d890`
- Defect: ends at "o"; worked-example fragment.
- Corrected term: Source of revenue.
- Proposed: "Source of revenue: in the worked example, only billable transaction minutes for the phone channel count as revenue, multiplied by the price per transaction minute."
- Source: billing-models.md worked example.

**243 · Productivity (merged) ** · `knowledge_version_1df818ec124249fbabd16928d6b2d467`
- Defect: Productivity definition merged with the Utilization formula, which is then mislabeled as a generic "metric".
- Corrected terms: Productivity; Utilization (split out).
- Proposed: "Productivity: an efficiency metric = handled volume / a chosen hours base (present hours, production hours, etc.). It measures how much output is produced per hour of a selected hour-type. Note: this record also contained 'Production Hours / Present Hours (excl. NHT)' - that is the Utilization formula, not Productivity; it belongs to the Utilization record (271) and must be removed here to avoid contradicting the standard's terminology."
- Formula/unit: transactions / hour.
- Source: terminology.md (Productivity) + hourly-breakdown-model.md (rates).

**245 · Mission footnote** · `knowledge_version_4ddec4a704f03129cae266cd95418a0d`
- Defect: footnote fragment.
- Corrected term: Mission statement footnotes.
- Proposed: "Mission statement footnote: company resources include IT equipment, facilities occupancy (rooms, floors), transportation, etc.; operational objectives means internal/Client KPIs and productivity."
- Source: introduction-and-role.md §1.1.

**097 · Allocating the volume** · `knowledge_version_5d4fbc939b5abfd6e4948a8881ccdcda`
- Defect: capability fragment ("is available") without explanation.
- Corrected term: Volume allocation.
- Proposed: "Volume allocation: the RTA's tool access to allocate incoming volume across queues (queue reassignment, priority changes) in real time. The route for a queue reassignment or priority change is RTA -> Agent [Supervisors informed]."
- Source: real-time-management.md, Technical setup + routing table.

### 3.6 Tools (STUB records)

**075 · NICE IEX Time-off Management** · `knowledge_version_80e8b72e50f57eb614a50e8aa235d75b`
- Defect: truncated at "even".
- Corrected term: NICE IEX Time-off Management module.
- Proposed: "NICE IEX built-in Time-off Management module is available and ready to be used globally, even though it does not fully cover the vacation-planning process described in the standard (slots from the capacity plan, real-time approval, prioritization waves). A more complete Global Vacation Planning Tool is under development."
- Source: vacation-planning.md, Tools.

**072 · TPS (STUB)** · `knowledge_version_b6f99c6cac95e1cd8c9db2f480c6fa71`
- Defect: tool name only.
- Corrected term: TPS.
- Proposed: "TPS: the organization's global WFM capacity planning tool. It is the source of the capacity file, the requirement and capacity waterfalls, and coverage-rate tracking; an active project aims to modernize it to align with the process described in the capacity planning chapter."
- Source: capacity-planning.md, Tools.

**073 · NICE IEX (STUB)** · `knowledge_version_86e4b7d160cf06d7dc99be208e2c8f8c`
- Defect: tool name only.
- Corrected term: NICE IEX.
- Proposed: "NICE IEX: the standard global WFM tool and the preferred Teleperformance scheduling platform. It covers scheduling, RTM adherence presentation, supervisor scheduling and the Agent-facing Webstation (preferences, availability points, time-off manager, schedule trade)."
- Source: scheduling.md / real-time-management.md / wfm-foundations tools lists.

**081 · NICE IEX Supervisor scheduling (STUB)** · `knowledge_version_21fa2b95830b655d9997f15aa8d3a9ea`
- Defect: module name only.
- Proposed: "NICE IEX Supervisor scheduling module: the tool used to build Supervisor schedules - maximizing the time Supervisors spend with their own Agents and ensuring hours-of-operations (HOOPS) coverage."
- Source: scheduling.md, Tools and process step 1e.

**083 · NICE IEX Webstation (STUB)** · `knowledge_version_3d7c15a59ad3882a92d6468d95f2417a`
- Defect: module name only.
- Proposed: "NICE IEX Webstation: the Agent-facing module covering schedule preferences, availabilities and availability points, time-off manager, and schedule trade."
- Source: scheduling.md, Tools; vacation-planning.md.

**052 · Scope (STUB)** · `knowledge_version_99defdd5b0742a183d1aa2ee099fb0a0`
- Defect: term name only.
- Corrected term: Scope.
- Proposed: "Scope: the BEST WFM standard is owned by WFM Standards & Tools (the Global WFM team in the 'Standards and Process office') and applies to all WFM teams and their stakeholders. It flexes to local needs - regional requirements, labor law, Client contract - while staying compliant with the global approach."
- Source: introduction-and-role.md.

**041 · Lateness and early leavers (STUB)** · `knowledge_version_4ed77a1b20de2eee49c254ac08e91497`
- Defect: term name only.
- Proposed: "Lateness and early leavers: an unplanned out-of-office shrinkage category covering Agents who arrive late or leave early versus their schedule. It feeds the unplanned out-of-office shrinkage rate (unplanned OOS hours / scheduled hours net)."
- Source: hourly-breakdown-model.md §2.2.4.

## 4. DUPLICATES

**Exact duplicates: none.** Verified two ways across all 289 approved records - `content_hash` equality and whitespace/case-normalized `normalized_content` equality - both returned zero groups. No record is therefore classified DUPLICATE.

A similarity scan (difflib ratio ≥ 0.75) returned only pairs that are semantically **complementary** (planned vs unplanned, gross vs net, paid vs unpaid, over vs under, Level 1 vs Level 2, in-city vs off-city, two sides of the same formula) - these are not duplicates and must not be merged blindly, because merging them would destroy the distinction the standard is built on. The clusters that *do* need consolidation are listed below with the canonical record to keep.

| # | Cluster | Records | Relationship | Canonical record to keep |
|---|---|---|---|---|
| D1 | Team-sizing table fragments | 031, 032, 033, 034, 035, 036 | Six cells of one table, same canonical_key `concept.customer_expert_headcounts_only` | New consolidated "WFM Team Sizing Ratios" record (Section 3.1); retire all six |
| D2 | Table-of-contents records | 040, 065, 066, 067 | Four TOCs of the same document | New consolidated "BEST WFM document structure" record (Section 3.3); retire all four |
| D3 | Source rows of four dashboards | 196, 197, 198, 199 | Same template, different tool lists | 198 (most complete: forecasting + capacity + scheduling tools + actuals source); fold the others in as the per-dashboard source list |
| D4 | Stages of two dashboards | 201, 202 | Same template, different stage lists | Keep both - they belong to different dashboards (capacity planning vs WFM gaps). Retitle with the dashboard name. |
| D5 | Metrics of two dashboards | 158, 159 | Same template, different content | Keep both - different dashboards. Retitle. |
| D6 | Project breakdown | 178, 179 | Same template; one aligns to scheduling, one to capacity planning | Keep both, but retitle "Project breakdown (scheduling)" / "(capacity planning)". |
| D7 | Scheduling-tool coverage | 190, 191 | Near-identical wording; 190 = schedules vs actuals (Level 2), 191 = requirement vs schedules for upcoming weeks (Level 1) | Keep both - retitle with the Level they belong to; do not merge. |
| D8 | "Once historical performance" | 167, 168 | Same opener, different second half (scheduling review vs RTM day review) | Keep both - retitle by context. |
| D9 | Remote location types | 230, 231 | Same template; off-city vs in-city | Keep both - retitle "Remote (off-city)" / "Remote (in-city)". |
| D10 | Gross-FTE movements | 213, 214 | Same template; code G (weekly transfer) vs code F (definitive transfer) | Keep both - retitle with the movement code. |
| D11 | AHT formula | 238 (contains AHT = talk + hold + ACW) | Subset of 272 | 272; strip the AHT sentence from 238, leaving the billing-table content |
| D12 | Efficiency formula | 242 | Repeats the Efficiency row of 239 | 239 (canonical rate table); keep 242 as the prose version or retire |
| D13 | Utilization formula inside Productivity | 243 | The sentence "Production Hours / Present Hours (excl. NHT)" is the Utilization formula | 271 (Utilization). Remove that sentence from 243. |
| D14 | PPH naming | 020, 134, 284 | 020 defines PPH; 134 truncated; 284 uses it for Direct Cost/PPH | 020 for the PPH definition; 284 for the GM application |
| D15 | Shrinkage taxonomy | 247, 273 | Same taxonomy; 247 is a table, 273 is prose | 273 as canonical; keep 247 only if the table form is valuable (otherwise retire) |

---

## 5. SUMMARY

### 5.1 Counts per class

| Class | Count | Share | Notes |
|---|---|---|---|
| COMPLETE | 189 | 65.4% | Includes ~70 thin-but-self-contained records and the 20 high-quality synthesized definitions (269-288). |
| INCOMPLETE | 81 | 28.0% | Truncated sentences, merged table columns, worked-example constants, dangling list markers. |
| STUB | 19 | 6.6% | Term names, role lists or tool names only. |
| DUPLICATE | 0 | 0.0% | No exact duplicates; 15 near-duplicate clusters need consolidation (Section 4). |
| **Total** | **289** | **100%** | |

### 5.2 Top 15 highest-value fixes

Ranked by how much grounded-answer quality improves per unit of curation effort.

| Rank | Fix | Records / gap | Why it matters | Effort |
|---|---|---|---|---|
| 1 | Rebuild the hourly-breakdown chain core levels | 039, 045, 046, 048, 049, 056, 061, 062, 063, 257, 258, 259 | Every staffing, coverage and shrinkage answer walks this chain; today the middle rungs are stubs or merged fragments. | M - 12 records from one reference file |
| 2 | Author the billing-model catalog and the revenue/cost lever tables | 029, 000, 006, 091, 092, 233, 237, plus missing C/D/G-K models | All commercial answers depend on "which assumptions move revenue vs cost"; only 2 of 11 models exist as fragments. | L - 11 model records + 2 matrices |
| 3 | Correct the Productivity/Utilization mislabel | 243 vs 271 | The corpus currently states the Utilization formula inside a Productivity record - a direct contradiction of the standard's terminology. | S |
| 4 | Split Leavers and Attrition | 030 | Merged definition; attrition (the % that drives capacity and hiring) has no record at all. | S |
| 5 | Define PPH vs Paid Hours cleanly | 134 (+ 020 canonical) | PPH is a naming trap already flagged by the standard; the record explaining it is truncated. | S |
| 6 | Consolidate the shrinkage category taxonomy | 028, 247, 273 | The 16 standard categories are what makes shrinkage comparable across sites; 028 promises them and delivers none. | S |
| 7 | Define FCA and forecast-accuracy bias correction | 107 + missing definition | The lock/correction workflow (track FCA, apply documented correction, keep both numbers visible) is a core forecasting practice. | S |
| 8 | Define Abandoned and Handled volume | 047, 060 | Top of the hours chain; service-level and abandon-rate math both need them. | S |
| 9 | Retag worked-example constants as examples | 095, 109, 113, 175 | "AHT cap: 300 seconds" will be quoted as a universal standard - it is one contract's example. | S |
| 10 | Rebuild WFM team-sizing ratios | 031-036, 236 | Six fragments where one ratio table belongs; sizing questions are common in the WFM consultant flow. | S |
| 11 | Define RTM control vocabulary: VTO, OT, backlog, action matrix (White/Green/Amber/Red) | Missing entirely from the approved corpus | RTM is one of the seven core responsibilities; today only its cadence and game plan exist. | M |
| 12 | Complete scheduling metrics | 212, 170, 128 + missing fulfilment / changes rate / shift variance | These are the metrics WFM Scheduling Analysts are scored on. | M |
| 13 | Replace "is available" capability fragments with real statements | 097, 112, 160, 161 | They assert tool access without saying what it enables - unusable for grounded answers. | S |
| 14 | Retire or replace table-of-contents records | 040, 065, 066, 067 | Navigation noise, not knowledge; also mis-tagged by primary_topic (e.g. 067 tagged vacation-and-timeoff). | S |
| 15 | Complete new-hire scheduling rules | 146 (+ 082, 083 for the tools) | NH scheduling is a recurring operational question and the record ends mid-list. | S |

### 5.3 Coverage verdict

- **Strong:** the rate/metric core is well covered by the late-sprint synthesized definitions (269-288) - Utilization, Occupancy, Efficiency, AHT, shrinkage, adherence, conformance, ASA, service level, coverage rate, Erlangs, availability rate - plus the two waterfalls (234, 244) and the P&L (281). These are the records to treat as canonical.
- **Weak:** the hours-chain levels (the middle rungs between transaction hours and scheduled hours gross), the billing-model archetypes, role/organization definitions, and the RTM control vocabulary. Roughly 100 records need rewriting before they can ground an answer, and about 40 more standard terms have no approved record at all.
- **Risk to watch:** several approved records present worked-example values as standards (095, 109, 113, 175) and one contradicts the standard's own terminology (243). Both failure modes are worse than a missing record, because retrieval will happily return them as authoritative.
- **Not groundable:** short abandon, WAPE, MAPE, net staffing, O2F/H2F do not appear anywhere in the reference library. If the product needs them, they must be authored as explicit GENERAL-WFM-EXPERTISE records - never attributed to BEST WFM.
