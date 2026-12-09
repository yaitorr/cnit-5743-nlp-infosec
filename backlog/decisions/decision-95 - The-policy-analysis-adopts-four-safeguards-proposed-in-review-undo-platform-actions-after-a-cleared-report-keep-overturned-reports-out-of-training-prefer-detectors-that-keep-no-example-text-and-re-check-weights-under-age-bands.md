---
id: decision-95
title: >-
  The policy analysis adopts four safeguards proposed in review: undo platform
  actions after a cleared report, keep overturned reports out of training,
  prefer detectors that keep no example text, and re-check weights under age
  bands
date: '2026-12-09T03:39:27Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The alignment review of the policy analysis (TASK-30) proposed safeguards for the harms the analysis found: a sent report cannot be withdrawn, a platform's confirmations can become training labels, a Sentinel index keeps raw example text, and our weights are set on PAN-2012, which predates age-banded chat.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The policy lead (David, 2026-12-08) accepted four recommendations:
- If an investigation goes nowhere or an appeal succeeds, the platform restores the account and removes the strike, or marks it overturned so it does not count toward a later pattern.
- A cleared or overturned report never enters an index or training set as a positive example.
- Prefer detectors that keep no example corpus, or keep embeddings without text, and state the inversion risk that remains (TASK-16).
- A platform with age bands re-checks the weights of q08, q12 and q13 on its own labelled data before relying on ours.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
These are recommendations in the report, not changes to our evaluation. The second one also guards against liability pressure leaking into later models through reviewer labels (policy analysis, section 3).
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Leave them as open questions in the report. Adopt only some.
<!-- SECTION:ALTERNATIVES:END -->

