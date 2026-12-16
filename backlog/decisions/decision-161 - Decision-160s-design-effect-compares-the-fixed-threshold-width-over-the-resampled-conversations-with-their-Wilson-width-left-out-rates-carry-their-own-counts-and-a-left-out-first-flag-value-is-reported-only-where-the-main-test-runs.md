---
id: decision-161
title: >-
  Decision-160's design effect compares the fixed-threshold width over the
  resampled conversations with their Wilson width, left-out rates carry their
  own counts, and a left-out first-flag value is reported only where the main
  test runs
date: '2026-12-15T16:25:52Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-160 item 2 put the design effect's Wilson interval on the resampled conversations only, so that both widths leave the held variation out. The second architectural review of its implementation showed that this is not what it does: the bootstrap's fixed-threshold width is still of the rate over every conversation, to which the held conversations add a constant, so it shrinks by about n_resampled / n, and dividing by the resampled Wilson width understates the design effect by about (n_resampled / n)^2. With independent conversations (true design effect 1) and a held group it measured 0.24 to 0.58; on PAN-2012's full slice the factor would be about (5,001 / 6,286)^2 = 0.63. The same review found that a left-out rate, computed at thresholds re-chosen without the held groups, had beside it only counts taken at the observed thresholds, which do not give it; and that a left-out first-flag value could be reported beside a main test that is not testable, since removing held validation negatives moves the thresholds. It also found false decision-160's consequence that its rule holds at least as few groups as fixed-order passes: a search over small synthetic worlds found two where it holds more.

Timing: settled before any bootstrap round, flag rate inside or outside the held group, or left-out value was computed. The preflight had shown counts only.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. Design effect where author groups are held (corrects decision-160 item 2): each round also computes each rate over the resampled conversations only (held ones at weight 0), at the observed thresholds; the design effect is the square of that interval's width over the Wilson width of the same conversations' count. Both sides then describe the same conversations. Where nothing is held it is decision-152 item 4's, unchanged.
2. Left-out rates (amends decision-159 item 4): each left-out rate is stored with its own (k, n), counted at the thresholds re-chosen without the held groups, so the value and its counts agree.
3. Left-out first flag (amends decision-160 item 3): a left-out first-flag difference is reported only where the main first-flag test runs and its own shared catches come from at least 15 author groups. Its shared-catch counts are stored either way.
4. decision-160's consequence that its rule holds at least as few groups as fixed-order passes is withdrawn: it can hold more. Its claim that the result does not depend on the order sampling groups are listed stands.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- The committed file gains, for each rate where groups are held, the fixed-threshold interval over the resampled conversations and the left-out (k, n); schema stays 2, since no schema-2 file has been committed.
- A test with independent conversations and a held group checks that the design effect is near 1, a known answer, not only its formula.
- On PAN-2012 the held set (one group) and the main intervals are unchanged; only the design effect and the left-out columns change.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
(1) Scale the Wilson width by n_resampled / n: cheaper, but right only when the held group's rate equals the rest's. Report no design effect for rates that include held groups: loses it where clustering is worst. (2) Rename the observed-threshold count to say it is only the design effect's denominator: leaves the left-out value without counts. (3) Report a left-out first-flag value wherever its own shared catches allow: shows a number beside "not testable", a sensitivity of a result that does not exist.
<!-- SECTION:ALTERNATIVES:END -->

