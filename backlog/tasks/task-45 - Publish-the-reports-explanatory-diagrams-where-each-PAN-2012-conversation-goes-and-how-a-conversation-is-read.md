---
id: TASK-45
title: >-
  Publish the report's explanatory diagrams: where each PAN-2012 conversation
  goes, and how a conversation is read
status: Done
assignee:
  - '@yaitorr'
created_date: '2026-12-13T21:56:35Z'
updated_date: '2026-12-13T22:46:10Z'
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
- [x] #1 Both diagrams are drawn by code in the package, every count read from committed results files and every marker (message 10, 15, 50) from the code constant that defines it
- [x] #2 A script writes each diagram as SVG and PNG; git keeps the SVG, and a check fails when a committed SVG differs from a fresh one
- [x] #3 After a merge to main the Pages workflow publishes SVG and PNG with the results site; the results notebook is unchanged
- [x] #4 report/README.md links each diagram SVG and PNG and says what it shows
- [x] #5 Tests cover the counts read, the rendered text, repeatable output and the freshness check
- [x] #6 A decision records how explanatory diagrams sit beside decision-102 Altair figures
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 If code changed: ruff check and pytest pass
- [x] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [x] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [x] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [x] #5 Decisions and reasoning written down, and the owner can explain them without help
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

After merge (PR 58): the Pages workflow succeeded on main at 4b1986d, and data-flow.svg/png and protocol.svg/png return 200 at <site>/diagrams/. Definition of Done #5 (the owner can explain the decisions without help) is the owner's to attest; the agent does not tick it.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
The report's two explanatory diagrams (data-flow: where each PAN-2012 conversation goes; protocol: how a conversation is read, with the latency credit curve) are now drawn by grooming_eval.diagrams as plain SVG, every count read from committed results (cross-checked between files) and every marked message from its code constant (decision-145). scripts/build_diagrams.py writes the SVG, committed under report/diagrams/, and a PNG; the Pages workflow publishes both at <site>/diagrams/, and a test fails when a committed SVG is stale. The results notebook is unchanged. The figures and diagrams now share palette.py and one freshness check (scripts/_freshness.py).

Verification: full suite passed in environments A and B; rendered PNGs inspected (fixed a collapsed label space and a lane-note overlap); mutations (field swap, hard-coded constant, missing leakage check, wrong group) are caught by the tests; publishing confirmed after merge.

Review fixes that changed what the diagram says: the leakage drop names its 6-message floor and the shorter repeats kept (decisions 73, 81); test is used only to drop leaked chats, never to tune; subset sizes are labelled planned.

Follow-ups: the subset boxes show planned sizes, not what the d1 and Sentinel subset sweeps realize; a shared typed reader for the subset counts file was not taken (it would change evaluation code). At a 6.5-inch page width the diagrams' text reads at about 5 to 7 points, so they need the full page width in Word.
<!-- SECTION:FINAL_SUMMARY:END -->
