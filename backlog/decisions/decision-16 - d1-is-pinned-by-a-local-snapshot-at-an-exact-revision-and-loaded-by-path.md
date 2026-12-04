---
id: decision-16
title: d1 is pinned by a local snapshot at an exact revision and loaded by path
date: '2026-12-04T14:50:13Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
d1-omni-600M ships its own Python (trust_remote_code), and modeling_d1.py loads its tokenizer with AutoTokenizer.from_pretrained(self.name_or_path). Loading by Hub name with revision= would pin the model and its code but let the tokenizer resolve to the Hub's current head, and would fetch the code that runs at load time, so it could not be read first. Same class of problem as Sentinel's encoder (decision 10).
Checked 2026-12-04: loading from a local directory works offline with the pinned files.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
scripts/fetch_d1.py downloads all 12 files of LiquidAI/d1-omni-600M at 02b55d7076f15129e59ab3f94783f32c4b088674 into git-ignored artifacts/models/d1-omni-600M/, and the model is loaded from that path. --check fails if any file's recorded download commit differs from REVISION or config.json's auto_map names anything other than the two entry points we reviewed. The README pinned-artifacts row and the script are checked against each other by tests/test_repo_hygiene.py.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Weights, code and tokenizer are pinned together, and the code can be read before anything executes it. 2.35 GB of disk per contributor, one extra script. Beyond the download record, all 12 files were also compared with the Hub's own record at the pinned commit (git blob IDs, and the stored SHA-256 for the weights) with no mismatches; that comparison is a one-off, not part of --check.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Hub name plus revision=: leaves the tokenizer unpinned and the code unread. Rely on the Hugging Face cache refs: fragile. Vendor the code into the repo: copies third-party code under another licence.
<!-- SECTION:ALTERNATIVES:END -->

