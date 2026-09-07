# WFM Quiz and Assessment Engine

## Scope

The quiz engine provides learner-facing practice using approved question versions from the WFM
Question Bank. It is server-scored and keeps answer keys out of all in-progress responses.

The learner UI is available at `/quiz`.

## Quiz flow

```text
Start request
  -> approved question pool
  -> secure random selection and option order
  -> protected IN_PROGRESS attempt
  -> learner-safe question payload
  -> one server-side submission
  -> score and topic aggregation
  -> SUBMITTED result, explanations, and incorrect-answer review
  -> historical progress
```

## Start API

`POST /api/quizzes`

```json
{
  "user_id": "employee-1",
  "topic": "capacity-planning",
  "difficulty": "INTERMEDIATE",
  "number": 10
}
```

Topic and difficulty may be blank to include all eligible approved questions. The number is
bounded to 1–50. Selection uses `secrets.SystemRandom`, removes duplicate question identities,
and randomizes multiple-choice/true-false option order before persisting the attempt snapshot.

The response includes a one-time `access_token` and learner-safe questions. It deliberately omits:

- `correct_answer`;
- `explanation`;
- `source_references`; and
- internal question version IDs.

The token is stored only as a SHA-256 hash. The database file is restricted to owner read/write
permissions where the operating system permits it.

## Submission API

`POST /api/quizzes/{attempt_id}/submit`

```json
{
  "user_id": "employee-1",
  "access_token": "returned-only-when-the-attempt-started",
  "answers": [
    {"position": 1, "answer": "..."},
    {"position": 2, "answer": "True"}
  ]
}
```

The server rejects missing, extra, duplicate, out-of-range, malformed, or repeat submissions.
The client cannot submit an `is_correct` value to influence scoring; that field is ignored.
Correct answers are loaded from the immutable question version stored on the server.

Scoring rules are deterministic:

- Multiple choice and true/false require a valid displayed option and exact normalized matching.
- Calculation answers compare validated numeric values with a small fixed tolerance.
- Short-answer and scenario answers use normalized exact matching against the approved answer key.
- Blank answers are recorded as incorrect; malformed answer objects are rejected.

## Results and progress

After submission, the response includes:

- total and correct counts;
- score percentage;
- each submitted answer and correctness;
- correct answers and explanations;
- source references for review;
- an `incorrect_questions` list; and
- score by topic.

Historical endpoints:

- `GET /api/users/{user_id}/quiz-history?limit=10`
- `GET /api/users/{user_id}/quiz-performance`

The database maintains per-user, per-topic totals for attempts, answered questions, correct
answers, average score, last score, and last attempt time. Attempt rows preserve the selected
question version and randomized option order so a later question-bank edit cannot change a
completed attempt.

## Approval and visibility

Quiz selection requires:

1. question version status `APPROVED`;
2. at least one valid source reference;
3. both source lifecycle and approval status approved;
4. no blocked source quality flags; and
5. no privileged or admin-only source sensitivity.

Draft, in-review, rejected, archived, privileged, and unapproved questions are never selected for
normal quiz attempts.

## Current authentication boundary

The per-attempt token protects an attempt in the current local implementation. User identity is
currently supplied by the client because platform authentication has not yet been implemented.
Before wider deployment, bind `user_id` to the authenticated identity at the API boundary and
protect history/performance routes with that identity. Do not treat the local user-ID field as a
replacement for authentication.
