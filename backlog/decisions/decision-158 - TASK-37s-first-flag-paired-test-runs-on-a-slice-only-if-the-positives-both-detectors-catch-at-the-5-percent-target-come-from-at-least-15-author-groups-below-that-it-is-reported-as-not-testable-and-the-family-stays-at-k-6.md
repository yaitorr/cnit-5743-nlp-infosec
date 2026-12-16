---
id: decision-158
title: >-
  TASK-37's first-flag paired test runs on a slice only if the positives both
  detectors catch at the 5 percent target come from at least 15 author groups;
  below that it is reported as not testable, and the family stays at k = 6
date: '2026-12-15T14:54:07Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-152 item 5 fixed a family of six paired tests at the 5% target, including (c) the mean paired difference in first-flag message among positives both detectors catch. decision-155 makes a bootstrap round in which a quantity is undefined stop the run. TASK-13's test read (d1 catches 51 of 3,220 grooming conversations at 5% on the shared subset) suggests, under independence, only about 12 (full slice) to 20 (flagged slice) shared catches. With few shared catches, a round that draws none of them is likely, so decision-155 would stop the whole run and no outcome would be reported.

Timing, stated plainly: this rule comes after d1's test results were read, so it amends decision-152's pre-registration. It is recorded before the actual shared-catch count has been computed or seen (the preflight of scripts/comparison_uncertainty.py had not run), and it depends only on how many shared catches there are, not on the direction or size of any difference, so it cannot be tuned toward a verdict.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. At the 5% target, on each slice separately (full and flagged), the first-flag paired test runs only if the positives both detectors catch at the observed thresholds come from at least 15 distinct author groups (decision-153's groups).
2. Below that, the outcome is reported as "not testable: too few shared catches", with the number of author groups and conversations behind it; no bootstrap interval is computed or reported for it, and the report may not say there is no difference.
3. The family stays at k = 6, so every remaining paired test is still judged at level 1 - 0.05/6: the bar for the other tests does not depend on which ones could run. Bonferroni stays valid (conservative) when fewer tests run.
4. The preflight reports the shared-catch author-group count beside the conversation count, per slice, as aggregates only.
5. Why 15: the bootstrap resamples author groups, so each shared-catch group is left out of a round with probability about (1 - 1/N)^N ~ e^-1, and all G of them with probability about e^-G; over 20,000 rounds 20000 * e^-15 ~ 0.6% is the chance decision-155 stops the run on account of this outcome.
6. That 0.6% is a floor, not an estimate: each round also re-chooses both thresholds, so a round can draw every shared-catch group and still have no shared catch when a threshold moves (d1 catches only 1.6% at 5%, so its catches are sensitive to its threshold). If a run above the cutoff still stops under decision-155, nothing is dropped: the method returns to the assignee, as decision-155 says.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- Amends decision-152 item 5 (the first-flag outcome may be reported as not testable) without superseding it; decision-155 is unchanged and still governs every quantity that runs, this one included above the cutoff.
- uncertainty.PairedTest gains a not-testable state with no interval; bootstrap skips the outcome on such a slice instead of raising; the committed file's family check accepts it. This is a contract change of the committed uncertainty file.
- Passing the cutoff makes the test runnable, not powerful: the results page states the shared-catch counts beside the verdict.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
(a) Keep decision-152 as is and let decision-155 stop the run if a round draws no shared catch: risks reporting nothing at all. (c) Drop the first-flag outcome and test k = 4: changes the family after d1's results and loosens the bar for the rest. (d) Count conversations rather than author groups: overstates protection, since the bootstrap draws groups. (e) A cutoff estimated by simulating the rounds: closer to the true stop rate, but takes more machinery, and a simulation of shared catches over rounds edges toward looking at the paired data before the rule is fixed.
<!-- SECTION:ALTERNATIVES:END -->

