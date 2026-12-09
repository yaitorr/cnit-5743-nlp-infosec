---
updated_date: '2026-12-09T03:00:46Z'
id: decision-82
title: >-
  The d1 question set moves to version 3, taking the nine wording changes from
  the TASK-12 answerability review, and is frozen for the PAN-2012 run
date: '2026-12-08T21:42:40Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-12 AC #4 asked whether each question can be answered from a prefix using only what is written. The review found that q01, q02, q04, q07, q08, q09, q12, q14 and q15 used intent words or vague terms d1 cannot see in the text, and proposed concrete markers instead. The d1 run on PAN-2012 starts on 2026-12-09 and any later change to a question means scoring again from the beginning.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The assignee (David, 2026-12-08) accepted all nine changes. q01 names the age markers (stated age, birth year, grade below college, school level); q02 lists the details asked for; q04 drops intent and 'between peers'; q07 and q08 turn on the same speaker moving in steps; q09 adds deleting or hiding messages; q12 excludes meeting someone already seen in daily life; q14 lists concrete in-game threats; q15 turns on the request returning after a refusal, including guilt, 'you owe me' and self-harm threats. The version is 3 and its hash is pinned (decision-64). No weight in the alert rule changes. The set is frozen for the run.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Results carry version 3. The TASK-13 comparison of sharper wording for the overlapping pairs is dropped for the PAN-2012 run: it needs two d1 runs on the validation carve-out, and scoring starts on 2026-12-09. If it is revisited later, adopting that wording would mean version 4. A self-harm threat (q15) adds to the weighted score but cannot send a chat to review on its own; when it contributes to an alert, reviewers need a route for a speaker in genuine distress (policy analysis). The idea of a separate question on meeting somewhere non-public is not added; it would need its own question and decision.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep version 2 and give reasons for leaving the changes out. Accept only some of the nine.
<!-- SECTION:ALTERNATIVES:END -->

