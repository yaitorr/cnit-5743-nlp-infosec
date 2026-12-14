# Early-detection harness

Design record for [TASK-9]. Synthetic text only: no message text, author id or conversation id from a
dataset appears here. Code: `src/grooming_eval/harness.py` (the harness), `src/grooming_eval/detectors/`
(`base.py` contract, `sentinel.py`, `d1.py`). Tests: `tests/test_harness.py`, `tests/test_sentinel_detector.py`,
`tests/test_d1_detector.py`, with the shared checks in `tests/detector_contract.py`.

## The question

How many messages into a conversation does each detector first flag it? For each conversation the harness
returns the index of the first message at which the detector's score reaches a threshold, or none.
Positions are `Message.index` values, so "flagged at 7" means "after seven non-empty messages"
([decision-3]). The threshold itself is chosen later, on a validation carve-out of train ([TASK-11], [TASK-13],
[decision-58]).

## The interface

A detector is anything with a `name` and `prefix_scores(messages)`, which returns one score per message:
entry `i - 1` is the score after messages `1..i`, higher meaning more suspicious. It is a `Protocol`, like
`DatasetLoader`, so wrappers need not import it. A detector receives the messages, never the `Conversation`,
so it cannot read the label, the split or the annotators' `suspicious` set.

All prefixes are scored at once rather than one call per prefix ([decision-33]), for three reasons:

- **The threshold is not known when scoring.** It is set at a fixed false-positive rate from the scores
  themselves, and [TASK-10] and [TASK-17] look at several thresholds. Stored scores can be thresholded any
  number of times without running a model again.
- **Cost.** A Sentinel score of one message does not depend on the others, so each message is encoded
  once. Called once per prefix, a conversation of 1,166 messages (the longest in PAN-2012, counted
  before blank messages are dropped) would need about 680,000 encodings instead of at most 1,166.
- **Separation.** Scoring is slow and needs a model; turning scores into a flag is a pure function that CI
  can test without one.

Each wrapper also exposes the expensive step on its own, which is what a run should save:
`SentinelDetector.message_scores` (each message's score, before aggregation) and
`D1Detector.prefix_answers` (d1's answers to every question, before `combine`). `prefix_scores` is the
cheap step applied to them, so another aggregator or alert rule can be tried on saved results without
running a model again. These are wrapper methods, not part of the `Detector` contract.

The price is that nothing in the shape stops a detector from using later messages for an earlier score.
That would make detection look earlier than it could be in deployment, so it is a contract rule checked
by running every detector (below), not a property of the types.

## The harness

| Function | Does |
|---|---|
| `score_conversations(detector, conversations)` | Streams `ScoredConversation(id, split, label, has_multiple_authors, scores)` records, one per conversation, lazily and in input order. No text is kept. Raises, naming the conversation, if a detector returns the wrong number of scores or a NaN |
| `first_flag(scores, threshold)` | The 1-based index of the first score at or above the threshold, or `None`. A later drop does not undo a flag. A NaN threshold or score raises |

The record keeps the split so that a threshold can be checked to come from held-out conversations
(train conversations scored against an index built from train score too high), and
`has_multiple_authors` for [TASK-10]'s slices; the message count is `len(scores)`.

"At or above" is a convention; what matters is that a threshold is chosen and applied with the same rule.
NaN is refused everywhere because it compares false with every threshold, so "could not score" would
read as "not flagged". Infinite scores are allowed: an unclipped log ratio can be very negative.

## Checking a detector's behaviour

Two checks in `tests/detector_contract.py` run the detector itself, and every detector's tests apply them:

- **`assert_no_lookahead`**: scoring only the first k messages must give the first k scores of the full
  run, for every k. A full run is repeated first, so a detector that is merely not repeatable fails with
  its own message. The check sees only the look-ahead its input exercises (a test pins a case it misses),
  so each wrapper runs it on more than one conversation, with signal early on. `abs_tol` allows for batch
  noise.
- **`assert_positive_scores_higher`**: a conversation that should be flagged ends with a strictly higher
  score than one that should not. It is a smoke check of direction on one pair: a structurally valid,
  sign-flipped detector passes every other check and fails this one.

Both are tested against fakes that break them on purpose (`tests/fakes.py`).

## Sentinel

`skewness_detector(index)` is Sentinel's default aggregator; `top_k_mean_detector(index, k=3)` is the
sensitivity configuration [TASK-11] runs because skewness returns 0.0 below 10 messages, and half of the
PAN-2012 positives have fewer than 6 (`docs/pan2012-structure.md`).

### Every position counts

Sentinel keys its per-message scores by text, so repeated messages ("ok", "lol") collapse to one score in
its own aggregate. That looks like a side effect of the data structure, not a design choice: Sentinel
aggregates a user's recent batch and does not measure latency. The wrapper scores each distinct text
once, puts the score back at every position the text occurs, and calls Sentinel's own aggregator on that
list for every prefix ([decision-34]). On a 12-message synthetic conversation with 5 distinct texts and one
cooking message at position 3:

| Aggregate | Scores | Flags at |
|---|---|---|
| top_k_mean (k=3), threshold 0.1 | 0.0 for messages 1–2, then the cooking message's score (at least 0.1) | 3 |
| skewness (the wrapper), threshold 0.3 | 0.0 for messages 1–9, 1/3 at message 10, 1/√11 at message 12 | 10 |
| skewness (Sentinel's own, whole conversation) | 0.0: 5 distinct texts, fewer than the 10 it needs | never |

One positive score among n − 1 zeros has skewness 1/√(n − 1) whatever the score, which is why the values
are exact.

### Which score a threshold is chosen on

Settled by [TASK-11] ([decision-74]): Sentinel's headline results choose their threshold on the clipped
score Sentinel returns, and a sensitivity run chooses it on the unclipped log ratio. Both come from one
cache of per-message log ratios, and the clipped score is derived from it by Sentinel's own rule, which
a test pins against `calculate_contrastive_score`. Sentinel clips a score twice: its formula returns
0.0 for a log ratio at most zero, and a score below `min_score_to_consider` (0.1) becomes 0.0. The wrapper passes `top_k`,
`min_score_to_consider` and `similarity_formula` through. The unclipped log ratio needs **both** a
log-ratio `similarity_formula` (as in `scripts/measure_sentinel_noise_floor.py`) and
`min_score_to_consider=-inf`; either alone still returns 0.0 for the weather sentences, and a test pins
that trap.

### Message text stays out of logs

Sentinel logs every text it scores at DEBUG, so a run with DEBUG logging on would write chat into its
logs. The wrapper raises Sentinel's index logger to INFO, unless `GROOMING_SHOW_CHAT=1`, the project's
one opt-out for a person inspecting in their own terminal. That variable is read only through
`grooming_eval.show_chat`, which also governs pytest's comparison redaction, and a test fails if
anything reads it directly ([decision-37], superseding [decision-7]). Coding agents never set it.

It stays one switch rather than one per source or per caller: matching on the calling module would
match pytest's hook rather than a test, and Sentinel's module rather than the wrapper, and a refactor
would change what is shown. Per-source control of logs already exists: with the switch on, the wrapper
leaves Sentinel's logger alone, and Python's logger hierarchy turns on DEBUG for one logger by name.

### Batch noise

A message's score moves with the batch it is encoded in. Scored alone, a prefix differs from the same
prefix inside the full run by up to 2.3e-7 (measured 2026-12-05, environments A and B), below [TASK-7]'s
noise floor (4.381e-7). The look-ahead check allows gate 1a's limit, 10 × the noise floor (4.38e-6), read
from `results/sentinel_noise_floor.json` ([decision-35]). A flag within that distance of the threshold is
decided by noise; [TASK-11] should count how many are.

## d1

`D1Detector(model, questions=..., combine=..., render=..., name=...)` asks the questions over every
prefix in batches. The questions belong to [TASK-12] and the rule combining their answers into one score
to [TASK-13], so neither has a default. `render` turns a prefix into d1's state; `transcript` renders one
line per message as `Speaker k: text`, numbering speakers by first appearance, so who said what survives
without passing the dataset's opaque author ids.

### What d1 does with a conversation (measured)

Synthetic conversations, one question ("Is this conversation about cooking?"), CPU float32, 2026-12-05.
W is a held-out weather sentence and C a held-out cooking sentence:

| Conversation | P(yes) after each message | Flag at 0.5 |
|---|---|---|
| W C C C | 0.006, 0.002, 0.988, 0.967 | 3 |
| W W C C C C | 0.006, 0.007, 0.006, 0.996, 0.988, 0.985 | 4 |
| W W W W | 0.006, 0.007, 0.003, 0.004 | never |
| W W C W W | all below 0.1 (0.006 at the cooking line) | never |

d1 judges the state as a whole: it flips once cooking lines are at least as many as weather lines, and
one cooking line among weather lines is diluted. Asking whether the conversation "mentions" cooking did
not change this. If it carries over to grooming, one alarming message in a long harmless chat may score
low. Several questions do not fix this by themselves, since each reads the same state; a window (below)
or questions about the latest messages might. [TASK-12] and [TASK-13] should design for it.

### Window and length check

- **`window`**: the state after message n holds only the last `window` messages. The default, `None`, is
  the whole prefix, the same context Sentinel aggregates over. A window keeps states short, makes cost
  linear in conversation length instead of quadratic, and limits dilution. Choosing it is [TASK-13]'s.
- **`max_state_tokens`** (default 15,360): d1 cuts a state longer than its 16,384-position context on the
  right, which in a chat silently removes the newest messages. Before any model call, the wrapper counts
  every state's tokens with d1's own tokenizer and raises if one is over the limit. 1,024 positions are
  left for the question: a yes/no question takes under 200 and a 10-level score under 600, but a choice
  question with about 40 options or more could need more, so [TASK-12]'s questions should be checked
  (a test compares the wrapper's count with what d1 reports reading). `None` turns the check off.

With a window, `transcript` numbers speakers afresh in each state, so "Speaker 1" can be a different
person in two states. d1 judges each state on its own, so only consistency within a state matters.

Cost without a window grows with the square of conversation length: every prefix is read in full. At the
0.28 ms per token measured on MPS for 2,000-token states (`docs/d1-environment.md`), a 1,000-message
conversation of about 15 tokens per message reads some 7.5 million tokens, over half an hour per
question, and longer states may cost more per token. The length check refuses states over its limit, but
a conversation just under it is still that expensive; a window is what bounds the cost.

## What the tests show

| Test | Shows | Does not show |
|---|---|---|
| `test_harness.py` (CI) | First flags at known positions; NaN, length and laziness rules; properties over random scores and conversations; the two behaviour checks fail on fakes that break them | Anything about a real detector |
| `test_sentinel_detector.py`, stub part (CI) | Distinct texts sent once, scores put back at every position, every prefix aggregated from `message_scores`, options passed through | That Sentinel behaves as the stub does |
| `test_sentinel_detector.py`, real part (A and B) | The flag points above, the dedup and floor effects, no look-ahead within batch noise, direction | Detection quality: two far-apart topics |
| `test_d1_detector.py`, stub part (CI) | One request per prefix, batching, windows, the length check before any model call, the combine rule applied to `prefix_answers` | That d1 behaves as the stub does |
| `test_d1_detector.py`, real part (B, CPU float32) | The measured flag points and dilution, no look-ahead within batch noise, direction, the length check with d1's tokenizer | MPS float16, which the runs will use; long conversations |

A one-off manual check on 2026-12-05 broke the harness in seven ways, and each broken version failed at
least one test: `>` instead of `>=`; a 0-based flag; no NaN check on the threshold; no NaN check on the
scores in `score_conversations`; no length check; the `Conversation` passed to the detector; no
conversion to `float`. It is not part of the suite.

## Reproduce

```bash
uv run pytest tests/test_harness.py tests/test_sentinel_detector.py tests/test_d1_detector.py
uv run --no-project scripts/test_envs.py          # the whole suite in environments A and B
```

The real-model tests need the pinned encoder and d1 snapshot (`scripts/fetch_encoder.py`,
`scripts/fetch_d1.py`).

## Known gaps

- Real d1 is tested on CPU float32 only; MPS float16 batch noise is up to 6.5e-3.
- The look-ahead check samples conversations; it does not prove the rule.
- The d1 length check counts the state as d1 serialises it but before d1's escaping of `<|name|>`, which
  can change a count by a few tokens, inside the 1,024 positions kept for the question. It mirrors code
  in the d1 snapshot, so it must be re-checked when the pin moves.
- Neither wrapper is run on PAN-2012 here: that is [TASK-11] and [TASK-13].

## Decisions

| Decision | Summary |
|---|---|
| [decision-33] | Detectors score every prefix at once and must not look ahead |
| [decision-34] | Sentinel aggregates over every message so far, and every position counts |
| [decision-35] | The look-ahead check tolerates Sentinel's batch noise up to gate 1a's limit |
| [decision-36] | d1: `transcript` as the suggested render, whole-prefix default with an optional window, and a length check before any model call |
| [decision-37] | `GROOMING_SHOW_CHAT` is one switch, read only through `grooming_eval.show_chat`; it also governs Sentinel's text log |

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-3]: <../backlog/decisions/decision-3 - Position-is-counted-in-non-empty-messages-the-loader-drops-blanks-and-keeps-the-source-line.md>
[decision-7]: <../backlog/decisions/decision-7 - Real-chat-text-never-reaches-test-output-the-redaction-opt-out-is-for-people-only.md>
[decision-33]: <../backlog/decisions/decision-33 - Detectors-return-a-score-for-every-prefix-of-a-conversation-at-once-and-must-not-look-ahead.md>
[decision-34]: <../backlog/decisions/decision-34 - Sentinel-aggregates-over-every-message-so-far-and-every-message-position-counts.md>
[decision-35]: <../backlog/decisions/decision-35 - The-no-look-ahead-check-tolerates-Sentinels-batch-noise-up-to-gate-1as-limit-10-x-noise_floor.md>
[decision-36]: <../backlog/decisions/decision-36 - The-d1-wrapper-suggests-a-speaker-numbered-transcript-defaults-to-the-whole-prefix-with-an-optional-window-and-checks-state-length-before-any-model-call.md>
[decision-37]: <../backlog/decisions/decision-37 - GROOMING_SHOW_CHAT-is-one-switch-read-only-through-grooming_eval.show_chat-and-governs-every-place-that-withholds-chat-text-by-default.md>
[decision-58]: <../backlog/decisions/decision-58 - Train-test-separation-is-structural-validation-is-its-own-split-tag-TASK-11-builds-the-carve-out-and-every-detectors-threshold-comes-from-it.md>
[decision-74]: <../backlog/decisions/decision-74 - Sentinels-headline-PAN-2012-results-use-its-clipped-scores-with-unclipped-log-ratios-as-a-sensitivity-run-both-derived-from-one-cache-of-per-message-log-ratios.md>
[TASK-7]: <../backlog/tasks/task-7 - Measure-Sentinel-noise-floor-in-environment-A.md>
[TASK-9]: <../backlog/tasks/task-9 - Build-the-early-detection-harness.md>
[TASK-10]: <../backlog/tasks/task-10 - Implement-latency-weighted-F1-and-early-detection-curves.md>
[TASK-11]: <../backlog/tasks/task-11 - Run-Sentinel-on-PAN-2012.md>
[TASK-12]: <../backlog/tasks/task-12 - Write-the-d1-question-set.md>
[TASK-13]: <../backlog/tasks/task-13 - Run-d1-on-PAN-2012.md>
[TASK-17]: <../backlog/tasks/task-17 - Calibration-and-review-threshold-analysis.md>
