---
id: decision-70
title: >-
  Docs link decisions and tasks with reference links whose definitions a script
  keeps current, and lychee checks every local link in CI
date: '2026-12-08T14:39:59Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Docs mention decisions and tasks by id (decision-54, TASK-13) with no link, so a reader has to find the file by number. Backlog names each file after its title and renames it whenever the title is edited, without updating links to it, so a plain link breaks silently. A first script that turned bare ids in prose into links needed its own markdown parser; an adversarial review found it broke URLs, links and code, and could make a line vanish when rendered.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Yai chose on 2026-12-08: authors write reference links, [decision-54] or [TASK-13]. scripts/link_backlog_refs.py only rebuilds a generated block of definitions at the end of each markdown file outside backlog/, and never edits prose; a test fails while a block is out of date. lychee (--offline, lychee.toml) checks every local link in a separate CI job. Docs cite the decision or task as the source of a choice, not a person or a pull request. The rule is in AGENTS.md (Conventions).
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Every existing mention in docs/, README.md and AGENTS.md is now a link. Rerun the script after a Backlog title edit. A bare id written without brackets is neither linked nor caught; pull-request reviewers check. Code comments keep bare ids. CI gains a links job that needs no Python.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Rewrite bare ids automatically (needs a markdown parser; rejected after review). Plain inline links with full paths (unreadable source, and every rename edits prose). Link only the backlog folders (never breaks, but the reader still searches). Move docs under backlog/docs (Backlog renames those files too and updates no references, tested). Biome (no file-existence check; markdown support is new and the repo has no Node toolchain).
<!-- SECTION:ALTERNATIVES:END -->

