# Review burden and operating threshold

Skeleton for TASK-22 (Frame the review burden and operating threshold). Every **Decision** line is
blank and is filled in by the policy lead. The options under each one are suggestions to weigh, not
recommendations already made.

## Purpose

Several tasks need a threshold or a notion of "early" that technical results alone cannot set:

- TASK-10 sets its latency penalty from "how many messages in is early" and plots a detection-rate
  curve at fixed false-positive rates.
- TASK-15 reports false-positive rates at an operating threshold.
- TASK-17 needs thresholds worth testing, reported as reviews per N conversations and missed positives.

This document says what a platform could plausibly accept. It does not compute any results.

## The review-burden equation

For N conversations, with prevalence π (the share of conversations that are grooming), detection rate
TPR and false-positive rate FPR at a given threshold:

```text
reviews per N  ≈  N × (π × TPR  +  (1 − π) × FPR)
missed per N   ≈  N × π × (1 − TPR)
```

The decisions below connect through this equation:

- **Review capacity** sets the left side: how many reviews a platform can afford.
- **Thresholds** pick the FPR that fits that capacity.
- **The cost of a miss versus an unnecessary review** says how far to trade misses for reviews.

**Worked example on PAN-2012.** The test split is 2.4% positive (see
[pan2012-structure.md](pan2012-structure.md)). Per 1,000 conversations, that is 24 positives and 976
negatives:

| FPR | Unnecessary reviews | True reviews (at most) | Total reviews per 1,000 (at most) |
|---|---|---|---|
| 1% | about 10 | 24 | about 34 |
| 5% | about 49 | 24 | about 73 |

PAN-2012 is built from sting logs, and its prevalence is very likely far higher than on a real platform.
As π falls, reviews approach FPR × N. So on a real platform the false-positive rate, not the detection
rate, sets the review burden.

## 1. Review capacity (AC #1)

> Plausible review capacity stated as a range (reviews per N conversations), with assumptions and
> sources.

**Inputs**

- The equation above, which turns a capacity into an FPR budget.
- Sources to find: platform transparency reports and trust-and-safety literature on moderator workload
  and review rates. _To do: no source collected yet._
- Assumptions to state: time per review, reviewer staffing, conversations per day, and platform size.

**Decision:** _________________

**Suggested decision points**

- **A. A sourced range per 1,000 conversations.** Take the published moderator workload and conversation
  volumes, and turn them into reviews per 1,000 conversations, low to high.
- **B. Two scenarios.** State capacity separately for a small platform with a few reviewers and a large
  one with a dedicated trust-and-safety team. The thresholds in section 4 are then given per scenario.
- **C. Capacity stated as an FPR budget.** Skip absolute reviewer numbers and state the highest FPR
  reviewers could absorb. Simpler, but it moves the uncertainty into the prevalence assumption.

**Reasoning:** _________________

## 2. Cost of a missed positive versus an unnecessary review (AC #2)

> Relative cost of a missed positive versus an unnecessary review described, with the reasoning.

**Inputs**

- Cost of a miss: harm to a child, and the conversation moving off-platform before anyone sees it
  (media progression, GS-05 in [grooming-taxonomy.md](grooming-taxonomy.md)).
- Cost of an unnecessary review: reviewer time, privacy intrusion into innocent children's chats, and
  alert fatigue that lowers review quality.
- The taxonomy's "no automatic punishment, one alert path" rule: every alert goes to a human, so an
  unnecessary review costs time and privacy, not a wrongful sanction.

**Decision:** _________________

**Suggested decision points**

- **A. A stated cost ratio.** "One missed positive is worth k unnecessary reviews", with k argued from
  the costs above. TASK-17 can then pick the threshold that minimises total cost.
- **B. Capacity-constrained.** No ratio: catch as many positives as possible within the review capacity
  from section 1.
- **C. Recall floor.** Set a minimum share of positives that must be caught, then minimise reviews
  subject to it.

**Reasoning:** _________________

## 3. What counts as early (AC #3)

> Recommendation for what counts as early, stated as a message count m (non-empty messages) so it can
> set the latency penalty in TASK-10 via p = ln(3)/(m − 1).

At message m the latency penalty is 0.5. TASK-10 currently defaults to m = 90 and will switch to the
value chosen here, logging the change.

**Inputs**

- TASK-10's implementation notes. Vogt et al. (2021) anchor the penalty at about 20 grooming messages,
  which is message 90 in their median labelled chat. They rejected anchoring at the median chat length
  as far too late.
- PAN-2012 positives: median 5 non-empty messages, and only 48.4% have 6 or more. Conversations are
  segments capped at 150 messages ([pan2012-structure.md](pan2012-structure.md)).
- Ringenberg et al. (2022, §5.2, §6, §8): online grooming moves faster than offline. Risk assessment
  often starts in the first 20% of a conversation (Black et al., 2015), and sexual content can appear
  early.
- To avoid: m = 5, the median positive length. Speed would then measure segment length, not earliness
  (TASK-10 notes).

**Decision:** m = ____

**Suggested decision points**

| Option | m | p = ln(3)/(m − 1) | For | Against |
|---|---|---|---|---|
| A. Vogt's anchor | 90 | 0.0123 | Comparable with the published early-detection papers | Half of PAN-2012 positives have fewer than 6 messages, so on our data every warning falls in the flat start of the penalty |
| B. Short window | 10 | 0.1221 | Rewards warnings in the first few turns, in line with Ringenberg on fast online grooming | Not comparable with Vogt; m = 10 needs its own justification |
| C. Minimum filtered length | 6 | 0.2197 | Matches the shortest conversation the VTPAN and PANC filters keep | Close to the median positive length (m = 5), which TASK-10 advises against |

**Reasoning:** _________________

## 4. Candidate operating thresholds (AC #4)

> Candidate operating thresholds proposed for TASK-15 and TASK-17 to evaluate, including candidate
> false-positive rates (for example 1% and 5%) for the TASK-10 detection-rate curve.

**Inputs**

- The capacity from section 1, turned into an FPR budget with the equation.
- The cost framing from section 2.
- TASK-10's curve fixes the threshold on the training split and reports the FPR reached at each message
  count.

**Decision:** _________________

**Suggested decision points**

- **A. The task's example values.** 1% and 5% FPR, fixed on train.
- **B. Capacity-derived.** The FPR implied by the low and high ends of the capacity range in section 1,
  alongside 1% and 5%.
- **C. A review budget instead of an FPR.** Thresholds set by reviews per 1,000 conversations, which is
  how TASK-17 reports results. This is easier for a platform to read but depends on prevalence.

**Reasoning:** _________________

## Caveats

- PAN-2012's prevalence (2.4% on test) is not a platform's. Any number per 1,000 conversations must say
  which prevalence it assumes.
- PAN-2012 latency is measured within segments, not whole conversations (TASK-10 notes).
- The online grooming literature leans on sting and decoy data, which may not represent real victims
  (Ringenberg et al., 2022, §6 to §8).

## Sources

- Ringenberg, T. R., Seigfried-Spellar, K. C., Rayz, J. M., & Rogers, M. K. (2022). A scoping review of
  child grooming strategies: pre- and post-internet. *Child Abuse & Neglect*, 123, 105392.
  <https://doi.org/10.1016/j.chiabu.2021.105392>
- Vogt, M., Leser, U., & Akbik, A. (2021). Early detection of sexual predators in chats. *ACL 2021*.
  <https://doi.org/10.18653/v1/2021.acl-long.386>
- Review capacity sources: _to do_.
