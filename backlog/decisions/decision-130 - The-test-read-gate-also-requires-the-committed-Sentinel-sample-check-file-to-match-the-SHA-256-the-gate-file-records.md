---
id: decision-130
title: >-
  The test-read gate also requires the committed Sentinel sample-check file to
  match the SHA-256 the gate file records
date: '2026-12-10T12:07:33Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Decision-118 opens the gate only when the gate file says TASK-39's step-1 sample check was reported, but that is a claim the gate cannot verify by itself. TASK-39 commits the check as results/sentinel_pan2012_check_sample.json, which records the SHA-256 of its own sweep and of the full-split sweep. Yai approved this at TASK-39's checkpoint 2 on 2026-12-10.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Decision-118 stands, with one more gate condition. GateFile records the SHA-256 of results/sentinel_pan2012_check_sample.json, and open_gate recomputes that file's hash and raises GateClosed on a mismatch or a missing file. Because the check document records the hashes of both sweeps, this one hash covers all three files.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
A changed or regenerated sample check after the attestation keeps the gate shut until a new gate file is written and attested. The gate reads one more committed file, with no chat text in it.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Record the hash without checking it: it would protect nothing. Hash the two sweep files separately: redundant, since the check document already records their hashes.
<!-- SECTION:ALTERNATIVES:END -->

