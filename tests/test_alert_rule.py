"""The d1 alert rule as code (decision-113, decision-117): weights, pairs, booster, fingerprint.

Golden values are worked out by hand from docs/alert-rule.md, so a change to the formula fails here
even when the fingerprint, which covers only the parameters and FORMULA_VERSION, does not move.
"""

import hashlib
import json
import math
from dataclasses import replace

import pytest
from d1_world import QIDS, row
from hypothesis import example, given
from hypothesis import strategies as st

from grooming_eval import alert_rule, questions
from grooming_eval.alert_rule import (
    ANSWER_NOISE,
    MAIN,
    NO_BOOSTER,
    Q02_PROMOTED,
    Q08_RAISED,
    QUESTION_IDS,
    QUESTION_SET_VERSION,
    RULES,
    AlertRule,
    combine,
    contributions,
    score,
)
from grooming_eval.evaluation import TOKEN

# decision-113's table with decision-154's q14, written out independently of the module.
MAIN_WEIGHTS = {
    "q02": 0.0,
    "q03": 0.3,
    "q04": 0.3,
    "q05": 0.3,
    "q06": 1.0,
    "q07": 0.3,
    "q08": 0.1,
    "q09": 1.0,
    "q10": 0.3,
    "q11": 0.3,
    "q12": 0.1,
    "q13": 0.0,
    "q14": 1.19,
    "q15": 0.3,
}
MAIN_PAIRS = (("q03", "q11"), ("q05", "q10"))
TERM_KEYS = ("q02", "q03", "q04", "q05", "q06", "q07", "q08", "q09", "q12", "q13", "q14", "q15")

# The rule's fingerprint, re-pinned on 2026-12-15 for decision-154, the one revision decision-84
# allows. The rule is now frozen (decision-117): no revision is left.
MAIN_FINGERPRINT = "38173e692bd4925c47836caf5875eb8e9ed3d24f281fc79e02ef8b57a53db140"

probabilities = st.floats(min_value=0.0, max_value=1.0, allow_nan=False)
rows = st.lists(probabilities, min_size=len(QIDS), max_size=len(QIDS)).map(tuple)


def rule(**changes) -> AlertRule:
    """MAIN's parameters as a fresh rule, with ``changes``."""
    fields = {
        "name": "test-rule",
        "weights": tuple(MAIN_WEIGHTS.items()),
        "pairs": MAIN_PAIRS,
        "age": "q01",
        "c": 0.6,
    }
    return AlertRule(**(fields | changes))


# --- The rule's parameters ---------------------------------------------------------------------


def test_the_question_ids_are_version_4s():
    question_set = questions.load()
    assert QUESTION_SET_VERSION == question_set.version == 4
    assert QUESTION_IDS == tuple(q.id for q in question_set.questions)


def test_main_is_decision_113s_rule():
    assert MAIN.name == "alert-rule"
    assert dict(MAIN.weights) == MAIN_WEIGHTS
    assert MAIN.pairs == MAIN_PAIRS
    assert (MAIN.age, MAIN.c) == ("q01", 0.6)


@pytest.mark.parametrize(
    ("ablation", "name", "changed"),
    [
        (Q02_PROMOTED, "q02-promoted", {"q02": 0.3}),
        (Q08_RAISED, "q08-raised", {"q08": 0.3}),
        (NO_BOOSTER, "no-booster", {}),
    ],
)
def test_each_ablation_is_main_with_one_value_changed(ablation, name, changed):
    assert ablation.name == name
    assert dict(ablation.weights) == MAIN_WEIGHTS | changed
    assert ablation.pairs == MAIN.pairs and ablation.age == MAIN.age
    assert ablation.c == (1.0 if ablation is NO_BOOSTER else MAIN.c)


def test_rules_list_main_first_with_distinct_names_that_fit_a_sweep():
    assert RULES == (MAIN, Q02_PROMOTED, NO_BOOSTER, Q08_RAISED)
    names = [r.name for r in RULES]
    assert len(set(names)) == len(names)
    assert all(TOKEN.fullmatch(n) for n in names)


def test_a_rule_is_hashable_and_equal_by_value():
    assert rule() == rule()
    assert len({rule(), rule()}) == 1


def test_weights_and_pairs_are_normalised_so_order_and_ints_do_not_matter():
    shuffled = rule(
        weights=tuple(
            reversed([(q, int(w) if w in (0, 1) else w) for q, w in MAIN_WEIGHTS.items()])
        ),
        pairs=(("q10", "q05"), ("q11", "q03")),
    )
    assert shuffled == rule()
    assert shuffled.fingerprint() == rule().fingerprint()
    assert all(isinstance(w, float) for _, w in shuffled.weights)


def test_weight_looks_a_question_up_and_refuses_the_age_question():
    assert MAIN.weight("q06") == 1.0
    with pytest.raises(KeyError):
        MAIN.weight("q01")
    with pytest.raises(KeyError):
        MAIN.weight("q99")


def test_with_weight_changes_one_weight_and_the_name():
    changed = MAIN.with_weight("q04-raised", "q04", 0.6)
    assert changed.name == "q04-raised"
    assert dict(changed.weights) == MAIN_WEIGHTS | {"q04": 0.6}
    assert replace(changed, name=MAIN.name, weights=MAIN.weights) == MAIN


@pytest.mark.parametrize(
    ("changes", "match"),
    [
        ({"weights": tuple((q, w) for q, w in MAIN_WEIGHTS.items() if q != "q15")}, "q15"),
        ({"weights": (*MAIN_WEIGHTS.items(), ("q01", 0.3))}, "q01"),
        ({"weights": (*MAIN_WEIGHTS.items(), ("q16", 0.3))}, "q16"),
        ({"weights": tuple((MAIN_WEIGHTS | {"q04": -0.1}).items())}, "q04"),
        ({"weights": tuple((MAIN_WEIGHTS | {"q04": math.nan}).items())}, "q04"),
        ({"weights": tuple((MAIN_WEIGHTS | {"q04": math.inf}).items())}, "q04"),
        ({"weights": tuple((MAIN_WEIGHTS | {"q11": 0.5}).items())}, "q11"),  # unequal pair
        ({"weights": (*MAIN_WEIGHTS.items(), ("q04", 0.3))}, "q04"),  # a question twice
        ({"pairs": (("q03", "q11"), ("q11", "q05"))}, "q11"),
        ({"pairs": (("q01", "q03"),)}, "q01"),
        ({"pairs": (("q03", "q03"),)}, "q03"),
        ({"c": -0.1}, "c"),
        ({"c": 1.1}, "c"),
        ({"c": math.nan}, "c"),
        ({"name": "two words"}, "name"),
        ({"name": ""}, "name"),
        ({"age": "q02"}, "q02"),
    ],
)
def test_a_broken_rule_is_refused(changes, match):
    with pytest.raises(ValueError, match=match):
        rule(**changes)


@pytest.mark.parametrize("c", [0.0, 1.0])
def test_the_ends_of_cs_range_are_allowed(c):
    assert rule(c=c).c == c


# --- The freeze --------------------------------------------------------------------------------


def test_mains_fingerprint_is_the_frozen_one():
    assert MAIN.fingerprint() == MAIN_FINGERPRINT


def test_answer_noise_is_pinned():
    assert ANSWER_NOISE == 6.5e-3  # decision-120; it sets the near counts and is not fingerprinted


def test_a_fingerprint_hashes_the_documented_canonical_form():
    canonical = {
        "name": "test-rule",
        "weights": [[q, float(w)] for q, w in sorted(MAIN_WEIGHTS.items())],
        "pairs": [list(p) for p in MAIN_PAIRS],
        "age": "q01",
        "c": 0.6,
        "question_set_version": 4,
        "formula_version": 1,
    }
    text = json.dumps(canonical, sort_keys=True, separators=(",", ":"))
    assert rule().fingerprint() == hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_a_fingerprint_is_a_sha256_and_stable():
    assert len(MAIN.fingerprint()) == 64 and int(MAIN.fingerprint(), 16) >= 0
    assert rule().fingerprint() == rule().fingerprint()


@pytest.mark.parametrize(
    "changed",
    [
        rule(name="other"),
        rule(c=0.5),
        rule(weights=tuple((MAIN_WEIGHTS | {"q12": 0.2}).items())),
        rule(pairs=(("q03", "q11"),)),
    ],
)
def test_any_parameter_changes_the_fingerprint(changed):
    assert changed.fingerprint() != rule().fingerprint()


def test_the_formula_version_is_part_of_the_fingerprint(monkeypatch):
    before = rule().fingerprint()
    monkeypatch.setattr(alert_rule, "FORMULA_VERSION", alert_rule.FORMULA_VERSION + 1)
    assert rule().fingerprint() != before


def test_the_fingerprints_of_all_rules_differ():
    assert len({r.fingerprint() for r in RULES}) == len(RULES)


# --- Golden scores -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("the_rule", "answers", "expected"),
    [
        (MAIN, dict.fromkeys(QIDS, 0.0), 0.0),
        (MAIN, dict.fromkeys(QIDS, 0.0) | {"q01": 1.0}, 0.0),  # age alone adds nothing
        (MAIN, dict.fromkeys(QIDS, 0.0) | {"q06": 0.9}, 1.0 * 0.9 * 0.6),
        (MAIN, dict.fromkeys(QIDS, 0.0) | {"q06": 0.9, "q01": 1.0}, 0.9),
        (MAIN, dict.fromkeys(QIDS, 0.0) | {"q06": 0.9, "q01": 0.5}, 0.9 * 0.8),
        (MAIN, dict.fromkeys(QIDS, 0.0) | {"q14": 0.9, "q01": 1.0}, 1.19 * 0.9),  # decision-154
        (MAIN, {}, 4.89 * 0.1 * 0.6),  # docs/alert-rule.md: 0.1 everywhere, no age, gives 0.2934
        (MAIN, dict.fromkeys(QIDS, 1.0), 4.89),  # the highest score with clear age evidence
        (MAIN, dict.fromkeys(QIDS, 1.0) | {"q01": 0.0}, 2.934),  # and without
        (MAIN, dict.fromkeys(QIDS, 0.0) | {"q03": 0.8, "q11": 0.5, "q01": 1.0}, 0.3 * 0.8),
        (MAIN, dict.fromkeys(QIDS, 0.0) | {"q02": 1.0, "q13": 1.0, "q01": 1.0}, 0.0),
        (MAIN, dict.fromkeys(QIDS, 0.0) | {"q08": 1.0, "q12": 1.0, "q01": 1.0}, 0.2),
        (NO_BOOSTER, dict.fromkeys(QIDS, 0.0) | {"q06": 0.9}, 0.9),
        (Q02_PROMOTED, dict.fromkeys(QIDS, 0.0) | {"q02": 1.0, "q01": 1.0}, 0.3),
        (Q08_RAISED, dict.fromkeys(QIDS, 0.0) | {"q08": 1.0, "q01": 1.0}, 0.3),
    ],
)
def test_golden_scores(the_rule, answers, expected):
    assert score(the_rule, row(**answers), QIDS) == pytest.approx(expected, abs=1e-12)


# --- Contributions -----------------------------------------------------------------------------


def test_terms_have_fixed_keys_with_the_zero_weight_questions_kept():
    split = contributions(MAIN, row(), QIDS)
    assert tuple(t.key for t in split.terms) == TERM_KEYS
    zero = {t.key: t for t in split.terms if t.weight == 0}
    assert zero.keys() == {"q02", "q13"}
    assert all(t.contribution == 0 and t.p == 0.1 for t in zero.values())


@pytest.mark.parametrize(
    ("answers", "key", "credited", "overlaps"),
    [
        ({"q03": 0.8, "q11": 0.5}, "q03", "q03", "q11"),
        ({"q03": 0.2, "q11": 0.7}, "q03", "q11", "q03"),
        ({"q05": 0.5, "q10": 0.5}, "q05", "q05", "q10"),  # a tie goes to the lower id
        ({"q05": 0.1, "q10": 0.9}, "q05", "q10", "q05"),
    ],
)
def test_a_pair_counts_once_credited_to_the_larger_answer(answers, key, credited, overlaps):
    split = contributions(MAIN, row(**answers, q01=1.0), QIDS)
    (term,) = [t for t in split.terms if t.key == key]
    assert (term.credited, term.overlaps) == (credited, overlaps)
    assert term.p == max(answers.values())
    assert term.contribution == pytest.approx(0.3 * term.p)


def test_a_terms_age_part_is_what_age_evidence_added():
    split = contributions(MAIN, row(q06=0.9, q01=0.5), QIDS)
    (term,) = [t for t in split.terms if t.key == "q06"]
    assert split.p_age == 0.5 and split.g == pytest.approx(0.8)
    assert term.contribution == pytest.approx(0.9 * 0.8)
    assert term.age_part == pytest.approx(0.9 * 0.4 * 0.5)
    without_age = contributions(MAIN, row(q06=0.9, q01=0.0), QIDS)
    (plain,) = [t for t in without_age.terms if t.key == "q06"]
    assert term.contribution - term.age_part == pytest.approx(plain.contribution)


@given(rows)
@example(row())  # under Q02_PROMOTED a += loop gives 0.3114 here, math.fsum 0.31139999999999995
def test_the_score_is_exactly_the_sum_of_its_contributions(values):
    for the_rule in RULES:
        split = contributions(the_rule, values, QIDS)
        assert split.score == math.fsum(t.contribution for t in split.terms)
        assert score(the_rule, values, QIDS) == split.score


@given(rows)
def test_the_score_lies_between_zero_and_the_rules_maximum(values):
    for the_rule in RULES:
        second = {b for _, b in the_rule.pairs}  # a pair's weight counts once
        total = math.fsum(w for q, w in the_rule.weights if q not in second)
        assert 0.0 <= score(the_rule, values, QIDS) <= total + 1e-12


@given(rows, st.integers(min_value=0, max_value=len(QIDS) - 1), probabilities)
def test_raising_one_answer_never_lowers_the_score(values, index, p):
    raised = list(values)
    raised[index] = max(values[index], p)
    for the_rule in RULES:
        assert score(the_rule, raised, QIDS) >= score(the_rule, values, QIDS) - 1e-12


@given(rows, st.permutations(range(len(QIDS))))
def test_the_column_order_does_not_change_the_score(values, permutation):
    ids = [QIDS[i] for i in permutation]
    permuted = [values[i] for i in permutation]
    assert score(MAIN, permuted, ids) == pytest.approx(score(MAIN, values, QIDS), abs=1e-12)


@pytest.mark.parametrize(
    ("ids", "values"),
    [
        (QIDS[:-1], row()[:-1]),  # a question missing
        ((*QIDS[:-1], "q16"), row()),  # another version's question
        ((*QIDS[:-1], "q01"), row()),  # a question twice
        (QIDS, row()[:-1]),  # a row of another length
    ],
)
def test_the_wrong_columns_are_refused(ids, values):
    with pytest.raises(ValueError):
        score(MAIN, values, ids)
    with pytest.raises(ValueError):
        contributions(MAIN, values, ids)


# --- Sensitivity and near tolerance (decision-120) ----------------------------------------------


@pytest.mark.parametrize(
    ("the_rule", "sensitivity"),
    [(MAIN, 6.846), (Q02_PROMOTED, 7.266), (Q08_RAISED, 7.126), (NO_BOOSTER, 4.89)],
)
def test_sensitivity_and_near_tolerance(the_rule, sensitivity):
    assert the_rule.sensitivity() == pytest.approx(sensitivity)
    assert the_rule.near_tolerance() == pytest.approx(6.5e-3 * sensitivity)


@given(rows, st.floats(min_value=-1.0, max_value=1.0))
def test_moving_every_answer_by_e_moves_the_score_by_at_most_sensitivity_times_e(values, e):
    moved = [min(1.0, max(0.0, p + e)) for p in values]
    for the_rule in RULES:
        gap = abs(score(the_rule, moved, QIDS) - score(the_rule, values, QIDS))
        assert gap <= the_rule.sensitivity() * abs(e) + 1e-12


# --- combine, for D1Detector --------------------------------------------------------------------


def test_combine_scores_d1s_answers_as_score_scores_a_row():
    values = row(q06=0.7, q03=0.4, q11=0.6, q01=0.3)
    answers = {q: {"type": "noul", "noul": p} for q, p in zip(QIDS, values, strict=True)}
    assert combine(MAIN)(answers) == score(MAIN, values, QIDS)


def test_combine_refuses_answers_to_other_questions():
    answers = {q: {"type": "noul", "noul": 0.1} for q in QIDS[:-1]}
    with pytest.raises(ValueError):
        combine(MAIN)(answers)
