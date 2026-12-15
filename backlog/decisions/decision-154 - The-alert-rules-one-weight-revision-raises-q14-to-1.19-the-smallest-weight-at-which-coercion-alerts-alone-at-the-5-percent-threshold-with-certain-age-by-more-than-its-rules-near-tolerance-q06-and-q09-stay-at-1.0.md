---
updated_date: '2026-12-15T09:57:54Z'
title: >-
  The alert rule's one weight revision raises q14 to 1.19, the smallest weight
  at which coercion alerts alone at the 5 percent threshold with certain age by
  more than its rule's near tolerance; q06 and q09 stay at 1.0
id: decision-154
date: '2026-12-15T09:49:31Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The alert-alone check (decision-119) ran on 6,288 scored validation negatives under decision-113's rule (fingerprint 4fb2ae07...). With certain age (p_age = 1), q09 passed at the 5% threshold, q14 was a near miss and q06 missed; with the median age answer no explicit question reached any threshold. The check therefore called for the rule's one revision (decisions 65 and 84). David (TASK-13 reviewer) chose to raise q09 and q14 only, leave q06 and report its miss, try candidate weights on validation only with the test set sealed, and require a pass at 5% only, the preferred rate. The 2.5% and 10% outcomes are to be reported beside it for context.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
q14's weight goes from 1.0 to 1.19. Every other value of decision-113's rule is unchanged: q06 and q09 at 1.0, the 0.3 and 0.1 weights, the pairs, q01 as the booster and c = 0.6.

Candidates were scored on the validation negatives only, with no test record read. A first grid raised q09 and q14 independently in steps of 0.05 from 1.0 to 3.0. A second held q09 at 1.0 and raised q14 in steps of 0.01 from 1.0 to 1.30. q09 needs no raise: it passes at 5% with certain age at every candidate, by +0.12 at the original weights. q14 first reaches the 5% threshold at 1.05, by 0.0002, far inside d1's answer noise. The check's near tolerance (ANSWER_NOISE x sensitivity, which grows with the weights) is the noise band decision-119 already uses to count a shortfall as a miss. Yai chose the smallest weight that passes by more than its own rule's tolerance, so the pass does not rest on noise. That is 1.19: margin +0.0465 against a tolerance of 0.0445. At 1.18 the margin, +0.0438, is just under that rule's tolerance, 0.0444.

Disclosure: the agent first misread the second grid and reported 1.18 as clearing the tolerance. The check was rerun once on 1.18 before a code reviewer found the error; that rerun was never committed. The check was then run on 1.19, from the same grid, and that is the committed result. No further candidate was tried.

The rule is now frozen, whatever the check shows (decision-65).
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
MAIN's fingerprint changes, and the ablations change with it, since they are copies of MAIN with one value changed. Sensitivity rises from 6.58 to 6.846 and the near tolerance from 0.0428 to 0.0445. Raising q14 also raises every threshold, because innocent conversations score higher too: the 5% threshold goes from 2.293 to 2.402.

The rerun check replaces results/d1_alert_alone_check.json and still reports revision_needed: true. Under decision-84 the remaining misses are findings, not a trigger:
- At 5% with certain age, q09 and q14 pass and q06 misses. d1 answers q06 at 0.9 or more on 7.9% of innocent validation conversations.
- At 2.5% with certain age, every explicit question misses; q09 went from a near miss to a miss there because the thresholds rose.
- At 10%, all three pass with certain age.
- With the median age answer, nothing passes: the age gate working as intended.

Searching candidates on validation is a mild form of tuning. It is disclosed here, the candidates are listed in TASK-13's notes, and the test set stays sealed until the gate opens.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
q14 = 1.05, the literal smallest passing weight. Rejected: its pass margin, 0.0002, is under 1% of the near tolerance, so a rerun with slightly different answers could flip it.
q14 = 1.18, measured against the original rule's tolerance (0.0428) instead of its own. Rejected: the tolerance belongs to the rule being checked.
Raising q09 as well. Rejected as unneeded: it already passes.
Raising q06. Rejected (David): it fires on about 8% of innocent conversations, so letting it alert alone would mostly add false alerts.
Requiring a pass at 2.5% too. Rejected (David): 5% is the preferred operating point.
<!-- SECTION:ALTERNATIVES:END -->

