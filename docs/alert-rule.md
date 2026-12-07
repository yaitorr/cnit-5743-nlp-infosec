# The d1 alert rule (TASK-25)

How d1's answers to the question set become one score per prefix and an alert. This rule is fixed before
any d1 test result is seen (TASK-13 AC #2), and TASK-13 applies it unchanged. Policy choices are David's
(decisions 65 to 67); Claude Code wrote this page at his direction.

## Inputs

- The answers d1 gives after a prefix of the conversation, for the 15 questions of **question-set version 2**
  (`grooming_eval.questions`, TASK-12). For question `q`, `p_q = answers[q]["noul"]`, d1's probability that the
  answer is yes. The rule is defined for version 2 only: a run on any other version needs a new rule.
- Each question's role, from the taxonomy (decision-26) through its tags (decision-63).
- d1 reads the whole prefix (decision-36's default). If TASK-13 chooses a window, it must do so before any test
  result, and say so with the results.

## The score

```
score = sum over questions q of  w_q * p_q * g
g     = c + (1 - c) * p_age          (p_age = p for q01, the age-evidence question)
c     = 0.6
```

| Role (decision-26) | Questions | Weight `w_q` |
|---|---|---|
| Alert-driving: explicit sexualization, secrecy, coercion | q06, q09, q14 | 1.0 |
| Weighted | q03, q04, q05, q07, q10, q11, q13, q15 | 0.3 |
| Weighted, low: media progression, meeting | q08, q12 | 0.1 |
| Context-only: direct age and location asks (GS-01 explicit) | q02 | 0 |
| Booster: age evidence (decision-27) | q01 | enters only through `g` |

The highest possible score is 5.6 with clear age evidence and 3.36 without. The score is not a probability.
TASK-17 calibrates it before decision-52's cuts (0.02 at k = 50, 0.04 at k = 25) are applied.

### Why this shape (decision-65)

- **Each strategy's share is exact.** The score is a sum, so each question's term is its contribution, and a
  reviewer sees which strategies drove the score (AC #6). The part each term gains from age, `w_q * p_q * (1 - c) * p_age`,
  can be shown on its own.
- **No dilution.** Weights are not divided by their total, so one weighted signal counts the same however many
  questions there are.
- **Age boosts, never gates (decision-27).** Without age evidence every term still counts, at 60%. Age alone adds
  nothing, because every term has `p_q` in it. Unlike a capped multiplier, the discount keeps a gap between a
  conversation with a minor and adult cybersex even when the explicit question is near certain, which is where
  PAN-2012's hard negatives are. The same discount applies to the alert-driving forms (decision-27).
- **Weights are set by hand, before any result (decision-66).** PAN-2012 has no strategy labels (decision-28),
  so per-strategy weights cannot be fitted, and its positives are stings with adult decoys, so a fit would learn
  the benchmark. The weights restate the taxonomy's roles: one explicit signal weighs as much as three ordinary
  ones, and meeting and app switches count mainly alongside other signals.

## Co-occurrence and order (decision-67)

Nothing is required. Each prefix's score uses only that prefix's answers, and d1 has read the whole prefix, so
a signal from earlier in the conversation is still in the answers. Meeting (GS-08) and media progression (GS-05)
carry a low weight, so on their own they rarely reach a threshold. Requiring an order, such as a meeting only
after sexualization, would mean the rule reads earlier prefixes' answers, a change to the detector's contract
that this rule does not need.

## The alert

A prefix alerts when `score >= t`, where `t` is the threshold for the run's false-positive rate, fixed on the
validation carve-out (decision-54: 2.5%, 5% preferred, 10%, and 1% for comparison). The harness flags the first
prefix that reaches `t`, and the flag is final. Every alert goes to a human reviewer (decision-28).

**Can an explicit signal alert alone?** Decision-26 says alert-driving means a weight high enough to cross the
review threshold alone. That depends on `t`, which is not known until validation. So TASK-13 reports, on the
validation carve-out only, whether one alert-driving answer at p = 0.9 and nothing else (score 0.54 without age
evidence, 0.9 with clear age evidence) reaches each threshold. If it does not, decision-26 is not met as written,
and David revisits the weights before any test result is seen.

## Ablations (AC #3)

Reported beside the main rule, on the same splits and thresholds protocol:

1. **GS-01 explicit promoted:** q02 at weight 0.3 instead of 0. If this helps, TASK-12 AC #2's context-only role
   would need rewording.
2. **No age booster:** `c = 1`, so age changes nothing.

These are sensitivity checks on two hand-set choices, not a search over weights.

## Privacy

Per-strategy contributions and scores per conversation or per prefix are per-conversation output: they go in
`results/private/` only (decision-40). Committed results are aggregates. The age term is an inference that a
participant is a minor, and a reviewer sees it as such.

## What this rule does not cover

- Implementing it: TASK-13 writes it as `D1Detector`'s `combine` plus a function that returns the contributions.
- Calibration and the cost of a threshold: TASK-17.
- Combining d1 with Sentinel: TASK-18.
- A sensitivity analysis of the hand-set weights beyond the two ablations, and a direct PAN-2012 count of
  GS-01 asks in positives versus negatives: no task covers these yet.
