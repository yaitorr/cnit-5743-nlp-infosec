# The shared PAN-2012 evaluation subset

Design record for TASK-35. Aggregate figures only: no message text, author id or conversation id from a
dataset appears here. Code: `src/grooming_eval/data/eval_subset.py`. Tests: `tests/test_eval_subset.py`.
Decisions: decision-77 (the subset) and decision-78 (thresholds and reporting).

## Why a subset

The brief compares two detectors on how early each flags grooming at a fixed low false-positive rate. Sentinel
is fast enough to score every PAN-2012 test conversation. d1 is not: measured on MPS float16 with the 15
questions of question-set version 2, every test conversation would take about 829 machine-hours even with
prefixes capped at 50 messages, against about 111 hours available before report writing starts on
2026-12-14 (TASK-36). So d1 scores a sample, and Sentinel is reported on that same sample as well, which makes
the comparison paired.

## What the subset is

| Group | Conversations | Salt |
|---|---|---|
| Test positives | all 3,737 | `pan2012-eval-subset-v1/test-positives` |
| Test negatives | 7,300 of 151,391 (floor 3,650) | `pan2012-eval-subset-v1/test-negatives` |
| Validation negatives | 7,300 of the carve-out's negatives (floor 3,650) | `pan2012-eval-subset-v1/validation-negatives` |

Validation positives are not scored: thresholds are chosen on negatives only (decisions 72 and 75).

- **Order within a group.** Each conversation id is ranked by the first 8 bytes, read big-endian, of
  SHA-256 over the salt, a NUL byte and the id; ties, which need a 64-bit collision, go by id
  (`hash_order`). Any first part of that order is a uniform random sample of the group. The order of two
  conversations depends only on their own ids, so adding or removing others never reorders them.
- **Merging the groups.** The next conversation comes from the group with the smallest share of its target
  done, ties in the order above (`interleave`). Wherever a run stops, no group is more than one conversation
  ahead of another in share of its target, so an early stop cannot leave, say, only positives scored.
- **Stopping.** A run stops by the clock or a budget, never by looking at scores (decision-77, item 4). The
  subset that is reported is what finished: `realized` checks that the finished ids are exactly the start of
  the merged order and refuses a gap, since a run that skipped conversations no longer holds a random sample.
- **The cap.** Only prefixes 1 to 50 are scored in the comparison, for both detectors, on test and on
  validation (`PREFIX_CAP`). A conversation first flagged after message 50 counts as not flagged in the
  comparison rows.

The salts were written into decision-77 before any run and are never redrawn; a different sample needs a new
version string and a new decision. `hash_order` lives in `grooming_eval.data.hash_order`; the validation
carve-out ranks its author groups with the same function and its own salt (decision-80).

## The evaluation-set dimension of the sweep

Every Sentinel row says which evaluation set it was computed on, so rows with different thresholds are never
compared without the reader seeing it (decision-78). The dimension itself is added to the sweep format in
TASK-11; this section says what each value means.

| | `full` | `subset` |
|---|---|---|
| Detectors | Sentinel only | Sentinel and d1 |
| Test conversations | the whole test split | the realized subset |
| Prefixes | all | 1 to 50 |
| Threshold chosen on | all validation negatives, uncapped | the realized validation negatives, capped at 50 |
| Same negatives for both detectors | n/a | yes |

In both, one threshold per detector configuration and target false-positive rate is used unchanged for the
full and flagged-slice rows, with the slice's own validation false-positive rate reported next to the target
(decisions 56 and 75). d1 has no `full` rows.

A `subset` row also needs the realized size of each group, so the prevalence correction below can be
recomputed from the row alone.

## The prevalence correction

The subset over-represents positives: about a third of it is positive, against 2.4% of the test split. Rates
computed within one label are unaffected, because each group is a uniform sample of its label:

- **Recall** (and the detection-rate curve) uses positives only.
- **False-positive rate** uses negatives only.

Anything that mixes the two labels must weight each conversation by the inverse of its group's realized
sampling fraction, `f = realized / population`:

| Measure | On the subset |
|---|---|
| Precision | `TP / f_pos` against `TP / f_pos + FP / f_neg` |
| F1 and latency-weighted F1 | from the corrected precision and the unweighted recall; speed uses true positives only, so it needs no weight |
| Reviews per 1,000 conversations | `1000 · (TP / f_pos + FP / f_neg) / (P + N)`, with `P` and `N` the population counts |

`f_pos` is 1 when the run reached every positive, and less if it stopped earlier. For flagged-slice rows, `f`
and the population counts are those of the slice. Raw subset precision is never shown without a label saying
it is uncorrected. The correction is computed where the other metrics are, in TASK-11's evaluation code.

## The Sentinel full-versus-subset check

Sentinel's `full` and `subset` numbers differ for three reasons at once: the sample, the 50-message cap and
the threshold. Because Sentinel's scores are cached per conversation, the three can be separated without
running it again, one change at a time:

1. **Sample.** Score the subset uncapped, at the `full` threshold. With the prevalence correction, its
   false-positive rate, recall and precision should agree with the `full` rows within the subset's
   confidence intervals. A larger gap means the sampling or the correction is wrong, and is investigated
   before any d1 result is read.
2. **Cap.** The same rows, capped at 50 messages, still at the `full` threshold. The change is what capping
   costs Sentinel: positives first flagged after message 50, and negatives that would have been flagged
   later.
3. **Threshold.** The capped rows at the `subset` threshold: what choosing the threshold on 7,300 capped
   validation negatives instead of all uncapped ones changes. This is the `subset` row d1 is compared with.

Only step 3 is a comparison row; steps 1 and 2 are reported as a check, so a reader can see how far
Sentinel's comparison numbers sit from its headline ones and why.

## Expected precision

Half-widths of 95% intervals at the target (normal approximation), in percentage points:

| Negatives | FPR 1% | 2.5% | 5% | 10% |
|---|---:|---:|---:|---:|
| 7,300, full split | 0.23 | 0.36 | 0.50 | 0.69 |
| about 1,816, flagged slice | 0.46 | 0.72 | 1.00 | 1.38 |
| 3,650 (floor), full split | 0.32 | 0.51 | 0.71 | 0.97 |

Recall is known to within 1.6 points on the full split (3,737 positives) and 2.4 on the slice (1,727). Small
cells, such as the slice at 1%, need Wilson intervals (TASK-37).
