---
id: decision-157
title: >-
  The test-read gate opens only on a committed step-1 check that passed; a
  failing check with attested investigation no longer opens it
date: '2026-12-15T14:28:31Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-118 let the gate open when its file recorded that TASK-39's step-1 check was reported and any gap beyond its intervals investigated, which Yai attests: a failed check could open it. decision-130 added the check document's SHA-256 to the gate but did not say whether the document must pass, and decision-134 assumed a failing check is never committed, as a review rule rather than code. While opening the PAN-2012 gate on 2026-12-15, TASK-13 found open_gate accepted any document with the recorded hash. Step 1 had failed one cell at 95% per cell on its first run and passed under decision-151's Bonferroni correction, adopted after that failure; decision-151 was merged to main (3a42ed2, 05:51 EST) before the gate file was committed (bfbd692, 06:08 EST).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Amends decisions 118 and 130. The gate opens only when the committed check document parses as step 1's sample check and records that it passed, in addition to decision-130's hash: d1_results.require_passing_check enforces it in open_gate and in the gate command (9f79593), and a failing, whole-split, unreadable or foreign document refuses with its reason. decision-118's route of a failed check opened by an attested investigation is withdrawn; a failed check is investigated and rerun under a recorded decision, as decision-151 did, before the gate can open. The gate file's sample_check value 'reported' now means a passing check was reported. Recorded by Yai on 2026-12-15.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The PAN-2012 gate opened on a check that passed under decision-151's correction, which a reader should see named wherever the opening is described. A future gate (CONDA under TASK-15) follows the same rule unless its own decision says otherwise. The gate still does not tie the check document to the run it reads (realized_ids_sha256); today they match, and that is left to the attestation.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep decision-118's attested route: rejected, since it lets a failed check open the test set on one person's word. Also tie the document to the run's realized ids in code: deferred, as the ids match today and the attestation covers it.
<!-- SECTION:ALTERNATIVES:END -->

