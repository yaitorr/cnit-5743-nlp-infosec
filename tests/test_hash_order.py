"""The one salted order every sample is drawn with (decisions 77 and 80)."""

import hashlib
import random

import pytest

from grooming_eval.data.hash_order import hash_order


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
    with pytest.raises(ValueError, match="repeated"):
        hash_order("salt", ["a", "b", "a"])
