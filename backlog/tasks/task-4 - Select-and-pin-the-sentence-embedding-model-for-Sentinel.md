---
id: TASK-4
title: Select and pin the sentence-embedding model for Sentinel
status: To Do
assignee: []
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-11-30T20:20:21Z'
labels:
  - sentinel
  - boilerplate
  - pickup-ready
  - track-tech
milestone: m-0
dependencies: []
references:
  - https://github.com/Roblox/Sentinel
documentation:
  - >-
    backlog/decisions/decision-9 -
    Sentinel-uses-all-MiniLM-L6-v2-its-own-default-and-TASK-16-validates-the-unvetted-MiniLM-inversion-model-first.md
  - >-
    backlog/decisions/decision-10 -
    The-encoder-is-pinned-by-a-local-snapshot-at-an-exact-revision-and-loaded-by-path.md
  - >-
    backlog/decisions/decision-11 -
    An-agent-always-works-on-behalf-of-the-task-assignee-and-any-proposal-is-discussed-with-them-before-the-agent-goes-ahead.md
type: task
ordinal: 4000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Sentinel needs a named sentence-transformers encoder, and every score, the noise floor and the privacy test depend on that choice. The embedding-inversion test in M3 can only run if an inversion model exists for the chosen encoder, so check availability before choosing.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Encoder name and exact model revision recorded in the README pinned-artifacts table
- [x] #2 Rationale recorded, including compatibility with the planned embedding-inversion test
- [x] #3 Model loads offline after the first download
- [ ] #4 Encoder proposed by the assignee and discussed with Yai, and the agreed choice recorded in the README table, before TASK-5 starts
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 If code changed: ruff check and pytest pass
- [x] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [x] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [x] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Hand-off: the assignee proposes the encoder, then discusses it with Yai (AC #4). TASK-16 needs an inversion model for the chosen encoder, so check availability before proposing.

2026-11-30 - Written by an agent (Claude) at the assignee's direction, in layers with a checkpoint after each; every design choice was put to the assignee first (encoder, pin mechanism, whether to pin gtr-t5-base, which tests to add).

What exists: scripts/fetch_encoder.py (downloads sentence-transformers/all-MiniLM-L6-v2 at 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 into git-ignored artifacts/models/; --check verifies each file's recorded download commit equals the pin, then loads it and encodes one synthetic string); a README row, rationale and reproduction commands; a test that the README row and the script name the same revision; decisions 9 (encoder) and 10 (pin mechanism).

Measured: offline load OK, embedding shape (384,); local model.safetensors sha256 starts 53aa51172d14, equal to the Hub LFS id; a throwaway environment resolved environment A's versions (sentence-transformers 3.4.1, transformers 4.57.6, numpy 1.26.4); on synthetic texts Sentinel 66c69854 builds, saves, reloads and scores an index whose encoder is the local directory path, but the saved relative path only resolves from the repo root. Finding passed to TASK-16: from_texts keeps the plaintext corpus and save() writes corpus.json.

Not verified: that the MiniLM inversion model (vec2text/sbert-L6-128-noise-0.00001) works at all; whether vec2text coexists with environment A; the metadata check has no unit test (it was checked by tampering with the recorded commit by hand).

Owner's to attest: AC #4 (encoder proposed and discussed, agreed choice recorded) and Definition of Done #5 (can explain the decisions without help). Not ticked by the agent.

Review (adversarial quality + code reviewer sub-agents, 2026-11-30): fixed - failure message wrongly said to delete the copy (re-running repairs it; measured: weights file untouched, metadata rewritten), docstring overclaimed "proves offline", huggingface_hub was undeclared (now <1, matching uv.lock for environment A), README row search now scoped to its section, REVISION format asserted, UTF-8 read, redundant is_file check removed (hub's reader already returns None for a missing file), round-trip test added using huggingface_hub's own writer. Not done, by choice: pinning the weights' sha256 (the check trusts the recorded commit and does not re-hash; decision 10 says so); hf_hub_download loop instead of snapshot_download globs. Known gap: the round-trip test is skipped in the default dev environment because huggingface_hub is not installed there; run it with: uv run --no-project --with pytest --with 'huggingface_hub<1' pytest tests/test_repo_hygiene.py. AGENTS.md gained the working-mode rule at the assignee's instruction (decision 11).
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Pinned Sentinel's encoder: sentence-transformers/all-MiniLM-L6-v2 at 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 (Sentinel's own default). Because Sentinel cannot take a revision, scripts/fetch_encoder.py downloads that exact revision into git-ignored artifacts/models/ and Sentinel is given the path; --check fails if any file was not downloaded from the pin, then loads the model and encodes one synthetic string (shape (384,)). A test keeps the README row and the script constant in step; a round-trip test of the metadata check runs when huggingface_hub is installed (skipped in the default dev environment). README gained the pin row, rationale and reproduction commands; decisions 9 (encoder), 10 (pin mechanism) and 11 (agent works on behalf of the assignee) record the reasoning; AGENTS.md carries the working-mode rule.

Verification: offline load OK; local safetensors sha256 matched the Hub LFS id when downloaded; on synthetic texts Sentinel 66c69854 built, saved, reloaded and scored an index using the local path (it only resolves from the repo root); ruff clean; 148 passed, 5 skipped; mutation checks showed the sync test and the metadata check fail when the pin is altered; the README section was rendered through GitHub's markdown API (one 3-row table, no stray markup).

Risks and follow-ups: the check trusts the recorded download commit and does not re-hash the weights; the MiniLM inversion model (vec2text/sbert-L6-128-noise-0.00001) has a blank model card and must be validated in TASK-16, with gtr-t5-base as the named fallback; from_texts keeps the plaintext corpus (noted on TASK-16); vec2text alongside environment A is untested; Windows behaviour of the metadata check is untested.

Not ticked, owner to attest: AC #4 (encoder proposed and discussed, agreed choice recorded) and Definition of Done #5 (can explain the decisions without help).
<!-- SECTION:FINAL_SUMMARY:END -->
