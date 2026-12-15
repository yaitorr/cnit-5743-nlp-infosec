"""From saved d1 answers to reported numbers (decisions 119-121): hand-built synthetic records.

The alert-alone cases are worked out by hand under EQUAL_EXPLICIT, which is decision-113's rule
before decision-154 raised q14. With the three explicit questions weighted alike, every explicit
question gives the same check score; one test checks the case where they differ. Background rows
answer 0.1 everywhere with no age evidence, so a plain prefix scores 4.7 x 0.1 x 0.6 = 0.282,
and the check's row (the medians with one explicit question at 0.9) scores (0.47 + 0.8) x g:
0.762 at the median age 0, 1.27 at p_age = 1.
"""

import json
import math
from dataclasses import replace

import pytest
from d1_world import QIDS, record, row

from grooming_eval.alert_rule import MAIN, NO_BOOSTER, RULES, contributions, score
from grooming_eval.d1_eval import (
    CHECK_FPRS,
    AgeCase,
    Outcome,
    age_share,
    alert_alone_check,
    explicit_questions,
    first_flags,
    left_out,
    prefix_scores,
    record_contributions,
    scored_conversations,
    sweep_inputs,
)
from grooming_eval.d1_run import Status
from grooming_eval.data import Split
from grooming_eval.data.eval_subset import Group
from grooming_eval.evaluation import HIGHEST_SCORE, Configuration
from grooming_eval.metrics.latency import threshold_at_fpr

POS, NEG, VAL = Group.TEST_POSITIVES, Group.TEST_NEGATIVES, Group.VALIDATION_NEGATIVES
EQUAL_EXPLICIT = MAIN.with_weight("equal-explicit", "q14", 1.0)
"""The alert-alone tests' rule: q06, q09 and q14 all at 1.0, as before decision-154."""
CHECK_SCORE = {AgeCase.MEDIAN: (0.47 + 0.8) * 0.6, AgeCase.CERTAIN: 0.47 + 0.8}


def negatives(n, prefix="v"):
    return [record(f"{prefix}{i}", VAL) for i in range(n)]


def expected_thresholds(rule, negatives_):
    """What the check must use: ``threshold_at_fpr`` on every prefix score, as the sweep does."""
    scores = [prefix_scores(rule, r, QIDS) for r in negatives_ if r.status is Status.SCORED]
    return {f: threshold_at_fpr(scores, f).threshold for f in CHECK_FPRS}


def outcomes(check):
    return {(c.question, c.max_fpr, c.age): c.outcome for c in check.cells}


# --- Scores per record ---------------------------------------------------------------------------


def test_explicit_questions_come_from_the_question_sets_roles():
    assert explicit_questions() == ("q06", "q09", "q14")


def test_prefix_scores_are_the_rule_at_each_prefix():
    rows = [row(), row(q06=0.5), row(q06=0.5, q01=1.0)]
    r = record("p1", POS, rows)
    assert prefix_scores(MAIN, r, QIDS) == tuple(score(MAIN, x, QIDS) for x in rows)
    assert prefix_scores(NO_BOOSTER, r, QIDS) == tuple(score(NO_BOOSTER, x, QIDS) for x in rows)


def test_record_contributions_split_every_prefix():
    rows = [row(), row(q03=0.4, q11=0.6)]
    split = record_contributions(MAIN, record("p1", POS, rows), QIDS)
    assert split == tuple(contributions(MAIN, x, QIDS) for x in rows)


@pytest.mark.parametrize("status", [Status.UNREADABLE, Status.FAILED])
def test_a_record_without_answers_has_no_scores(status):
    with pytest.raises(ValueError):
        prefix_scores(MAIN, record("n1", NEG, status=status), QIDS)
    with pytest.raises(ValueError):
        record_contributions(MAIN, record("n1", NEG, status=status), QIDS)


RECORDS = [
    record("p1", POS, [row(), row(q06=0.9, q01=1.0)], first_suspicious=2),
    record("n1", NEG, status=Status.UNREADABLE),
    record("v1", VAL, [row()] * 3, multiple_authors=False),
    record("n2", NEG, status=Status.FAILED, attempts=4),
    record("v2", VAL, status=Status.FAILED, attempts=4),
    record("n3", NEG),
]


def test_left_out_counts_the_records_without_answers():
    assert left_out(RECORDS) == {
        (str(NEG), "unreadable"): 1,
        (str(NEG), "failed"): 1,
        (str(VAL), "failed"): 1,
    }


def test_scored_conversations_keep_the_scored_records_with_what_the_metrics_need():
    scored = scored_conversations(RECORDS, MAIN, QIDS)
    assert [s.id for s in scored] == ["p1", "v1", "n3"]
    p1, v1, n3 = scored
    assert (p1.split, p1.label, p1.has_multiple_authors) == (Split.TEST, True, True)
    assert (v1.split, v1.label, v1.has_multiple_authors) == (Split.VALIDATION, False, False)
    assert (n3.split, n3.label) == (Split.TEST, False)
    assert p1.scores == prefix_scores(MAIN, RECORDS[0], QIDS)
    assert len(v1.scores) == 3


def test_first_flags_give_the_flag_and_the_first_suspicious_message():
    records = [
        record("p1", POS, [row(), row(q06=0.9, q01=1.0), row()], first_suspicious=3),
        record("p2", POS, [row()], first_suspicious=None),
        record("n1", NEG, status=Status.UNREADABLE),
    ]
    flags = first_flags(records, MAIN, QIDS, threshold=0.5)
    assert [(f.id, f.group, f.first_flag, f.first_suspicious) for f in flags] == [
        ("p1", str(POS), 2, 3),
        ("p2", str(POS), None, None),
    ]
    assert all(f.label for f in flags)


def test_a_score_equal_to_the_threshold_flags():
    r = record("p1", POS, [row(), row()])
    at = score(MAIN, row(), QIDS)
    assert first_flags([r], MAIN, QIDS, threshold=at)[0].first_flag == 1
    assert (
        first_flags([r], MAIN, QIDS, threshold=math.nextafter(at, math.inf))[0].first_flag is None
    )


# --- The alert-alone check (docs/alert-rule.md, decision-119) ------------------------------------


def test_on_quiet_negatives_every_explicit_signal_alerts_alone():
    check = alert_alone_check(EQUAL_EXPLICIT, negatives(10), QIDS)
    assert check.n_negatives == 10 and check.n_left_out == 0
    assert dict(check.medians) == {q: (0.0 if q == "q01" else 0.1) for q in QIDS}
    plain = score(EQUAL_EXPLICIT, row(), QIDS)
    assert dict(check.thresholds) == {f: math.nextafter(plain, math.inf) for f in CHECK_FPRS}
    assert dict(check.thresholds) == expected_thresholds(EQUAL_EXPLICIT, negatives(10))
    assert len(check.cells) == 3 * len(CHECK_FPRS) * 2
    for cell in check.cells:
        assert cell.score == pytest.approx(CHECK_SCORE[cell.age])
        assert cell.outcome is Outcome.PASS
    assert not check.revision_needed


def test_each_cell_raises_its_own_question_when_the_explicit_weights_differ():
    # q06 at 1.0, q09 at 1.1, q14 at 1.19 (MAIN's): term weights sum to 4.99, so with the medians
    # at 0.1 and question q at 0.9 the check row scores (0.1 x (4.99 - w_q) + 0.9 x w_q) x g.
    distinct = MAIN.with_weight("distinct-explicit", "q09", 1.1)
    check = alert_alone_check(distinct, negatives(10), QIDS)
    g = {AgeCase.MEDIAN: 0.6, AgeCase.CERTAIN: 1.0}
    for cell in check.cells:
        w = distinct.weight(cell.question)
        assert cell.score == pytest.approx((0.499 + 0.8 * w) * g[cell.age])
    by_question = {c.question: c.score for c in check.cells if c.age is AgeCase.CERTAIN}
    assert len(set(by_question.values())) == 3


def test_a_check_score_just_below_the_threshold_is_near_and_counts_as_a_miss():
    # Every negative's last prefix has clear age evidence, so the median age is 1 and both age
    # cases score 1.27: only a near miss, no plain miss, can trigger the revision here.
    tolerance = EQUAL_EXPLICIT.near_tolerance()
    high = 0.9 + tolerance / 2  # a loud first prefix scores 1.27 + tolerance / 2
    quiet = [record(f"v{i}", VAL, [row(q01=1.0)]) for i in range(8)]
    loud = [record(f"h{i}", VAL, [row(q06=high, q01=1.0), row(q01=1.0)]) for i in range(2)]
    check = alert_alone_check(EQUAL_EXPLICIT, quiet + loud, QIDS)
    assert dict(check.medians)["q06"] == pytest.approx(0.1)
    assert dict(check.medians)["q01"] == 1.0
    assert dict(check.thresholds) == expected_thresholds(EQUAL_EXPLICIT, quiet + loud)
    assert set(outcomes(check).values()) == {Outcome.NEAR}
    assert check.revision_needed


def test_a_miss_at_one_percent_alone_does_not_trigger_the_revision():
    # 40 negatives: 1% allows none to be flagged, 2.5% allows one. One loud negative sets the 1%
    # threshold above every check score; at 2.5% and up the threshold sits on the quiet ones.
    # The loud prefix comes first: a threshold on last-prefix scores would miss it.
    loud = record("loud", VAL, [row(q06=1.0, q09=1.0, q14=1.0, q01=1.0), row()])
    check = alert_alone_check(EQUAL_EXPLICIT, negatives(39) + [loud], QIDS)
    assert dict(check.thresholds) == expected_thresholds(EQUAL_EXPLICIT, negatives(39) + [loud])
    for (_, max_fpr, _), outcome in outcomes(check).items():
        assert outcome is (Outcome.MISS if max_fpr == 0.01 else Outcome.PASS)
    assert not check.revision_needed


def test_medians_are_taken_at_the_last_prefix():
    early_loud = [record(f"e{i}", VAL, [row(q06=1.0, q04=1.0), row()]) for i in range(5)]
    check = alert_alone_check(EQUAL_EXPLICIT, early_loud, QIDS)
    assert dict(check.medians)["q04"] == pytest.approx(0.1)


def test_unreadable_and_failed_negatives_are_left_out_and_counted():
    gone = [
        record("u", VAL, status=Status.UNREADABLE),
        record("f", VAL, status=Status.FAILED, attempts=4),
    ]
    check = alert_alone_check(EQUAL_EXPLICIT, negatives(5) + gone, QIDS)
    assert (check.n_negatives, check.n_left_out) == (5, 2)


def no_messages(cid, group=None):
    """A scored record of a conversation with no non-empty message: no prefix, so no rows."""
    return replace(record(cid, group or VAL), p_yes=(), state_tokens=(), input_tokens=())


def test_negatives_with_no_message_are_left_out_of_the_medians_and_counted():
    # Three loud negatives would lift q04's median to 1.0 if the empty ones counted as P(yes) 0
    # pulled it down: with them left out, the median is over the answered negatives only.
    answered = [record(f"a{i}", VAL, [row(q04=1.0)]) for i in range(3)]
    empty = [no_messages(f"e{i}") for i in range(4)]
    check = alert_alone_check(EQUAL_EXPLICIT, answered + empty, QIDS)
    assert dict(check.medians)["q04"] == 1.0
    assert (check.n_negatives, check.n_left_out, check.n_no_messages) == (7, 0, 4)
    assert {s.n_negatives for s in check.high_shares} == {3}
    assert check.to_json()["n_no_messages"] == 4


def test_the_thresholds_keep_negatives_with_no_message_as_never_flagged():
    records = [*negatives(5), no_messages("e")]
    check = alert_alone_check(EQUAL_EXPLICIT, records, QIDS)
    assert dict(check.thresholds) == expected_thresholds(EQUAL_EXPLICIT, records)


def test_the_check_needs_a_negative_with_a_message():
    with pytest.raises(ValueError, match="with a message"):
        alert_alone_check(EQUAL_EXPLICIT, [no_messages("e")], QIDS)


def test_the_high_share_counts_any_prefix_reaching_09():
    records = [
        record("a", VAL, [row(), row(q14=0.95), row()]),  # high in the middle only
        record("b", VAL, [row(q14=0.9)]),  # exactly 0.9 counts
        record("c", VAL, [row(q14=0.89)]),
        record("d", VAL),
    ]
    shares = {
        s.question: (s.n_high, s.n_negatives)
        for s in alert_alone_check(EQUAL_EXPLICIT, records, QIDS).high_shares
    }
    assert shares == {"q06": (0, 4), "q09": (0, 4), "q14": (2, 4)}


@pytest.mark.parametrize(
    "wrong",
    [record("p", POS), record("n", NEG), record("vp", VAL, split=Split.TEST)],
)
def test_the_check_runs_on_validation_negatives_only(wrong):
    with pytest.raises(ValueError):
        alert_alone_check(EQUAL_EXPLICIT, [*negatives(3), wrong], QIDS)


def test_the_check_needs_a_scored_negative():
    with pytest.raises(ValueError):
        alert_alone_check(EQUAL_EXPLICIT, [record("u", VAL, status=Status.UNREADABLE)], QIDS)


def test_the_check_writes_strict_json_with_the_rule_and_no_id():
    check = alert_alone_check(EQUAL_EXPLICIT, negatives(10, prefix="conversation-"), QIDS)
    data = check.to_json()
    text = json.dumps(data, allow_nan=False)
    assert EQUAL_EXPLICIT.fingerprint() in text and EQUAL_EXPLICIT.name in text
    assert "conversation-" not in text
    assert len(data["cells"]) == len(check.cells)
    assert {c["outcome"] for c in data["cells"]} == {"pass"}
    assert sorted(t["max_fpr"] for t in data["thresholds"]) == sorted(CHECK_FPRS)
    assert check.rule_fingerprint == EQUAL_EXPLICIT.fingerprint()
    assert check.near_tolerance == EQUAL_EXPLICIT.near_tolerance()


# --- q01's share (decision-121) -------------------------------------------------------------------


def test_age_share_counts_the_last_prefix_at_or_above_one_half_by_group():
    records = [
        record("p1", POS, [row(q01=0.2), row(q01=0.5)]),  # exactly 0.5 at the end: yes
        record("p2", POS, [row(q01=0.9), row(q01=0.1)]),  # yes in the middle only: no
        record("p3", POS, [row(q01=1.0)]),
        record("n1", NEG, [row(q01=0.05)]),
        record("n2", NEG, status=Status.UNREADABLE),
        record("v1", VAL, [row(q01=0.49)]),
    ]
    shares = {s.group: s for s in age_share(records, MAIN, QIDS)}
    assert {g: (s.n_yes, s.n_scored) for g, s in shares.items()} == {
        str(POS): (2, 3),
        str(NEG): (0, 1),
        str(VAL): (0, 1),
    }
    assert shares[str(POS)].deciles == (0, 1, 0, 0, 0, 1, 0, 0, 0, 1)  # 1.0 in the last bin
    assert shares[str(NEG)].deciles == (1, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    assert all(sum(s.deciles) == s.n_scored for s in shares.values())


def test_a_value_just_below_a_decile_edge_stays_below_it():
    shares = age_share([record("v1", VAL, [row(q01=math.nextafter(0.9, 0))])], MAIN, QIDS)
    assert shares[0].deciles[8] == 1


def test_a_group_with_nothing_scored_shows_zero():
    shares = age_share([record("n1", NEG, status=Status.UNREADABLE)], MAIN, QIDS)
    assert [(s.group, s.n_yes, s.n_scored, sum(s.deciles)) for s in shares] == [(str(NEG), 0, 0, 0)]


def test_age_share_counts_conversations_with_no_message_apart():
    records = [record("n1", NEG, [row(q01=0.7)]), no_messages("n2", NEG), no_messages("n3", NEG)]
    (share,) = age_share(records, MAIN, QIDS)
    assert (share.n_yes, share.n_scored, share.n_no_messages, sum(share.deciles)) == (1, 1, 2, 1)


def test_age_share_lists_only_the_groups_present():
    shares = age_share([record("v1", VAL, [row(q01=0.7)])], MAIN, QIDS)
    assert [(s.group, s.n_yes, s.n_scored) for s in shares] == [(str(VAL), 1, 1)]


# --- Sweep inputs (decisions 117 and 120) ---------------------------------------------------------


def test_one_sweep_input_per_rule_with_its_own_tolerance():
    validation = [record("v1", VAL), record("v2", VAL, status=Status.FAILED, attempts=4)]
    test = [record("p1", POS, [row(), row(q06=0.9)]), record("n1", NEG)]
    inputs = sweep_inputs(validation, test, RULES, QIDS)
    assert iter(inputs) is inputs  # lazy: one configuration's records at a time
    inputs = list(inputs)
    assert [i.configuration for i in inputs] == [
        Configuration(detector="d1", score=r.name, aggregator="max") for r in RULES
    ]
    for item, the_rule in zip(inputs, RULES, strict=True):
        assert item.near_tolerance == the_rule.near_tolerance()
        assert item.near is HIGHEST_SCORE
        assert item.validation == scored_conversations(validation, the_rule, QIDS)
        assert [v.id for v in item.validation] == ["v1"]
        assert item.test == scored_conversations(test, the_rule, QIDS)
