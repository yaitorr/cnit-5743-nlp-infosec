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
    group_of,
    ids_sha256,
    interleave,
    realized,
)
from grooming_eval.data.hash_order import hash_order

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


@pytest.mark.parametrize(
    ("split", "label", "group"),
    [
        pytest.param(Split.TEST, True, A, id="test-positive"),
        pytest.param(Split.TEST, False, B, id="test-negative"),
        pytest.param(Split.VALIDATION, False, C, id="validation-negative"),
        pytest.param(Split.VALIDATION, True, None, id="validation-positive"),
    ],
)
def test_group_of_maps_split_and_label_to_a_group(split, label, group):
    assert group_of(make_conversation("c0", split, ["x"], label=label)) is group


@pytest.mark.parametrize("label", [True, False])
def test_group_of_refuses_train(label):
    with pytest.raises(ValueError, match="c0: train is never evaluated"):
        group_of(make_conversation("c0", Split.TRAIN, ["x"], label=label))


@pytest.mark.parametrize("split", [Split.TEST, Split.VALIDATION])
@pytest.mark.parametrize("label", [1, 0, None])
def test_group_of_refuses_a_label_that_is_not_a_bool(split, label):
    # Truthiness would quietly make 1 a positive and 0 or None a negative.
    with pytest.raises(ValueError, match="c0: unexpected"):
        group_of(make_conversation("c0", split, ["x"], label=label))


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


# --- One token for a group's scored ids (decision-114) -------------------------------------------


def test_ids_sha256_is_pinned_so_every_detector_computes_the_same_token():
    """Sorted by code point, each id UTF-8 then a NUL byte. Pinned literals: a reader in another
    language checks its own implementation against these."""
    assert ids_sha256(["b", "a"]) == (
        "8fb20ef63ced4145fc2e983ffe597d1dcff39154c3bf21f0fa9dde6a0c50fdc9"
    )
    assert ids_sha256([]) == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    # "z" (U+007A) sorts before "é" (U+00E9) by code point, whatever a locale would say.
    assert ids_sha256(["é", "z"]) == (
        "efadce5f1814ce942000cb3e0e3c457ce4f302e086edca52fb4f14b11f76b259"
    )


IDS = st.text(st.characters(blacklist_categories=("Cs",), blacklist_characters="\0"), min_size=1)


@given(st.lists(IDS, unique=True), st.randoms())
def test_ids_sha256_ignores_input_order(ids, rng):
    shuffled = list(ids)
    rng.shuffle(shuffled)
    assert ids_sha256(shuffled) == ids_sha256(ids)


def test_ids_sha256_keeps_ids_apart():
    """Without the separator, ["ab", "c"] and ["a", "bc"] would hash the same bytes."""
    assert ids_sha256(["ab", "c"]) != ids_sha256(["a", "bc"])
    assert ids_sha256(["a"]) != ids_sha256(["a", "b"])


@pytest.mark.parametrize("ids", [["a", "b", "a"], ["", ""]])
def test_ids_sha256_refuses_a_repeated_id(ids):
    with pytest.raises(ValueError, match="twice"):
        ids_sha256(ids)


def test_ids_sha256_refuses_an_id_holding_the_separator():
    """["a\\0b"] would hash the same bytes as ["a", "b"]."""
    with pytest.raises(ValueError):
        ids_sha256(["a\0b"])
