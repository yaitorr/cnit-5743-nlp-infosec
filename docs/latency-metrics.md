# Latency-weighted F1 and detection-rate curves

Design record for TASK-10. Synthetic values only: no message text, author id or conversation id from a
dataset appears here. Code: `src/grooming_eval/metrics/latency.py`, re-exported from `grooming_eval.metrics`.
Tests: `tests/test_latency_metrics.py`.

## The question

The brief's first question is how many messages into a grooming conversation each detector first flags it,
at a fixed low false-positive rate. Plain F1 says whether a conversation was flagged, not when. TASK-10 adds
two measures on top of the harness's first-flag positions (`docs/early-detection-harness.md`):

- **Latency-weighted F1** (Vogt et al., 2021), the headline number: F1 discounted by how late the typical
  correct flag came.
- **A detection-rate curve**: at a threshold fixed on train, the share of positives flagged by message k,
  with the false-positive rate reached by message k next to it.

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
is 0.2651, not the 0.25 a straight line would give.

Vogt anchors `p` where about 20 grooming messages have been exchanged in the median labelled ChatCoder2
chat, which is message 90, and rejects the median chat length (1,055 messages) as far too late. This
project keeps that value only so results can be compared with his (decision-41). `p_from_anchor(m)` gives
the `p` for TASK-22's answer to "how many messages in is early", and results will switch to it and say so.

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

The paper does not cover these cases (decision-43):

- **No true positives:** `speed` is `None`, because a median of nothing is undefined. `f_latency` is 0.0,
  as F1 is.
- **A zero denominator:** precision with nothing flagged, or recall with no positives, is 0.0, the same
  rule as scikit-learn's `zero_division=0`.
- **An empty positive conversation** (no non-empty messages) can never be flagged, so it counts as a miss.
  Dropping it would inflate recall.

## The functions

Every function takes plain values: a label per conversation and its first-flag position, or, to choose a
threshold, the negatives' score sequences (decision-42). None needs a dataset, an id or text, so Sentinel,
d1 and the cascade are scored the same way, and every result holds counts and rates only.

| Function | Returns |
|---|---|
| `latency_penalty(l, p)`, `p_from_anchor(m)` | The penalty, and the `p` that puts 0.5 at message `m` |
| `speed(latencies, p)` | `1 - median(penalty)`, or `None` with no latencies |
| `latency_f1(labels, flagged_at, *, p)` | `LatencyF1(tp, fp, fn, precision, recall, f1, speed, f_latency)` |
| `threshold_at_fpr(negative_scores, max_fpr)` | `OperatingPoint(threshold, fpr, n_flagged, n_negatives)` |
| `flag_rate_by_k(flagged_at, max_messages)` | `FlagRates(messages_seen, n_flagged, n_total)`, with `.rate` |
| `detection_curve(labels, flagged_at, *, max_messages)` | `DetectionCurve(positives, negatives)`, two `FlagRates` over the same k |

In a run (TASK-11, TASK-13), the steps are: choose the threshold on train negatives, apply it to each test
conversation with `first_flag`, then pass the labels and positions to `latency_f1` and `detection_curve`.

### Choosing the threshold

The threshold is set so that at most `max_fpr` of the train negatives are ever flagged (decision-44). A
negative is flagged at `t` if any of its prefix scores is `>= t`, the rule `first_flag` applies, so it is
flagged exactly when its maximum score is at least `t`. The function sorts the negatives' maxima from high
to low and lowers the threshold one distinct value at a time, taking a whole tie at once, until the next
step would pass the target.

Ties are common: many negatives score exactly 0.0, because Sentinel clips and its skewness aggregate is 0.0
below 10 messages. So the target is often not reachable exactly. For 100 negatives with maxima 0.9 (2),
0.7 (8) and 0.0 (90) and a 5% target:

| Threshold | Negatives flagged | Rate | Within 5%? |
|---|---|---|---|
| just above 0.9 | 0 | 0% | yes |
| 0.9 | 2 | 2% | yes: chosen |
| 0.7 | 10 | 10% | no |

The function returns 0.9 and reports 2%, not 5%. Two detectors can therefore run at different reached rates;
results report the rate reached, not only the target. A negative with no messages is never flagged but
stays in the denominator. If even the top tie overshoots, the threshold goes just above the top score (the
next float up), and a `+inf` top score that must be excluded raises.

The threshold must come from train: choosing it on test tunes it to the answers being graded.
`ScoredConversation.split` lets a run check this; the function cannot.

### The curve

`flag_rate_by_k` counts, for one group, how many conversations were flagged at or before each message k.
The denominator is the whole group at every k (decision-45): a positive that ended at message 3 unflagged
is still a miss at message 50. So the curve never decreases, and it ends at full-length recall (positives)
and the overall false-positive rate (negatives). K defaults to the latest flag.

Counts travel with rates (decision-46). "Reviews per N conversations" for the policy analysis (TASK-17,
TASK-22) is a direct reading, and `flag_rate_by_k` works on a group with no positives, such as benign game
chat (TASK-15).

## Limits on PAN-2012

- **Speed barely varies.** With the default `p`, the penalty is 0.5 only at message 90, and half of PAN-2012's
  positives have fewer than 6 non-empty messages (`docs/pan2012-structure.md`). Nearly every flag falls in
  the flat start of the penalty, so speed hardly separates a flag at message 1 from one at message 5. The
  curve, in absolute message counts, shows the difference.
- **Latency is within a segment.** PAN-2012 cuts conversations at 25-minute gaps and caps them at 150
  messages, so "message 5" means five messages into a segment, not into the chat. Vogt computes speed on
  full-length grooming chats and F1 on segments (Sec. 5.1); here both are on segments, so our speed is not
  comparable with his. PANC, which would fix this, is not expected (decision-47).
- **The curve is ours.** Vogt sweeps a "skepticism" setting rather than fixing a false-positive rate
  (Fig. 4), so the curve has no published counterpart.

## What the tests show

| Shows | Does not show |
|---|---|
| The AC1 values (penalty 0.2651 at 45, speed 0.7349, F_latency 0.5879) against hand arithmetic, not the code's own output | That latency-weighted F1 is the right earliness measure for short segments |
| Median, not mean; speed over true positives only; the edge conventions | That a run picks its threshold on train: the function cannot see the split |
| The threshold is the lowest within the target, takes ties whole, and agrees with `first_flag` (property test) | Anything about a real detector or real data |
| The curve is cumulative over a fixed denominator and ends at recall and the overall rate | The thresholding rule itself: if `first_flag` changed, the tests would follow it, not catch it |

A one-off manual check on 2026-12-06 broke the implementation in ten ways. Nine broken versions failed at
least one test: mean instead of median, speed over every flag, latency off by one, 0/0 as 1.0, `>=` at
the target, an exclusive threshold, a tie counted as one, empty negatives dropped from the denominator,
and rates over the flagged only. The tenth, setting `f_latency` to F1 when there are no true positives,
cannot fail a test: F1 is always 0 then, so it computes the same thing. The check is not part of the
suite.

## Reproduce

```bash
uv run pytest tests/test_latency_metrics.py
uv run --no-project scripts/test_envs.py          # the whole suite in environments A and B
```

Pure Python: `math`, `statistics`, `collections` and `itertools`. No model, data or seed is involved.

## Decisions

| Decision | Summary |
|---|---|
| decision-41 | `p` is an argument; the default is Vogt's `ln(3)/89` |
| decision-42 | Metrics take labels and first-flag positions only |
| decision-43 | Speed is `None` without true positives; zero denominators give 0.0 |
| decision-44 | The threshold is the lowest within the target, and the rate reached is reported |
| decision-45 | The curve counts every positive at every message count |
| decision-46 | Counts travel with rates; `flag_rate_by_k` is public |
| decision-47 | PANC is not expected; PAN-2012 is the evaluation dataset |
