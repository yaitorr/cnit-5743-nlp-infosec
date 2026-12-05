# Spike B: equivalence tolerances

Written **before** any A-vs-B comparison is run, so the thresholds cannot be tuned to the outcome.

## Question

Does running Sentinel in a single environment alongside d1 (overriding Sentinel's tested pins:
`sentence-transformers>=4`, `transformers>=5.15`) change its behavior compared with the pinned
reference environment (A: `sentence-transformers<4`, `transformers<5`, `numpy<2`)?

## Method

Score the same fixed texts with the same index in both environments and compare. Comparison texts are
synthetic or benign, or kept local under `artifacts/`; only aggregate differences are committed.

## Step 0: noise floor

Run environment A twice on the same texts with different batch sizes (1 vs 32). Any difference is
numerical noise. Record the maximum absolute difference of the compared quantity (the log ratio,
below) as `noise_floor`.

**The compared quantity is the log ratio, not the returned score.** Sentinel scores a text as the log
of how much closer it is to the positive examples than to the negative ones (the *log ratio*). It
then sets the score to 0.0 when the log ratio is at most zero, and again to 0.0 when the score is
below 0.1 (`min_score_to_consider`). On the 200 texts of TASK-7, 94 are zeroed by the first rule and
125 in all return exactly 0.0, so the noise on those texts is invisible in the returned scores and a
rank correlation would tie them. The 0.1 cut-off is also a cliff: a text within noise of it moves by
about 0.1, more than 20,000 times the floor below. Gates 1a and 1b therefore use the log ratio,
which is continuous and has a distinct value for every text (`similarity_formula` in Sentinel's
scorer, `min_score_to_consider=-inf`; decision log, 2026-12-05).

### Result (TASK-7)

| Quantity | Value |
|---|---|
| `noise_floor` (max absolute log-ratio difference, batch size 1 vs 32) | **4.381e-7** |
| Gate 1a threshold (10 x `noise_floor`) | 4.38e-6 |
| Configuration | CPU float32, environment A (Apple M4, macOS 27.0.0, 4 torch threads) |
| Texts | 200 neutral synthetic texts, `make_texts(200, seed=0)`, 1 to 20 sentences each |
| Measured | 2026-12-05 |

The other configurations are recorded in `results/sentinel_noise_floor.json` for context and are not
gate values: MPS float32 2.405e-7, and MPS float16 1.684e-4 (a cast Sentinel does not make). On MPS
only the encoder runs on the accelerator; the similarity search stays on the CPU. The same texts
scored twice at one batch size agree exactly, so the differences are batch-size effects. The
difference of the returned scores (2.967e-7 on CPU float32) is a diagnostic, not the floor. The floor
depends little on the texts: seeds 0 to 5 gave 3.7e-7 to 4.9e-7 on CPU float32. To reproduce (add
`--seed N --output <file>` for another seed):

```bash
HF_HUB_OFFLINE=1 UV_PROJECT_ENVIRONMENT=.venv-sentinel uv run python \
    scripts/measure_sentinel_noise_floor.py
```

## Gates

B is accepted only if **all** gates pass. Gates 1a and 1b use the log ratio (Step 0), compared on CPU
float32, the configuration `noise_floor` was measured on.

| Gate | Quantity | Threshold | Status |
|---|---|---|---|
| 1a | Max absolute log-ratio difference, A vs B | at most 10 x `noise_floor` | Confirmed (2026-12-05) |
| 1b | Spearman rank correlation of log ratios | at least 0.999 | Confirmed (2026-12-05) |
| 2 | Agreement of flag decisions at the operating threshold (chosen on A) | at least 99.5% | Confirmed (2026-11-18) |
| 3 | Flipped decisions, A vs B, on PAN-2012 test | exactly 0 (per-conversation flag, and index of the first flagging message) | Confirmed (2026-11-24) |

## Comparison conditions

A and B differ in the libraries on purpose: that is what Spike B tests. Everything else is held
identical, so that a difference can be attributed to the libraries. TASK-8 records each of these for
both environments and does not compare if any differs:

- the same `torch` and `numpy` versions (2.15.0 and 1.26.4 in A and in `.venv-d1` on 2026-12-05);
  sentence-transformers, transformers and tokenizers are the ones under test;
- the same device and dtype: CPU float32;
- the same encoder snapshot (`scripts/fetch_encoder.py`) and the same texts
  (`make_texts`, checked by the golden hash in `tests/test_synthetic_topics.py`);
- one fixed batch size and one fixed thread count (`torch.set_num_threads`), recorded;
- log ratios for gates 1a and 1b, as above.

## Reading a failure of gate 1a

Gate 1a is a tight limit (4.38e-6 as measured), and a legitimate numerical change between library
versions (a different attention kernel, say) could exceed it without any tokenizer difference. The
gate and its limit do not change. To say what a failure means, TASK-8 compares A and B in this order
and reports the first level that differs:

1. **Token ids**, as exact integer equality with no tolerance. A difference is a tokenizer change.
2. **Raw embeddings** (before scoring), when the token ids are identical. A difference is a numerical
   change in the model code or its kernels.
3. **Log ratios**, which is gate 1a itself. The returned scores follow from them and are reported
   alongside.

The verdict stays with the gate: a failed 1a is a failed 1a, whatever its cause. The levels only
attribute it, so the decision in TASK-8 can weigh the evidence. Texts are reported by index, never by
content.

## Open items

- **Operating threshold (gates 2 and 3).** It does not exist yet (TASK-11, TASK-22). Gates 1a and 1b
  use the log ratio, but gates 2 and 3 are about flag decisions, which depend on the scores Sentinel
  returns and on how it aggregates them per conversation. Which score the threshold is chosen on,
  and so what gates 2 and 3 compare, is open, and has to be settled before gates 2 and 3 are evaluated (TASK-26, split out of
  TASK-8 because it needs TASK-11, which chooses the threshold). A threshold below 0.1 cannot be expressed on the returned scores.

- **Gate 3 was restated on 2026-11-24** after counting positives (TASK-2; see
  `docs/pan2012-structure.md`). P = 3,737 positive test conversations (any predator author), so one
  flipped positive moves recall by about 0.027%, so 0.1% would have tolerated three flips (3.7 would
  fit). Flips among the 151,391 negatives affect precision instead. We chose zero flips instead: it is stricter, needs no assumption about how the latency-weighted F1 of
  TASK-10 responds to a flip, and is easy to verify. Gate 3 must still be smaller than the smallest
  detector-vs-detector gap we intend to claim.
- Gates 1 and 2 use judgment values (10x, 0.999, 99.5%), confirmed as-is on 2026-11-18. Rationale to
  state if asked: 10x leaves headroom above numerical noise while staying far below what a tokenization
  change would cause (expectation, not yet measured).

## Decision log

| Date | Change | Reason |
|---|---|---|
| 2026-11-18 | Gate 3 set to 0.1% (provisional) | Lowered from 1%; pending the positive count |
| 2026-11-18 | Gates 1a, 1b, 2 confirmed as proposed | Accepted by project owner before any comparison was run |
| 2026-11-24 | Gate 3 restated from 0.1% relative F1 to zero flipped decisions | P = 3,737 (test), so 0.1% would allow three flips of positives; zero flips is stricter and independent of the not-yet-written metric |
| 2026-12-05 | Gates 1a and 1b restated to use the log ratio (Sentinel's score before its clip at zero and its 0.1 cut-off), compared on CPU float32 | The returned score hides noise: 125 of 200 texts return exactly 0.0 (94 from the clip at zero, 31 from the 0.1 cut-off), so a rank correlation would tie them and 1a cannot see their noise, and the cut-off is a cliff where one text within noise of 0.1 moves by about 0.1 (more than 20,000 x the floor). The log ratio is continuous and distinct for all 200 texts. A first draft only removed the 0.1 cut-off; review found 94 ties remained. Decided by the project owner before any comparison was run; CPU float32 is the reference (decision 20). Decision 24 |
| 2026-12-05 | Comparison conditions fixed, and gate 1a failures read in the order token ids, embeddings, log ratios | Approved by the project owner before any comparison was run. 10x stays: loosening it on a guess would be tuning. A failure is attributed, not excused. Decision 23 |
| 2026-12-05 | `noise_floor` = 4.381e-7 (max absolute log-ratio difference; CPU float32, 200 texts, seed 0, batch 1 vs 32, measured 2026-12-05), so gate 1a is at most 4.38e-6 | TASK-7. MPS float32 2.4e-7 and MPS float16 1.7e-4 recorded for context; no near-threshold flips occurred, and the same batch scored twice agrees exactly |
