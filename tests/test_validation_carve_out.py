"""The validation carve-out (TASK-11 AC #8, decision-72): author groups, stratified, stable.

Synthetic conversations only. Each helper conversation's messages are written by the given authors
in turn, so "shares an author" is set up explicitly.
"""

import json
import math
import os
import random
import subprocess
import sys
from pathlib import Path

import pytest
from fakes import make_conversation
from hypothesis import given
from hypothesis import strategies as st

from grooming_eval.data import Split, only
from grooming_eval.data.validation import SALT, VALIDATION_SHARE, carve_out


def conv(cid, *authors, label=False, split=Split.TRAIN):
    """A conversation with one message per author, in order (no authors: no messages)."""
    return make_conversation(
        cid, split, [f"m{i}" for i in range(len(authors))], label=label, authors=authors or ("x",)
    )


def solo_groups(prefix, n, *, label=False):
    """``n`` conversations that share no author with anything: ``n`` groups."""
    return [conv(f"{prefix}{i}", f"{prefix}-author-{i}", label=label) for i in range(n)]


def ids(conversations):
    return {c.id for c in conversations}


def authors_of(conversations):
    return {m.author for c in conversations for m in c.messages if m.author}


# --- Grouping ----------------------------------------------------------------------------------


def test_conversations_joined_through_a_shared_author_stay_together():
    """a-b, b-c and c-d form one group by transitivity; whichever side it lands on, it is whole."""
    chain = [conv("c1", "a", "b"), conv("c2", "b", "c"), conv("c3", "c", "d")]
    result = carve_out([*chain, *solo_groups("n", 20)], share=0.5)
    sides = [ids(result.index_side), ids(result.validation)]
    assert any({"c1", "c2", "c3"} <= side for side in sides)


def test_a_blank_author_joins_nothing():
    """Two chats whose only common author is blank ("unknown") are two groups, not one."""
    result = carve_out([conv("x", "", "x1"), conv("y", "", "y1")], share=0.5)
    assert result.counts.n_groups == (2, 0)


def test_a_conversation_with_no_messages_is_its_own_group():
    empty = make_conversation("e", Split.TRAIN, [])
    result = carve_out([empty, conv("c", "a")], share=0.5)
    assert result.counts.n_groups == (2, 0)


def test_a_group_with_one_positive_is_positive_and_moves_whole():
    """Stratification is by group: the negatives that share an author with a positive go with it."""
    group = [conv("p", "pred", "decoy", label=True), conv("n", "decoy", "friend")]
    result = carve_out([*group, *solo_groups("q", 3, label=True)], share=0.5)
    assert result.counts.n_groups == (0, 4)
    sides = [ids(result.index_side), ids(result.validation)]
    assert any({"p", "n"} <= side for side in sides)


@given(
    st.lists(
        st.tuples(st.lists(st.sampled_from("abcdefghij"), min_size=1, max_size=3), st.booleans()),
        min_size=1,
        max_size=40,
    )
)
def test_no_author_is_on_both_sides(rows):
    train = [conv(f"c{i}", *authors, label=label) for i, (authors, label) in enumerate(rows)]
    result = carve_out(train, share=0.3)
    assert not authors_of(result.index_side) & authors_of(result.validation)
    assert ids(result.index_side) | ids(result.validation) == ids(train)
    assert not ids(result.index_side) & ids(result.validation)


# --- How many go to validation -----------------------------------------------------------------


def test_the_share_is_taken_within_each_label():
    """10 positive and 20 negative groups at 20%: exactly 2 and 4 groups go to validation."""
    train = [*solo_groups("p", 10, label=True), *solo_groups("n", 20)]
    counts = carve_out(train, share=0.2).counts
    assert counts.n_groups == (20, 10)
    assert counts.n_validation_groups == (4, 2)
    assert counts.n_validation == (4, 2)
    assert counts.n_index_side == (16, 8)


def test_the_share_is_rounded_per_label_not_over_the_pool():
    """3 and 3 groups at 50%: floor(1.5 + 0.5) = 2 per label, 4 in all; pooled it would be 3."""
    train = [*solo_groups("p", 3, label=True), *solo_groups("n", 3)]
    assert carve_out(train, share=0.5).counts.n_validation_groups == (2, 2)


@pytest.mark.parametrize(
    ("share", "n", "expected"),
    [
        pytest.param(0.25, 2, 1, id="half-rounds-up-not-to-even"),  # round(0.5) would give 0
        pytest.param(0.2, 2, 0, id="0.4-rounds-down"),
        pytest.param(0.2, 3, 1, id="0.6-rounds-up"),
        pytest.param(0.2, 13, 3, id="2.6-rounds-up"),
    ],
)
def test_the_number_of_groups_rounds_half_up(share, n, expected):
    counts = carve_out(solo_groups("n", n), share=share).counts
    assert counts.n_validation_groups == (expected, 0)


def test_the_default_share_is_the_recorded_one():
    assert VALIDATION_SHARE == 0.2  # decision-72; changing it is a new decision


def test_counts_report_the_largest_group_per_label():
    big_negative = [conv("n1", "a", "b"), conv("n2", "b", "c"), conv("n3", "c")]
    big_positive = [conv("p1", "x", label=True), conv("p2", "x")]
    counts = carve_out([*big_negative, *big_positive, conv("s", "solo")], share=0.5).counts
    assert counts.largest_group == (3, 2)
    assert (counts.share, counts.salt) == (0.5, SALT)


# --- What each side looks like -----------------------------------------------------------------


def test_validation_is_retagged_and_nothing_else_changes():
    train = [*solo_groups("p", 5, label=True), *solo_groups("n", 5)]
    result = carve_out(train, share=0.4)
    by_id = {c.id: c for c in train}
    assert result.validation, "the share must put something in validation for this test"
    for c in result.validation:
        assert c.split is Split.VALIDATION
        original = by_id[c.id]
        assert (c.messages, c.label, c.suspicious) == (
            original.messages,
            original.label,
            original.suspicious,
        )
    assert all(c == by_id[c.id] for c in result.index_side)


def test_the_index_guard_rejects_the_validation_side():
    """decision-72: an index built through only(Split.TRAIN, ...) cannot swallow validation."""
    result = carve_out(solo_groups("n", 10), share=0.5)
    assert list(only(Split.TRAIN, result.index_side)) == list(result.index_side)
    with pytest.raises(ValueError, match="validation"):
        list(only(Split.TRAIN, result.validation))


def test_each_side_keeps_the_input_order():
    train = solo_groups("n", 12)
    result = carve_out(train, share=0.5)
    position = {c.id: i for i, c in enumerate(train)}
    for side in (result.index_side, result.validation):
        assert [position[c.id] for c in side] == sorted(position[c.id] for c in side)


def test_repr_shows_counts_not_conversations():
    result = carve_out(solo_groups("secret-id-", 4), share=0.5)
    assert "secret-id-" not in repr(result)


# --- Determinism -------------------------------------------------------------------------------


def pairs(n):
    """``n`` groups of two conversations sharing an author; the larger id comes first."""
    return [conv(f"g{i}-{side}", f"u{i}") for i in range(n) for side in ("b", "a")]


def test_the_draw_is_pinned_to_the_salted_hash_of_each_groups_smallest_id():
    """Golden values, computed outside the code from the docstring's rule. Keying a group on its
    largest id, or on its first conversation in input order, would pick g1, g2 and g4 instead."""
    result = carve_out(pairs(6), share=0.5)
    assert ids(result.validation) == {"g0-a", "g0-b", "g2-a", "g2-b", "g3-a", "g3-b"}


def test_the_split_does_not_depend_on_input_order():
    train = [*solo_groups("p", 7, label=True), *solo_groups("n", 23), *pairs(6)]
    shuffled = train[:]
    random.Random(0).shuffle(shuffled)
    assert ids(carve_out(train).validation) == ids(carve_out(shuffled).validation)


CHILD = """
import json, sys
sys.path.insert(0, {tests!r})
from fakes import make_conversation
from grooming_eval.data import Split
from grooming_eval.data.validation import carve_out
train = [make_conversation(f"n{{i}}", Split.TRAIN, ["m"], authors=(f"a{{i}}",)) for i in range(40)]
print(json.dumps(sorted(c.id for c in carve_out(train).validation)))
"""


def test_the_split_is_the_same_in_every_process():
    """Python's own hash() of a str changes with PYTHONHASHSEED; the carve-out must not."""
    code = CHILD.format(tests=str(Path(__file__).parent))
    runs = []
    for seed in ("1", "2"):
        child = subprocess.run(
            [sys.executable, "-c", code],
            env={**os.environ, "PYTHONHASHSEED": seed},
            capture_output=True,
            text=True,
        )
        assert child.returncode == 0, child.stderr  # synthetic data only, safe to show
        runs.append(child.stdout)
    assert runs[0] == runs[1]
    assert len(json.loads(runs[0])) == 8  # 40 groups at 20%


# --- Refusals ----------------------------------------------------------------------------------


@pytest.mark.parametrize("split", [Split.TEST, Split.VALIDATION])
def test_only_train_is_accepted(split):
    with pytest.raises(ValueError, match=split.value):
        carve_out([conv("ok", "a"), conv("bad", "b", split=split)])


@pytest.mark.parametrize("share", [0.0, 1.0, -0.1, 1.5, math.nan])
def test_a_share_outside_zero_to_one_is_refused(share):
    with pytest.raises(ValueError, match="share"):
        carve_out(solo_groups("n", 3), share=share)


def test_an_empty_train_is_refused():
    with pytest.raises(ValueError, match="empty"):
        carve_out([])
