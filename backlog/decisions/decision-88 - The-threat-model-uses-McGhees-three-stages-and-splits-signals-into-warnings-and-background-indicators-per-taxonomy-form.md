---
id: decision-88
title: >-
  The threat model uses McGhee's three stages and splits signals into warnings
  and background indicators per taxonomy form
date: '2026-12-08T23:49:11Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-31 asks for a threat model of how grooming escalates, framed as indicators and warnings, traced to the taxonomy. The brief's diagram uses McGhee et al.'s three stages. The alert rule weights signals by evidence against false-flag cost, which differs from how close harm is.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The assignee (David, 2026-12-08): stages follow McGhee et al. (2011): personal information, grooming, approach, with the brief's caveat that real chats don't move in order. Warnings (escalation near) are GS-04 explicit, GS-06 explicit, GS-10 both forms, GS-05 both, GS-07 both (with q03 alongside, as the alert rule pairs it with q11) and GS-08; everything else is a background indicator. The gap with the alert rule is explained, not changed: the threat model ranks how close harm is, the alert rule ranks evidence strength against false-flag cost, and the rule stays frozen. Also: a section on what a warning should trigger (warnings move a case up the review queue; imminent harm is reported first), how much time a warning leaves, and how results are read stage by stage; a section on signals outside our detectors (photo requests and sextortion as a warning; behavioural, account and repetition signals; the child's vulnerability and resistance) stated as limitations; one paragraph linking the extremism comparison; group chats as a limitation; sources already in use only.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The page frames the report's 'how early' question. Low-weight warnings (meeting, moving apps) are flagged as a known gap rather than a rule change. Signals text-only detectors cannot see are stated as limits of our results.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
O'Connell's (2003) finer stages (would need a brief diagram change). Leave explicit secrecy out of warnings. Propose weight changes for a later version. Add a method source from intelligence analysis.
<!-- SECTION:ALTERNATIVES:END -->

