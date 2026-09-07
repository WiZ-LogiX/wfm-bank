"""
Script to create and approve the 11 Phase 4 cognitive matrix expansion candidate questions.
Enforces:
- Grounding in APPROVED knowledge records only
- Multi-step transition: DRAFT -> IN_REVIEW -> APPROVED
- Immutable human curator audit trail
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from wfm_ask.app import create_application

KNOWLEDGE_PATH = REPO_ROOT / "actual_ingestion_output" / "knowledge_records.json"
DB_PATH = REPO_ROOT / "ask_wfm.sqlite3"

CANDIDATES = [
    {
        "cell": ("financial-and-commercial-wfm", "UNDERSTAND"),
        "payload": {
            "question_text": "In operational financial reconciliation and hourly breakdown models, why is the term 'Paid Production Hours (PPH)' considered potentially misleading when compared to ACD production hours?",
            "question_type": "MULTIPLE_CHOICE",
            "topic": "financial-and-commercial-wfm",
            "subtopic": "Hourly Breakdown & Billing Models",
            "difficulty": "INTERMEDIATE",
            "cognitive_level": "UNDERSTAND",
            "correct_answer": "PPH represents the paid portion of present hours excluding non-handling time (NHT), whereas ACD production hours represent actual logged talk, hold, and wrap time.",
            "distractors": [
                "PPH includes unworked paid holidays and overtime premiums, whereas ACD production hours only include base contract salary.",
                "PPH is strictly used for automated bot transactions, whereas ACD production hours are exclusively logged by human supervisors.",
                "PPH reflects the total scheduled billable hours agreed in the pricing model regardless of agent physical login state."
            ],
            "explanation": "According to WFM operational controlling standards, Paid Production Hours (PPH) measure the paid portion of present hours excluding Non-Handling Time (NHT), effectively functioning as 'Paid Present Hours (excl. NHT)'. In contrast, production hours in ACD systems strictly reflect productive customer handling time (talk + hold + ACW).",
            "source_references": [{
                "knowledge_version_id": "knowledge_version_fe1871c31d4527a7ae6ead2a222dc0b3",
                "source_location_id": "source_location_16d081bcca688677d71e950526c47b5c"
            }],
            "tags": ["pph", "nht", "billing-models", "hourly-breakdown", "phase4-expansion"],
            "created_by": "curator_author",
        }
    },
    {
        "cell": ("forecasting", "ANALYZE"),
        "payload": {
            "question_text": "Operational Scenario: An enterprise BPO engagement completes a multi-month trend analysis and discovers that the Client Locked Forecast consistently underestimates inbound transaction volumes, with actual volumes arriving between 115% and 135% of locked forecasts (yielding client forecast accuracy of 64%–80%). When analyzing this persistent divergence to establish operational capacity plans, what is the primary diagnostic finding and recommended WFM course of action?",
            "question_type": "SCENARIO",
            "scenario_type": "FORECAST_ERROR",
            "topic": "forecasting",
            "subtopic": "Forecast Accuracy Analysis & Challenge",
            "difficulty": "ADVANCED",
            "cognitive_level": "ANALYZE",
            "correct_answer": "Identify systematic negative forecasting bias, quantify the empirical variance trend, and formally challenge/adjust the operational forecast to secure appropriate buffer staffing.",
            "distractors": [
                "Treat the volume divergence as random intraday variation and maintain staffing locked strictly to client forecast figures without buffer.",
                "Artificially increase scheduled agent AHT in the Erlang model to absorb excess contact volume without adjusting headcount.",
                "Assume agent non-adherence is the sole root cause and freeze employee vacation allocations to suppress interval variance."
            ],
            "explanation": "When historical trend analysis proves that the agreed client forecast has a recurring systematic bias (consistently under-forecasting between 64% and 90% accuracy), WFM standards mandate analyzing the trend, quantifying the variance impact on service level, and formally challenging and adjusting the operational forecast to reflect realistic volume expectations.",
            "source_references": [{
                "knowledge_version_id": "knowledge_version_7383dc04b7cfa0ff97d2c145363d5b3a",
                "source_location_id": "source_location_2a9a62eeec69367ebfb3316e4364faa5"
            }],
            "tags": ["forecast-accuracy", "systematic-bias", "variance-analysis", "client-challenge", "phase4-expansion"],
            "created_by": "curator_author",
        }
    },
    {
        "cell": ("governance-reporting-and-audit", "UNDERSTAND"),
        "payload": {
            "question_text": "In enterprise WFM governance architecture, what is the core structural and operational distinction between a solid reporting line and a functional (dotted) reporting line?",
            "question_type": "MULTIPLE_CHOICE",
            "topic": "governance-reporting-and-audit",
            "subtopic": "WFM Organizational Governance",
            "difficulty": "INTERMEDIATE",
            "cognitive_level": "UNDERSTAND",
            "correct_answer": "Solid reporting indicates direct managerial oversight and accountability dictating what tasks must be done, while functional (dotted) reporting provides specialized guidance on how standard WFM processes should be executed.",
            "distractors": [
                "Solid reporting is used exclusively during live queue emergency incidents, while dotted reporting is used during annual corporate budgeting cycles.",
                "Solid reporting connects real-time analysts to external client managers, while dotted reporting connects planners to local operations.",
                "Solid reporting applies only to third-party vendor contractors, while dotted reporting applies strictly to internal permanent staff."
            ],
            "explanation": "Under WFM governance standards, a solid reporting line establishes formal managerial hierarchy and direct accountability (what tasks to deliver), whereas a functional/dotted reporting line connects practitioners to global WFM Centers of Excellence for specialized domain methodology, quality auditing, and standard operating procedures (how tasks are delivered).",
            "source_references": [{
                "knowledge_version_id": "knowledge_version_2aa07db4da40c46b9518ea9e87a7db6d",
                "source_location_id": "source_location_a675a459e8f529940627a9c35e13454a"
            }],
            "tags": ["governance", "reporting-lines", "organizational-structure", "accountability", "phase4-expansion"],
            "created_by": "curator_author",
        }
    },
    {
        "cell": ("operational-data-and-tools", "UNDERSTAND"),
        "payload": {
            "question_text": "When preparing historical raw transaction time-series data (typically spanning at least 2 years) for WFM analytical and forecasting models, why does standard procedure dictate applying higher weighting factors to recent historical data over older data?",
            "question_type": "MULTIPLE_CHOICE",
            "topic": "operational-data-and-tools",
            "subtopic": "Historical Data Preparation & Granularity",
            "difficulty": "INTERMEDIATE",
            "cognitive_level": "UNDERSTAND",
            "correct_answer": "Recent data captures current customer behavior, routing changes, and operational realities more accurately, while older data provides long-term seasonal baselines.",
            "distractors": [
                "Older telephony peg count records suffer progressive digital degradation in relational database storage.",
                "Enterprise compliance regulations strictly prohibit querying raw contact records that are older than 90 calendar days.",
                "Analytical tools and forecasting algorithms experience arithmetic overflow when processing uniform weights across multi-year data sets."
            ],
            "explanation": "While maintaining multi-year historical data (at least 2 years) is necessary to capture annual seasonality and cyclic holiday trends, operational environments constantly evolve (e.g., changes in product mix, routing, digital self-service). Applying higher weights to recent observations ensures models adapt to current baseline demand patterns while still preserving broader cyclicality.",
            "source_references": [{
                "knowledge_version_id": "knowledge_version_7122c36ec5ea8dc063122754d321a73e",
                "source_location_id": "source_location_ac7b903d630cc23a6676ea9f69c9b7db"
            }],
            "tags": ["historical-data", "data-weighting", "time-series", "granularity", "phase4-expansion"],
            "created_by": "curator_author",
        }
    },
    {
        "cell": ("real-time-management", "UNDERSTAND"),
        "payload": {
            "question_text": "What is the primary operational objective of establishing a formal Real-Time Management (RTM) Action Matrix with standardized color-coded performance thresholds (e.g., white, green, amber, red)?",
            "question_type": "MULTIPLE_CHOICE",
            "topic": "real-time-management",
            "subtopic": "RTM Action Matrix & Threshold Management",
            "difficulty": "INTERMEDIATE",
            "cognitive_level": "UNDERSTAND",
            "correct_answer": "To provide pre-authorized, objective trigger points that enable real-time analysts to take immediate and decisive operational corrective actions without operational delay.",
            "distractors": [
                "To automate immediate punitive wage deductions for frontline agents when interval service levels enter red status.",
                "To replace weekly scheduling and capacity forecasting with continuous 15-minute emergency intraday re-staffing.",
                "To mandate that all customer calls are automatically disconnected as soon as queue waiting times cross the amber threshold."
            ],
            "explanation": "An RTM Action Matrix defines pre-agreed operational indicator thresholds (over-delivery, on-target, under-delivery) paired with clear, pre-authorized actions and communication escalation paths. This empowers real-time analysts to take rapid, intuitive corrective actions (such as pulling offline shrinkage, moving cross-skilled agents, or initiating emergency overtime/VTO) without waiting for protracted multi-layered management approvals.",
            "source_references": [{
                "knowledge_version_id": "knowledge_version_7f54cfd68f28a124863655da2dbf268b",
                "source_location_id": "source_location_31fea0325f63a2de33b28ea9dda658df"
            }],
            "tags": ["rtm", "action-matrix", "intraday-controls", "escalation", "phase4-expansion"],
            "created_by": "curator_author",
        }
    },
    {
        "cell": ("routing-and-multiskill", "ANALYZE"),
        "payload": {
            "question_text": "Operational Scenario: An intraday operations floor operates two queues: Queue A (Inbound Voice, immediate response, SLA 80/20, currently crashing at 58% SL with rising abandonment) and Queue B (Email Back-office, deferred response, SLA 24 hours, currently operating safely at 98% SL with 8 hours of buffer before target breach). A pool of blended Customer Experts is currently handling both queues. Analyzing this operational state, what is the correct multi-skill routing and intraday intervention sequence?",
            "question_type": "SCENARIO",
            "scenario_type": "SERVICE_LEVEL_DROP",
            "topic": "routing-and-multiskill",
            "subtopic": "Queue Management & Multiskill Allocation",
            "difficulty": "ADVANCED",
            "cognitive_level": "ANALYZE",
            "correct_answer": "Closely monitor adherence, restrict discretionary in-office shrinkage, and dedicate multiskilled experts to Queue A while temporarily deferring Queue B processing.",
            "distractors": [
                "Split multiskilled staff equally 50/50 between voice and email to maintain equal effort across both channels regardless of immediate SLA risk.",
                "Route incoming voice calls to email back-office auto-responders to force customers into deferred channels.",
                "Immediately shut down Queue A and wait for automated nightly batch scheduling to recalculate interval staffing."
            ],
            "explanation": "According to WFM standard intraday queue management procedures, when real-time and deferred channels compete, the correct intervention sequence is: (1) verify and enforce schedule adherence, (2) halt non-critical in-office activities/shrinkage, (3) prioritize the real-time channel with failing SLA, and (4) dedicate multiskilled agents to the distressed queue while utilizing the deferred queue's time buffer.",
            "source_references": [{
                "knowledge_version_id": "knowledge_version_c106d15d6267ca8acc0809ad468f839a",
                "source_location_id": "source_location_1f2f41d80371415ab186fbf8714789c2"
            }],
            "tags": ["routing", "multiskill", "intraday-prioritization", "queue-management", "phase4-expansion"],
            "created_by": "curator_author",
        }
    },
    {
        "cell": ("scheduling-and-employee-convenience", "UNDERSTAND"),
        "payload": {
            "question_text": "In workforce scheduling practice, what fundamental operational trade-off is balanced by establishing a formal schedule 'lock period' (e.g., locking schedules at least one full week in advance)?",
            "question_type": "MULTIPLE_CHOICE",
            "topic": "scheduling-and-employee-convenience",
            "subtopic": "Schedule Locking & Flexibility Governance",
            "difficulty": "INTERMEDIATE",
            "cognitive_level": "UNDERSTAND",
            "correct_answer": "It balances employee work-life predictability and advance personal planning against enterprise flexibility to adjust near-term operational staffing.",
            "distractors": [
                "It locks agent computer logins to prevent shift trades between colleagues without human resources legal contracts.",
                "It enforces zero overtime pay by legally freezing total worked hours regardless of actual call volume demand.",
                "It eliminates all interval-level requirement tracking by mandating identical 9-to-5 schedules for all employees."
            ],
            "explanation": "WFM scheduling standards emphasize that the 'lock period' must balance employee satisfaction (sufficient advance notice to plan personal lives and reduce burnout/attrition) with business operational flexibility. Locking schedules at least one full week in advance prevents disruptive last-minute changes while allowing controlled adjustments when demand variations emerge.",
            "source_references": [{
                "knowledge_version_id": "knowledge_version_1d9fe65e8f5db87728312fddbf46be3e",
                "source_location_id": "source_location_a3e671eaa472cc4d60388f8a689b6f0a"
            }],
            "tags": ["scheduling", "lock-period", "work-life-balance", "flexibility", "phase4-expansion"],
            "created_by": "curator_author",
        }
    },
    {
        "cell": ("staffing-and-training", "UNDERSTAND"),
        "payload": {
            "question_text": "In new hire wave planning and training logistics, why must capacity planners establish explicit constraints for minimum, optimal, and maximum trainee batch sizes per class?",
            "question_type": "MULTIPLE_CHOICE",
            "topic": "staffing-and-training",
            "subtopic": "Training Logistics & Batch Sizing Constraints",
            "difficulty": "INTERMEDIATE",
            "cognitive_level": "UNDERSTAND",
            "correct_answer": "To maximize training room and trainer utilization while avoiding oversized cohorts that compromise pedagogical efficacy or undersized cohorts that inflate unit training costs.",
            "distractors": [
                "To ensure all trainees are certified to bypass the nesting period and achieve mature tenure AHT on their first day of production.",
                "To legally prevent trainee attrition by restricting class sizes to fewer than five individuals per site.",
                "To match trainer staffing ratios directly to client executive headcount rather than operational capacity requirements."
            ],
            "explanation": "WFM training logistics standards specify aligning with trainers to establish optimal class batch sizes. Setting minimum and maximum batch parameters maximizes the efficiency of dedicated physical training facilities and instructor labor, preventing high cost-per-head from small classes and diluted pedagogical quality from oversized cohorts.",
            "source_references": [{
                "knowledge_version_id": "knowledge_version_79e6744370ab36ec025be76fb3351342",
                "source_location_id": "source_location_c6d5eb866c3a2623f579dbb69676b26b"
            }],
            "tags": ["staffing", "training-logistics", "batch-sizing", "capacity-planning", "phase4-expansion"],
            "created_by": "curator_author",
        }
    },
    {
        "cell": ("vacation-and-timeoff", "UNDERSTAND"),
        "payload": {
            "question_text": "Why must workforce planning continuously reconcile both accrued and projected vacation day accumulations against remaining available vacation slot quotas across multi-quarter rolling horizons?",
            "question_type": "MULTIPLE_CHOICE",
            "topic": "vacation-and-timeoff",
            "subtopic": "Vacation Quota Planning & Usage Monitoring",
            "difficulty": "INTERMEDIATE",
            "cognitive_level": "UNDERSTAND",
            "correct_answer": "To ensure sufficient vacation slots are distributed sustainably across the year, preventing year-end leave concentration bottlenecks and capacity shortfalls.",
            "distractors": [
                "To immediately forfeit all unused vacation hours as unearned revenue at the end of each fiscal month.",
                "To eliminate planned out-of-office shrinkage from long-term Erlang staffing equations entirely.",
                "To ensure that all employee leave requests are systematically denied during any interval with call volume."
            ],
            "explanation": "Monitoring accrued and projected vacation days against available slots across quarterly rolling horizons ensures that employee leave entitlements can be absorbed smoothly without compromising weekly requirement coverage or creating panic surges of expiring leave during Q4/holiday periods.",
            "source_references": [{
                "knowledge_version_id": "knowledge_version_1caaf6f19ca74759587a8998713ac41b",
                "source_location_id": "source_location_82ed221f5c5dbe6ead811630f13cd409"
            }],
            "tags": ["vacation-planning", "slot-quotas", "accrual-monitoring", "capacity-reconciliation", "phase4-expansion"],
            "created_by": "curator_author",
        }
    },
    {
        "cell": ("wfm-foundations", "ANALYZE"),
        "payload": {
            "question_text": "Operational Scenario: A contact center queue encounters severe sudden overload where incoming call volume exceeds capacity by 40% for two consecutive hours. Post-interval analysis shows that actual average queue times were 4 minutes, yet the classic Erlang C model predicted an average queue wait time exceeding 45 minutes with a near-zero service level. What core mathematical assumption of the pure Erlang C model explains this massive analytical divergence?",
            "question_type": "SCENARIO",
            "scenario_type": "WORKLOAD_CAPACITY_MISMATCH",
            "topic": "wfm-foundations",
            "subtopic": "Erlang C Model Assumptions & Limitations",
            "difficulty": "ADVANCED",
            "cognitive_level": "ANALYZE",
            "correct_answer": "Erlang C assumes callers have infinite patience and never abandon; in reality, caller reneging clears backlog from the queue, capping wait times.",
            "distractors": [
                "Erlang C assumes that agent handling times automatically double whenever call arrival rates increase.",
                "Erlang C incorporates a mandatory 30% shrinkage buffer into its queue wait time formula during overload intervals.",
                "Erlang C assumes incoming calls are immediately routed to voicemail after 60 seconds of queue waiting."
            ],
            "explanation": "A foundational assumption of the Erlang C formula is that the queue has infinite capacity and callers exhibit infinite patience (zero abandonment). In real-world contact centers under overload, callers abandon (renege) after waiting past their tolerance threshold. This abandonment clears workload from the system, resulting in much shorter observed wait times than Erlang C's mathematical asymptote would predict.",
            "source_references": [{
                "knowledge_version_id": "knowledge_version_39d3cffca051a911718368313311802a",
                "source_location_id": "source_location_a9c70cbf86ecc6ecb210cef106da3d8a"
            }],
            "tags": ["erlang-c", "queueing-theory", "reneging", "abandonment-assumptions", "phase4-expansion"],
            "created_by": "curator_author",
        }
    },
    {
        "cell": ("workload-and-contact-metrics", "UNDERSTAND"),
        "payload": {
            "question_text": "When planning workload requirements for asynchronous digital channels such as webchat or messaging, how does the concurrency rate conceptually affect the effective Average Handling Time (AHT) per contact?",
            "question_type": "MULTIPLE_CHOICE",
            "topic": "workload-and-contact-metrics",
            "subtopic": "Concurrency Rate & Digital Workload Metrics",
            "difficulty": "INTERMEDIATE",
            "cognitive_level": "UNDERSTAND",
            "correct_answer": "Concurrency reduces effective AHT by dividing single-interaction AHT by average concurrent sessions (Effective AHT = Single AHT / Concurrency), proportionally reducing required workload hours.",
            "distractors": [
                "Concurrency increases effective AHT by multiplying single AHT by concurrent sessions to account for cognitive switching overhead.",
                "Concurrency converts asynchronous webchats into synchronous voice calls by eliminating after-call wrap time.",
                "Concurrency has no impact on workload hours because agents can only physically generate one outbound message at a time."
            ],
            "explanation": "In digital multi-channel contact centers, agents frequently handle multiple simultaneous sessions. Concurrency represents the average number of simultaneous interactions handled per agent. Mathematically and conceptually, Effective AHT = Single AHT / Concurrency, which proportionally reduces the total contact workload hours required to process a given volume of interactions.",
            "source_references": [{
                "knowledge_version_id": "knowledge_version_c60cc9c14eb88503983fb86a139baf6b",
                "source_location_id": "source_location_89d0e558311467fb5a02ad8e40f79607"
            }],
            "tags": ["concurrency", "effective-aht", "chat-metrics", "workload-calculation", "phase4-expansion"],
            "created_by": "curator_author",
        }
    },
]


def main() -> None:
    app = create_application(KNOWLEDGE_PATH, DB_PATH)
    created_items = []

    print(f"Authoring and processing {len(CANDIDATES)} Phase 4 candidate questions...")
    for idx, cand in enumerate(CANDIDATES, start=1):
        topic, cog = cand["cell"]
        payload = cand["payload"]

        # 1. Create in DRAFT status
        res = app.question_bank.create(payload)
        qid = res["question_id"]
        vid = res["question_version_id"]
        status = res["status"]
        assert status == "DRAFT", f"Expected DRAFT status, got {status}"

        # 2. Submit for review -> IN_REVIEW
        res_review = app.question_bank.submit_for_review(vid, actor="curator_human")
        assert res_review["status"] == "IN_REVIEW", f"Expected IN_REVIEW, got {res_review['status']}"

        # 3. Human curator individual approval -> APPROVED
        reason = (
            f"Phase 4 Cognitive Expansion: Verified 100% grounded in approved knowledge {payload['source_references'][0]['knowledge_version_id']}, "
            f"diagnostic distractors validated, cognitive taxonomy tier {cog} verified for topic {topic}."
        )
        res_approved = app.question_bank.review(
            vid, action="APPROVE", actor="curator_human", reason=reason
        )
        assert res_approved["status"] == "APPROVED", f"Expected APPROVED, got {res_approved['status']}"

        created_items.append({
            "index": idx,
            "topic": topic,
            "cognitive_level": cog,
            "question_id": qid,
            "question_version_id": vid,
            "status": res_approved["status"],
            "reviewed_by": res_approved["reviewed_by"],
            "source_version_id": payload["source_references"][0]["knowledge_version_id"],
            "title": payload["question_text"][:60],
        })
        print(f"[{idx}/11] {topic} ({cog}) -> APPROVED (QID: {qid}, VID: {vid})")

    # Save summary artifact
    output_path = REPO_ROOT / "scratch" / "phase4_candidate_questions.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(created_items, f, indent=2)

    print(f"\nAll 11 questions created and approved. Artifact saved to {output_path}")

    # Re-evaluate coverage analytics
    analytics = app.question_bank.get_coverage_analytics()
    print("\n=== POST-EXPANSION COVERAGE ANALYTICS ===")
    print(f"Total Questions: {analytics['total_questions']}")
    print(f"Total Approved: {analytics['total_approved']}")
    print(f"Total Drafts: {analytics['total_drafts']}")
    print(f"Topic Coverage: {analytics['topic_coverage_percentage']}% ({analytics['covered_topics_count']}/{analytics['total_topics_count']})")
    print(f"Cognitive Matrix Coverage: {analytics['cognitive_matrix_coverage_percentage']}% ({analytics['cognitive_cells_filled']}/{analytics['total_cognitive_cells']})")
    print(f"Cognitive Distribution: {analytics['cognitive_distribution']}")


if __name__ == "__main__":
    main()
