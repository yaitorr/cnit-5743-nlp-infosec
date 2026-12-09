"""Duplicates between the index side and held-out chats (TASK-11 AC #1, decision-73).

Texts are synthetic tokens. A "chat" is its message texts in order; authors are set to differ across
sides on purpose, since matching ignores them.
"""

from dataclasses import asdict

import pytest
from fakes import make_conversation
from hypothesis import given
from hypothesis import strategies as st

from grooming_eval.data import Split
from grooming_eval.data.base import MIN_MESSAGES
from grooming_eval.data.leakage import leakage

SIX = [f"s{i}" for i in range(6)]


def index_chat(cid, texts, *, label=False):
    return make_conversation(cid, Split.TRAIN, texts, label=label, authors=("i1", "i2"))


def held_out(cid, texts):
    return make_conversation(cid, Split.TEST, texts, authors=("t1", "t2"))


def validation_chat(cid, texts):
    return make_conversation(cid, Split.VALIDATION, texts, authors=("v1", "v2"))


def run(index, test, validation=(), **options):
    return leakage(list(index), list(validation), list(test), **options)


# --- What is dropped ---------------------------------------------------------------------------


def test_an_equal_chat_is_dropped_whatever_its_authors():
    drop, counts = run([index_chat("i", SIX, label=True)], [held_out("t", SIX)])
    assert drop == frozenset({"i"})
    assert counts.n_equal == (0, 1)


def test_an_index_chat_containing_a_test_chat_is_dropped():
    drop, counts = run([index_chat("i", ["a", *SIX, "b"])], [held_out("t", SIX)])
    assert drop == frozenset({"i"})
    assert counts.n_containing == (1, 0)
    assert counts.n_equal == (0, 0)


def test_an_index_chat_contained_in_a_test_chat_is_dropped():
    """The split-segment case: an index segment that is a run inside a longer test chat."""
    drop, counts = run([index_chat("i", SIX)], [held_out("t", ["a", "b", *SIX, "c"])])
    assert drop == frozenset({"i"})
    assert counts.n_contained == (1, 0)


def test_containment_must_be_contiguous():
    gapped = [*SIX[:3], "gap", *SIX[3:]]
    drop, counts = run([index_chat("i", gapped)], [held_out("t", SIX)])
    assert drop == frozenset()
    assert counts.n_containing == (0, 0)


def test_order_matters():
    drop, _ = run([index_chat("i", SIX[::-1])], [held_out("t", SIX)])
    assert drop == frozenset()


def test_a_short_exact_repeat_is_counted_not_dropped():
    """decision-81: a five-message chat repeated verbatim is counted; one merely sitting inside a
    longer chat (or a one-line "hi" inside thousands) is neither dropped nor counted."""
    five = SIX[:5]
    drop, counts = run(
        [index_chat("eq", five), index_chat("in", ["x", *five, "y"], label=True)],
        [held_out("t", five)],
    )
    assert drop == frozenset()
    assert counts.n_short_equal == (1, 0)


@pytest.mark.parametrize("short_side", ["index", "test"])
def test_the_minimum_applies_to_the_shorter_chat_whichever_side_it_is_on(short_side):
    """A five-message chat inside a seven-message one is too short to drop, on either side,
    and is not a short repeat either: it is inside the other chat, not equal to it."""
    short, long = SIX[:5], ["x", *SIX[:5], "y"]
    index, test = (short, long) if short_side == "index" else (long, short)
    drop, counts = run([index_chat("i", index)], [held_out("t", test)])
    assert drop == frozenset()
    assert counts.n_short_equal == (0, 0)


def test_the_default_minimum_is_min_messages():
    _, counts = run([index_chat("i", SIX)], [held_out("t", SIX)])
    assert counts.min_length == MIN_MESSAGES == 6


def test_the_minimum_can_be_lowered():
    drop, _ = run([index_chat("i", ["hi"])], [held_out("t", ["hi"])], min_length=1)
    assert drop == frozenset({"i"})


def test_empty_chats_match_nothing():
    empty_index = index_chat("e", [])
    drop, counts = run([empty_index, index_chat("i", SIX)], [held_out("t", []), held_out("u", SIX)])
    assert drop == frozenset({"i"})
    assert counts.n_short_equal == (0, 0)


def test_one_index_chat_is_counted_once_however_many_test_chats_it_matches():
    _, counts = run([index_chat("i", SIX)], [held_out("t1", SIX), held_out("t2", SIX)])
    assert counts.n_equal == (1, 0)


def test_a_chat_matching_several_ways_is_counted_once_as_equal():
    _, counts = run([index_chat("i", SIX)], [held_out("t1", SIX), held_out("t2", ["a", *SIX])])
    assert (counts.n_equal, counts.n_contained) == ((1, 0), (0, 0))


def test_validation_never_causes_a_drop():
    drop, _ = run([index_chat("i", SIX)], test=[], validation=[validation_chat("v", SIX)])
    assert drop == frozenset()


# --- Shared texts ------------------------------------------------------------------------------


def test_shared_texts_are_counted_per_split_as_distinct_texts_after_the_drop():
    index = [
        index_chat("kept", ["hi", "hi", "lol", "only-index"]),
        index_chat("dropped", SIX),  # its texts no longer count once it is dropped
    ]
    test = [held_out("t", SIX), held_out("u", ["hi", "lol"])]
    validation = [validation_chat("v", ["lol", "s0"])]
    drop, counts = run(index, test, validation)
    assert drop == frozenset({"dropped"})
    assert counts.n_texts_shared_test == 2  # "hi" and "lol", each once
    assert counts.n_texts_shared_validation == 1  # "lol"; "s0" left with the dropped chat


# --- What leaves the function ------------------------------------------------------------------


def test_the_counts_hold_no_ids():
    _, counts = run([index_chat("index-secret", SIX)], [held_out("test-secret", SIX)])
    flat = repr(asdict(counts))
    assert "secret" not in flat
    assert all(isinstance(v, int | tuple) for v in asdict(counts).values())


@pytest.mark.parametrize("split", [Split.TEST, Split.VALIDATION])
def test_the_index_side_must_be_train(split):
    stray = make_conversation("x", split, SIX)
    with pytest.raises(ValueError, match=split.value):
        run([stray], [held_out("t", ["a"])])


def test_the_test_side_must_be_test():
    with pytest.raises(ValueError, match="train"):
        run([index_chat("i", SIX)], [index_chat("not-test", SIX)])


def test_the_validation_side_must_be_validation():
    with pytest.raises(ValueError, match="test"):
        run([index_chat("i", SIX)], [held_out("t", ["a"])], validation=[held_out("v", ["a"])])


# --- Against a brute-force reference ----------------------------------------------------------


def _inside(needle, haystack):
    return any(
        haystack[k : k + len(needle)] == needle for k in range(len(haystack) - len(needle) + 1)
    )


def reference(index, test, min_length):
    """All pairs compared directly: what ``leakage`` must agree with, however it finds runs."""
    drop, buckets, short = set(), [], []
    for cid, codes, label in index:
        matched = [
            t
            for t in test
            if min(len(codes), len(t)) >= max(min_length, 1)
            and (_inside(codes, t) or _inside(t, codes))
        ]
        if matched:
            drop.add(cid)
            if codes in matched:
                buckets.append(("equal", label))
            elif any(len(t) < len(codes) for t in matched):
                buckets.append(("containing", label))
            else:
                buckets.append(("contained", label))
        if 0 < len(codes) < min_length and codes in test:
            short.append(label)
    tally = {
        b: (buckets.count((b, False)), buckets.count((b, True)))
        for b in ("equal", "containing", "contained")
    }
    return drop, tally, (short.count(False), short.count(True))


# Three tokens and short chats, and index chats often cut from test chats (whole or a slice), so
# equal, containing, contained and short repeats at every length near min_length all turn up.
chats = st.lists(st.sampled_from("abc"), max_size=7).map(tuple)


@st.composite
def sides(draw):
    test = draw(st.lists(chats, max_size=6))
    index = []
    for n in range(draw(st.integers(0, 6))):
        if test and draw(st.booleans()):
            source = draw(st.sampled_from(test))
            start = draw(st.integers(0, len(source)))
            codes = source[start : draw(st.integers(start, len(source)))]
        else:
            codes = draw(chats)
        index.append((f"i{n}", codes, draw(st.booleans())))
    return index, test


@given(sides(), st.integers(1, 4))
def test_drops_and_counts_match_comparing_every_pair(sides, min_length):
    index, test = sides
    drop, counts = run(
        [index_chat(cid, list(codes), label=label) for cid, codes, label in index],
        [held_out(f"t{n}", list(codes)) for n, codes in enumerate(test)],
        min_length=min_length,
    )
    want_drop, want_tally, want_short = reference(index, test, min_length)
    assert drop == want_drop
    assert (counts.n_equal, counts.n_containing, counts.n_contained) == (
        want_tally["equal"],
        want_tally["containing"],
        want_tally["contained"],
    )
    assert counts.n_short_equal == want_short
