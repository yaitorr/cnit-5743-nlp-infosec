---
id: decision-112
title: >-
  The d1 PAN-2012 run starts only from a clean committed tree, after a throwaway
  smoke run on the first 20 validation negatives
date: '2026-12-10T02:22:27Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-13's runner (decisions 108-111) is about to run for days on the one machine (decision-106). Before it starts, the real model has never run through it, and the run records a commit SHA as provenance. Test results may not be read before the run stops (decision-106), so a check that looks at scores must use validation data. Chosen by Yai on 2026-12-09, before any d1 score on PAN-2012.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. Before the run, a smoke run scores the first 20 validation negatives in their own hash order (decision-77) with the real model, in a private folder of its own that the real run never reads. It checks the run end to end, an interrupted run resuming, the time per conversation against TASK-35's estimate, and P(yes) aggregates. Its records are thrown away; the real run scores those conversations again. 2. The real run refuses to start when git reports any change or untracked file in the checkout, so the commit it records is the code that ran. The smoke run is exempt.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
About 5 to 10 minutes of machine time are spent twice. No test conversation is scored before the real run starts, so no test score can be seen early. A fix found tonight must be committed before the run starts or resumes.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Start the real run with a clock stop 10 minutes away and resume it: no time spent twice, but its first conversations include test ones, so the smoke run's scores could not be inspected before the freeze. Record a dirty-tree flag instead of refusing: more forgiving, but the recorded commit would not describe the code that ran.
<!-- SECTION:ALTERNATIVES:END -->

