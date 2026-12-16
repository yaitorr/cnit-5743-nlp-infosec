---
id: TASK-17
title: Calibration and review-threshold analysis
status: To Do
assignee: []
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-16T10:12:27Z'
labels:
  - experiment
  - track-both
milestone: m-2
dependencies:
  - TASK-11
  - TASK-13
  - TASK-22
  - TASK-25
documentation:
  - >-
    backlog/decisions/decision-179 -
    TASK-16-TASK-17-TASK-18-and-TASK-43-close-unrun-at-the-end-of-the-tech-track-the-cascade-is-estimated-from-the-paired-counts-instead-amending-decision-106-item-4.md
priority: medium
type: task
ordinal: 17000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Calibration results tell a platform what a review threshold costs: how many conversations humans must review and how many positives slip through. This is the bridge between the technical results and the policy analysis.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Calibration measured for d1 probabilities and, where meaningful, Sentinel scores
- [ ] #2 For several thresholds: reviews per N conversations and missed positives, with caveats about PAN-2012 class balance
- [ ] #3 Presented in a form the policy lead can use directly
- [ ] #4 Calibration is also measured for the combined score the reviewer sees (the output of the TASK-25 rule), in addition to the per-question calibration in #1; the per-strategy contributions stay available as context
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 If code changed: ruff check and pytest pass
- [ ] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [ ] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [ ] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-07 (from TASK-10's alignment review, agreed with Yai): the validation carve-out helper that decision-2 gave this task is now built in TASK-11 (decision-58, which supersedes decision-2); reuse it rather than building another. 'Reviews per N conversations' counts PAN-2012 segments, which are cut at 25-minute gaps and nominally capped at 150 messages, not whole chats, so a platform's per-chat review load differs; say so when presenting to the policy lead. Report on the full split and on the flagged slice (decision-56).

2026-12-07 (David, policy lead; from the policy analysis, TASK-30): beside reviews per N and missed positives, please also report, at each cut: (a) reviewer time including the second independent review now required before any NCMEC report (TASK-30, docs/policy-analysis.md), which TASK-22's budget does not include; (b) the number of reports that would be sent; (c) the number of conversations kept at any one time under the 90-day deletion date for unflagged and review-cleared chats and the one-year preservation of reported ones. These follow from the counts by arithmetic; on PAN-2012 they inherit its artificial share of positives, so present them as an illustration of the method.

2026-12-09 (agent, at Yai's direction, from TASK-11): TASK-11's results page already reports, at each of Sentinel's target rates on PAN-2012's test split, with each rate's n and numerator:
- first reviews per 1,000 (every flag);
- second reviews per 1,000 (every catch, decision-92);
- first reviews where grooming is rare, against decision-57's budget;
- grooming missed.

Against David's 2026-12-07 note:
- (b) Reports that would be sent: covered. They equal the second reviews, assuming the first reviewer escalates exactly the real catches. That assumption is the policy lead's to confirm.
- (a) Reviewer time: partly covered. The page gives review counts and decision-57's 5 to 7 minutes per review, not total time.
- (c) Conversations kept under the 90-day and one-year retention rules: not covered.

Sentinel only; d1's rows wait for TASK-13. Code: grooming_eval.report.

2026-12-15 From TASK-13's test read (Claude Code, at Yai's direction): d1, with question set version 4 and the frozen alert rule, catches 51 of 3,220 grooming conversations (1.6%) at 4.0% false alarms at the 5% target on the shared subset, fewer than random flagging would; no ablation beats random. Results: results/d1_pan2012_sweep.json. For this task: d1's review cost at 5% is about 39 first reviews per 1,000 at test prevalence with about 1.0% adjusted precision; calibrating d1 has little value at this level, and decision-106 item 4 already ranks it to drop first.

2026-12-16 (Claude Code, at Yai's direction): closed unrun at the end of the tech track and archived, decision-179. Its reasoning for this task is item 2 there.
<!-- SECTION:NOTES:END -->

## Comments

<!-- COMMENTS:BEGIN -->
author: @yaitorr
created: 2026-12-04T11:41:52Z

---

Raised in the PR 17 review (TASK-21 taxonomy), for whoever picks this up:

1. The roles proposed for strategies (alert-driving, weighted, context-only) need a rule for combining d1's per-question probabilities into a conversation-level alert and score. No task we read (TASK-10, 12, 21, 22) defines it. Which signals can alert alone, and which count only alongside others?
2. Is co-occurrence required (for example a meeting proposal only counts after an earlier sexualization or secrecy signal)?
3. Are context-only answers (age, location, personal information) an annotation for the reviewer or an input to the score? TASK-12 says "excluded from alert logic".
4. How is the combined score calibrated and thresholded? Calibration is measured per question today (AC #1); if weights or co-occurrence enter, calibrate the combined output too, since that is what a reviewer queue sees.
5. Explicit-form alerts count against TASK-22's review-capacity budget, so reviews per N conversations (AC #2) should include them and not treat them as a separate path.
6. TASK-12 justifies context-only with "common in harmless chat", which An et al. (2025) do not measure. A positives-versus-negatives count of age and location asks on PAN-2012 (counts and addresses only, no text) would show whether they help as context in a combined score.

These are questions for the policy lead (David) and the TASK-17 owner; no answer is proposed here.

---

author: @yaitorr
created: 2026-12-05T11:32:03Z

---

Correction to my earlier comment. Item 1 said no task we read defines the rule that combines d1's per-question outputs. TASK-13 AC #2 does require one ("defined and justified before looking at test results"), but only as a condition on running d1, with nobody assigned to design it. That design now has its own task, TASK-25, and this task depends on it. Two notes for whoever picks this up. First, AC #1 says "calibration measured for d1 probabilities", which can mean per question or the combined output. I read it as per question, and I think both should be calibrated for transparency: the reviewer sees the combined score, and the per-strategy contributions stay available as context for why it is what it is. I added AC #4 here for the combined score, and a matching AC on TASK-25 so the rule has to expose each strategy's contribution. Second, the review-capacity thresholds from TASK-22 do not depend on the rule, so the two can proceed in parallel until this task needs the combined score.

---
<!-- COMMENTS:END -->
