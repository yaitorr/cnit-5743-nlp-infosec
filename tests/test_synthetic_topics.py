"""The deterministic text generator behind the noise-floor measurement (TASK-7).

Spike B scores these texts in two environments and compares the results, so the texts must be the
same everywhere, and neutral: built only from the hand-written cooking and weather sentences.
"""

import hashlib
import re
import statistics

import pytest

from grooming_eval.synthetic_topics import COOKING, MAX_SENTENCES, WEATHER, make_texts

POOL = set(COOKING + WEATHER)

# Every sentence in the pool ends in a full stop and nothing else in it does.
SENTENCE_BREAK = re.compile(r"(?<=\.) ")

# make_texts(200, seed=0) as shipped. If this fails, the texts changed: environments A and B would
# no longer score the same texts, so an earlier measurement must be redone before it is compared.
# Find out what changed (the pool, MAX_SENTENCES, the generator) before regenerating this value.
GOLDEN_SHA256 = "c3b98378df0f695bc213755123989c524ea3d85aeed362c9eb35802c9f1adb02"


def sentences(text: str) -> list[str]:
    return SENTENCE_BREAK.split(text)


def test_the_sentence_pool_has_no_repeats():
    """A repeated sentence would make the sentence-splitting below ambiguous."""
    assert len(POOL) == len(COOKING) + len(WEATHER)
    assert all(s.endswith(".") and s.count(".") == 1 for s in POOL)


def test_same_arguments_give_the_same_texts():
    assert make_texts(50, seed=3) == make_texts(50, seed=3)


def test_a_different_seed_gives_different_texts():
    assert make_texts(50, seed=3) != make_texts(50, seed=4)


def test_the_texts_are_the_shipped_ones():
    digest = hashlib.sha256("\n".join(make_texts(200, seed=0)).encode()).hexdigest()
    assert digest == GOLDEN_SHA256


@pytest.mark.parametrize("seed", range(20))
def test_returns_exactly_n_unique_texts(seed):
    """Sentinel keys scores by text, so a repeat would silently shrink the result. A collision is
    only likely among the shortest texts, so one seed could pass by luck; try many."""
    texts = make_texts(200, seed=seed)
    assert len(texts) == len(set(texts)) == 200


def test_every_sentence_comes_from_the_neutral_pool():
    """Nothing but the hand-written sentences, so no grooming-like or real text can appear."""
    for text in make_texts(200, seed=0):
        assert set(sentences(text)) <= POOL


def test_lengths_run_from_one_sentence_to_the_cap():
    counts = [len(sentences(t)) for t in make_texts(200, seed=0)]
    assert min(counts) == 1
    assert max(counts) == MAX_SENTENCES


def test_lengths_are_spread_not_bunched():
    """Padding differences need both short and long texts in the same batch of 32."""
    counts = sorted(len(sentences(t)) for t in make_texts(200, seed=0))
    assert counts[len(counts) // 4] < MAX_SENTENCES / 2 < counts[3 * len(counts) // 4]


def test_texts_mix_both_topics():
    """A cooking-vs-weather index must see scores on both sides, not one topic only."""
    texts = make_texts(200, seed=0)
    long_texts = [t for t in texts if len(sentences(t)) >= 6]
    mixed = [
        t
        for t in long_texts
        if not set(sentences(t)) <= set(COOKING) and not set(sentences(t)) <= set(WEATHER)
    ]
    assert len(mixed) > len(long_texts) / 2


def test_order_is_not_sorted_by_length():
    """The generator shuffles; a batch of 32 taken in order must mix short and long texts."""
    counts = [len(sentences(t)) for t in make_texts(200, seed=0)]
    assert counts != sorted(counts)
    assert max(counts[:32]) - min(counts[:32]) > MAX_SENTENCES // 2


def test_every_length_from_one_sentence_to_the_cap_appears():
    counts = {len(sentences(t)) for t in make_texts(200, seed=0)}
    assert counts == set(range(1, MAX_SENTENCES + 1))


def test_topic_proportions_vary_from_text_to_text():
    """If every text were half cooking, scores against a cooking-vs-weather index would bunch up.

    A fixed 50/50 mix gives a spread of the cooking share of at most about 0.16 over texts of ten
    sentences or more (chance alone); a share drawn per text gives about 0.3.
    """
    long_texts = [t for t in make_texts(200, seed=0) if len(sentences(t)) >= 10]
    shares = [sum(s in COOKING for s in sentences(t)) / len(sentences(t)) for t in long_texts]
    assert statistics.pstdev(shares) > 0.22


def test_a_single_text_can_be_requested():
    assert len(make_texts(1, seed=0)) == 1


@pytest.mark.parametrize("n", [0, -5])
def test_rejects_a_count_below_one(n):
    with pytest.raises(ValueError, match="at least 1"):
        make_texts(n)


def test_refuses_a_count_the_short_lengths_cannot_supply():
    """Only 24 distinct one-sentence texts exist, so thousands of texts cannot all be distinct."""
    with pytest.raises(RuntimeError, match="distinct"):
        make_texts(5000)
