---
id: decision-64
title: >-
  Each version of the d1 question set is pinned to a hash of its questions and
  tags, so any change needs a new version
date: '2026-12-07T13:12:58Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-13 records QuestionSet.version with each run so results trace to the exact questions. Nothing stopped someone editing a question's wording or tags and keeping the old version number.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
David (assignee) chose this on 2026-12-07. tests/test_d1_questions.py keeps VERSION_HASHES, a map from version to the SHA-256 of the question entries (d1 specs and tags, keys sorted). A test fails when the file's content does not match its version's hash; the fix is to bump the version and add its hash, keeping old entries.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
A wording or tag change is visible in review as a version bump. Results from different versions are not mixed silently. Re-ordering the questions also counts as a change.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Version by convention only (rejected: easy to forget); hash only the d1 text (rejected: a tag change alters TASK-25's score too).
<!-- SECTION:ALTERNATIVES:END -->

