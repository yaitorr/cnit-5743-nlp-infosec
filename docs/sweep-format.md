# The sweep file format

A sweep is one detector's results over a grid fixed before the run ([decision-39]), on one evaluation set
([decision-114]), written as one JSON file under `results/` and committed. [TASK-11] writes the first one, `results/sentinel_pan2012_sweep.json`;
[TASK-13] (d1) writes its own in the same format, so the results notebook reads every detector the same way.
The cascade ([TASK-18]) would have too; it closed unrun ([decision-179]).

Read and write a sweep only through `grooming_eval.evaluation`: `write_sweep` checks what may be
committed, and `read_sweep` rebuilds the typed records (`parse_sweep` does the same for a document
already parsed from JSON). Read one cell with `SweepFile.row(...)` or
`SweepFile.curve(...)`; a cell the file does not hold raises `LookupError`. Each (configuration, `max_fpr`,
`p_anchor`, `slice`) is at most one row and each (configuration, `max_fpr`, `slice`) at most one curve, all
inside `grid`: building or reading a file that breaks this raises `ValueError`, so a loop over the rows never
counts a cell twice. This page says what the file holds and why, for a reader who wants to use or audit the
numbers.

## What a sweep may hold

Counts, rates and settings only ([decision-40]). No conversation id, author, text or token from the chats,
and nothing in dataset order. Rows and curves are typed records of counts and rates, so they have nowhere
to put any of these; `meta` is where a string could slip in, and `write_sweep` enforces what can be
checked mechanically:

- It refuses a path under `results/private/` or `artifacts/`, because the file is meant to be committed.
- Every string in `meta` must be one short token (letters, digits and `_ . : / + -`, at most 64
  characters). Chat text and joined lists of ids do not fit. Keys that name ids or authors (`id`, `ids`,
  `author`, ...) are refused, and so are lists of strings ([decision-81]).
- JSON has no infinity or NaN. An infinite threshold is written as the string `"inf"` or `"-inf"`; any
  other non-finite number is refused.

A single id-shaped token cannot be told from a setting name, so the check does not catch everything. The
residue is accepted ([decision-81]); per-conversation output belongs in `results/private/` (see AGENTS.md).

## Top level

| Key | Holds |
|---|---|
| `schema` | `3`: rows name their near rule since [decision-97], and their evaluation set since [decision-114]. `read_sweep` refuses any other value; `scripts/migrate_sweep_schema_3.py` rewrites a schema-2 file without reading any data. |
| `grid` | The grid the rows cover, fixed before the run: `grooming_eval.evaluation.GRID` on the full test split, `SUBSET_GRID` (curves to message 50) on the evaluation subset. |
| `evaluation` | Which conversations, prefixes and validation negatives every row and curve in the file was computed on. One per file. |
| `sampling` | For a subset file, how the run sampled PAN-2012; `null` for the full split. |
| `meta` | What a reader needs to trust and reproduce the sweep. |
| `rows` | One row per configuration, target rate, latency anchor and slice. |
| `curves` | Detection-rate curve counts per configuration, target rate and slice. |

## `grid`

| Key | Meaning |
|---|---|
| `max_fprs` | Target false-positive rates a threshold is chosen for ([decision-54]). |
| `p_anchors` | Latency-penalty anchors `m`: a flag at message `m` earns half credit, and `p = ln 3 / (m - 1)`. 15 is [decision-53]'s, 90 is Vogt's default ([decision-41]). |
| `max_messages` | How far each detection curve runs ([decision-49]). |
| `slices` | Which conversations rows are computed on: `full` (every test conversation) and `flagged` (at least 6 non-empty messages and at least 2 authors, [decision-56]). |

Nothing in the grid is in a detector's score units. The near-threshold tolerance, which is, sits in each
row ([decision-81]).

## `evaluation`

[decision-78] has every row say whether it is a full-split or a subset row, so rows with different
thresholds are never compared unseen. A file holds one combination ([decision-114]); every row and curve
repeats it, so rows joined across files keep their label.

| Key | Values |
|---|---|
| `evaluation_set` | `full-split`: the whole test split (not `full`, which names a slice). `subset`: the realized evaluation subset ([decision-77]), less the conversations [TASK-13]'s d1 run records as unreadable or failed, which both detectors' subset rows leave out. The one exception is step 1 of Sentinel's full-versus-subset check (`threshold_source` `validation`, no cap), which keeps them, so its `unreadable` and `failed` are 0 ([decision-116]). |
| `threshold_source` | `validation`: all validation negatives, uncapped ([decision-72], [decision-75]). `subset-validation`: the realized validation negatives, capped like test ([decision-78]). |
| `prefix_cap` | The last prefix scored (`50`), or `null` for every prefix. A conversation first flagged after it counts as not flagged. |

Four combinations mean something, and each has a name in `grooming_eval.evaluation`:

| Name | Set | Threshold source | Cap | Used for |
|---|---|---|---|---|
| `FULL_SPLIT` | `full-split` | `validation` | none | Sentinel's headline rows |
| `COMPARISON` | `subset` | `subset-validation` | 50 | Sentinel versus d1, and step 3 of the check in `docs/evaluation-subset.md` |
| `CHECK_SAMPLE` | `subset` | `validation` | none | step 1 of that check |
| `CHECK_CAP` | `subset` | `validation` | 50 | step 2 of that check |

`sweep` applies the cap itself, to test and, for `subset-validation`, to validation, so no caller can forget
it.

## `sampling`

What the prevalence correction and the below-floor label need, as counts ([decision-114], [decision-115]).

| Key | Meaning |
|---|---|
| `populations` | For each slice, the whole test split's `negatives` and `positives`, from `results/pan2012_eval_subset_counts.json`. The full slice's must equal the test groups' `population`. |
| `groups` | For each group of [decision-77] (`test-positives`, `test-negatives`, `validation-negatives`): `population`, `realized` (how far the run got in its order), `unreadable` and `failed` (left out of every row), and `realized_ids_sha256`, a SHA-256 over the realized ids, left-out ones included (`eval_subset.ids_sha256`). Two detectors' files cover the same realized sample exactly when these hashes match. The hash says nothing about which conversations were left out ([decision-122]): both detectors' sweeps take those ids from the same private d1 run record, and `Sampling.left_out` holds them in memory only, so a sampling read back from a file cannot be swept. |

Every detector's run builds this with `evaluation.subset_sampling`, from the counts file, `realized()`'s
output and the ids the d1 run recorded as unreadable or failed, so two files describe one sample the same way.
`sweep` checks that its records are that sample by their hashes, and `SweepFile` checks every row's counts
against it, on build and on read.

A subset file is below the floor ([decision-106], item 2) when either negative group's `realized` is under
3,650. That is a property of the file (`SweepFile.below_floor`), not stored on rows: a reader that joins rows
across files keeps each file's label with its rows, and shows it on every one.

## `meta`

| Key | Meaning |
|---|---|
| `dataset` | For example `pan2012`. |
| `pins` | One scalar per key: what ran. For Sentinel: `environment` (`A`, `B`, or `other` for any other virtual environment), `python`, `platform`, `torch_threads`, package versions, `encoder_revision`, `sentinel_commit`. |
| `settings` | One scalar per key: what the run was under, by the names the index and the score cache record them under. For Sentinel: `carve_out_salt`, `carve_out_share`, `leakage_min_length`, `device` (where the encoder ran: the fastest the machine had, [decision-96]), `top_k`, `neg_to_pos_ratio` (`"all"`: every distinct benign text) and `seed`; `n_harmful_texts`, `n_benign_texts` and a SHA-256 of each side's texts; the `noise_floor` the tolerance comes from (that device's own float32 measurement); `clip_cut_off`, the log ratio at which clipped scores jump from 0 ([decision-97]); `n_validation_records` and `n_test_records`. |
| `carve_out` | The validation carve-out's counts (`CarveOutCounts`): share, salt, groups, conversations, largest group. |
| `leakage` | The leakage check's counts (`LeakageCounts`), or `null` for a detector without an index (d1). |
| `reported` | The operating points the report quotes, each a configuration and a `max_fpr`. Every other row is exploration. |

Pairs written as two-element lists are always `[negatives, positives]`.

## `rows`

One threshold is chosen per configuration and `max_fpr`, on the threshold source's validation negatives,
and applied unchanged to every slice of test ([decision-75]). A conversation counts as flagged once any prefix's score
reaches the threshold, so it is flagged exactly when its highest score does.

| Key | Meaning |
|---|---|
| `configuration` | `detector`, `score` and `aggregator`, for example `sentinel`, `clipped`, `skewness`. The notebook filters on these. |
| `evaluation` | The file's `evaluation`, repeated. |
| `max_fpr`, `p_anchor`, `p`, `slice` | The grid cell. |
| `threshold` | The threshold chosen for this configuration and `max_fpr`. |
| `near_tolerance` | How far numerical noise may move a score, in this configuration's score units; the near counts are judged with it. For Sentinel it is 10 times the noise floor of a log ratio ([decision-35]): exact for a top-k mean, approximate for skewness, which divides by a spread. |
| `near_rule` | Which rule judged `n_near_positives` and `n_near_negatives`: `highest_score` (the highest score within `near_tolerance` of the threshold) or `clipped_cut_off:0.1` (Sentinel's clipped scores, cut-off 0.1). A rule with a parameter carries it after a colon, so two rules that judge differently never share a name. A detector with its own rule names it here, so rows joined across detectors say what their near counts mean ([decision-97]). |
| `selection_n_flagged`, `selection_n_negatives` | Validation negatives flagged at the threshold, out of the threshold source's validation negatives: the counts the threshold was chosen on. The same on every slice. |
| `validation_n_flagged`, `validation_n_negatives` | The same on the row's slice of validation. This rate can exceed `max_fpr`, because the threshold was not chosen on the slice. |
| `tp`, `fp`, `fn`, `tn` | Test conversations at the threshold, on the row's slice, as scored. |
| `population` | The slice's whole-test-split `negatives` and `positives`. On a full row they equal `fp + tn` and `tp + fn`. |
| `recall` | `tp / (tp + fn)`. |
| `precision`, `f1` | Estimates for the population ([decision-115]). On a full row, from the counts. On a subset row, prevalence-corrected: each label is weighted by the inverse of its sampling fraction, scored over population, so `precision` is **not** `tp / (tp + fp)`. The raw value is `uncorrected_precision(row)`, and whatever shows it says it is uncorrected. |
| `speed`, `f_latency` | Latency-weighted F1 at `p` ([TASK-10]): `f1` times `speed`, which uses true positives only and needs no correction. `speed` is `null` when nothing was correctly flagged. |
| `n_near_positives`, `n_near_negatives` | The slice's test positives and negatives whose flag noise within `near_tolerance` could flip. By default, those whose highest score lies within `near_tolerance` of the threshold. Sentinel's clipped scores jump at `clip_cut_off`, so for them a conversation is near when a log ratio lies within `near_tolerance` of the cut-off, or when one is above it and its highest score is near the threshold; one whose log ratios are all below the cut-off scores 0 under any such noise and is never near ([decision-97]). That rule is conservative for skewness, which stays 0 under 10 messages. In a capped file, near is judged only on the messages up to the cap ([decision-125]). |

Every rate within one label (recall, false-positive rates) comes with its numerator and denominator, so a
reader can tell 2 of 4 from 200 of 400. Precision, F1 and latency-weighted F1 on a subset row are estimates,
not counts; the row holds everything they are computed from.

Reviews per 1,000 conversations are computed from a row, not stored: `first_reviews_per_thousand` and
`second_reviews_per_thousand` in `grooming_eval.evaluation` estimate them for the population on any row.
`grooming_eval.report`'s count-based helpers (`precision`, `first_reviews`, `second_reviews`,
`reviews_per_thousand`) refuse a subset row. Rows come
one configuration after another, and within each in grid order (`max_fpr`, then anchor, then slice); curves
likewise (`max_fpr`, then slice). Never in conversation order.

## `curves`

For each configuration, `max_fpr` and slice, how many test conversations had been flagged after each
number of messages seen ([TASK-10]'s `FlagRates`): `messages_seen` runs from 1 to `max_messages`, and
`positives_flagged` and `negatives_flagged` are counts at each point, out of `n_positives` and
`n_negatives`. The counts are cumulative, and the denominators do not shrink: a conversation shorter than a
point still counts, with its flag (or none) carried forward. A flag later than `max_messages` falls outside
the curve, so the last point can sit below the row's recall or false-positive rate.

## Adding a detector

A new detector writes its own sweep file with `GRID` and `FULL_SPLIT` for the full test split, or with
`SUBSET_GRID`, `COMPARISON` and the run's `Sampling` for the evaluation subset, so its rows line up with
Sentinel's of the same evaluation cell by cell. The results page reads early catches at
`EARLY_ANCHOR` (message 15, [decision-53]), so a grid meant for that page keeps it among its anchors. It fills
`configuration` with its own names, `settings` with its own settings and `leakage` with `null` if it has no
index. A new grouping of conversations within PAN-2012 is a new entry in `grooming_eval.evaluation.SLICES`, not a
new field. A grouping from another dataset goes in that dataset's own aggregate file instead, as
[TASK-15]'s slang bands on CONDA do (`results/sentinel_conda_false_flags.json`, [decision-168]).

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-35]: <../backlog/decisions/decision-35 - The-no-look-ahead-check-tolerates-Sentinels-batch-noise-up-to-gate-1as-limit-10-x-noise_floor.md>
[decision-39]: <../backlog/decisions/decision-39 - The-results-notebook-is-one-static-page-of-experiment-results-read-from-committed-aggregates-and-the-report-carries-the-narrative.md>
[decision-40]: <../backlog/decisions/decision-40 - Statistics-over-conversations-may-be-committed-at-any-granularity-per-conversation-rows-chat-text-and-the-data-itself-stay-out.md>
[decision-41]: <../backlog/decisions/decision-41 - Latency-weighted-F1-takes-the-penalty-constant-p-as-an-argument-defaulting-to-Vogts-ln3-89.md>
[decision-49]: <../backlog/decisions/decision-49 - The-detection-rate-curves-range-is-a-required-argument-never-read-off-the-data.md>
[decision-53]: <../backlog/decisions/decision-53 - Early-means-within-15-non-empty-messages-so-the-runs-latency-penalty-uses-p-ln3-14.md>
[decision-54]: <../backlog/decisions/decision-54 - Evaluate-false-positive-rates-of-2.5-5-preferred-and-10-fixed-on-held-out-data-with-1-for-comparison-only.md>
[decision-56]: <../backlog/decisions/decision-56 - Results-are-reported-on-the-full-splits-single-author-conversations-included-and-on-the-flagged-slice.md>
[decision-72]: <../backlog/decisions/decision-72 - Train-test-separation-is-structural-the-validation-carve-out-takes-20-of-trains-author-groups-stratified-by-label-and-every-detectors-threshold-comes-from-it.md>
[decision-75]: <../backlog/decisions/decision-75 - One-operating-threshold-per-detector-configuration-and-target-rate-chosen-on-all-validation-negatives-applies-to-the-full-split-and-the-flagged-slice-alike.md>
[decision-77]: <../backlog/decisions/decision-77 - d1-and-Sentinel-are-compared-on-every-PAN-2012-test-positive-plus-7300-test-and-7300-validation-negatives-taken-in-a-salted-hash-order-with-prefixes-capped-at-50-messages.md>
[decision-78]: <../backlog/decisions/decision-78 - Sentinel-and-d1-comparison-rows-take-both-thresholds-from-the-same-realized-validation-negatives-capped-at-50-messages-and-d1-is-reported-on-the-subset-only.md>
[decision-81]: <../backlog/decisions/decision-81 - Leakage-counts-short-chats-only-as-exact-repeats-the-near-threshold-tolerance-is-set-per-configuration-the-sweeps-meta-is-typed-and-a-cache-is-read-only-under-its-expected-provenance.md>
[decision-96]: <../backlog/decisions/decision-96 - TASK-11-encodes-on-the-fastest-device-the-machine-has-in-float32-and-records-which.md>
[decision-97]: <../backlog/decisions/decision-97 - For-clipped-Sentinel-scores-a-flag-counts-as-near-the-threshold-when-a-log-ratio-sits-within-tolerance-of-the-clipping-cut-off-or-when-one-is-above-the-cut-off-and-the-highest-score-is-within-tolerance-of-the-threshold.md>
[decision-106]: <../backlog/decisions/decision-106 - If-a-d1-run-slips-what-finished-is-reported-with-its-size-PAN-2012-may-run-until-its-target-but-no-later-than-noon-on-2026-12-14-and-CONDA-takes-the-rest-of-the-day.md>
[decision-114]: <../backlog/decisions/decision-114 - Subset-rows-carry-their-evaluation-set-threshold-source-and-prefix-cap-one-combination-per-sweep-file-at-schema-3-with-the-cap-applied-by-sweep.md>
[decision-115]: <../backlog/decisions/decision-115 - Subset-precision-F1-latency-weighted-F1-and-reviews-are-prevalence-corrected-with-f-scored-over-population-and-raw-subset-precision-appears-only-labelled-uncorrected.md>
[decision-116]: <../backlog/decisions/decision-116 - Step-1-of-the-Sentinel-full-versus-subset-check-keeps-the-conversations-d1-could-not-read-or-failed-on-steps-2-and-3-leave-them-out.md>
[decision-122]: <../backlog/decisions/decision-122 - A-subset-file-hashes-each-groups-realized-ids-and-the-two-detectors-sweeps-share-one-private-list-of-left-out-conversations.md>
[decision-125]: <../backlog/decisions/decision-125 - The-clipped-near-rule-takes-the-prefix-cap-as-a-required-argument-so-a-capped-sweeps-near-counts-read-only-messages-up-to-the-cap.md>
[decision-168]: <../backlog/decisions/decision-168 - CONDA-is-scored-by-Sentinel-only-one-conversation-per-match-at-PAN-2012s-full-split-thresholds-and-grouped-by-fixed-slang-bands-chosen-before-any-score.md>
[decision-179]: <../backlog/decisions/decision-179 - TASK-16-TASK-17-TASK-18-and-TASK-43-close-unrun-at-the-end-of-the-tech-track-the-cascade-is-estimated-from-the-paired-counts-instead-amending-decision-106-item-4.md>
[TASK-10]: <../backlog/tasks/task-10 - Implement-latency-weighted-F1-and-early-detection-curves.md>
[TASK-11]: <../backlog/tasks/task-11 - Run-Sentinel-on-PAN-2012.md>
[TASK-13]: <../backlog/tasks/task-13 - Run-d1-on-PAN-2012.md>
[TASK-15]: <../backlog/tasks/task-15 - False-positive-analysis-on-benign-chat.md>
[TASK-18]: <../backlog/archive/tasks/task-18 - Evaluate-the-Sentinel-to-d1-cascade.md>
