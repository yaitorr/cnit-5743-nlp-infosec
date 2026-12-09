---
id: decision-84
title: >-
  If the one weight revision still leaves an explicit signal unable to alert
  alone, the alert rule stays as it is and the miss is reported as a finding
date: '2026-12-08T21:43:21Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Decision-26 says an alert-driving signal should cross the review threshold alone. TASK-13 checks this on the validation carve-out before any test result, and decision-65 allows the weights one revision if the check fails. The review of TASK-25 asked what happens if the revised weights still miss.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The assignee (David, 2026-12-08): the rule stays as revised and the miss is reported: at that threshold an explicit signal alerts only alongside other signals on our data. No further revision.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The rule is fixed after at most one revision, before any test result. The report states the miss and which thresholds it affects. Decision-26's intent is then only partly met on PAN-2012.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep revising until the check passes (raising the explicit weights also raises the negatives' scores, so this chases the threshold instead of testing the role). Drop the alert-alone requirement.
<!-- SECTION:ALTERNATIVES:END -->

