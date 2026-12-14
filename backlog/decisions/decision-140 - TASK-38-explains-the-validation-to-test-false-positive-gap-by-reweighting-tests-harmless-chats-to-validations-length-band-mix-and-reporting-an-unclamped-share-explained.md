---
id: decision-140
title: >-
  TASK-38 explains the validation-to-test false-positive gap by reweighting
  test's harmless chats to validation's length-band mix and reporting an
  unclamped share explained
date: '2026-12-12T14:50:05Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
AC #3 asks why false-positive rates move from validation to test. Validation and test differ in their mix of chat lengths, and skewness cannot flag chats under 10 messages, so a mix difference alone moves the rate. The method had to separate that from everything else without rescoring.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Direct standardisation: test's per-band false-positive rates, weighted by validation's band shares, give test at validation's mix. The share explained is (test at validation's mix - test) / (validation - test), not clamped, so a mix that widens the gap shows as negative and a tiny gap gives an unstable share; the page shows the rates beside it. Each split's share of harmless chats in bands skewness can flag is reported too. Shared authors are not reweighted: validation has none (decision-72), so test's chats by new and known authors are shown beside validation's rate.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
On 6+ messages, 2+ authors at clipped skewness 5%, the length mix explains 1% of the 18.0% to 10.8% gap, while test's new authors (17.2%) sit with validation and known authors (5.6%) do not. Over all chats the gap is small and the share is unstable (-237%), so the page shows rates first. Only the skewness settings are explained; the top-3 mean sensitivity run is not.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
A regression on band and authorship: needs a three-way cut, which decision-137 rules out for committed cells. Clamping the share to 0-100%: hides a mix that widens the gap. Indirect standardisation: equivalent here, less direct to read.
<!-- SECTION:ALTERNATIVES:END -->

