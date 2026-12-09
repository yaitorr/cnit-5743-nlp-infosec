---
id: decision-99
title: >-
  Any case in which apparent abuse material or enticement of a minor is found,
  at any stage, is reported and excluded from the extremism research dataset,
  text included
date: '2026-12-09T11:36:45Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Decision-87 excluded cases already reported to NCMEC, but kept unreported cases with any abuse images removed at the platform. Removing an image means someone at the platform has seen apparent child sexual abuse material. That is actual knowledge under 18 U.S.C. 2258A(a), which requires a report, and the report then excludes the case under decision-87. So the remove-and-keep path either cannot occur or rests on a failure to report. The same holds for online enticement of a minor, reportable since the REPORT Act. Decision-86's consequences already say such cases cannot be kept as data.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Yai, reviewing TASK-33 with David's agreement to proceed without him (2026-12-09): any case in which apparent child sexual abuse material or online enticement of a minor is found, at the platform before sharing or by annotators later, is reported by the platform and excluded, text included. No case is kept with material removed. If annotators find such material, they stop, the case is withdrawn and the platform reports it; the researchers' copy is destroyed inside the enclave and the destruction is logged. This keeps decision-87's rule for reported cases and replaces its rule for unreported ones.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The dataset holds only cases a platform acted on in which no apparent abuse material or enticement was found. The 764 overlap and most confirmed grooming fall outside it, and are studied with the grooming detectors and published research instead. No reading of 2258A(h)(5) is needed, and the design never asks researchers to hold abuse material.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Decision-87 as written: remove images at the platform and keep the text of unreported cases.
<!-- SECTION:ALTERNATIVES:END -->

