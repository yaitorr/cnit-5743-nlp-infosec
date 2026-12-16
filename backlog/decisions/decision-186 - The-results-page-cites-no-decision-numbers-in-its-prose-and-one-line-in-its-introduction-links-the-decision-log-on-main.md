---
id: decision-186
title: >-
  The results page cites no decision numbers in its prose, and one line in its
  introduction links the decision log on main
date: '2026-12-16T17:26:49Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The public results page cited about 40 decisions by bare number (for example 'Decision-57 puts the working budget...'). None was linked, and the link script does not cover the notebook, so a reader could not open them. TASK-42's holistic editorial pass raised it; the brief already follows this pattern (decision-55).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Page prose, callouts and tooltips name no decision numbers. The introduction says every method choice is recorded, with its reasoning and the alternatives, in the project's decision log, and links backlog/decisions on main. A sentence whose subject was a decision is reworded to state the fact (for example 'The project's working budget is 25 first reviews per 1,000'). Code comments and docstrings keep their citations. The Not run yet and Dropped placeholders keep their task number, which names the work rather than citing a choice.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The page reads as results for a public reader; provenance is one click away, in one place, and stays in the code for maintainers. A new section follows the same rule; reviewers check for it.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Link each reference to its file on main: needs the link script and lychee extended to the notebook, and Backlog renames files when titles change. Keep bare numbers: unreadable for the site's audience.
<!-- SECTION:ALTERNATIVES:END -->

