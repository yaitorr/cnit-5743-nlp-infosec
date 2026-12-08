---
id: decision-83
title: >-
  The alert rule reports a third ablation, media progression (q08) at weight 0.3
  instead of 0.1, because age-banded chat may make app and media switching a
  stronger signal
date: '2026-12-08T21:43:20Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Roblox has limited chat to nearby age bands since January 2026, so a groomer has to pass as a near-peer or move the child to another app (docs/policy-analysis.md, section 4). That may make media progression (GS-05, q08) a stronger signal than decision-66's 0.1 weight assumes. PAN-2012 predates age bands, so it cannot show the benefit, only the cost on our data. Decision-66 lists two ablations.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The assignee of TASK-25 (David, 2026-12-07): test it and note it as a limitation. Ablation 3 scores q08 at 0.3 instead of 0.1, with its own thresholds set on the validation carve-out (decision-54), reported beside the main rule. It adds to decision-66's two ablations; decision-66's weights stand. Earlier drafts on the TASK-25 branch numbered this decision 70, then 71; renumbered to avoid ids taken on main and on the TASK-11 branch.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Three ablations are reported. Like the others, the result is a finding for the report and a question for a later version, never a change to the rule after test results are seen. The low q08 weight is listed as a limitation in docs/alert-rule.md and the policy analysis.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Raise q08's weight in the main rule now (no evidence on PAN-2012, and the rule must be fixed before results). Note the limitation only, without an ablation.
<!-- SECTION:ALTERNATIVES:END -->

