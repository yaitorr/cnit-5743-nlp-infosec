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

**Decision:** Moderate budget: about 25 reviews per 1,000 conversations. _(Chosen by David on 2026-12-05.
The figure is a working value with no source yet.)_

**What it allows**, from the equation:

- At low, real-platform prevalence, reviews ≈ FPR × N, so 25 per 1,000 allows an FPR of about 2.5%.
- At PAN-2012's 2.4% prevalence, a perfect detector already uses about 24 of the 25 reviews on true
  positives. That leaves 1 review for the 976 negatives, an FPR of only about 0.1%.

**Reasoning:** _To write: why moderate, and the source or assumption behind each end of the range (the
criterion asks for a range)._

## 2. Cost of a missed positive versus an unnecessary review (AC #2)

> Relative cost of a missed positive versus an unnecessary review described, with the reasoning.

**Inputs**

- Cost of a miss: harm to a child, and the conversation moving off-platform before anyone sees it
  (media progression, GS-05 in [grooming-taxonomy.md](grooming-taxonomy.md)).
- Cost of an unnecessary review: reviewer time, privacy intrusion into innocent children's chats, and
  alert fatigue that lowers review quality.
- The taxonomy's "no automatic punishment, one alert path" rule: every alert goes to a human, so an
  unnecessary review costs time and privacy, not a wrongful sanction.

**Decision:** Cost ratio k = 50: one missed positive costs as much as about 50 unnecessary reviews.
_(Chosen by David on 2026-12-05, lowered from k = 100 to give more weight to the privacy cost of needless
reviews.)_

**What it implies:** catching grooming still dominates. Minimising total cost would accept up to about 50
extra reviews to catch one more positive, which is more than the about 25 reviews per 1,000 conversations
from section 1 allow. So the review budget in section 1 may still be the binding limit, and TASK-17 will
show whether it is.

If d1's probabilities are calibrated (TASK-17), the cost-minimising rule is to flag when the probability
exceeds 1/(1 + k) = 1/51 ≈ 0.0196 (about 2%). Section 4 takes the stricter of the two: the threshold from
k, or the one the section 1 budget allows.

**Reasoning:** _To write: why a miss is worth about 50 unnecessary reviews, and why 100 was too high. The
reason given so far is privacy: every needless review exposes an innocent child's conversation to a
reviewer. Reviewer time and alert fatigue also belong here._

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

**Decision:** a short window, m = 8 to 10 non-empty messages, for PAN-2012. _(Chosen by David on
2026-12-05.)_

| m | p = ln(3)/(m − 1) |
|---|---|
| 8 | 0.1569 |
| 10 | 0.1221 |

Working value for TASK-10: m = 10 (p = ln(3)/9 ≈ 0.1221). _To confirm: 10 or 8. TASK-10 takes a single m,
and could report m = 8 as a sensitivity check._

**Reasoning:**

- **PAN-2012 holds abbreviated chat logs.** Its conversations are segments cut at 25-minute gaps and
  capped at 150 messages. Positives have a median of 5 non-empty messages, and only 48.4% have 6 or more.
  On logs this short, Vogt et al.'s m = 90 puts every warning in the flat start of the penalty, so the
  metric cannot tell a warning at message 1 from one at message 5 (TASK-10 notes).
- **A short window fits how online grooming unfolds.** Ringenberg et al. (2022, §5.2, §6, §8) find
  that online grooming moves faster than offline. Risk assessment often starts in the first 20% of a
  conversation (Black et al., 2015), and sexual content can appear early.
- **It stays above the median positive length.** Unlike m = 5, the window does not just measure segment
  length (TASK-10 notes).
- **This m is for PAN-2012, not for every dataset.** Future practical testing may use more complete or
  thorough chat logs, such as PANC, which keeps grooming chats at full length (TASK-14), or real platform
  logs. On full-length conversations, m should be revisited, and an anchor closer to Vogt et al.'s may
  fit better.
- **Cost:** results with this m are not directly comparable with Vogt et al. (2021). TASK-10 can report
  F_latency at m = 90 alongside for comparison.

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
