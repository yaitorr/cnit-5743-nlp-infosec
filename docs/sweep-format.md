# The sweep file format

A sweep is one detector's results over a grid fixed before the run ([decision-39]), written as one JSON
file under `results/` and committed. [TASK-11] writes the first one, `results/sentinel_pan2012_sweep.json`;
[TASK-13] (d1) and [TASK-18] (the cascade) write theirs in the same format, so the results notebook reads
every detector the same way.

Read and write a sweep only through `grooming_eval.evaluation`: `write_sweep` checks what may be
committed, and `read_sweep` rebuilds the typed records. Read one cell with `SweepFile.row(...)` or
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
| `schema` | `2` (rows name their near rule since [decision-97]). `read_sweep` refuses any other value. |
| `grid` | The grid the rows cover, fixed before the run: `grooming_eval.evaluation.GRID` on the full test split; a run on an evaluation subset names its own (decision-77, which lands with TASK-35). |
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

One threshold is chosen per configuration and `max_fpr`, on all validation negatives, and applied
unchanged to every slice of test ([decision-75]). A conversation counts as flagged once any prefix's score
reaches the threshold, so it is flagged exactly when its highest score does.

| Key | Meaning |
|---|---|
| `configuration` | `detector`, `score` and `aggregator`, for example `sentinel`, `clipped`, `skewness`. The notebook filters on these. |
| `max_fpr`, `p_anchor`, `p`, `slice` | The grid cell. |
| `threshold` | The threshold chosen for this configuration and `max_fpr`. |
| `near_tolerance` | How far numerical noise may move a score, in this configuration's score units; the near counts are judged with it. For Sentinel it is 10 times the noise floor of a log ratio ([decision-35]): exact for a top-k mean, approximate for skewness, which divides by a spread. |
| `near_rule` | Which rule judged `n_near_positives` and `n_near_negatives`: `highest_score` (the highest score within `near_tolerance` of the threshold) or `clipped_cut_off:0.1` (Sentinel's clipped scores, cut-off 0.1). A rule with a parameter carries it after a colon, so two rules that judge differently never share a name. A detector with its own rule names it here, so rows joined across detectors say what their near counts mean ([decision-97]). |
| `selection_n_flagged`, `selection_n_negatives` | Validation negatives flagged at the threshold, out of all validation negatives: the counts the threshold was chosen on. The same on every slice. |
| `validation_n_flagged`, `validation_n_negatives` | The same on the row's slice of validation. This rate can exceed `max_fpr`, because the threshold was not chosen on the slice. |
| `tp`, `fp`, `fn`, `tn` | Test conversations at the threshold, on the row's slice. |
| `precision`, `recall`, `f1` | From those counts. |
| `speed`, `f_latency` | Latency-weighted F1 at `p` ([TASK-10]). `speed` is `null` when nothing was correctly flagged. |
| `n_near_positives`, `n_near_negatives` | The slice's test positives and negatives whose flag noise within `near_tolerance` could flip. By default, those whose highest score lies within `near_tolerance` of the threshold. Sentinel's clipped scores jump at `clip_cut_off`, so for them a conversation is near when a log ratio lies within `near_tolerance` of the cut-off, or when one is above it and its highest score is near the threshold; one whose log ratios are all below the cut-off scores 0 under any such noise and is never near ([decision-97]). That rule is conservative for skewness, which stays 0 under 10 messages. |

Every rate comes with its numerator and denominator, so a reader can tell 2 of 4 from 200 of 400. Rows come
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

A new detector writes its own sweep file with `GRID`, so its rows line up with Sentinel's cell by cell; a run
on an evaluation subset names its own grid (decision-77, which lands with TASK-35). The results page reads early catches at
`EARLY_ANCHOR` (message 15, [decision-53]), so a grid meant for that page keeps it among its anchors. It fills
`configuration` with its own names, `settings` with its own settings and `leakage` with `null` if it has no
index. A new grouping of conversations (for example [TASK-15]'s slang and standard English) is a new entry in
`grooming_eval.evaluation.SLICES`, not a new field.

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-35]: <../backlog/decisions/decision-35 - The-no-look-ahead-check-tolerates-Sentinels-batch-noise-up-to-gate-1as-limit-10-x-noise_floor.md>
[decision-39]: <../backlog/decisions/decision-39 - The-results-notebook-is-one-static-page-of-experiment-results-read-from-committed-aggregates-and-the-report-carries-the-narrative.md>
[decision-40]: <../backlog/decisions/decision-40 - Statistics-over-conversations-may-be-committed-at-any-granularity-per-conversation-rows-chat-text-and-the-data-itself-stay-out.md>
[decision-41]: <../backlog/decisions/decision-41 - Latency-weighted-F1-takes-the-penalty-constant-p-as-an-argument-defaulting-to-Vogts-ln3-89.md>
[decision-49]: <../backlog/decisions/decision-49 - The-detection-rate-curves-range-is-a-required-argument-never-read-off-the-data.md>
[decision-53]: <../backlog/decisions/decision-53 - Early-means-within-15-non-empty-messages-so-the-runs-latency-penalty-uses-p-ln3-14.md>
[decision-54]: <../backlog/decisions/decision-54 - Evaluate-false-positive-rates-of-2.5-5-preferred-and-10-fixed-on-held-out-data-with-1-for-comparison-only.md>
[decision-56]: <../backlog/decisions/decision-56 - Results-are-reported-on-the-full-splits-single-author-conversations-included-and-on-the-flagged-slice.md>
[decision-75]: <../backlog/decisions/decision-75 - One-operating-threshold-per-detector-configuration-and-target-rate-chosen-on-all-validation-negatives-applies-to-the-full-split-and-the-flagged-slice-alike.md>
[decision-81]: <../backlog/decisions/decision-81 - Leakage-counts-short-chats-only-as-exact-repeats-the-near-threshold-tolerance-is-set-per-configuration-the-sweeps-meta-is-typed-and-a-cache-is-read-only-under-its-expected-provenance.md>
[decision-96]: <../backlog/decisions/decision-96 - TASK-11-encodes-on-the-fastest-device-the-machine-has-in-float32-and-records-which.md>
[decision-97]: <../backlog/decisions/decision-97 - For-clipped-Sentinel-scores-a-flag-counts-as-near-the-threshold-when-a-log-ratio-sits-within-tolerance-of-the-clipping-cut-off-or-when-one-is-above-the-cut-off-and-the-highest-score-is-within-tolerance-of-the-threshold.md>
[TASK-10]: <../backlog/tasks/task-10 - Implement-latency-weighted-F1-and-early-detection-curves.md>
[TASK-11]: <../backlog/tasks/task-11 - Run-Sentinel-on-PAN-2012.md>
[TASK-13]: <../backlog/tasks/task-13 - Run-d1-on-PAN-2012.md>
[TASK-15]: <../backlog/tasks/task-15 - False-positive-analysis-on-benign-chat.md>
[TASK-18]: <../backlog/tasks/task-18 - Evaluate-the-Sentinel-to-d1-cascade.md>
