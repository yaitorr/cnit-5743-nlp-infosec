---
id: decision-18
title: >-
  The reviewed d1 remote code is pinned by SHA-256, and the executed copy is
  checked
date: '2026-12-04T14:50:14Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
trust_remote_code runs the model's Python with our permissions. The download record cannot see a file edited after the download, and transformers runs a copy of the code from ~/.cache/huggingface/modules/transformers_modules/, not from the snapshot directory. The five code files were read in full on 2026-12-04 before the first load (docs/d1-environment.md), and the assignee spot-checked them.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
scripts/fetch_d1.py holds CODE_SHA256, the SHA-256 of the five files as read; every --check fails if one differs. tests/test_d1_smoke.py also hashes the files of the module that actually executes. Updating the hashes means re-reading the code first.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Edited code, or a re-fetch at another revision, cannot be loaded without being noticed. The test of the executed copy guards a change in transformers' behaviour: today transformers re-copies a changed file, so a tampered cache copy would not survive a load. A hash pin says the code is the code we read; it does not say the code is safe beyond what the read found.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Trust the download record alone: blind to edits after download. Hash only the snapshot: does not cover the copy that runs. Load by Hub name and review nothing in advance: the situation the task warns against.
<!-- SECTION:ALTERNATIVES:END -->

