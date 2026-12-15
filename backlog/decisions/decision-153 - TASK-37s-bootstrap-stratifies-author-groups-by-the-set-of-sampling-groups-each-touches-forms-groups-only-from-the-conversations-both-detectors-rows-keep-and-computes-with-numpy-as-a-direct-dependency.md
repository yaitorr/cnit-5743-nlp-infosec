---
id: decision-153
title: >-
  TASK-37's bootstrap stratifies author groups by the set of sampling groups
  each touches, forms groups only from the conversations both detectors' rows
  keep, and computes with numpy as a direct dependency
date: '2026-12-14T22:45:57Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-152 has the bootstrap resample author groups within each sampling group, a group that spans sampling groups being drawn whole, but does not say which stratum a spanning group belongs to. In PAN-2012 one author can write both grooming and harmless conversations, so spanning groups exist. The contract's architectural review (2026-12-14) raised this, and asked whether conversations left out of both detectors' rows (decision-110, decision-111) join groups. 20,000 rounds over about 16,000 conversations are too slow in pure Python; numpy is already installed through pandas and scikit-learn, and Sentinel's detector imports it. Chosen by Yai on 2026-12-14, before any d1 test result was read. This adds to decision-152 and supersedes none of it.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. A stratum is the set of sampling groups (test positives, test negatives, validation negatives) an author group's conversations fall in. Each round draws, within each stratum, as many author groups as it holds, with replacement, each drawn group bringing all its conversations.
2. Author groups are formed only from the conversations the comparison rows keep: the realized validation negatives and the realized test subset, less the unreadable and failed ones.
3. The committed diagnostic gives, per sampling group, the number of author groups, the effective number and a size histogram, and the number of strata and of author groups that span sampling groups. The stop rule of decision-152 item 2 applies per sampling group.
4. numpy>=1.26 becomes a direct dependency, with no upper bound (environment A pins below 2 through Sentinel). The committed file records the numpy version and the bit generator beside the seed, since numpy does not promise the same random stream across versions.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- A spanning author group stays whole, so dependence through a shared author is kept inside one draw.
- A stratum with few author groups adds little variation, so intervals are slightly narrow there; the diagnostic shows how many such groups there are.
- A left-out conversation cannot join two groups that share no author among the analysed conversations.
- Rerunning with another numpy version may give slightly different bounds; the Monte Carlo error says how much that can matter.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- Assign a spanning group to the sampling group holding most of its conversations: simpler, but other sampling groups' counts vary between rounds.
- No strata: simplest, but the number of positives changes every round.
- Join groups through left-out conversations too: links through conversations nobody analyses.
- Pure Python: no new dependency, but hours per run.
<!-- SECTION:ALTERNATIVES:END -->

