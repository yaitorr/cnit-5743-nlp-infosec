---
id: decision-117
title: >-
  The alert rule is an AlertRule value in grooming_eval.alert_rule whose
  ablations are copies with one value changed, and a test pins its fingerprint
  so the frozen rule cannot change unseen
date: '2026-12-10T03:46:44Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-13 Track B implements decision-113's rule and its three ablations (decision-66, decision-83), and must show the rule was fixed before any PAN-2012 test result was read (AC #2). Chosen by Yai on 2026-12-09, before any d1 result, from the options an agent put to them (Track B plan, choices 1, 2 and 5).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. A frozen dataclass AlertRule in src/grooming_eval/alert_rule.py holds the weights keyed by question id, the two max-pairs, the age question and c, for question-set version 4. MAIN is decision-113's rule; the ablations are dataclasses.replace copies of MAIN with one value changed: q02 at 0.3, c = 1, q08 at 0.3.
2. A rule has a fingerprint, a SHA-256 of its canonical JSON form, recorded in every output. The freeze is a decision naming the fingerprint and the commit, and a test pins MAIN's fingerprint, so any later edit to the rule fails the suite.
3. Sweep configurations: detector d1; score alert-rule, q02-promoted, no-booster, q08-raised; aggregator max (a conversation is flagged when its highest prefix score reaches the threshold).
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The score, its contributions and D1Detector's combine come from one object, so they cannot disagree. A revision under decision-84 changes MAIN and its fingerprint, and the ablations follow MAIN. A rule refuses question ids other than version 4's.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Loose weight dictionaries per variant: the ablations could drift from MAIN. A decision alone as the freeze: nothing in the code would notice an edit after the freeze. Putting the rule in detectors/d1.py: mixes the policy rule with the model wrapper.
<!-- SECTION:ALTERNATIVES:END -->

