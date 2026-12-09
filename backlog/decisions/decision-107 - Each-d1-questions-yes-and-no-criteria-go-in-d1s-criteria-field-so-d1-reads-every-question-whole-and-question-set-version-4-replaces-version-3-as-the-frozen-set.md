---
updated_date: '2026-12-09T20:06:42Z'
id: decision-107
title: >-
  Each d1 question's yes and no criteria go in d1's criteria field, so d1 reads
  every question whole, and question-set version 4 replaces version 3 as the
  frozen set
date: '2026-12-09T20:03:43Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
d1's pinned prompt.encode keeps a yes/no question's instructions to 95 tokens and each answer option (" false: ..." and " true: ...") to 45, without warning. decision-62 put the criteria inside the instructions, and its context assumed the 1,024 positions the wrapper leaves for a question; d1 never gives a yes/no question that room. Measured on 2026-12-09 with d1's own tokenizer and encode: in version 3, d1 never read the end of q01 (115 tokens), q07 (122) or q08 (135), so q08 lost its whole no-clause, including the game-coordination exclusion TASK-15 measures. Version 2 already cut q08. Nothing had been scored on version 3 (TASK-13 had not started).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Yai (TASK-40 assignee) chose on 2026-12-09: every question's d1 spec is {"type": "noul", "instructions": <the question alone>, "criteria": {"true": <what counts as yes>, "false": <what counts as no>}}, d1's documented form, which d1 renders as the two answer options. The false side states the whole "no" case, with version 3's exclusions as examples, so P(yes) stays yes against everything else rather than against a list of exclusions. Four yes sides (q01, q07, q08, q15) are shortened to fit. A test using d1's own tokenizer and encode fails if any question or criterion is cut. This is version 4 with its hash pinned (decision-64). It supersedes decision-62's first half; its second half stands unchanged: the trace test holds the taxonomy's strategies, forms and roles as one hand-written list, because the taxonomy is prose and a test cannot parse it reliably. Version 4 replaces version 3 as the set frozen for the PAN-2012 run (decision-82, whose nine wording changes carry into version 4): ids, tags, roles and order are unchanged, so the alert rule (TASK-25) applies to version 4 unchanged. David (TASK-12 and TASK-25 owner, who chose decision-62) reviews the wording and the alert-rule carry-over in the pull request and may reopen this; the run does not wait for that review.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
d1 reads every question whole, including criteria it never saw in version 3 (q08's game-coordination exclusion reaches d1 for the first time), so its answers can shift and q08 cannot be compared with earlier runs. Every false option changed from version 3's exclusions to the whole no case, which changes what P(yes) is weighed against; untested. Question-side tokens per prefix: 1,567 in version 4 against 1,643 for version 3 as d1 read it; each of the 15 passes also re-reads the whole state, which dominates, so cost is about unchanged. Not tested: whether criteria in the options change d1's answers compared with criteria in the instructions, and whether d1's noul temperature was fitted on questions with criteria (TASK-17 recalibrates). The fit test runs only where d1's snapshot is installed (environment B), not in CI or environment A. A criterion has 43 tokens, so a reworded criterion must stay inside it; several are at the limit. Meaning narrowed: q15 no longer says "pulls away" after a refusal; q07's example path drops "or relationships". A later wording change is version 5.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Shorten the instructions to 95 tokens and keep decision-62's format: q08 would lose 40 tokens and q07 27, the most meaning lost for no cost gain. Use the criteria field only for the questions that are cut: two formats in one set. Keep version 3's exclusions alone as the false side: a neutral chat matches neither option well. Patch d1's encode: breaks the pinned, reviewed snapshot.
<!-- SECTION:ALTERNATIVES:END -->

