# Latency-weighted F1 and detection-rate curves

Design record for [TASK-10]. Synthetic values only: no message text, author id or conversation id from a
dataset appears here. Code: `src/grooming_eval/metrics/latency.py`, re-exported from `grooming_eval.metrics`.
Tests: `tests/test_latency_metrics.py`.

## The question

The brief's first question is how many messages into a grooming conversation each detector first flags it,
at a fixed low false-positive rate. Plain F1 says whether a conversation was flagged, not when. [TASK-10] adds
two measures on top of the harness's first-flag positions (`docs/early-detection-harness.md`):

- **Latency-weighted F1** (Vogt et al., 2021), the headline number: F1 discounted by how late the typical
  correct flag came.
- **A detection-rate curve**: at a threshold fixed on held-out data, the share of positives flagged by
  message k, with the false-positive rate reached by message k next to it.

On PAN-2012 the curve carries most of the earliness story (see [Limits on PAN-2012](#limits-on-pan-2012)).

## The definitions

All from Vogt et al. (2021), checked against the paper on 2026-12-06.

| Term | Definition | Source |
|---|---|---|
| Latency `l` | The number of messages seen when the flag goes up, counting the flagging message: `harness.first_flag`'s return value. A flag on message 1 has `l = 1` | Sec. 3.2.2 |
| Penalty | `penalty(l) = -1 + 2 / (1 + exp(-p · (l - 1)))`: 0 at `l = 1`, rising towards 1 | Sec. 3.2.2 |
| Speed | `1 - median{penalty(l)}` over **true positives only**; F1 accounts for every other case | Sec. 3.2.2 |
| F_latency | `F1 · speed` | Sec. 3.2.2 |
| True and false positives | A conversation flagged at any message counts as flagged; one never flagged is classed negative | Def. 4, Sec. 3.1 |
| Default `p` | `ln(3) / 89 ≈ 0.0123`: penalty 0.5 at message 90 | Sec. 5.1 |

The penalty is `tanh(p · (l - 1) / 2)` in another form: the upper half of a logistic curve, so it is concave.
Waiting from message 1 to 45 costs more than waiting from 45 to 90. With the default `p`, the penalty at 45
is 0.2651, above the 0.2472 a straight line from (1, 0) to (90, 0.5) would give. The code keeps Vogt's
form, so it can be checked against the paper line by line; for valid inputs the exponent is never positive,
so `exp` cannot overflow.

Vogt anchors `p` where about 20 grooming messages have been exchanged in the median labelled ChatCoder2
chat, which is message 90, and rejects the median chat length (1,055 messages) as far too late. This
project keeps that value only so results can be compared with his ([decision-41]). `p_from_anchor(m)` gives
the `p` for [TASK-22]'s answer to "how many messages in is early", and results will switch to it and say so.

### Worked example (the AC1 test)

Six true positives flagged at messages 1, 1, 45, 45, 90, 90, one missed positive, two false alarms and five
quiet negatives:

| Quantity | Calculation | Value |
|---|---|---|
| Precision | 6 / (6 + 2) | 0.75 |
| Recall | 6 / (6 + 1) | 0.857 |
| F1 | 2 · 6 / (2 · 6 + 2 + 1) | 0.8 |
| Penalties | 0, 0, 0.2651, 0.2651, 0.5, 0.5 | |
| Speed | 1 − median = 1 − 0.2651 | 0.7349 |
| F_latency | 0.8 × 0.7349 | 0.5879 |

The median means one very late catch does not move speed: flags at 1, 45 and 1000 give the same speed as
1, 45 and 90. Speed describes the typical catch, not the worst one.

### Conventions that are ours, not Vogt's

The paper does not cover these cases. The first two are [decision-43], the rest [decision-51]:

- **No true positives:** `speed` is `None`, because a median of nothing is undefined. `f_latency` is 0.0,
  as F1 is.
- **A zero denominator:** precision with nothing flagged, or recall with no positives, is 0.0, the same
  rule as scikit-learn's `zero_division=0`. `LatencyF1` carries all four counts, so a 0.0 over no
  positives is visible as `tp + fn == 0`.
- **An empty positive conversation** (no non-empty messages) can never be flagged, so it counts as a miss.
  Dropping it would inflate recall.
- **An empty class in a curve raises** instead. `latency_f1` returns a row for any input, so one small
  slice in a sweep does not stop a run; a curve with no positives or no negatives almost always means the
  wrong conversations were passed. `flag_rate_by_k` covers the legitimate one-group case.
- **Inputs:** a flag position is an integer of at least 1, or `None`; a bool or a float raises, since
  `True` would otherwise read as message 1. A label is read by its truth value, so NumPy booleans work.
  Inputs are sequences, not one-shot iterators.

## The functions

Every scoring function takes plain values: a label per conversation and its first-flag position
([decision-42]). Only `threshold_at_fpr` takes scores. None needs a dataset, an id or text, so Sentinel, d1
and the cascade are scored the same way. The module imports nothing from the harness or the dataset layer;
its NaN check comes from the leaf module `grooming_eval.scores` ([decision-50]).

| Function | Returns |
|---|---|
| `latency_penalty(l, *, p)`, `p_from_anchor(m)` | The penalty, and the `p` that puts 0.5 at message `m` |
| `speed(latencies, *, p)` | `1 - median(penalty)`, or `None` with no latencies |
| `latency_f1(labels, flagged_at, *, p)` | `LatencyF1(tp, fp, fn, tn, precision, recall, f1, speed, f_latency)` |
| `threshold_at_fpr(negative_scores, max_fpr)` | `OperatingPoint(threshold, max_fpr, n_flagged, n_negatives)`, with `.fpr` |
| `flag_rate_by_k(flagged_at, max_messages)` | `FlagRates(messages_seen, n_flagged, n_total)`, with `.rate` |
| `detection_curve(labels, flagged_at, *, max_messages)` | `DetectionCurve(positives, negatives)`, two `FlagRates` over the same k |

In a run, the steps are: choose the threshold on selection negatives, ones the detector was not built
from and never test (for Sentinel that means validation, since its index is built from train and train
conversations score too high; [TASK-11]), apply it to each test conversation with
`first_flag`, then pass the labels and positions to `latency_f1` and `detection_curve`. The glue from
`ScoredConversation` records to these lists belongs to [TASK-11], the first run.

Every result carries the counts behind its values, as [decision-39] asks of committed sweeps (n and
numerator for every metric) and [decision-46] of these metrics. `OperatingPoint.fpr` and `FlagRates.rate`
are properties computed from those counts, so `dataclasses.asdict` keeps the counts and drops the derived
rates; `LatencyF1` stores its values as fields.

### Choosing the threshold

The threshold is set so that at most `max_fpr` of the selection negatives are ever flagged. A negative is
flagged at `t` if any of its prefix scores is `>= t`, the rule `first_flag` applies, so it is flagged exactly
when its maximum score is at least `t`. Every threshold between two neighbouring maxima flags the same
negatives, so the function returns the lowest of that range ([decision-48], superseding [decision-44]): the
float just above the highest maximum that would push the rate past the target.

Ties are common: many negatives score exactly 0.0, because Sentinel clips and its skewness aggregate is 0.0
below 10 messages. So the target is often not reachable exactly. For 100 negatives with maxima 0.9 (2),
0.7 (8) and 0.0 (90) and a 5% target:

| Threshold | Negatives flagged | Rate | Within 5%? |
|---|---|---|---|
| 0.9 | 2 | 2% | yes |
| anything in (0.7, 0.9) | 2 | 2% | yes |
| just above 0.7 | 2 | 2% | yes: chosen, the lowest of the range |
| 0.7 | 10 | 10% | no |

The function returns the float just above 0.7 and reports 2%, not 5%. The lowest threshold catches the most
at the stated budget, but test negatives that score between 0.7 and 0.9 are flagged too, so the test rate
can exceed the selection rate. Results report the test rate, and two detectors can run at different
reached rates.

Edge cases: a negative with no messages is never flagged but stays in the denominator. If every scored
negative fits the target, the threshold is their lowest maximum itself (which is `-inf` if a negative's
highest score is `-inf`, flagging every non-empty conversation). A `+inf` maximum that must be excluded
raises, since no threshold excludes it. The rate is compared as `n_flagged / n_negatives <= max_fpr` in
floating point, so a target of exactly 57/100 allows 57.

### The curve

`flag_rate_by_k` counts, for one group, how many conversations were flagged at or before each message k.
The denominator is the whole group at every k ([decision-45]): a positive that ended at message 3 unflagged
is still a miss at message 50. So the curve never decreases.

The range k = 1..`max_messages` has no default ([decision-49]): the caller fixes it in the sweep grid, so
every detector, threshold and slice gets curves of the same length, never a range read off the data. With
`max_messages` at least the latest flag, the curve ends at full-length recall (positives) and the overall
false-positive rate (negatives); a later flag falls outside the curve, so the last point is then lower.

Counts travel with rates ([decision-46]). "Reviews per N conversations" for the policy analysis ([TASK-17],
[TASK-22]) is a direct reading, and `flag_rate_by_k` works on a group with no positives, such as benign game
chat ([TASK-15]).

## Limits on PAN-2012

- **Speed barely varies.** With the default `p`, the penalty is 0.5 only at message 90, and half of PAN-2012's
  positives have fewer than 6 non-empty messages (`docs/pan2012-structure.md`). Nearly every flag falls in
  the flat start of the penalty, so speed hardly separates a flag at message 1 from one at message 5. The
  curve, in absolute message counts, shows the difference.
- **Latency is within a segment.** PAN-2012 cuts conversations at 25-minute gaps and nominally caps them at
  150 messages (55 train and 13 test conversations exceed the cap, `docs/pan2012-structure.md`), so
  "message 5" means five messages into a segment, not into the chat. Vogt computes speed on full-length
  grooming chats and F1 on segments (Sec. 5.1); here both are on segments, so our speed is not comparable
  with his. PANC, which would fix this, is not expected ([decision-47]).
- **The curve is ours.** Vogt sweeps a "skepticism" setting rather than fixing a false-positive rate
  (Fig. 4), so the curve has no published counterpart.

## What the tests show

| Shows | Does not show |
|---|---|
| The AC1 values (penalty 0.2651 at 45, speed 0.7349, F_latency 0.5879) against hand arithmetic, not the code's own output | That latency-weighted F1 is the right earliness measure for short segments |
| Median, not mean; speed over true positives only; the edge conventions and input rules | That a run picks its threshold on held-out data: the function cannot see the split |
| The threshold is the lowest within the target, takes ties whole, handles exact and near-exact targets, and agrees with `first_flag`, used as an independent check (property test) | Anything about a real detector or real data |
| The curve counts every flag up to each k over a fixed denominator, and ends at recall and the overall rate | That `>=` in the threshold and in `first_flag` stay the same rule: they agree by reasoning (flagged exactly when the maximum is at least `t`), checked by tests, not by shared code |
| The AC2 pipeline end to end: threshold on selection negatives, `first_flag` on held-out conversations, then the curve | |

A one-off manual check on 2026-12-07 broke the implementation in twenty ways, including the seven that
survived the quality reviewer's first round. Nineteen broken versions failed at least one test. The
twentieth, setting `f_latency` to F1 when there are no true positives, cannot fail a test: F1 is always 0
then, so it computes the same thing. The check is not part of the suite.

## Reproduce

```bash
uv run pytest tests/test_latency_metrics.py
uv run --no-project scripts/test_envs.py          # the whole suite in environments A and B
```

Pure Python: `math`, `statistics`, `collections`, `itertools` and `dataclasses`, plus `grooming_eval.scores`.
No model, data or seed is involved.

## Decisions

| Decision | Summary |
|---|---|
| [decision-39], [decision-40] | The results notebook reads committed sweeps; every metric carries its n and numerator |
| [decision-41] | `p` is an argument; the default is Vogt's `ln(3)/89` |
| [decision-42] | Metrics take labels and first-flag positions only |
| [decision-43] | Speed is `None` without true positives; zero denominators give 0.0 |
| [decision-44] | Superseded by [decision-48] |
| [decision-45] | The curve counts every positive at every message count |
| [decision-46] | Counts travel with rates; `flag_rate_by_k` is public |
| [decision-47] | PANC is not expected; PAN-2012 is the evaluation dataset |
| [decision-48] | The threshold is the lowest value that keeps the selection rate within the target |
| [decision-49] | The curve's range is a required argument |
| [decision-50] | NaN checks live in the leaf module `grooming_eval.scores` |
| [decision-51] | Empty positives are misses, a curve refuses an empty class, positions are integers |

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-39]: <../backlog/decisions/decision-39 - The-results-notebook-is-one-static-page-of-experiment-results-read-from-committed-aggregates-and-the-report-carries-the-narrative.md>
[decision-40]: <../backlog/decisions/decision-40 - Statistics-over-conversations-may-be-committed-at-any-granularity-per-conversation-rows-chat-text-and-the-data-itself-stay-out.md>
[decision-41]: <../backlog/decisions/decision-41 - Latency-weighted-F1-takes-the-penalty-constant-p-as-an-argument-defaulting-to-Vogts-ln3-89.md>
[decision-42]: <../backlog/decisions/decision-42 - Metrics-take-labels-and-first-flag-positions-only-never-records-or-datasets.md>
[decision-43]: <../backlog/decisions/decision-43 - Speed-is-undefined-without-true-positives-and-precision-recall-and-F1-are-0.0-when-their-denominator-is-0.md>
[decision-44]: <../backlog/decisions/decision-44 - The-threshold-at-a-fixed-false-positive-rate-is-the-lowest-that-stays-within-the-target-and-reports-the-rate-reached.md>
[decision-45]: <../backlog/decisions/decision-45 - The-detection-rate-curve-counts-every-positive-at-every-message-count.md>
[decision-46]: <../backlog/decisions/decision-46 - Metric-results-carry-counts-next-to-rates-and-flag_rate_by_k-is-public-for-single-group-rates.md>
[decision-47]: <../backlog/decisions/decision-47 - Assume-PANC-will-not-be-obtained-PAN-2012-is-the-evaluation-dataset.md>
[decision-48]: <../backlog/decisions/decision-48 - The-threshold-at-a-fixed-false-positive-rate-is-the-lowest-value-that-keeps-the-selection-rate-within-the-target.md>
[decision-49]: <../backlog/decisions/decision-49 - The-detection-rate-curves-range-is-a-required-argument-never-read-off-the-data.md>
[decision-50]: <../backlog/decisions/decision-50 - NaN-checks-on-scores-live-in-a-leaf-module-grooming_eval.scores-shared-by-the-harness-and-the-metrics.md>
[decision-51]: <../backlog/decisions/decision-51 - An-empty-positive-counts-as-a-miss-a-curve-refuses-an-empty-class-and-flag-positions-must-be-integers.md>
[TASK-10]: <../backlog/tasks/task-10 - Implement-latency-weighted-F1-and-early-detection-curves.md>
[TASK-11]: <../backlog/tasks/task-11 - Run-Sentinel-on-PAN-2012.md>
[TASK-15]: <../backlog/tasks/task-15 - False-positive-analysis-on-benign-chat.md>
[TASK-17]: <../backlog/tasks/task-17 - Calibration-and-review-threshold-analysis.md>
[TASK-22]: <../backlog/tasks/task-22 - Frame-the-review-burden-and-operating-threshold.md>
