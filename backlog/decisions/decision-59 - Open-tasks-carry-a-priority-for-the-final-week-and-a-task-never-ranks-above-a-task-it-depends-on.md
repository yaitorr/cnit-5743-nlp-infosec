---
updated_date: '2026-12-14T19:44:03Z'
id: decision-59
title: >-
  Open tasks carry a priority for the final week, and a task never ranks above a
  task it depends on
date: '2026-12-07T11:06:57Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The team keeps working until Monday 2026-12-14, then turns to the final report and the video. Fifteen tasks were open, none with a priority or an owner, so nothing said which work to drop if the week runs short. Backlog supports High, Medium and Low priorities natively (task edit --priority, task list --sort priority).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Priorities mean:

- High: must be done before the report and presentation.
- Medium: would strengthen the report and presentation.
- Low: optional.

A task never ranks above a task it depends on, so a High task's dependencies are all High or Done. Priorities are set backwards from what the report must answer (how early, who is wrongly flagged, what is retained), not task by task.

The privacy focus area must appear in the report, so TASK-16 is split: what Sentinel's saved index keeps and the comparison with d1's inputs move to TASK-29 (High, settled from the pinned code with no TASK-11 run), and TASK-16 keeps the inversion experiment (Medium). TASK-24 depends on TASK-29, TASK-11 and TASK-13 and is High.

Intended priorities:

- High: TASK-11, 12, 13, 15, 21, 23, 24, 25, 28, 29 (and TASK-22, which open pull request #27 finishes).
- Medium: TASK-16, 17, 18.
- Low: TASK-14, 26, 27.

TASK-21 was finished in pull request #17, so it needs no priority. TASK-22 is finished in open pull request #27 and is left untouched to avoid a conflict there. Every other open task has its priority set.

Agreed by Yai. The ranking covers David's tasks too (TASK-12, 21, 22, 23, 24), so David's agreement is given by approving the pull request that carries this decision. In its review David raised TASK-23 to High (who is wrongly flagged is one of the brief's three questions, and the bias section needs what the rates mean for the people flagged) and agreed to TASK-17 at Medium: the report states the review cost at the operating points from TASK-22 and the runs, and the calibrated comparison comes if time allows.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- The board sorts by priority, and the Medium and Low tasks are the ones to drop if the week runs short.
- The privacy section of the report rests on what Sentinel's index keeps (a saved index stores raw text as corpus.json), which needs no attack; the inversion result strengthens it if it arrives in time.
- The longest High chain runs through d1: TASK-21, 25, 12, then 13, which scores every prefix. TASK-15, 24 and 28 wait on TASK-13, and TASK-15 also has to obtain CONDA and needs a loader for it. A slip in d1 delays four High tasks; whether those may report Sentinel alone if TASK-13 is late is left open for the team.
- TASK-29 is mostly recording an existing finding (TASK-4, 2026-11-30) with code references, so its cost is small.
- With TASK-26 at Low, the two-environment rule (decision-32: every change passes in A and B) and TASK-11's threshold chosen in environment A likely hold to the end of the project.

Proposed brief edits, for the team to approve in the pull request that carries this decision (decision-55):

1. Section "What we'll measure", privacy focus area. Now: a saved Sentinel index already holds the raw text, so the sharper question is whether an embeddings-only index or a leaked embeddings file can be turned back into text. Contradiction: the inversion test is now optional, so the finding the report commits to is the retention one. New wording: "A saved Sentinel index keeps the raw text it was built from, so reading it needs no attack; we verify this from the pinned code and compare it with what d1 needs as input. Whether an embeddings-only index or a leaked embeddings file can be turned back into text (Vec2Text) is a stretch goal; if we don't run it, the report names it as an open question."
2. Section "Milestones", final milestone. Now: alongside, the review threshold and what it costs, cascade results, policy recommendations, and the dataset-gap design. Contradiction: calibration and the cascade are now optional. New wording for the alongside line: "Alongside: the review threshold and what it costs at the operating points we ran, policy recommendations, and the dataset-gap design for extremist recruitment; calibration and cascade results if time allows."

Edits 1 and 2 were approved by David in the review of pull request #30 and published in the brief on 2026-12-08.

Further proposed brief edits, for the team to approve in the pull request that carries them (decision-55):

3. Section "Milestones", Milestone 3. Now: "Alongside: the bias experiments (false positives on PAN-2012 and CONDA) and the embedding-inversion test." Contradiction: the inversion test is now a stretch goal, and the privacy work the report commits to is what a saved Sentinel index keeps. New wording: "Alongside: the bias experiments (false positives on PAN-2012 and CONDA), the privacy check of Sentinel's saved index, and the embedding-inversion test as a stretch goal."
4. Section "Suggested roles", Yai's list. Now: "The embedding-inversion privacy test." Contradiction: same as edit 3. New wording: "The privacy check of what a saved Sentinel index keeps, and the embedding-inversion test as a stretch goal."

Further proposed brief edit, from TASK-34 (carried in the pull request for TASK-34; decision-55):

5. Section "What we'll measure", bridge box. Now: "Calibration results tell a platform what a review threshold costs." Contradiction: this decision made calibration optional. New wording: "Results at the operating points we ran tell a platform what a review threshold costs: how many conversations humans must review and how many cases slip through; calibration sharpens this if time allows."

Edit 5 was approved by David in the review of pull request #42 and published in the brief on 2026-12-14.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- No priorities: leaves the choice of what to drop to whoever runs out of time first.
- Rating each task on its own: produced contradictions where a High task depended on a Medium one.
- Archiving TASK-14 (PANC): decision-47 leaves it open in case ChatCoder2 arrives, which Low (optional) already expresses.
- Keeping TASK-16 whole at High: puts the riskiest experiment on the critical path of the privacy section.
<!-- SECTION:ALTERNATIVES:END -->

