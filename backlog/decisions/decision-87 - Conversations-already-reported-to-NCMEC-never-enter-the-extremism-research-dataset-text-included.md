---
superseded_by: decision-99
updated_date: '2026-12-09T11:36:52Z'
id: decision-87
title: >-
  Conversations already reported to NCMEC never enter the extremism research
  dataset, text included
date: '2026-12-08T22:02:41Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The extremism dataset design (decision-86) takes confirmed cases from platform trust-and-safety records. 764-type cases are often reportable under 18 U.S.C. 2258A (abuse material, and since the REPORT Act online enticement), so a reported case's text is reported content. The policy analysis holds that reported content is preserved for law enforcement, not reused.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The assignee of TASK-33 (David, 2026-12-08): reported cases are excluded entirely, even after the one-year legal hold. The dataset holds only cases a platform acted on without a report. Unreported cases still have any abuse images removed at the platform.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Consistent with the policy analysis, and no untested legal reading of 2258A(h)(5). The dataset under-represents the 764 overlap, which is studied with the grooming detectors and published research instead.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Allow the text of reported cases after the legal hold, by agreement with the platform, never images.
<!-- SECTION:ALTERNATIVES:END -->

