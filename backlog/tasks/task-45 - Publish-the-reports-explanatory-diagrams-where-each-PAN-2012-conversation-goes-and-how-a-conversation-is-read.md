---
id: TASK-45
title: >-
  Publish the report's explanatory diagrams: where each PAN-2012 conversation
  goes, and how a conversation is read
status: In Progress
assignee:
  - '@yaitorr'
created_date: '2026-12-13T21:56:35Z'
updated_date: '2026-12-13T22:18:12Z'
labels:
  - track-tech
dependencies: []
documentation:
  - >-
    backlog/decisions/decision-145 -
    The-reports-explanatory-diagrams-are-plain-SVG-drawn-in-grooming_eval.diagrams-from-committed-results-git-keeps-each-SVG-and-the-Pages-workflow-renders-a-PNG-and-publishes-both-beside-the-report-figures.md
priority: medium
ordinal: 39000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The final report explains its method with two drawn diagrams: one shows where each PAN-2012 conversation goes (index side, validation carve-out, leakage drop, thresholds, full split and shared subset), the other how a detector reads a conversation message by message, with the latency credit curve. They were first drawn by a one-off script outside the repo, with numbers typed in by hand, so nothing checks them against the results and the report cannot link them. They are not data charts and do not belong on the results page; they need to be generated from the repository and published beside the report figures so the report and slides can cite them by name.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Both diagrams are drawn by code in the package, every count read from committed results files and every marker (message 10, 15, 50) from the code constant that defines it
- [ ] #2 A script writes each diagram as SVG and PNG; git keeps the SVG, and a check fails when a committed SVG differs from a fresh one
- [ ] #3 After a merge to main the Pages workflow publishes SVG and PNG with the results site; the results notebook is unchanged
- [ ] #4 report/README.md links each diagram SVG and PNG and says what it shows
- [ ] #5 Tests cover the counts read, the rendered text, repeatable output and the freshness check
- [ ] #6 A decision records how explanatory diagrams sit beside decision-102 Altair figures
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 If code changed: ruff check and pytest pass
- [ ] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [ ] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [ ] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. grooming_eval.diagrams: plain-SVG drawing helpers; DataFlowCounts read from results/pan2012_structure.json, the Sentinel sweep meta (carve-out, leakage) and results/pan2012_eval_subset_counts.json; data_flow(counts) and protocol() return SVG text; DIAGRAMS registry names each diagram with the results it reads.
2. scripts/build_diagrams.py: writes <name>.svg and <name>.png (vl-convert svg_to_png, 3x) to report/diagrams/; --check compares committed SVGs only.
3. tests/test_diagrams.py: counts, text, constants, repeatable build, check.
4. Workflows: figures.yml runs the diagram tests; pages.yml writes site/diagrams/.
5. report/README.md: a Diagrams section with links; decision beside decision-102.
6. Reviewers: architectural, quality, code, editorial.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Claude (agent) writes the code at the direction of @yaitorr, who chose: plain SVG module (not Altair), a new task, numbers read from results. The owner attests to understanding the decisions.

Reviews (architectural, quality, code, editorial; run as general-purpose agents reading .claude/agents/, since this session predates them). Fixed: leakage label now names the 6-message floor and the shorter repeats kept (decision-73, decision-81); test is "never used to tune; used only to drop leaked chats"; subset sizes labelled planned; reported targets read from the sweep; cross-file checks (subset populations against carve-out and test split); largest-group footnote only when it must hold; protocol constants checked and patchable; Diagram mirrors Figure (read/draw/svg); freshness check shared in scripts/_freshness.py; colours all in palette.py; tests rebuilt on a synthetic results root (mutations: field swap, hard-coded constant, missing leakage check, wrong group, all caught).
Known gap: the subset boxes show the planned sizes from pan2012_eval_subset_counts.json, not what the d1 and Sentinel subset sweeps realize; when those sweeps are committed, the diagram could read realized counts from them.
Not taken: a shared typed reader for the subset counts file used by both evaluation.subset_sampling and the diagram (architectural finding 4). It would change evaluation code outside this task; worth its own task if the file gains more readers.
<!-- SECTION:NOTES:END -->
