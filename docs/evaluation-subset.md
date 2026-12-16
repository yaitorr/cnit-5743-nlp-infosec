# The shared PAN-2012 evaluation subset

Design record for [TASK-35]. Aggregate figures only: no message text, author id or conversation id from a
dataset appears here. Code: `src/grooming_eval/data/eval_subset.py` and `src/grooming_eval/data/hash_order.py`.
Tests: `tests/test_eval_subset.py` and `tests/test_hash_order.py`. Decisions: [decision-77] (the subset) and
[decision-78] (thresholds and reporting).

## Why a subset

The brief compares two detectors on how early each flags grooming at a fixed low false-positive rate. Sentinel
is fast enough to score every PAN-2012 test conversation. d1 is not: measured on MPS float16 with the 15
questions of question-set version 2, every test conversation would take about 829 machine-hours even with
prefixes capped at 50 messages, against about 111 hours available before report writing starts on
2026-12-14 ([TASK-36]). So d1 scores a sample, and Sentinel is reported on that same sample as well, which makes
the comparison paired.

## What the subset is

| Group | Conversations | Salt |
|---|---|---|
| Test positives | all 3,737 | `pan2012-eval-subset-v1/test-positives` |
| Test negatives | 7,300 of 151,391 (floor 3,650) | `pan2012-eval-subset-v1/test-negatives` |
| Validation negatives | 7,300 of the carve-out's 8,995 (floor 3,650) | `pan2012-eval-subset-v1/validation-negatives` |

Validation positives are not scored: thresholds are chosen on negatives only ([decision-72] and [decision-75]).

- **Order within a group.** Each conversation id is ranked by the first 8 bytes, read big-endian, of
  SHA-256 over the salt, a NUL byte and the id; ties, which need a 64-bit collision, go by id
  (`hash_order`). Any first part of that order is a uniform random sample of the group. The order of two
  conversations depends only on their own ids, so adding or removing others never reorders them.
- **Merging the groups.** The next conversation comes from the group with the smallest share of its target
  done, ties in the order above (`interleave`). Wherever a run stops, no group is more than one conversation
  ahead of another in share of its target, so an early stop cannot leave, say, only positives scored.
- **Stopping.** A run stops by the clock or a budget, never by looking at scores ([decision-77], item 4). The
  subset that is reported is what finished: `realized` checks that the finished ids are exactly the start of
  the merged order and refuses a gap, since a run that skipped conversations no longer holds a random sample.
- **The cap.** Only prefixes 1 to 50 are scored in the comparison, for both detectors, on test and on
  validation (`PREFIX_CAP`). A conversation first flagged after message 50 counts as not flagged in the
  comparison rows.

Counts by group and slice, for each group's population, the subset at its target and the subset where both
negative groups reach the floor, are in `results/pan2012_eval_subset_counts.json`
(`scripts/count_eval_subset.py`). At the target the subset holds 18,337 conversations and 216,430 prefixes
under the cap; at the floor, 9,168 conversations, of which 1,868 are positives, since the groups advance
together. The flagged slice is judged on the whole conversation, as for the full split; no conversation in the
subset would change slice if it were judged on its first 50 messages instead.

The salts were written into [decision-77] before any run and are never redrawn; a different sample needs a new
version string and a new decision. `hash_order` lives in `grooming_eval.data.hash_order`; the validation
carve-out ranks its author groups with the same function and its own salt ([decision-80]).

## The evaluation-set dimension of the sweep

Every row says which evaluation set it was computed on, so rows with different thresholds are never
compared without the reader seeing it ([decision-78]). [TASK-39] added the dimension, the threshold source and
the prefix cap to the sweep format ([decision-79], [decision-114]); `docs/sweep-format.md` gives the fields.

| | `full-split` | `subset` |
|---|---|---|
| Detectors | Sentinel only | Sentinel and d1 |
| Test conversations | the whole test split | the realized subset |
| Prefixes | all | 1 to 50 |
| Threshold chosen on | all validation negatives, uncapped | the realized validation negatives, capped at 50 |
| Same negatives for both detectors | n/a | yes |

In both, one threshold per detector configuration and target false-positive rate is used unchanged for the
full and flagged-slice rows, with the slice's own validation false-positive rate reported next to the target
([decision-56] and [decision-75]). d1 has no `full-split` rows.

A `subset` row also carries its slice's population of each label, so the prevalence correction below can be
recomputed from the row alone; the file carries each group's realized, unreadable and failed counts.

## The prevalence correction

The subset over-represents positives: about a third of it is positive, against 2.4% of the test split. Rates
computed within one label are unaffected, because each group is a uniform sample of its label:

- **Recall** (and the detection-rate curve) uses positives only.
- **False-positive rate** uses negatives only.

Anything that mixes the two labels must weight each conversation by the inverse of its label's sampling
fraction, `f = scored / population` in the row's slice ([decision-115]). Scored is realized less the
conversations the d1 run records as unreadable or failed, which both detectors' rows leave out. With this `f`,
corrected precision is `R·N_pos / (R·N_pos + FPR·N_neg)`, the row's own recall `R` and false-positive rate
`FPR` at the population counts `N_pos` and `N_neg`: the estimate assumes an excluded conversation would be
flagged at the rate of scored ones of its label. That is not random for the unreadable ones, which are long,
but they are at most a handful per group.

| Measure | On the subset |
|---|---|
| Precision | `TP / f_pos` against `TP / f_pos + FP / f_neg` |
| F1 and latency-weighted F1 | from the corrected precision and the unweighted recall; speed uses true positives only, so it needs no weight |
| First reviews per 1,000 conversations | `1000 · (TP / f_pos + FP / f_neg) / (N_pos + N_neg)` |
| Second reviews per 1,000 ([decision-92]) | `1000 · (TP / f_pos) / (N_pos + N_neg)` |

`f_pos` is 1 when the run scored every positive, and less if it stopped earlier or failed on some. For flagged-slice rows, `f`
and the population counts are those of the slice. Raw subset precision is never shown without a label saying
it is uncorrected. The arithmetic is `grooming_eval.metrics.population_estimate`, beside the other metrics;
`grooming_eval.evaluation` applies it to rows (`first_reviews_per_thousand`, `second_reviews_per_thousand`).

## The Sentinel full-versus-subset check

Sentinel's `full-split` and `subset` numbers differ for three reasons at once: the sample, the 50-message cap and
the threshold. Because Sentinel's scores are cached per conversation, the three can be separated without
running it again, one change at a time ([TASK-39]):

1. **Sample.** Score the subset uncapped, at the `full-split` threshold, keeping the conversations d1 could
   not read or failed on ([decision-116]). Only the reported points gate the check ([decision-124]). When the
   run reached every positive, true positives and recall must equal the `full-split` rows exactly;
   otherwise the full split's recall must lie within the Wilson interval of the sample's. The full split's
   false-positive rate must lie within the Wilson interval of the sample's either way, and corrected
   precision is reported beside the full split's without gating. Every interval in the check, including
   those of the cells that do not gate, uses one width, Bonferroni-corrected for the number of interval
   tests that gate (two per reported cell when the run stopped short of the positives), so a sound sample
   fails the check as a whole with probability at most about 5%; "about" because Wilson coverage is
   approximate. The sample is a random draw of conversations from the finite test split it is compared with,
   so how conversations cluster by author does not change this. The correction was adopted after the first
   run failed one cell, a failure the decision attributes to chance (p = 0.02), and it records that run
   ([decision-151]). With most positives reached, recall's interval is far wider than the sampling
   variation it tests (no finite-population correction), so recall can hardly fail; the false-positive
   rate carries the check. A larger gap means the sampling or the correction is wrong, and is investigated
   before any d1 result is read.
2. **Cap.** The same rows, capped at 50 messages, still at the `full-split` threshold, now leaving out the
   conversations d1 could not read or failed on, as the comparison rows do. The change is what capping
   costs Sentinel (positives first flagged after message 50, and negatives that would have been flagged
   later), plus that exclusion, whose size is reported with it.
3. **Threshold.** The capped rows at the `subset` threshold: what choosing the threshold on the realized
   capped validation negatives instead of all uncapped ones changes. This is the `subset` row d1 is compared with.

Only step 3 is a comparison row; steps 1 and 2 are reported as a check, so a reader can see how far
Sentinel's comparison numbers sit from its headline ones and why.

d1's run stopped at the clock on 2026-12-14 with 3,220 of 3,737 test positives, 6,289 test negatives and
6,289 validation negatives realized, above the floor; it recorded 4 conversations as unreadable and none as
failed. Step 1 passed on that run under [decision-151].

### The check document

Code: `src/grooming_eval/subset_check.py` (the check), `src/grooming_eval/sentinel_subset.py` (Sentinel's
subset sweeps) and the `check-sample` and `subset` steps of `scripts/run_sentinel_pan2012.py`. Tests:
`tests/test_subset_check.py`, `tests/test_sentinel_subset.py` and `tests/test_run_sentinel_pan2012.py`.

| File in `results/` | Written by | Holds |
|---|---|---|
| `sentinel_pan2012_check_sample_sweep.json` | `check-sample` | step 1's sweep (`check-sample`) |
| `sentinel_pan2012_check_sample.json` | `check-sample` | step 1's check |
| `sentinel_pan2012_check_cap_sweep.json` | `subset` | step 2's sweep (`check-cap`) |
| `sentinel_pan2012_subset_sweep.json` | `subset` | step 3's sweep (`comparison`), the one d1 is compared with |
| `sentinel_pan2012_subset_check.json` | `subset` | the whole check |

A check document is JSON with `kind` `subset-check` and `schema` 2. It records the rule (`interval`
`wilson`, `alpha` 0.05, `family`, the number of interval tests that gate, and `z`, the width every interval
uses), the `reported` points, `inputs` (the SHA-256 of each sweep it compared and each group's realized count
and realized-ids hash), `below_floor`, `differences` (any threshold, selection count or near setting that
differs from the full split), one entry per configuration, rate and slice in `points` with its counts and
verdicts, and `passed`. The whole check adds `cap_change`, `threshold_change` and `excluded` (each group's
unreadable and failed counts). Every verdict, the family and the width are recomputed when the document is
read, and one that contradicts its counts is refused. No id, author or text appears in it.

`check-sample` writes its sweep and check even when step 1 fails, and exits 1; a failing check is never
committed, which review enforces ([decision-134]). The test-read gate records the committed check's SHA-256
([decision-130]), and `subset` refuses to run unless that check passed and was computed from the committed
sweeps as they are now.

### Running the check

In environment A, offline, once d1's run has stopped (the run folder and its combined cache are private, so
point the options at wherever the run's folder is):

```bash
HF_HUB_OFFLINE=1 uv run --extra sentinel --locked python scripts/run_sentinel_pan2012.py check-sample \
    --d1-run results/private/d1_pan2012 --cache results/private/sentinel_pan2012_message_scores.jsonl.gz
```

Commit its two files if it passed. After [TASK-13]'s `scripts/d1_pan2012_results.py gate` and `open`:

```bash
HF_HUB_OFFLINE=1 uv run --extra sentinel --locked python scripts/run_sentinel_pan2012.py subset \
    --d1-run results/private/d1_pan2012 --d1-cache results/private/d1_pan2012_answers.jsonl.gz \
    --cache results/private/sentinel_pan2012_message_scores.jsonl.gz
```

## Expected precision

Half-widths of 95% intervals at the target (normal approximation), in percentage points:

| Negatives | FPR 1% | 2.5% | 5% | 10% |
|---|---:|---:|---:|---:|
| 7,300, full split | 0.23 | 0.36 | 0.50 | 0.69 |
| 1,841, flagged slice | 0.45 | 0.71 | 1.00 | 1.37 |
| 3,650 (floor), full split | 0.32 | 0.51 | 0.71 | 0.97 |

Recall is known to within 1.6 points on the full split (3,737 positives) and 2.4 on the slice (1,727) at the
target. A run stopped at the floor has scored only the positives the order reached with the negatives, 1,868
(861 in the slice), so recall there is known to within 2.3 and 3.3 points. Small cells, such as the slice at
1%, need Wilson intervals ([TASK-37]).

These widths treat conversations as independent draws. Between detectors they are not: one author writes
many conversations, and an author's conversations are flagged or cleared together. [TASK-37] measured how
much that widens the comparison's intervals, as a design effect per rate (up to 4.4, for recall), in
`results/pan2012_comparison_uncertainty.json` ([decision-152]). The subset check's step 1 is unaffected,
since its sample is drawn conversation by conversation from the split it is compared with ([decision-165]).

## Uncertainty of the comparison

After the comparison sweeps are committed, [TASK-37]'s bootstrap reruns in about a minute in environment B,
with its seed, round count, numpy version and bit generator recorded in its output ([decision-164]). It
rebuilds both detectors' inputs from the data and the private caches, checks them against the committed
sweeps, and writes only the committed file:

```bash
uv run --project envs/spike-b --locked python scripts/comparison_uncertainty.py run \
    --data data/pan2012 --cache results/private/sentinel_pan2012_message_scores.jsonl.gz \
    --d1-run results/private/d1_pan2012 --d1-cache results/private/d1_pan2012_answers.jsonl.gz
```

`preflight` in place of `run` prints the author-group diagnostic and the shared catches without
resampling.

## Where first flags land

[TASK-28]'s placement check reruns in environment B, once the three sweeps it reads are
committed (Sentinel on the full split and on the subset, and d1). It rebuilds each reported configuration's
test records, refuses unless the recomputed (tp, fp, fn, tn) equal every committed row's and the runs'
cached first suspicious messages equal the loader's ([decision-178]), and writes only
`results/first_flag_placement.json`. It draws nothing at random, so it has no seed:

```bash
uv run --project envs/spike-b --locked python scripts/first_flag_placement.py run \
    --data data/pan2012 --cache results/private/sentinel_pan2012_message_scores.jsonl.gz \
    --d1-run results/private/d1_pan2012 --d1-cache results/private/d1_pan2012_answers.jsonl.gz
```

`preflight` in place of `run` prints the same counts and medians and writes nothing. The figure and the
results page then read the committed file: `uv run --group notebooks python scripts/build_figures.py`.

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-56]: <../backlog/decisions/decision-56 - Results-are-reported-on-the-full-splits-single-author-conversations-included-and-on-the-flagged-slice.md>
[decision-72]: <../backlog/decisions/decision-72 - Train-test-separation-is-structural-the-validation-carve-out-takes-20-of-trains-author-groups-stratified-by-label-and-every-detectors-threshold-comes-from-it.md>
[decision-75]: <../backlog/decisions/decision-75 - One-operating-threshold-per-detector-configuration-and-target-rate-chosen-on-all-validation-negatives-applies-to-the-full-split-and-the-flagged-slice-alike.md>
[decision-77]: <../backlog/decisions/decision-77 - d1-and-Sentinel-are-compared-on-every-PAN-2012-test-positive-plus-7300-test-and-7300-validation-negatives-taken-in-a-salted-hash-order-with-prefixes-capped-at-50-messages.md>
[decision-78]: <../backlog/decisions/decision-78 - Sentinel-and-d1-comparison-rows-take-both-thresholds-from-the-same-realized-validation-negatives-capped-at-50-messages-and-d1-is-reported-on-the-subset-only.md>
[decision-79]: <../backlog/decisions/decision-79 - Score-transforms-are-element-wise-a-sweep-over-a-slice-missing-a-class-raises-and-the-full-subset-dimension-enters-the-sweep-format-once-TASK-13-has-realized-its-ids.md>
[decision-80]: <../backlog/decisions/decision-80 - The-validation-carve-out-and-the-evaluation-subset-draw-with-one-salted-hash-rule-hash_order-a-carve-out-groups-key-is-its-smallest-conversation-id.md>
[decision-92]: <../backlog/decisions/decision-92 - Every-flag-gets-human-review-and-a-report-to-NCMEC-needs-a-second-independent-review-first-except-where-a-child-is-in-imminent-danger.md>
[decision-114]: <../backlog/decisions/decision-114 - Subset-rows-carry-their-evaluation-set-threshold-source-and-prefix-cap-one-combination-per-sweep-file-at-schema-3-with-the-cap-applied-by-sweep.md>
[decision-115]: <../backlog/decisions/decision-115 - Subset-precision-F1-latency-weighted-F1-and-reviews-are-prevalence-corrected-with-f-scored-over-population-and-raw-subset-precision-appears-only-labelled-uncorrected.md>
[decision-116]: <../backlog/decisions/decision-116 - Step-1-of-the-Sentinel-full-versus-subset-check-keeps-the-conversations-d1-could-not-read-or-failed-on-steps-2-and-3-leave-them-out.md>
[decision-124]: <../backlog/decisions/decision-124 - Step-1-of-the-Sentinel-full-versus-subset-check-passes-on-exact-true-positives-when-d1-reached-every-positive-and-on-Wilson-intervals-otherwise-gating-only-the-reported-points.md>
[decision-130]: <../backlog/decisions/decision-130 - The-test-read-gate-also-requires-the-committed-Sentinel-sample-check-file-to-match-the-SHA-256-the-gate-file-records.md>
[decision-134]: <../backlog/decisions/decision-134 - check-sample-writes-its-sweep-and-report-even-when-step-1-fails-and-exits-1-a-failing-check-is-never-committed.md>
[decision-151]: <../backlog/decisions/decision-151 - Step-1-of-the-Sentinel-full-versus-subset-check-bounds-its-family-wise-error-with-a-Bonferroni-correction-over-the-interval-tests-that-gate-adopted-after-a-chance-failure.md>
[decision-152]: <../backlog/decisions/decision-152 - TASK-37-uses-Wilson-intervals-on-every-row-an-author-group-bootstrap-that-re-chooses-thresholds-at-the-reported-points-and-six-Bonferroni-corrected-paired-tests-at-the-5-percent-target.md>
[decision-164]: <../backlog/decisions/decision-164 - TASK-37-writes-no-private-per-conversation-outputs-decision-152-item-7-lists-what-would-stay-private-if-kept-and-the-bootstrap-replicates-regenerate-from-the-recorded-seed-numpy-version-and-bit-generator.md>
[decision-165]: <../backlog/decisions/decision-165 - Clustering-by-author-does-not-enter-the-subset-checks-step-1-so-decision-152s-consequence-that-docs-evaluation-subset.md-reports-a-measured-design-effect-there-is-withdrawn.md>
[decision-178]: <../backlog/decisions/decision-178 - TASK-28s-committed-placement-takes-first-marked-lines-from-the-loader-checked-against-each-run-withholds-medians-below-MIN_N-and-leaves-Wilson-intervals-to-the-reader.md>
[TASK-13]: <../backlog/tasks/task-13 - Run-d1-on-PAN-2012.md>
[TASK-28]: <../backlog/tasks/task-28 - Check-whether-first-flags-land-on-suspicious-messages-or-early-small-talk.md>
[TASK-35]: <../backlog/tasks/task-35 - Fix-a-shared-seeded-PAN-2012-evaluation-subset-that-d1-can-afford.md>
[TASK-36]: <../backlog/tasks/task-36 - Schedule-d1s-machine-time-up-to-the-2026-12-14-cut-off.md>
[TASK-37]: <../backlog/tasks/task-37 - Report-uncertainty-and-a-paired-test-for-the-Sentinel-versus-d1-comparison.md>
[TASK-39]: <../backlog/tasks/task-39 - Report-Sentinel-on-the-evaluation-subset-and-check-it-against-its-full-split-results.md>
