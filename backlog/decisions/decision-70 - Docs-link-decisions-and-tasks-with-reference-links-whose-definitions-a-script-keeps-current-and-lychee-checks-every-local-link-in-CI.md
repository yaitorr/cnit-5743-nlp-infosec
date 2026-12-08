---
updated_date: '2026-12-08T14:55:07Z'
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
Yai chose on 2026-12-08: authors write reference links, [decision-54] or [TASK-13]. scripts/link_backlog_refs.py only rebuilds a generated block of definitions at the end of each markdown file outside backlog/, and never edits prose. It reads the markdown with markdown-it-py (CommonMark), so code, HTML and existing links are told apart by a spec parser rather than by regexes. A test fails while a block is out of date. lychee (--offline, lychee.toml) checks every local link in a separate CI job. Docs cite the decision or task as the source of a choice, not a person or a pull request. The rule is in AGENTS.md (Conventions).
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Every existing mention in docs/, README.md and AGENTS.md is now a link. Rerun the script after a Backlog title edit. A bare id written without brackets is neither linked nor caught; pull-request reviewers check. Code comments keep bare ids. The script refuses, with a message, any file it cannot rebuild safely: text below the block, a second block, a backlog label defined by hand, a leading zero. markdown-it-py (>=4,<5) joins the dev dependencies of the root project and of environment B, and the script's inline header; unlike the fetch scripts it imports its dependency at module level, because every code path needs it and it is light. CI gains a links job that needs no Python.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Rewrite bare ids automatically (needs a markdown parser of our own; rejected after review). Find labels with regexes instead of a parser (a first version did; it approximated code spans and fences, and a reviewer found labels it missed). Plain inline links with full paths (unreadable source, and every rename edits prose). Link only the backlog folders (never breaks, but the reader still searches). Move docs under backlog/docs (Backlog renames those files too and updates no references, tested). Biome or markdownlint (Node toolchain for one rule; Biome has no file-existence check).
<!-- SECTION:ALTERNATIVES:END -->

