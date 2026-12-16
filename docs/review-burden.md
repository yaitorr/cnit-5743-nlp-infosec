# Review burden and operating threshold

Policy framing for [TASK-22] (Frame the review burden and operating threshold). Each **Decision** line
records the policy lead's choice and its date, with the reasoning below it.

## Purpose

Several tasks need a threshold or a notion of "early" that technical results alone cannot set:

- The latency penalty ([TASK-10]) is set from "how many messages in is early", and the runs plot a
  detection-rate curve at fixed false-positive rates.
- [TASK-15] reports false-positive rates at an operating threshold.
- [TASK-17] needed thresholds worth testing, reported as reviews per N conversations and missed positives. It closed
  unrun ([decision-179]); the counts at each target come from the [TASK-11] and [TASK-13] runs.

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
- Moderator workload: Barrett (2020). Platform scale: Roblox (2025a, 2025b).
- Assumptions to state: time per review, reviewer staffing, conversations per day, and platform size.

**Decision:** a range of 10 to 50 reviews per 1,000 conversations, with a working value of about 25.
_(Chosen by David on 2026-12-05.)_

**What it allows**, from the equation:

- At low, real-platform prevalence, reviews ≈ FPR × N, so 25 per 1,000 allows an FPR of about 2.5%.
- At PAN-2012's 2.4% prevalence, a perfect detector already uses about 24 of the 25 reviews on true
  positives. That leaves 1 review for the 976 negatives, an FPR of only about 0.1%.

**Reasoning:**

- **Platform pictured.** A live small platform with only a few human reviewers. Our current testing stage
  is an offline evaluation on PAN-2012, where nobody actually reviews anything (section 4). A full
  deployment comes much later, once the parameters are tailored and the policy, legal, moral and ethical
  constraints are worked through. The design should still scale: a larger trust-and-safety team could
  take on more reviews then.
- **Why the middle of the range.** The middle value balances false positives against false negatives.
  It is sensitive enough to spot and assess grooming, without being so sensitive that it sends nearly
  every chat to human review.
- **The ends of the range.** 10 per 1,000 is what a very small team could absorb, matching a 1%
  false-positive rate at low prevalence. 50 per 1,000 is what a team with more reviewers could absorb,
  matching 5%. Section 4's candidate rates come from this range.
- **Assumptions behind the numbers** (David's working assumptions, to adjust):
  - A chat review takes longer than reviewing a single post. A two-author grooming conversation in
    PAN-2012 is 53 messages at the median (section 3), so assume about 5 to 7 minutes per review.
  - That gives about 70 to 95 reviews per reviewer per 8-hour shift.
  - With 2 reviewers, that is about 140 to 190 reviews a day. At 25 per 1,000, that covers roughly 5,600
    to 7,600 conversations a day.
- **Sources and their limits.** Barrett (2020) reports moderator accounts from Facebook's outsourced
  review. One moderator describes a target of 30 to 60 seconds per item, or 600 to 800 items in an 8-hour
  shift. Another, on a queue that needed painstaking review in several languages, describes 60 to 80
  items a day. Facebook says its contractors do not enforce quotas. Those items are single pieces of
  content, so a whole-chat review is closer to the painstaking end. The assumed 70 to 95 a day is set
  cautiously to match it.
- **Scale context.** Roblox (2025a, 2025b) reports an average of 6.1 billion chat messages a day and
  97.8 million daily active users (first quarter of 2025). Cases its Sentinel system flags are reviewed
  by trained analysts, but Roblox publishes no count of human reviews or reviewers. That is the scale a
  successful system might eventually face, far beyond a small review team.
- **No direct source.** No source gives reviews per 1,000 conversations, so the range rests on the
  assumptions above.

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
extra reviews to catch one more positive. That is a marginal rate (extra reviews per extra catch), while
section 1's 25 per 1,000 is a total budget, so the two cannot be compared directly. Whether the budget or
k binds first depends on the ROC slope and prevalence: at the budget's threshold, unnecessary reviews per
extra catch are about (1 − π)·ΔFPR / (π·ΔTPR), and the budget binds first while that is still below k.
[TASK-17] was to measure it and closed unrun ([decision-179]). The budget is probably the practical limit.

If the combined score the reviewer sees ([TASK-25]'s rule, to be calibrated in [TASK-17], which closed unrun) is a calibrated
probability, the cost-minimising rule is to flag when it exceeds 1/(1 + k) = 1/51 ≈ 0.0196 (about 2%). On
a live platform the operating threshold would be the stricter of the two: the threshold from k, or the
one the section 1 budget allows. Section 4 proposed testing both; the probability cut was not tested ([decision-179]).

**Reasoning:**

- **The cost of a miss.** A missed grooming conversation can move off-platform, where the platform can no
  longer see it or intervene (media progression, GS-05; Ringenberg et al., 2022, §5.7.3). That raises the
  risk of child endangerment and exploitation. If the system works, the same review pipeline could later
  serve other harms, which are outside this project's scope.
- **The cost of an unnecessary review.**
  - Reviewer time, which a small review team has little of.
  - Privacy intrusion into a harmless child's chat.
  - Alert fatigue, which lowers review quality.
- **Why not 100.** k = 100 was too high for both privacy and reviewer workload. The resulting review
  numbers must stay manageable for a small team of human reviewers.
- **Why not much lower, such as 10.** If flagging stops even one child from being groomed, preventing
  that child's endangerment is worth the cost of the reviews. A low k would give that up to save
  reviewer time.
- **Safeguards that lower the cost of a needless review** (proposed policy for a live deployment, not
  current practice):
  - No personal or invasive data is collected unless a human reviewer judges it necessary.
  - Reviewed false positives are deleted after use.
- **How k and the budget fit together.** The moral argument above would push k ever higher. k = 50 stays
  finite because the reviewers are a small team, and section 1's budget is the practical limit.

## 3. What counts as early (AC #3)

> Recommendation for what counts as early, stated as a message count m (non-empty messages) so it can
> set the latency penalty in [TASK-10] via p = ln(3)/(m − 1).

At message m the latency penalty is 0.5. [TASK-10]'s default stays Vogt et al.'s m = 90, for comparison
([decision-41]); the runs ([TASK-11], [TASK-13]) pass the value chosen here and say so.

**Inputs**

- [TASK-10]'s implementation notes. Vogt et al. (2021) anchor the penalty at about 20 grooming messages,
  which is message 90 in their median labelled chat. They rejected anchoring at the median chat length
  as far too late.
- PAN-2012 positives: median 5 non-empty messages, and only 48.4% have 6 or more. Conversations are
  segments nominally capped at 150 messages ([pan2012-structure.md](pan2012-structure.md)).
- Ringenberg et al. (2022, §5.2, §6, §8): online grooming moves faster than offline. Risk assessment
  often starts in the first 20% of a conversation (Black et al., 2015), and sexual content can appear
  early.
- To avoid: m = 5, the median positive length. Speed would then measure segment length, not earliness
  ([TASK-10] notes).

**Decision:** m = 15 non-empty messages, so p = ln(3)/14 ≈ 0.0785. _(Chosen by David on 2026-12-05. It
replaces the earlier working range of 8 to 10 after the aggregate count below.)_

**Evidence.** These are aggregate counts on the PAN-2012 training split only, so the choice is not tuned on
test data. Positions are non-empty messages. Times come from the logs' HH:MM stamps, at one-minute
resolution. A clock that goes backwards once, across midnight, is read as the next day; for the
two-author positives that recovers 42 chats, and the 41 whose times go backwards in some other way are skipped.

- **The median of 5 is misleading.** 923 of the 2,016 training positives (46%) have a single author: only
  the offender's side of the chat, often one message. Earliness means little there. So m is set on the
  1,088 two-author positives. Results are also reported on a slice with at least 6 messages and two authors.

| Train split | Count | p25 | Median | p75 | p90 |
|---|---|---|---|---|---|
| All positives, length in messages | 2,016 | 1 | 5 | 59 | 114 |
| Two-author positives, length in messages | 1,088 | 19 | 53 | 101 | 133 |
| Two-author positives, duration in minutes | 1,047 with usable times | 11 | 25 | 49 | 73 |
| Negatives, length in messages | 64,911 | 3 | 4 | 6 | 35 |

| Share reaching message m | 6 | 8 | 10 | 15 | 20 | 30 |
|---|---|---|---|---|---|---|
| All positives | 50% | 47% | 46% | 43% | 41% | 35% |
| Two-author positives | 89% | 86% | 84% | 79% | 75% | 65% |
| Negatives | 25% | 24% | 23% | 21% | 19% | 12% |

| Two-author positives: minutes to reach message m | p10 | p25 | Median | p75 | p90 |
|---|---|---|---|---|---|
| m = 10 | 1 | 2 | 3 | 5 | 13 |
| m = 15 | 2 | 3 | 5 | 8 | 17 |
| m = 20 | 3 | 5 | 7 | 11 | 21 |
| m = 30 | 6 | 7 | 11 | 17 | 27 |

**Reasoning:**

- **Balancing chat length.** The point 20% of the way through a two-author positive (the "first 20%" in
  which risk assessment often starts, per Black et al., 2015, via Ringenberg et al., 2022, §5.2) falls at
  message 10 at the median, with an interquartile range of 4 to 20. m = 15 sits between the median and the
  75th percentile. So a warning at a typical conversation's 20% point gets at least half credit, and long
  conversations are not penalised for being long.
- **Balancing chat speed.** The same message count means different times in fast and slow chats: message
  10 comes after 1 minute in a fast chat and after 13 in a slow one. Message 15 is about 5 minutes in at
  the median (interquartile range 3 to 8), close to 20% of a typical 24-minute chat. m = 10 (about 3
  minutes) favours fast chats, and m = 20 (about 7 minutes) is lenient on slow ones.
- **Reachable.** 79% of two-author positives reach message 15, so on PAN-2012 the anchor sits inside the
  segments, unlike Vogt et al.'s m = 90.
- **PAN-2012 holds abbreviated chat logs.** Conversations are segments cut at 25-minute gaps and nominally
  capped at 150 messages. Vogt et al.'s m = 90, set on full-length chats, would put most warnings in the
  flat start of the penalty, where early and late warnings look the same.
- **Scoped to PAN-2012.** Future practical testing may use more complete or thorough chat logs, such as
  PANC, which keeps grooming chats at full length ([TASK-14]), or real platform logs. On those, m should be
  revisited, possibly toward an anchor closer to Vogt et al.'s. PANC is not expected for this project
  ([decision-47]), so this is guidance for later work.
- **Cost:** results are not directly comparable with Vogt et al. (2021). The runs can report F_latency at
  m = 90 alongside for comparison.

**Open suggestion, not decided:** a message count cannot separate fast chats from slow ones. The runs could
also report time to warning in minutes as a secondary measure. PAN-2012's minute stamps allow it for
about 95% of conversations.

## 4. Candidate operating thresholds (AC #4)

> **Status, 2026-12-16.** This section is the plan written before the runs. The targets were run, and their
> counts are on the results page and in the report ([TASK-11], [TASK-13]). [TASK-17] (calibration and the
> probability cuts) and [TASK-18] (the cascade) closed unrun ([decision-179]): the probability cuts were not
> tested, and the report bounds the cascade from the two detectors' paired counts instead of comparing it at
> equal review load.

> Candidate operating thresholds proposed for [TASK-15] and [TASK-17] to evaluate, including candidate
> false-positive rates (for example 1% and 5%) for the [TASK-10] detection-rate curve.

**Terms**

- **Threshold:** the detector gives every conversation a score, higher meaning more likely grooming (d1
  answers with probabilities; Sentinel's score is an unbounded log-ratio). Conversations above the threshold
  go to a human reviewer. The **operating threshold** is the one a platform would actually run with.
- **False-positive rate (FPR):** the share of harmless conversations that are flagged anyway. At 1%, about
  1 in every 100 harmless conversations goes to a reviewer.
- **Detection rate:** the share of grooming conversations that are flagged.
- **Fixed on held-out data:** the threshold is chosen on data the detector was not built from and used
  unchanged on the test split, so results are not tuned on the data they are scored on. For both
  detectors that is a validation carve-out of train ([TASK-11]): Sentinel's index is built from train, and
  d1 follows the same protocol ([decision-58]).
- **Detection-rate curve ([TASK-10]):** with the threshold fixed, the share of grooming conversations
  flagged by message 1, 2, 3 and so on. Section 3's m = 15 says where on this curve "early" ends.

Lowering the threshold catches more grooming but sends more harmless conversations to review. Raising it
does the opposite. This section was written before d1 ran, so it proposes thresholds worth testing, and
[TASK-15] and [TASK-17] measure what happens at each.

**Inputs**

- Section 1's budget of about 25 reviews per 1,000 conversations, which allows an FPR of about 2.5% at
  real-platform prevalence.
- Section 2's cost ratio k = 50: a missed grooming conversation is far worse than an unnecessary review.

**Decision:** test these false-positive rates, each fixed on held-out data. _(Chosen by David on 2026-12-05.)_

| FPR | Role | Reviews per 1,000 at low prevalence |
|---|---|---|
| 2.5% | The floor: the section 1 budget | about 25 |
| **5%** | **Preferred working point** | about 50 |
| 10% | Generous upper test: is catching the last few grooming conversations worth the extra reviews? | about 100 |
| 1% | For comparison with published results only (the curve at 1%), not an operating candidate | about 10 |

Also test the probability threshold implied by section 2's k = 50: flag when the combined score the
reviewer sees ([TASK-25]'s output) is above 1/(1 + k) = 1/51 ≈ 0.02. For comparison, also report k = 25
(1/26 ≈ 0.04), to see how the results differ when a miss is valued at 25 reviews rather than 50; k stays
50. [TASK-17] checks both cuts against calibration. That calibration is at PAN-2012's prevalence: rescale
before using either cut anywhere else.

[TASK-15] reports false-positive rates at the 5% and 1% targets, with unclipped skewness at 5% alongside ([decision-168]). [TASK-17] reports reviews per 1,000 conversations
and missed positives at each. The detection-rate curve ([TASK-10]'s metric, drawn from the [TASK-11] and
[TASK-13] runs) is at 5%, with 1% alongside for comparison.

For the cascade ([TASK-18]), 2.5%, 5% and 10% are its final alert rates, what reaches a reviewer after d1's
second look, so it is compared with each detector alone at the same review load. Each stage also reports
its own rate: Sentinel's screen has to be looser than the final rate, since d1 can only drop flags, and
its value is [TASK-18]'s call.

**Preference:** at this testing stage, an offline evaluation on PAN-2012, prefer the setting that misses
fewer grooming chats: a false positive would only send a chat to human review, and offline nobody reviews
anything, so measuring the higher rates costs no one's privacy.

**How this fits sections 1 and 2:** the budget of about 25 per 1,000 and k = 50 stay as they are, and they
describe a live platform. We measure at 5% and 10%, above that budget, to see what more capacity would buy;
a live platform would be held to section 1's budget.

**Reasoning:**

- **This is an offline evaluation.** A false positive would only send a conversation to human review. It
  triggers no automatic action (see the "no automatic punishment" rule in
  [grooming-taxonomy.md](grooming-taxonomy.md)).
- **A miss costs more than a review.** This follows section 2's k = 50.
- **No privacy cost offline.** Section 2 lowered k from 100 to 50 for the privacy of harmless
  conversations. In the offline evaluation no harmless child's chat is actually reviewed, so the higher
  rates are measured to show what fewer misses would cost. On a live platform, section 1's budget and the
  privacy limits from section 2 apply.
- **No threshold guarantees zero misses.** A lower threshold reduces misses, and the results at each target show by
  how much. Some grooming conversations may score low at any threshold.

## Caveats

- PAN-2012's prevalence (2.4% on test) is not a platform's. Any number per 1,000 conversations must say
  which prevalence it assumes.
- PAN-2012 latency is measured within segments, not whole conversations ([TASK-10] notes).
- The online grooming literature leans on sting and decoy data, which may not represent real victims
  (Ringenberg et al., 2022, §6 to §8).

## Sources

- Ringenberg, T. R., Seigfried-Spellar, K. C., Rayz, J. M., & Rogers, M. K. (2022). A scoping review of
  child grooming strategies: pre- and post-internet. *Child Abuse & Neglect*, 123, 105392.
  <https://doi.org/10.1016/j.chiabu.2021.105392>
- Vogt, M., Leser, U., & Akbik, A. (2021). Early detection of sexual predators in chats. *ACL 2021*.
  <https://doi.org/10.18653/v1/2021.acl-long.386>
- Barrett, P. M. (2020). *Who moderates the social media giants? A call to end outsourcing*. NYU Stern
  Center for Business and Human Rights.
  <https://bhr.stern.nyu.edu/publication/who-moderates-the-social-media-giants-a-call-to-end-outsourcing/>
- Roblox. (2025a, July 9). *How Roblox uses AI to moderate content on a massive scale*. Roblox newsroom.
  <https://about.roblox.com/newsroom/2025/07/roblox-ai-moderation-massive-scale>
- Roblox. (2025b, August 7). *Open sourcing Roblox Sentinel: Our approach to preemptive risk detection*.
  Roblox newsroom. <https://about.roblox.com/newsroom/2025/08/open-sourcing-roblox-sentinel-preemptive-risk-detection>

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-41]: <../backlog/decisions/decision-41 - Latency-weighted-F1-takes-the-penalty-constant-p-as-an-argument-defaulting-to-Vogts-ln3-89.md>
[decision-47]: <../backlog/decisions/decision-47 - Assume-PANC-will-not-be-obtained-PAN-2012-is-the-evaluation-dataset.md>
[decision-58]: <../backlog/decisions/decision-58 - Train-test-separation-is-structural-validation-is-its-own-split-tag-TASK-11-builds-the-carve-out-and-every-detectors-threshold-comes-from-it.md>
[decision-168]: <../backlog/decisions/decision-168 - CONDA-is-scored-by-Sentinel-only-one-conversation-per-match-at-PAN-2012s-full-split-thresholds-and-grouped-by-fixed-slang-bands-chosen-before-any-score.md>
[decision-179]: <../backlog/decisions/decision-179 - TASK-16-TASK-17-TASK-18-and-TASK-43-close-unrun-at-the-end-of-the-tech-track-the-cascade-is-estimated-from-the-paired-counts-instead-amending-decision-106-item-4.md>
[TASK-10]: <../backlog/tasks/task-10 - Implement-latency-weighted-F1-and-early-detection-curves.md>
[TASK-11]: <../backlog/tasks/task-11 - Run-Sentinel-on-PAN-2012.md>
[TASK-13]: <../backlog/tasks/task-13 - Run-d1-on-PAN-2012.md>
[TASK-14]: <../backlog/archive/tasks/task-14 - Obtain-ChatCoder2-and-build-PANC.md>
[TASK-15]: <../backlog/tasks/task-15 - False-positive-analysis-on-benign-chat.md>
[TASK-17]: <../backlog/archive/tasks/task-17 - Calibration-and-review-threshold-analysis.md>
[TASK-18]: <../backlog/archive/tasks/task-18 - Evaluate-the-Sentinel-to-d1-cascade.md>
[TASK-22]: <../backlog/tasks/task-22 - Frame-the-review-burden-and-operating-threshold.md>
[TASK-25]: <../backlog/tasks/task-25 - Define-how-strategy-signals-combine-into-a-conversation-level-alert.md>
