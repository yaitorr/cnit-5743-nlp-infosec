---
superseded_by: decision-107
updated_date: '2026-12-09T20:03:45Z'
id: decision-62
title: >-
  Each d1 question's yes/no criteria go into its instructions, and the test
  checks the questions against a strategy list written once in the test
date: '2026-12-07T11:27:58Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-12 AC #1 asks for criteria per question. d1 reads only the instructions it is given, and a question with its criteria stays far below the 1,024 positions the wrapper leaves for a question (decision-36). The taxonomy (docs/grooming-taxonomy.md) is prose, so a test cannot read strategies, forms and roles from it reliably.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Each question's instructions sent to d1 are the question followed by its yes and no criteria. The trace test holds the taxonomy's 10 strategy IDs, their forms and roles as one hand-written list, and checks every question against it and that every strategy is covered. Chosen by David (policy lead) on 2026-12-07.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Answers should be more consistent across prefixes, at the cost of a longer input on every d1 pass (more TASK-13 compute). Whether criteria help cannot be tested before TASK-13 without breaking the freeze on wording. A change to the taxonomy needs the test's list updated by hand in the same PR.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Criteria as documentation only (shorter prompts, less guidance for d1). Parsing the taxonomy markdown in the test (no duplicate list, but brittle to rewording).
<!-- SECTION:ALTERNATIVES:END -->

