"""The one salted order every sample is drawn with (decisions 77 and 80)."""

import hashlib
import random

import pytest
from hypothesis import given
from hypothesis import strategies as st

from grooming_eval.data.hash_order import hash_order

ids_lists = st.lists(st.text("abcdef0123456789", min_size=1, max_size=8), unique=True, max_size=40)


def test_ids_are_ranked_by_the_first_eight_bytes_of_the_salted_digest():
    """Computed here from the rule itself, so a change to the formula fails this test, dropping the
    NUL byte included (without it, salt "ab" with id "c" and salt "a" with id "bc" hash alike)."""
    ids = [f"c{i}" for i in range(20)]

    def rank(cid):
        digest = hashlib.sha256(b"salt" + b"\0" + cid.encode("utf-8")).digest()
        return int.from_bytes(digest[:8], "big")

    assert hash_order("salt", ids) == sorted(ids, key=rank)


def test_the_order_does_not_depend_on_the_input_order():
    ids = [f"c{i}" for i in range(50)]
    shuffled = ids[:]
    random.Random(1).shuffle(shuffled)
    assert hash_order("salt", ids) == hash_order("salt", shuffled)


def test_a_different_salt_is_a_different_draw():
    ids = [f"c{i}" for i in range(50)]
    assert hash_order("one", ids) != hash_order("two", ids)


def test_a_repeated_id_is_refused():
    with pytest.raises(ValueError, match=r"repeated ids: \['a'\]"):
        hash_order("salt", ["a", "b", "a"])


def test_the_order_matches_a_known_answer():
    # Known answer for SHA-256(salt, NUL, id), first 8 bytes big-endian, computed outside the
    # module, so it also catches a change that the test above would copy. Little-endian, a missing
    # NUL or the wrong 8 bytes each give a different order. The non-ASCII id pins UTF-8: latin-1
    # would place it before c0.
    ids = [f"c{i}" for i in range(8)] + ["cé"]
    assert hash_order("pan2012-eval-subset-v1/test-negatives", ids) == [
        "c6", "c3", "c1", "c7", "c2", "c4", "c0", "cé", "c5",
    ]  # fmt: skip


@given(ids_lists)
def test_the_order_is_a_permutation(ids):
    assert sorted(hash_order("s", ids)) == sorted(ids)


@given(ids_lists, st.data())
def test_a_subsets_order_is_the_full_order_restricted_to_it(ids, data):
    # Each id's rank depends only on the salt and the id, so adding or removing conversations
    # never reorders the others: a sample is stable, and nesting holds.
    subset = data.draw(st.sets(st.sampled_from(ids)) if ids else st.just(set()))
    full = hash_order("s", ids)
    assert hash_order("s", subset) == [i for i in full if i in subset]


def test_any_iterable_and_empty_input_are_accepted():
    assert hash_order("s", iter(["b", "a"])) == hash_order("s", ["a", "b"])
    assert hash_order("s", []) == []


def test_the_order_is_not_id_order():
    # A uniform order puts the first tenth of the ranking anywhere in id order: its mean position
    # in id order is near the middle. Sorting by id, or a hash that kept id order, would put it at
    # the start. The result is fixed by the formula, so this cannot be flaky.
    ids = [f"c{i:05d}" for i in range(10_000)]
    first_tenth = hash_order("pan2012-eval-subset-v1/test-negatives", ids)[:1_000]
    mean_position = sum(int(i[1:]) for i in first_tenth) / len(first_tenth)
    assert 4_500 < mean_position < 5_500
