---
id: decision-148
title: >-
  Joint deliverables are named with both authors' Purdue IDs, baughm16-ytorresv;
  single-author work keeps ytorresv
date: '2026-12-14T15:49:54Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
AGENTS.md named every deliverable YYYY-MM-DD_ytorresv_CNIT-57400_<work>.<ext>, with only Yai's ID, though the final report and the 10-minute video (TASK-34) are written and presented by David and Yai together. Raised when TASK-34's build script started writing the report to dist/.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Deliverables by both authors (the final report and video) are named YYYY-MM-DD_baughm16-ytorresv_CNIT-57400_<work>.<ext>: David's Purdue ID, then Yai's, joined by a hyphen. Single-author work keeps ytorresv. scripts/build_report.py writes the report under the joint name. Decided by Yai.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
AGENTS.md, the README's layout table, report/README.md, scripts/build_report.py and TASK-34's description name the joint form. The video's export follows the same rule when it lands.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep ytorresv alone: misattributes joint work to one author. Name only the report specially, leaving the AGENTS.md rule as is: the video would need the same exception, and the rule would no longer describe what is in dist/.
<!-- SECTION:ALTERNATIVES:END -->

