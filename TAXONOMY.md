# WFM Knowledge Taxonomy

**Status:** proposed, source-validated taxonomy; final ownership approval still required  
**Purpose:** organize WFM knowledge, questions, quizzes, formulas, and restricted source artifacts without confusing topic, navigation category, scope, or tag

## 1. Taxonomy Design Rules

1. A **domain** is a major WFM capability or knowledge area.
2. A **capability** is a coherent activity within a domain.
3. A **subtopic** is a focused subject that can support articles, definitions, formulas, procedures, questions, and quizzes.
4. A **concept** is a semantic node such as `coverage rate`, `AHT`, or `FTE`; concepts are also modeled as knowledge entities, not only taxonomy nodes.
5. A **category** is a navigation/audience grouping, not a semantic claim. For example, “Learner Essentials” and “WFM Practitioner Playbook” are categories.
6. A **tag** is an orthogonal controlled facet such as `global-standard`, `formula`, `historical`, `restricted`, or `monthly`.
7. **Scope** is stored separately from taxonomy: global, account, site, LOB, language, channel, contract, country, role, and time period are applicability dimensions, not topics.
8. Content type is stored separately: article, definition, procedure, formula, calculation, worked example, scenario, FAQ, question, or quiz.
9. Every source-backed taxonomy node has an evidence status: `SOURCE_VALIDATED`, `SOURCE_PARTIAL`, `CANDIDATE`, or `DEPRECATED`.
10. The taxonomy never resolves conflicting content. Conflicts remain in the knowledge model and are tagged/linked explicitly.

## 2. Evidence Used to Validate the Taxonomy

| Evidence | Taxonomy impact |
|---|---|
| The 108-page procedure PDF: WFM Essentials, Forecasting, Capacity Planning, Scheduling, RTM, Routing, Vacation, Optimized GM, Reports/Governance, Team Structure, Meetings, Audit | Establishes the core global WFM domains and their direct subtopics. |
| Standalone definition workbook: `Gap`, `Requirement`, and `Staffing` rows | Confirms account-model concepts for forecast/target, productive/downtime hours, requirement, capacity, gross/net/exempt FTE, shrinkage, attrition, training, and coverage. |
| Embedded `Definitions` sheet in the large capacity workbook | Confirms the same 193-row definition set; it is an exact duplicate of the standalone workbook and is not a second taxonomy authority. |
| Large capacity workbook: requirement/staffing pairs, training, historical, EPS exports, dashboards, PBI/transformation sheets | Adds staffing/training, status/data, historical, dashboard, and source-lineage subtopics; most of this layer is restricted. |
| Account-specific capacity workbook: three repeated capacity plans and FTE distributor | Confirms local FTE, shrinkage, hiring, training, seats/assets, nesting, weekly/monthly, and coverage subtopics. |
| Initial staffing workbook: assumptions, daily interval sheets, support ratios, schedule | Confirms intraday staffing, interval allocation, support-role ratios, and worked-example subtopics; the file is draft/local, not global policy. |

## 3. Proposed Domain Hierarchy

```text
WFM Foundations
├── Workload and Contact-Center Metrics
│   ├── Hourly Breakdown Model
│   ├── AHT / concurrency / transaction hours
│   ├── Availability / occupancy / utilization / efficiency
│   ├── Service Level and queue outcomes
│   └── Shrinkage and time allocation
├── Forecasting
├── Capacity Planning
├── Staffing and Training
├── Scheduling and Employee Convenience
├── Real-Time Management
│   └── Intraday Management
├── Routing and Multi-Skill
├── Vacation and Time-Off Planning
├── Financial and Commercial WFM
└── Governance, Reporting, and Audit

Restricted cross-cutting area
└── Operational Data, Tools, and Model Lineage
```

The restricted area is intentionally separate from normal learning domains. It documents source structure and data handling for authorized WFM/admin users; it is not a normal-user knowledge category.

## 4. Domain Definitions and Coverage

| Key | Domain | Status | Source coverage | Normal-user default |
|---|---|---|---|---:|
| `wfm-foundations` | WFM Foundations | `SOURCE_VALIDATED` | Direct in WFM Essentials and introduction sections | Yes |
| `workload-and-contact-metrics` | Workload and Contact-Center Metrics | `SOURCE_VALIDATED` | Direct hourly breakdown, rates, RTM metrics, and workbook definitions | Yes, curated |
| `forecasting` | Forecasting | `SOURCE_VALIDATED` | Direct chapter 3.1 and workbook forecast/actual fields | Yes, curated |
| `capacity-planning` | Capacity Planning | `SOURCE_VALIDATED` | Direct chapter 3.2 and requirement/capacity sheets | Yes for principles; practitioner for model detail |
| `staffing-and-training` | Staffing and Training | `SOURCE_VALIDATED` | Workbook staffing/training sheets and capacity planning recruitment guidance | Practitioner by default |
| `scheduling-and-employee-convenience` | Scheduling and Employee Convenience | `SOURCE_VALIDATED` | Direct chapter 3.3 and schedule sheets | Yes, curated |
| `real-time-management` | Real-Time Management | `SOURCE_VALIDATED` | Direct chapter 3.4 and ops dashboards | Practitioner by default |
| `routing-and-multiskill` | Routing and Multi-Skill | `SOURCE_VALIDATED` | Direct chapter 3.5 | Practitioner by default |
| `vacation-and-timeoff` | Vacation and Time-Off Planning | `SOURCE_VALIDATED` | Direct chapter 3.6 and vacation-slot guidance | Yes, subject to local/legal scope |
| `financial-and-commercial-wfm` | Financial and Commercial WFM | `SOURCE_VALIDATED` | Billing, P&L, OEI, and optimized-GM sections | Restricted details; curated concepts may be normal-user |
| `governance-reporting-and-audit` | Governance, Reporting, and Audit | `SOURCE_PARTIAL` | Direct governance chapter; audit KPI graphic incomplete | Practitioner/admin by default |
| `operational-data-and-tools` | Operational Data, Tools, and Model Lineage | `SOURCE_VALIDATED` for structure; not learning policy | Workbook raw/export/dashboard structures | Restricted |

## 5. Detailed Taxonomy

### 5.1 WFM Foundations — `wfm-foundations`

**Purpose:** Establish shared WFM language and the role of WFM in operational and financial outcomes.

**Subtopics:**

- `mission-and-role`: WFM purpose, responsibilities, stakeholders, and the WFM role in company resources and profitability.
- `core-terminology`: pricing, contractual assumptions, billing, sizing, paid, billed/billable, FTE, headcount, NHT, CE, WFM roles.
- `location-and-operating-model`: B&M, cloud campus, remote/WAHA, hybrid, and operating-hours context.
- `wfm-responsibility-map`: forecasting, capacity planning, scheduling, RTM, routing, vacation, optimized GM.
- `wfm-team-structure`: Analyst, Planning, Scheduling, RTA, Team Leader, Manager, Director/VP; skills, RACI, learning plan.

**Primary concepts:** FTE, headcount, NHT, gross/net, billable, productive hours, WFM role.

**Default exposure:** Foundational concepts may be normal-user; internal contacts, org charts, personal names, and admin links remain restricted.

### 5.2 Workload and Contact-Center Metrics — `workload-and-contact-metrics`

**Purpose:** Define how demand becomes workload, hours, staffing need, and operational outcomes.

**Subtopics:**

- `hourly-breakdown-model`: offered, abandoned, handled, single AHT, concurrency, AHT, transaction hours, available hours, production hours, present hours, scheduled net, scheduled gross.
- `volume-and-handle-rate`: offered volume, handled volume, abandon rate, handled rate, contractual threshold.
- `aht-and-concurrency`: talk/hold/ACW, single AHT, concurrency, channel-specific treatment.
- `availability-occupancy-utilization-efficiency`: distinct formulas and denominator conventions.
- `service-level-and-queue-outcomes`: service level, abandonment, queue volume, backlog, handling rate, and RTM action thresholds.
- `shrinkage-and-time-allocation`: in-office, unplanned out-of-office, planned out-of-office, break/training/meeting/technical statuses.
- `present-production-and-scheduled-hours`: time hierarchy and waterfall alignment.

**Primary concepts:** AHT, availability, occupancy, utilization, efficiency, service level, workload, shrinkage, productive hours.

**Exposure:** Definitions and sanitized formulas may be normal-user; contract thresholds, source status rows, and operational results are scoped/restricted.

### 5.3 Forecasting — `forecasting`

**Purpose:** Predict demand and the assumptions needed for capacity and schedule decisions.

**Subtopics:**

- `forecast-types-and-horizon`: long-term, guidance, locked, internally agreed, advisory/current month, and finance forecast.
- `transaction-forecasting`: history, trend, seasonality, events, anomalies, and allocation by time grain.
- `aht-forecasting`: AHT learning curve, groups, weighted averages, and validation.
- `availability-forecasting`: Erlang C, simulation, historical availability, and limitations.
- `shrinkage-forecasting`: in-office, planned out-of-office, unplanned out-of-office.
- `leaver-forecasting`: voluntary/involuntary leavers, contract end, promotion, transfer, and replacement attrition.
- `forecast-actual-projection`: locked forecast integrity and projection trail.
- `forecast-accuracy`: variance, bias, historical comparison, and version archives.

**Primary concepts:** locked forecast, projection, forecast accuracy, AHT learning curve, Erlang C, shrinkage forecast, leaver forecast.

**Exposure:** Methodology may be normal-user/WFM learner; actual forecasts and account history require scope.

### 5.4 Capacity Planning — `capacity-planning`

**Purpose:** Align weekly requirement, capacity, people, and company resources across a rolling horizon.

**Subtopics:**

- `requirement-waterfall`: offered forecast through volume handled, transaction hours, production, present, scheduled net, scheduled gross.
- `capacity-waterfall`: gross FTE through capacity hours and offered-volume-equivalent capacity.
- `coverage-and-gap-analysis`: capacity/requirement, under/over capacity, target coverage, gap explanation.
- `contractual-assumptions`: threshold, productive hours, downtime, billing-model anchor, and scope.
- `capacity-data-layers`: forecast, actuals, projection, locked/unlocked periods.
- `recruitment-and-resources`: new hires, pass rate, training attrition, seats, IT, facilities, training rooms.
- `capacity-governance`: preparation, run, meeting, sign-off, minutes, tracker, and weekly archive.

**Primary concepts:** requirement, capacity, coverage rate, FTE movement, contractual threshold, production-hours anchor.

**Exposure:** Principles and synthetic examples may be normal-user; account-level headcount, hiring plans, seats, and client forecasts are restricted.

### 5.5 Staffing and Training — `staffing-and-training`

**Purpose:** Model the workforce supply pipeline from headcount movements through training, nesting, and productive capacity.

**Subtopics:**

- `gross-net-exempt-scheduled-fte`: FTE levels and their relationships.
- `leavers-transfers-promotions`: voluntary/involuntary leavers, contract end, hours changes, transfers, promotions.
- `new-hire-pipeline`: requested numbers, recruitment buffer, training start, graduation/pass rate, production entry.
- `training-waves-and-nesting`: training weeks, training attrition, nesting week 1/2, heads on floor.
- `support-role-sizing`: Supervisor, QA, RTA, scheduler, manager, trainer, and local ratio benchmarks.
- `intraday-staffing-patterns`: interval demand, present/required staffing, daily/intraweek distribution.
- `staffing-model-validation`: draft/local assumptions, hard-coded percentages, sanity checks.

**Primary concepts:** attrition, leaver, training attrition, graduation rate, nesting, heads on floor, support ratio, scheduled FTE.

**Exposure:** WFM practitioner by default; employee/trainee rows and current local plans are data-privileged.

### 5.6 Scheduling and Employee Convenience — `scheduling-and-employee-convenience`

**Purpose:** Translate interval requirements into legal, skilled, fair, and employee-understandable schedules.

**Subtopics:**

- `interval-requirement`: 15-minute recommended interval and 30-minute maximum from the procedure.
- `schedule-generation`: requirements, skills, availability, preferences, legal rules, shrinkage, lunches, fairness.
- `schedule-methods`: preference-based, rotating, fixed, shift bidding, and mixed recommendation.
- `publish-and-lock`: publish horizon, full-week lock, notice, and change controls.
- `availability-and-preference`: contractual availability versus employee preference and end dates.
- `new-hire-and-support-schedules`: training, nesting, Supervisor/coach support, and critical intervals.
- `scheduling-metrics`: efficiency, over/under, fulfillment, swaps, schedule changes, shift variance.
- `employee-convenience`: fairness, consistency, vacation slots, and schedule experience.

**Primary concepts:** scheduling efficiency, over/under, availability, preference, lock, shift variance.

**Exposure:** General process and employee-convenience concepts may be normal-user; individual schedules/preferences remain restricted.

### 5.7 Real-Time Management — `real-time-management`

**Purpose:** Manage intraday performance and resource allocation against plan and objectives.

**Subtopics:**

- `intraday-management`: start-of-day, remaining-day, interval, and end-of-day planning.
- `plan-versus-actual`: volume, AHT, attendance, adherence, shrinkage, service level, backlog.
- `adherence-monitoring`: Agent, Supervisor, Quality, SME, and RTA adherence context.
- `action-matrix`: White/Green/Amber/Red thresholds and actions.
- `communication-scheme`: RTA/Supervisor/Agent routing and local legal constraints.
- `skills-and-queue-actions`: queue reassignment, priority, skill changes, blended/multi-skill support.
- `outage-management`: detection, escalation, affected people, lost time, source, KPI/billing effect.
- `action-tracking`: interval result, cumulative result, action, improvement, comment.

**Primary concepts:** RTM, intraday, adherence, action matrix, outage, VTO, OT, service-level action.

**Exposure:** Practitioner by default; live employee/queue data restricted.

### 5.8 Routing and Multi-Skill — `routing-and-multiskill`

**Purpose:** Connect interactions to queues and Agents with the right skill logic.

**Subtopics:**

- `queue-groups-and-skills`: queue setup, skill links, unused/missing skills.
- `blended-routing`: automatic switching among work types.
- `multi-skilled-routing`: configured skill allocation and settings.
- `routing-strategies`: priority, severity, intelligent queue, history, preferred Agent, language/geography, callback/time.
- `fcr-and-transfer-reduction`: first-contact resolution and unnecessary transfer reduction.
- `routing-review-and-optimization`: setup checks, live monitoring, and AI-assisted skill management.

**Primary concepts:** queue, skill, blended, multi-skilled, priority, FCR, availability rate.

**Exposure:** Practitioner by default; current routing configuration restricted.

### 5.9 Vacation and Time-Off Planning — `vacation-and-timeoff`

**Purpose:** Balance employee vacation access, fairness, legal rules, and capacity stability.

**Subtopics:**

- `vacation-slots`: derive daily availability from capacity coverage.
- `accrual-and-forecast`: accrued and future vacation need.
- `rolling-periods`: quarterly rolling visibility and new-hire forecasts.
- `booking-and-approval`: real-time slot approval, change, cancellation, monitoring.
- `prioritization`: legal rules, family situation, absenteeism, FCFS, seniority, rotation, random, points.
- `peak-period-controls`: high season and critical business periods.

**Primary concepts:** vacation slot, accrual, prioritization, rolling period, legal restriction.

**Exposure:** General fairness/process concepts may be normal-user; personal requests, balances, and local legal rules are scoped/restricted.

### 5.10 Financial and Commercial WFM — `financial-and-commercial-wfm`

**Purpose:** Explain how WFM assumptions affect revenue, direct cost, gross margin, and EBITDA.

**Subtopics:**

- `billing-models`: transaction, transaction hour/minute, production hour/minute, present hour, employed FTE, sale, amount collected, workstation, project, portfolio, blended.
- `contractual-billing-assumptions`: billable definition, threshold/cap, NHT, bonus/malus, rate card.
- `hourly-financial-model`: revenue, intercompany costs, direct costs, GM, SG&A, EBITDA.
- `direct-cost-pph`: direct cost per present hour and cost categories.
- `optimized-gm`: scenario sensitivity and assumption comparison across pricing, commitment, capacity, schedule, and actuals.
- `operational-efficiency`: actual versus pricing/commitment/reforecast revenue/hour and cost/hour gaps.

**Primary concepts:** billing model, billable, Direct Cost/PPH, GM, EBITDA, OEI, AHT cap.

**Exposure:** High-level educational concepts may be normal-user; rate cards, contracts, commercial assumptions, and account GM results require Finance/contract scope.

### 5.11 Governance, Reporting, and Audit — `governance-reporting-and-audit`

**Purpose:** Make WFM work measurable, reconciled, reviewed, and accountable.

**Subtopics:**

- `capacity-dashboard`: weekly/monthly six-month view, stages, coverage, resources.
- `short-term-plan`: interval requirement versus schedules and actuals.
- `schedules-convenience`: preferences, fairness, vacation, changes, shift variance.
- `rtm-plan-versus-actual`: near-real-time and end-of-day reconciliation.
- `wfm-gaps-monitoring`: stage-by-stage hourly model and financial gaps.
- `adherence-dashboard`: scheduled versus present hours and infractions.
- `team-structure-and-sizing`: roles, ratios, scorecards, RACI, learning.
- `meetings-and-cadence`: forecast, capacity, schedules, RTM, operations performance, financial projections.
- `process-audit`: audit grid, evidence, internal efficiency, and audit KPIs.

**Primary concepts:** reconciliation, coverage, adherence, RACI, scorecard, audit evidence, meeting cadence.

**Exposure:** Curated learning content may be WFM practitioner; audit controls, contacts, and evidence records are admin-only.

**Coverage warning:** The detailed audit KPI list from the source PDF is image-based and remains `SOURCE_PARTIAL` until manually transcribed and approved.

### 5.12 Operational Data, Tools, and Model Lineage — `operational-data-and-tools`

**Purpose:** Catalog the data structures and implementation artifacts that support WFM models without presenting them as user-facing knowledge.

**Subtopics:**

- `source-file-structure`: workbook/sheet/table/range/defined-name inventory.
- `raw-operational-data`: historical, export, attendance/status, and training rows.
- `transformation-and-reporting`: query, normalized capacity, PBI, EPS, summary, gap, and dashboard logic.
- `model-parameters`: manual input cells, local assumptions, period headers, status mappings.
- `data-quality-and-errors`: `#REF!`, `#N/A`, `#VALUE!`, external references, stale caches, duplicate headers.
- `source-lineage`: source version, location, extraction confidence, and transformations.
- `tool-and-access-governance`: internal tools, admin links, contacts, and role boundaries.

**Exposure:** Restricted. These records support admins, source owners, and data stewards, not normal-user Q&A.

## 6. Validation of Suggested User Categories

The user's proposed terms were checked against the supplied files. They are mapped as follows:

| Suggested term | Taxonomy decision | Evidence / caveat |
|---|---|---|
| Forecasting | Core domain | Direct procedure chapter and workbook forecast/projection fields. |
| Capacity Planning | Core domain | Direct procedure chapter and requirement/staffing/capacity sheets. |
| Staffing | Core domain `staffing-and-training` | Strong workbook coverage and recruitment/training guidance. |
| Scheduling | Core domain | Direct procedure chapter and schedule models. |
| Intraday Management | Capability under `real-time-management` | Same operational area as RTM; avoid duplicate top-level domains. |
| Real-Time Management | Core domain | Direct procedure chapter and operations dashboards. |
| Service Level | Subtopic under workload/queue metrics and RTM | Directly used in the RTM action matrix and gap monitoring; not a standalone procedure chapter. |
| AHT | Subtopic under workload/contact metrics | Direct hourly model, forecasting, capacity, RTM, and workbook fields. |
| ASA | Candidate subtopic, not source-validated | Not found as a first-class defined concept in the supplied source set; add only after an approved source or owner definition is provided. |
| Occupancy | Subtopic under workload/contact metrics | Directly defined and distinguished from utilization. |
| Shrinkage | Cross-cutting subtopic | Directly defined; connects workload, capacity, staffing, scheduling, and RTM. |
| Adherence | Subtopic under RTM and governance/reporting | Directly used in RTM, dashboards, and audit/reporting guidance. |
| Forecast Accuracy | Subtopic under forecasting and governance | Direct forecasting and report-review coverage. |
| FTE | Cross-cutting concept under foundations/capacity/staffing | Directly defined and used throughout the workbooks. |
| Workload | Cross-cutting concept under workload/capacity | Represented by transaction/production/present/scheduled hours; no separate chapter needed. |
| Erlang C | Method subtopic under forecasting/capacity | Directly named as an availability/staffing method; retain its limitations. |
| Performance Management | Candidate/adjacent capability | Scorecards and performance monitoring appear, but a complete performance-management process is not present in the supplied corpus. Do not make it a core domain yet. |

## 7. Categories

Categories should support navigation and role-based learning without changing semantic meaning. Initial categories:

| Category key | Audience | Contents |
|---|---|---|
| `learner-foundations` | All learners | Approved definitions, core concepts, simple examples, basic quizzes. |
| `wfm-practitioner-playbook` | WFM practitioners | Procedures, formulas, capacity, forecasting, scheduling, RTM, routing, vacation. |
| `wfm-leadership-and-governance` | WFM leads/managers | Governance, team sizing, meeting cadence, reports, GM/OEI. |
| `calculator-guides` | Practitioners | Formula assumptions, input definitions, guardrails, and worked calculations. |
| `scenario-lab` | Practitioners/learners | Sanitized scenarios and decision questions. |
| `assessment-library` | Learners/reviewers | Approved questions, quizzes, answer explanations. |
| `account-local-guidance` | Authorized account users | Scoped local rules, assumptions, and examples. |
| `source-and-data-administration` | WFM/data admins | Provenance, source diagnostics, raw-data catalog, conflicts, and approval queue. |
| `audit-administration` | Audit admins | Restricted audit evidence, grid, KPI, and compliance workflow. |

Category access must never grant access beyond the underlying content sensitivity and scope.

## 8. Controlled Tag Vocabulary

Tags are optional facets, but high-risk classifications should be mirrored by structured fields.

### Authority and lifecycle

`global-standard`, `account-rule`, `local-operating-model`, `derived-model`, `illustrative-example`, `raw-operational`, `draft`, `historical`, `approved`, `superseded`, `retired`.

### Quality and review

`needs-owner-review`, `conflict`, `source-partial`, `broken-reference`, `external-reference`, `cached-value`, `image-based`, `duplicate-source`, `formula-tested`, `formula-untested`.

### Content type

`article`, `definition`, `concept`, `procedure`, `formula`, `calculation`, `worked-example`, `scenario`, `faq`, `question`, `quiz`.

### Time and unit basis

`interval`, `daily`, `weekly`, `monthly`, `quarterly`, `annual`, `hours`, `fte`, `transactions`, `rate`, `percentage`.

### Operational context

`phone`, `chat`, `email`, `back-office`, `queue`, `skill`, `site`, `lob`, `language`, `training`, `nesting`, `new-hire`, `support-role`, `vacation`.

### Audience and sensitivity

`normal-user`, `wfm-practitioner`, `wfm-admin`, `finance-contract`, `hr-legal`, `data-privileged`, `audit-admin`.

Free-text tags should not be allowed in released content. New tags require an owner, definition, group, and deprecation policy.

## 9. Relationship Predicates

Use explicit directed predicates between topics or knowledge entities:

| Predicate | Meaning |
|---|---|
| `BROADER_THAN` / `NARROWER_THAN` | Taxonomy hierarchy outside parent field. |
| `RELATED_TO` | Useful association without dependency. |
| `PREREQUISITE_FOR` | Knowledge required before another item. |
| `USES_FORMULA` | Procedure/calculation/question uses a formula. |
| `DERIVED_FROM` | Content or calculation is derived from source/content. |
| `EXAMPLE_OF` | Worked example illustrates a concept/formula/procedure. |
| `APPLIES_TO` | Content applies to a scope, metric, or stage. |
| `CONTRASTS_WITH` | Deliberate distinction such as occupancy versus utilization. |
| `CONFLICTS_WITH` | Competing statements; must also have conflict record. |
| `SUPERSEDES` | New version replaces an earlier one for the same scope. |

`CONTRADICTS` and `SUPERSEDES` require an owner decision; they are never inferred solely from text similarity.

## 10. Assignment Rules

1. Each released knowledge version gets exactly one primary domain/topic and may have multiple secondary topics.
2. Definitions usually receive one primary concept topic, plus related metric/process topics where needed.
3. Procedures receive the domain they execute and secondary topics for input/output concepts.
4. Formulas receive the primary metric/waterfall topic, a formula tag, unit/time tags, and the applicable scope.
5. Worked examples receive the topic of the formula/process plus `illustrative-example` or `account-rule` authority.
6. Scenarios receive the operational domain, decision stage, and relevant KPI topics.
7. Questions inherit the primary topic from their learning objective and retain direct evidence links.
8. Raw and admin artifacts receive the restricted operational-data domain even when they contain formulas that resemble learner content.
9. Account/local content must never be tagged `global-standard` unless a reviewer explicitly promotes it.
10. `ASA` and `Performance Management` remain candidate areas until additional approved evidence is added.

## 11. Taxonomy Change Control

Any new domain, renamed node, merge, split, alias, or deprecation requires:

- owner and rationale;
- source evidence or a documented product need;
- impact review for knowledge, questions, quizzes, and reports;
- migration plan for existing links;
- approval and effective date;
- audit-log event;
- preservation of the old key as a deprecated alias where search compatibility is needed.

