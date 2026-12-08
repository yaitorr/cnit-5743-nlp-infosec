"""Tests for the shared PAN-2012 evaluation subset (TASK-35, decision-77).

The claims under test are the ones the comparison rests on: the order is fixed by the recorded
salts alone, any first part of it is a fair sample of every group, and a run's finished ids are
checked to be exactly such a first part. All conversations are synthetic.
"""

import random
from fractions import Fraction

import pytest
from fakes import make_conversation
from hypothesis import given
from hypothesis import strategies as st

from grooming_eval.data import Split
from grooming_eval.data.eval_subset import (
    FLOOR,
    PREFIX_CAP,
    TARGETS,
    Group,
    evaluation_order,
    interleave,
    realized,
)
from grooming_eval.data.hash_order import hash_order

ids_lists = st.lists(st.text("abcdef0123456789", min_size=1, max_size=8), unique=True, max_size=40)

# --- the recorded values ----------------------------------------------------------------------


def test_salts_and_sizes_are_the_ones_decision_77_records():
    # Changing any of these draws a different sample: that needs a new decision, not an edit.
    assert [g.salt for g in Group] == [
        "pan2012-eval-subset-v1/test-positives",
        "pan2012-eval-subset-v1/test-negatives",
        "pan2012-eval-subset-v1/validation-negatives",
    ]
    assert dict(TARGETS) == {
        Group.TEST_POSITIVES: None,
        Group.TEST_NEGATIVES: 7_300,
        Group.VALIDATION_NEGATIVES: 7_300,
    }
    assert (PREFIX_CAP, FLOOR) == (50, 3_650)


# --- hash_order -------------------------------------------------------------------------------


def test_hash_order_matches_the_recorded_formula():
    # Known answer for SHA-256(salt, NUL, id), first 8 bytes big-endian, computed outside the
    # module. Little-endian, a missing NUL or the wrong 8 bytes each give a different order, so a
    # change to the formula on any machine fails here. The non-ASCII id pins UTF-8: latin-1
    # would place it before c0.
    ids = [f"c{i}" for i in range(8)] + ["c\u00e9"]
    assert hash_order(Group.TEST_NEGATIVES.salt, ids) == [
        "c6", "c3", "c1", "c7", "c2", "c4", "c0", "c\u00e9", "c5",
    ]  # fmt: skip


@given(ids_lists.flatmap(lambda ids: st.tuples(st.just(ids), st.permutations(ids))))
def test_hash_order_ignores_input_order(case):
    ids, shuffled = case
    assert hash_order("s", shuffled) == hash_order("s", ids)


@given(ids_lists)
def test_hash_order_is_a_permutation(ids):
    assert sorted(hash_order("s", ids)) == sorted(ids)


@given(ids_lists, st.data())
def test_a_subsets_order_is_the_full_order_restricted_to_it(ids, data):
    # Each id's rank depends only on the salt and the id, so adding or removing conversations
    # never reorders the others: the sample is stable, and nesting holds.
    subset = data.draw(st.sets(st.sampled_from(ids)) if ids else st.just(set()))
    full = hash_order("s", ids)
    assert hash_order("s", subset) == [i for i in full if i in subset]


def test_hash_order_accepts_any_iterable_and_empty_input():
    assert hash_order("s", iter(["b", "a"])) == hash_order("s", ["a", "b"])
    assert hash_order("s", []) == []


def test_hash_order_rejects_a_repeated_id():
    with pytest.raises(ValueError, match="x1"):
        hash_order("s", ["x1", "x2", "x1"])


def test_different_salts_give_different_orders():
    ids = [f"c{i}" for i in range(50)]
    assert hash_order("salt-a", ids) != hash_order("salt-b", ids)


def test_hash_order_is_not_id_order():
    # A uniform order puts the first tenth of the ranking anywhere in id order: its mean position
    # in id order is near the middle. Sorting by id, or a hash that kept id order, would put it at
    # the start. The result is fixed by the formula, so this cannot be flaky.
    ids = [f"c{i:05d}" for i in range(10_000)]
    first_tenth = hash_order(Group.TEST_NEGATIVES.salt, ids)[:1_000]
    mean_position = sum(int(i[1:]) for i in first_tenth) / len(first_tenth)
    assert 4_500 < mean_position < 5_500


# --- interleave -------------------------------------------------------------------------------

A, B, C = Group.TEST_POSITIVES, Group.TEST_NEGATIVES, Group.VALIDATION_NEGATIVES


def test_interleave_advances_groups_by_share_of_target_with_ties_in_mapping_order():
    orders = {A: ["a1", "a2"], B: ["b1", "b2", "b3", "b4"]}
    # 0/2 vs 0/4 tie -> A; 1/2 vs 0/4 -> B; 1/2 vs 1/4 -> B; 1/2 vs 2/4 tie -> A; then A is done.
    assert interleave(orders, {A: 2, B: 4}) == [
        (A, "a1"), (B, "b1"), (B, "b2"), (A, "a2"), (B, "b3"), (B, "b4"),
    ]  # fmt: skip


def test_interleave_breaks_ties_by_the_order_of_orders_not_targets_or_the_enum():
    orders = {B: ["b1", "b2"], A: ["a1", "a2"]}
    assert interleave(orders, {A: 2, B: 2}) == [(B, "b1"), (A, "a1"), (B, "b2"), (A, "a2")]


def test_interleave_three_way_ties():
    orders = {A: ["a1"], B: ["b1", "b2"], C: ["c1", "c2"]}
    # All at 0 -> A, which is then done; B and C tie at 0 -> B; 1/2 vs 0/2 -> C; tie -> B; C.
    assert interleave(orders, {A: 1, B: 2, C: 2}) == [
        (A, "a1"), (B, "b1"), (C, "c1"), (B, "b2"), (C, "c2"),
    ]  # fmt: skip


def test_interleave_takes_only_the_start_of_a_longer_order():
    assert interleave({A: ["a1", "a2", "a3"]}, {A: 2}) == [(A, "a1"), (A, "a2")]


@pytest.mark.parametrize(
    ("orders", "targets"),
    [
        pytest.param({A: ["a1"]}, {A: 1, B: 1}, id="target-without-order"),
        pytest.param({A: ["a1"], B: ["b1"]}, {A: 1}, id="order-without-target"),
        pytest.param({A: ["a1"]}, {A: 0}, id="target-below-1"),
        pytest.param({A: ["a1"]}, {A: 2}, id="fewer-ids-than-target"),
    ],
)
def test_interleave_rejects_inconsistent_inputs(orders, targets):
    with pytest.raises(ValueError):
        interleave(orders, targets)


def test_interleave_names_the_short_group():
    with pytest.raises(ValueError, match=B.value):
        interleave({A: ["a1"], B: ["b1"]}, {A: 1, B: 2})


@st.composite
def ranked_groups(draw):
    groups = draw(st.lists(st.sampled_from(list(Group)), min_size=1, max_size=3, unique=True))
    targets = {g: draw(st.integers(1, 30)) for g in groups}
    orders = {
        g: [f"{g.value}-{i}" for i in range(targets[g] + draw(st.integers(0, 5)))] for g in groups
    }
    return orders, targets


@given(ranked_groups())
def test_every_point_of_the_merge_leaves_groups_equally_far_along(case):
    # The reason for interleaving: wherever a run stops, no group is more than one item ahead of
    # another in share of target, so an early stop cannot leave, say, only positives scored.
    orders, targets = case
    merged = interleave(orders, targets)
    done = dict.fromkeys(targets, 0)
    for group, _ in merged:
        done[group] += 1
        shares = {g: Fraction(done[g], targets[g]) for g in targets}
        for g in targets:
            for h in targets:
                assert shares[g] - shares[h] <= Fraction(1, targets[g])


@given(ranked_groups())
def test_each_group_contributes_the_start_of_its_own_order(case):
    orders, targets = case
    merged = interleave(orders, targets)
    assert len(merged) == sum(targets.values())
    for g in targets:
        assert [i for group, i in merged if group is g] == orders[g][: targets[g]]


# --- evaluation_order -------------------------------------------------------------------------


def _pan2012_like(n_pos=5, n_test_neg=7_300, n_val_neg=7_300, n_val_pos=3):
    """Synthetic test and validation conversations, one message each, ids prefixed by group."""

    def make(prefix, n, split, label):
        return [make_conversation(f"{prefix}{i}", split, ["x"], label=label) for i in range(n)]

    return (
        make("tp", n_pos, Split.TEST, True)
        + make("tn", n_test_neg, Split.TEST, False)
        + make("vn", n_val_neg, Split.VALIDATION, False)
        + make("vp", n_val_pos, Split.VALIDATION, True)
    )


@pytest.fixture(scope="module")
def pan2012_like():
    return _pan2012_like(n_test_neg=7_400, n_val_neg=7_350)


def test_evaluation_order_groups_by_split_and_label_and_meets_the_targets(pan2012_like):
    order = evaluation_order(pan2012_like)
    by_group = {g: [i for group, i in order if group is g] for g in Group}
    assert len(by_group[A]) == 5  # every positive
    assert len(by_group[B]) == len(by_group[C]) == 7_300
    assert all(i.startswith("tp") for i in by_group[A])
    assert all(i.startswith("tn") for i in by_group[B])
    assert all(i.startswith("vn") for i in by_group[C])  # validation positives are left out


def test_evaluation_order_is_each_groups_hash_order_interleaved(pan2012_like):
    # Composes the module's own functions; it means something because the known-answer tests
    # above pin both of them. What it adds: one salt per group, and the merge in Group's order.
    ids = {g: [c.id for c in pan2012_like if c.id.startswith(p)] for g, p in
           [(A, "tp"), (B, "tn"), (C, "vn")]}  # fmt: skip
    expected = interleave(
        {g: hash_order(g.salt, ids[g]) for g in Group},
        {A: len(ids[A]), B: 7_300, C: 7_300},
    )
    assert evaluation_order(pan2012_like) == expected


def test_evaluation_order_ignores_input_order(pan2012_like):
    shuffled = list(pan2012_like)
    random.Random(0).shuffle(shuffled)
    assert evaluation_order(shuffled) == evaluation_order(pan2012_like)


def test_evaluation_order_refuses_a_train_conversation():
    conversations = _pan2012_like() + [make_conversation("tr0", Split.TRAIN, ["x"])]
    with pytest.raises(ValueError, match="tr0"):
        evaluation_order(conversations)


@pytest.mark.parametrize(
    ("sizes", "group"),
    [
        pytest.param({"n_test_neg": 7_299}, B, id="test-negatives"),
        pytest.param({"n_val_neg": 7_299}, C, id="validation-negatives"),
    ],
)
def test_evaluation_order_refuses_too_few_negatives(sizes, group):
    # Taking whatever is there instead would quietly change the sample decision-77 fixed.
    with pytest.raises(ValueError, match=group.value):
        evaluation_order(_pan2012_like(**sizes))


def test_evaluation_order_refuses_no_test_positives():
    with pytest.raises(ValueError, match=A.value):
        evaluation_order(_pan2012_like(n_pos=0))


@pytest.mark.parametrize(
    "extra",
    [
        pytest.param(make_conversation("tn0", Split.TEST, ["x"]), id="within-a-group"),
        pytest.param(make_conversation("tn0", Split.VALIDATION, ["x"]), id="across-groups"),
    ],
)
def test_evaluation_order_refuses_a_repeated_id(extra):
    # One id twice would be scored twice, and realized() works on a set of ids.
    with pytest.raises(ValueError, match="tn0"):
        evaluation_order([*_pan2012_like(), extra])


# --- realized ---------------------------------------------------------------------------------

ORDER = [(A, "a1"), (B, "b1"), (C, "c1"), (A, "a2"), (B, "b2")]


@pytest.mark.parametrize("k", range(len(ORDER) + 1))
def test_realized_is_the_finished_start_of_the_order(k):
    done = {i for _, i in ORDER[:k]}
    assert realized(ORDER, done) == ORDER[:k]


def test_realized_rejects_a_gap():
    # b1 was skipped: what finished is no longer the start of each group's hash order.
    with pytest.raises(ValueError):
        realized(ORDER, {"a1", "c1"})


def test_realized_rejects_an_id_outside_the_order():
    with pytest.raises(ValueError, match="z9"):
        realized(ORDER, {"a1", "z9"})
