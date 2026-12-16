---
id: decision-184
title: >-
  The results page shows the full-versus-subset check one step at a time at the
  reported points, each row the one the check compared, with decision-151's
  history stated as recorded
date: '2026-12-16T16:47:36Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-42 AC #4: a reader should see how far Sentinel's comparison rows sit from its whole-test-split rows and why. TASK-39's check (decision-124, decision-151) compares them in three steps, and step 1 was judged at a Bonferroni width chosen after the first run failed one test at 95%.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
One tab per slice, with the whole split and steps 1 to 3 stacked at the 5% and 1% targets: threshold (to every digit, so a one-float shift shows), grooming caught, harmless flagged, precision (adjusted on the sample's rows, decision-115). Step 1's rates carry the interval they were judged by, labelled with its width (99.4%), apart from the page's 95% intervals. The other step-1 cells are in an accordion. subset_check.step_rows takes the check and refuses any row whose counts or threshold differ from what the check recorded, so the table cannot show a row the check did not judge. The prose about the steps is computed from the files and worded so it stays true; decision-151's history (the first run's failing test and its counts) is fixed text, because it is a recorded event, not a statistic of today's files. Tests on the committed files pin both, so a rerun that changes them fails CI instead of silently changing the page.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
A reader sees which change moves the numbers (the cut at message 50 at 5%; a one-float threshold shift at 1%) and that the post-hoc correction is disclosed. Rerunning the check means updating decision-151's numbers or the test fails.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Show only the verdict: hides what each step changes. Every cell visible: 32 rows bury the 4 that decide it. Rebuild the history from today's counts: a rerun could drop or rewrite it. Trust the caller to pass the check's files: the guarantee would depend on call order.
<!-- SECTION:ALTERNATIVES:END -->

