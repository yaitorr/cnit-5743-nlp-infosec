---
id: TASK-46
title: Report-build tools in doctor.py and ONBOARDING.md, as information only
status: To Do
assignee: []
created_date: '2026-12-14T15:44:53Z'
labels:
  - track-tech
dependencies: []
priority: low
ordinal: 40000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Building the final report (scripts/build_report.py, decision-147) needs pandoc, and for the PDF a TeX distribution with lualatex (TinyTeX) and rsvg-convert for SVG figures. Today only report/README.md says so: scripts/doctor.py and the tool table in ONBOARDING.md know nothing of them, so whoever builds the report first finds out from build_report.py's "not found" message. Most contributors never build the report, so a missing tool must not fail doctor or block onboarding; it should only tell them what the report build would need. Raised in the editorial review of TASK-34's build script; Yai asked for it as a separate task. Starts once the build script is on main.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 scripts/doctor.py reports pandoc, lualatex and rsvg-convert at INFO level: installed with its version, or not installed with the install hint for the contributor's OS; a missing tool never makes doctor exit non-zero
- [ ] #2 The install hints match the commands in report/README.md ("Tools"), with the Windows hints marked untested like the existing ones
- [ ] #3 ONBOARDING.md lists the three tools as optional, needed only to build the report, and points to report/README.md
- [ ] #4 doctor's unit tests cover both the installed and the missing case for the new checks, and the missing case is shown to exit 0
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 If code changed: ruff check and pytest pass
- [ ] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [ ] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [ ] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->
