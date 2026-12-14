---
updated_date: '2026-12-14T15:50:06Z'
title: >-
  The report builds to PDF through LuaLaTeX or to Word through reference.docx
  with one uv script, citing from the project's single APA 7 bibliography in
  docs/references
id: decision-147
date: '2026-12-14T15:21:57Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-34 chose Markdown in report/report.md, exported to Word with report/reference.docx by a pandoc command typed from the README; the PDF was to be exported from Word by hand. References were to be typed by hand in APA 7. Yai proposed binding the export to a script and following the PDF build of another course project (pandoc defaults, LuaLaTeX, a BibTeX file and the official APA 7 CSL), keeping the Word path so David's workflow still works.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
scripts/build_report.py exports report/report.md to dist/<date>_baughm16-ytorresv_CNIT-57400_final-report.<pdf|docx>: `uv run --no-project scripts/build_report.py [--to docx]`. Standard library only, like doctor.py. Settings live in pandoc defaults files in report/pandoc/: common.yaml (citeproc with the CSL project's APA 7 style, warnings fatal, and a failed build leaves no file) stacked with pdf.yaml (LuaLaTeX, APA layout like the milestones: Times face at 12 pt, double spacing, 1-inch margins) or docx.yaml (reference.docx). No hook or CI job builds it: dist/ is git-ignored and CI has no TeX. Which of the two exports is the submission stays TASK-34's call.

The project has one bibliography, docs/references/references.bib, seeded from the publisher's BibTeX where one exists. docs/references/README.md keeps the notes on each source under its key instead of a hand-typed citation, so a citation exists once. tests/test_references.py (no pandoc needed, so it runs in CI) checks that the bib and the README hold the same keys, each once, and that every key report.md cites is in the bib; where pandoc is installed, its citation parser's known answers are also checked against pandoc.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Citations are @key against one .bib, so the PDF and Word reference lists, and the notes in docs/references, cannot drift; a mistyped key fails the tests and the build. The tests check consistency, not correctness: an entry is right only if it was taken from the publisher and its rendered form checked against the APA 7 examples. Contributors need pandoc, and for the PDF a TeX distribution (TinyTeX) and rsvg-convert for SVG figures. The PDF and Word layouts are set separately (LaTeX variables versus reference.docx), so they will not look identical.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
PDF only, as in the template: drops the Word path TASK-34 chose. Word only, scripted: keeps a hand export step for the PDF. A [project.scripts] entry point (`uv run build-report`): shorter, but puts report tooling in the grooming_eval package and needs the project environment. A pre-commit hook rebuilding a committed PDF, as in the template: dist/ is git-ignored here. The apa7 LaTeX class: heavier and awkward with pandoc's template. A separate report/references.bib: duplicates the sources docs/references already lists. Keeping hand-typed citations in the README beside the bib: two copies of each citation that no test can reconcile.
<!-- SECTION:ALTERNATIVES:END -->

