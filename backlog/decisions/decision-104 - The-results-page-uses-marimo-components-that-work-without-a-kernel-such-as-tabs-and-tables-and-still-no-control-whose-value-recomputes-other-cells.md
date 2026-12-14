---
id: decision-104
title: >-
  The results page uses marimo components that work without a kernel, such as
  tabs and tables, and still no control whose value recomputes other cells
date: '2026-12-09T17:42:25Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-76 fixed TASK-11's notebook as "static, no marimo UI controls", because the published page is a static export with no Python behind it. The page now uses mo.ui.tabs and mo.ui.table, and AGENTS.md asks notebooks to use marimo's documented components and idioms. Tabs, table sorting and paging, and chart tooltips run in the browser and work on the static page; a slider or dropdown whose value feeds another cell does nothing there.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Agreed by Yai Torres (TASK-11 assignee) on 2026-12-09. Notebooks on the results site may use marimo components that work without a kernel (for example mo.ui.tabs, mo.ui.table, mo.accordion, and a chart's own tooltips). They still use no control whose value recomputes other cells. This replaces only decision-76's notebook clause ("static, no marimo UI controls"); the rest of decision-76 stands.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The page can group results in tabs and show sortable tables on a phone without a Python server. A reader cannot change a parameter and see results recompute; exploration stays a fixed set of precomputed views. The AGENTS.md rule and this decision say the same thing.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep decision-76's clause and replace tabs and tables with markdown: no interactivity at all, and long tables are hard to read on a phone. Allow every control: they would render on the static site but do nothing, which misleads readers.
<!-- SECTION:ALTERNATIVES:END -->

