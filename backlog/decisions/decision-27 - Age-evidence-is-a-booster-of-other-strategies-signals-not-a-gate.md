---
id: decision-27
title: Age evidence is a booster of other strategies' signals, not a gate
date: '2026-12-05T12:25:38Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
GS-04 explicit form needed a judgement that the talk is directed at a minor, or it would fire on adult cybersex, which PAN-2012 uses as a hard negative. Bihani (2025, p. 67) labels grooming only when an age discrepancy is stated or inferable. But age asks are GS-01 context-only signals, and risk assessment starts early (Ringenberg section 5.2), so the age answer may not have arrived when another signal appears. This was settled in the PR 17 review, with the policy lead preferring to miss fewer grooming chats.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
A stated or inferred age is not a strategy and does nothing alone. When another strategy signal is present, it raises that signal weight. It is not a precondition for alerting. With no age evidence the other signals still count, at a lower weight. The same booster applies to the explicit forms of GS-04, GS-06 and GS-10. It is the one stated exception to context-only never changing the score.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Adult-only chats with no age evidence can still score on explicit sexual talk, so hard negatives are handled by weight, not exclusion. Whether they cross the review threshold is an empirical question for TASK-15 and TASK-23, and whether the booster helps at all is tested by the ablation in TASK-25 AC #3. TASK-25 sets how much it boosts. PAN-2012 positives are stings with decoys posing as minors, so the booster may look stronger on the benchmark than in real chat.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
A gate on every alert-driving form: rejected because it delays or suppresses alerts when age is not yet known, which costs early detection and recall. A per-strategy requirement (only GS-04 needs a minor): rejected because GS-06 and GS-10 explicit forms alert alone too and adult chats look the same on the surface.
<!-- SECTION:ALTERNATIVES:END -->

