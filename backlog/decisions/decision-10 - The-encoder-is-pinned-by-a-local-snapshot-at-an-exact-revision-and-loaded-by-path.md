---
id: decision-10
title: >-
  The encoder is pinned by a local snapshot at an exact revision and loaded by
  path
date: '2026-11-30T20:10:14Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Sentinel loads SentenceTransformer(name) and cannot take a revision, and a Hub name resolves to the repo head. all-MiniLM-L6-v2 has had only metadata commits recently (head 1110a243, 2026-06-01), so its weights have been stable, but nothing guarantees it, and each contributor downloads their own copy.
Checked 2026-11-30 with synthetic texts at Sentinel commit 66c69854 in a throwaway environment matching environment A: from_texts(model_name=<directory>) builds an index, save() records that string as the encoder, and load() scores with it. A relative path only resolves when the working directory is the repo root; loading from elsewhere fails with "Path ... not found".
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
scripts/fetch_encoder.py downloads the ten files SentenceTransformer needs, at the pinned commit, into git-ignored artifacts/models/all-MiniLM-L6-v2/. Sentinel is given that relative path. The script's --check fails if any file's recorded download commit differs from REVISION. A test in tests/test_repo_hygiene.py fails if the README pinned-artifacts row and the script name different revisions.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The pin is enforced, not just recorded. Saved indexes record a path, not a Hub name, so they load only with the repo root as working directory (they live under artifacts/ and are per-contributor anyway). Bumping the pin means editing the script and the README row; the test guards that. The metadata check trusts what huggingface_hub recorded and does not re-hash file contents.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Load by Hub name and record the revision: a label, not a guarantee. Rely on the Hugging Face cache refs/main: fragile. Wrap Sentinel's loader to pass revision=: invasive for a third-party pin. Record an absolute path: machine-specific.
<!-- SECTION:ALTERNATIVES:END -->

