---
updated_date: '2026-12-14T14:54:59Z'
id: decision-146
title: >-
  The editorial reviewer keeps the report's working drafts in report/ current
  until each is moved into Office, after which the Office file is the working
  copy
date: '2026-12-14T14:46:12Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The report and the video are drafted in the repository so drafts are reviewed in pull requests, as the review of TASK-34's plan asked: the report in report/report.md (Markdown, exported to Word with pandoc, TASK-34's format choice) and the video's slides and script in report/video/slides.md, a working copy moved into PowerPoint when the deck is built. A draft goes stale whenever a result it cites lands or changes (TASK-13, TASK-15, TASK-23, TASK-28, TASK-32) or a decision changes something it claims. Once a draft moves into Office for good, two copies exist and drift apart unless one is named the working copy.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The editorial reviewer's brief in AGENTS.md also covers the working drafts listed in report/README.md: a result that lands or changes, or a decision that changes something a draft claims, is carried into the draft or flagged. When a draft moves into PowerPoint or Word for good, its file gets a one-line note at the top saying so, with the date, and from then on the Office file is the working copy: the reviewer no longer checks that draft.

Agreed by Yai on 2026-12-14; David, who owns TASK-34, confirms or amends it in review.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Tasks that change results the drafts cite get one more thing to check before their pull request, at no cost to tasks that do not. A moved draft stays in the repository as a record but is not kept current, so nobody should read numbers from it after its move date. The rule lives in AGENTS.md (the reviewer's source of truth), the reviewer's agent description, and report/README.md.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
A test that compares the drafts' numbers with committed results: rejected, because prose rounds and rephrases, so it would be brittle, and the drafts are short-lived. No rule at all: the reviewer's brief says only "docs", so it would not think to open the drafts when a result lands. Deleting a draft once it is moved: possible, but a dated note keeps the record of what was reviewed here.
<!-- SECTION:ALTERNATIVES:END -->

