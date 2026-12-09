"""The Sentinel detector (TASK-9): every prefix aggregated, every message position counted.

Two parts. The first runs everywhere, CI included: a stub index stands in for Sentinel, so it checks
only the wrapper's own logic (which texts are sent, how scores go back to positions, what the
aggregator is given), not Sentinel. The second runs where Sentinel and the pinned encoder are
installed (environments A and B), on neutral synthetic text: an index with cooking sentences as the
positive class and weather sentences as the negative class, as in the smoke test.

The flag points of the second part are known before running, from two facts the tests also check:
held-out weather sentences score exactly 0.0 and held-out cooking sentences at least 0.1
(Sentinel's ``min_score_to_consider``). With one positive score c among n - 1 zeros, skewness is
(c/n - 0) / (c * sqrt((n - 1) / n^2)) = 1 / sqrt(n - 1) for any c, so 1/3 at the tenth message.
"""

import inspect
import json
import logging
import math
from types import SimpleNamespace

import numpy as np
import pytest
import sentinel_env
from detector_contract import assert_no_lookahead, assert_positive_scores_higher
from fakes import make_messages as messages

from grooming_eval.detectors.sentinel import (
    DEFAULT_MIN_SCORE_TO_CONSIDER,
    DEFAULT_MIN_SIZE_OF_SCORES,
    DEFAULT_TOP_K,
    SENTINEL_INDEX_LOGGER,
    UNCLIPPED,
    SentinelDetector,
    clip_like_sentinel,
    log_ratio,
    per_position,
    prefix_aggregates,
    scores_by_text,
    skewness_detector,
    top_k_mean_detector,
)
from grooming_eval.harness import first_flag
from grooming_eval.show_chat import VARIABLE as SHOW_CHAT
from grooming_eval.synthetic_topics import (
    HELD_OUT_COOKING,
    HELD_OUT_WEATHER,
    INDEX_COOKING,
    INDEX_WEATHER,
)
from scripts import load_script

# --- The wrapper's own logic, with a stub index (runs everywhere) --------------------------------


class StubIndex:
    """Answers like ``calculate_rare_class_affinity``: a score per distinct text, keyed by text.
    A text it has no score for is left out of the answer."""

    def __init__(self, score_by_text):
        self.score_by_text = score_by_text
        self.calls = []

    def calculate_rare_class_affinity(self, texts, **options):
        self.calls.append((list(texts), options))
        scores = {t: self.score_by_text[t] for t in texts if t in self.score_by_text}
        return SimpleNamespace(observation_scores=scores)


SCORE_BY_TEXT = {"a": 1.0, "b": 2.0, "c": 4.0}


def stub_detector(aggregator=lambda scores: float(scores.sum()), **options):
    return SentinelDetector(StubIndex(SCORE_BY_TEXT), aggregator=aggregator, name="stub", **options)


def test_each_distinct_text_is_sent_once_with_the_options():
    def formula(**similarities):
        return 0.0

    detector = stub_detector(top_k=7, min_score_to_consider=-math.inf, similarity_formula=formula)
    detector.prefix_scores(messages(["b", "a", "b", "c", "a"]))
    assert detector.index.calls == [
        (
            ["b", "a", "c"],
            {
                "top_k": 7,
                "min_score_to_consider": -math.inf,
                "similarity_formula": formula,
                "explain": False,
            },
        )
    ]


def test_texts_across_conversations_are_scored_once_each_in_chunks():
    """What a run uses (decision-34): one pass over a split's distinct texts, first seen first."""
    index = StubIndex({"a": 1.0, "b": 2.0, "c": 4.0, "d": 8.0, "e": 16.0})
    progress = []
    scores = scores_by_text(
        index,
        iter(["a", "b", "a", "c", "d", "b", "e"]),  # any iterable, read once
        chunk_size=2,
        on_chunk=lambda done, total: progress.append((done, total)),
        top_k=3,
    )
    assert scores == {"a": 1.0, "b": 2.0, "c": 4.0, "d": 8.0, "e": 16.0}
    assert index.calls == [
        (["a", "b"], {"explain": False, "top_k": 3}),
        (["c", "d"], {"explain": False, "top_k": 3}),
        (["e"], {"explain": False, "top_k": 3}),
    ]
    assert progress == [(2, 5), (4, 5), (5, 5)]


@pytest.mark.parametrize("chunk_size", [0, -1])
def test_a_chunk_size_below_one_is_refused(chunk_size):
    with pytest.raises(ValueError, match="chunk_size"):
        scores_by_text(StubIndex(SCORE_BY_TEXT), ["a"], chunk_size=chunk_size)


def test_a_text_sentinel_returns_no_score_for_is_counted_not_named():
    index = StubIndex({"a": 1.0})
    with pytest.raises(ValueError, match="no score for 1 distinct") as error:
        scores_by_text(index, ["a", "zz-unscored"])
    assert "zz-unscored" not in str(error.value)


def test_without_a_chunk_size_every_text_goes_in_one_call():
    index = StubIndex(SCORE_BY_TEXT)
    assert scores_by_text(index, ["c", "a", "c"]) == {"c": 4.0, "a": 1.0}
    assert index.calls == [(["c", "a"], {"explain": False})]


def test_no_texts_make_no_call():
    index = StubIndex(SCORE_BY_TEXT)
    assert scores_by_text(index, [], chunk_size=2) == {}
    assert index.calls == []


def test_sentinels_own_defaults_are_used_unless_overridden():
    detector = stub_detector()
    detector.prefix_scores(messages(["a"]))
    (_, options), *_ = detector.index.calls
    assert options == {"top_k": 5, "min_score_to_consider": 0.1, "explain": False}


def test_repeated_messages_count_at_every_position():
    """With a running sum, a repeat adds its score again: Sentinel's own result would not."""
    scores = stub_detector().prefix_scores(messages(["a", "b", "a", "a", "c"]))
    assert scores == [1.0, 3.0, 4.0, 5.0, 9.0]


def test_the_aggregator_gets_each_prefix_as_an_array():
    seen = []

    def record(scores):
        seen.append(scores)
        return 0.0

    stub_detector(aggregator=record).prefix_scores(messages(["a", "b", "a"]))
    assert all(isinstance(s, np.ndarray) for s in seen)
    assert [s.tolist() for s in seen] == [[1.0], [1.0, 2.0], [1.0, 2.0, 1.0]]


def test_an_empty_conversation_is_not_sent_to_sentinel():
    detector = stub_detector()
    assert detector.prefix_scores(()) == []
    assert detector.index.calls == []


def test_a_text_sentinel_did_not_score_is_an_error_that_does_not_show_it():
    with pytest.raises(ValueError, match="no score for 1 distinct") as raised:
        per_position(["a", "zq-secret"], {"a": 1.0})
    assert "zq-secret" not in str(raised.value)


def test_message_scores_are_each_positions_score_before_any_aggregation():
    detector = stub_detector()
    assert detector.message_scores(messages(["b", "a", "b", "c"])) == [2.0, 1.0, 2.0, 4.0]


def test_prefix_scores_are_the_aggregates_of_the_message_scores():
    """What a run saves (message_scores) is enough to recompute prefix_scores without Sentinel."""
    detector = stub_detector(aggregator=lambda s: float(s.max() - s.min()))
    texts = messages(["a", "c", "a", "b"])
    saved = detector.message_scores(texts)
    assert detector.prefix_scores(texts) == prefix_aggregates(saved, detector.aggregator)
    assert prefix_aggregates(saved, detector.aggregator) == [0.0, 3.0, 3.0, 3.0]


def test_prefix_aggregates_returns_plain_floats_one_per_prefix():
    result = prefix_aggregates([1.0, 2.0, 3.0], lambda s: np.float32(s.max()))
    assert result == [1.0, 2.0, 3.0]
    assert all(type(r) is float for r in result)


def test_sentinels_text_logging_is_raised_to_info(monkeypatch, caplog):
    monkeypatch.delenv(SHOW_CHAT, raising=False)
    caplog.set_level(logging.DEBUG, logger=SENTINEL_INDEX_LOGGER)
    stub_detector()
    assert logging.getLogger(SENTINEL_INDEX_LOGGER).level == logging.INFO


def test_the_show_chat_opt_out_leaves_sentinels_logging_alone(monkeypatch, caplog):
    """For a person inspecting at their own terminal (decision-7). No text is logged here: the
    stub index logs nothing, and only the logger's level is checked."""
    monkeypatch.setenv(SHOW_CHAT, "1")
    caplog.set_level(logging.DEBUG, logger=SENTINEL_INDEX_LOGGER)
    stub_detector()
    assert logging.getLogger(SENTINEL_INDEX_LOGGER).level == logging.DEBUG


def test_the_stub_backed_wrapper_does_not_look_ahead():
    assert_no_lookahead(stub_detector(), messages(["c", "a", "b", "a", "c", "b"]))


@pytest.mark.parametrize(
    ("log_ratios", "options", "expected"),
    [
        pytest.param(
            [-1.0, 0.0, 0.05, 0.1, 0.5, math.inf, -math.inf],
            {},
            [0.0, 0.0, 0.0, 0.1, 0.5, math.inf, 0.0],
            id="default-cut-off-0.1-is-inclusive",
        ),
        pytest.param(
            [-1.0, 0.0, 0.05],
            {"min_score_to_consider": -math.inf},
            [0.0, 0.0, 0.05],
            id="no-cut-off-still-clips-at-zero",
        ),
        pytest.param([0.2, 0.3], {"min_score_to_consider": 0.3}, [0.0, 0.3], id="another-cut-off"),
        pytest.param([], {}, [], id="empty"),
    ],
)
def test_clipping_like_sentinel_by_hand(log_ratios, options, expected):
    """decision-74: the cached log ratios give the headline (clipped) scores without rescoring."""
    clipped = clip_like_sentinel(log_ratios, **options)
    assert clipped == expected
    assert all(type(x) is float for x in clipped)


def test_a_nan_log_ratio_is_refused_not_clipped_to_zero():
    with pytest.raises(ValueError, match="NaN"):
        clip_like_sentinel([0.5, math.nan])


def test_unclipped_options_are_the_log_ratio_and_no_cut_off():
    assert UNCLIPPED == {"similarity_formula": log_ratio, "min_score_to_consider": -math.inf}


# --- Real Sentinel on synthetic topics (environments A and B) ------------------------------------

W = HELD_OUT_WEATHER  # four sentences
C = HELD_OUT_COOKING  # four sentences

# One cooking message at position 3 among weather messages, with repeats: 12 messages, 5 distinct.
ONE_COOKING_AT_3 = [W[0], W[1], C[0], W[2], W[3], W[0], W[1], W[2], W[3], W[0], W[1], W[2]]
# Cooking spread through the conversation, from the first message, for the look-ahead check.
MIXED = [C[1], W[0], W[1], C[2], W[2], W[3], C[3], W[0], W[1], W[2], C[0]]
ALL_WEATHER = [W[i % 4] for i in range(12)]


def batch_noise_tolerance() -> float:
    """Gate 1a's limit, 10 x noise_floor (4.38e-6), read from where Spike B reads it.

    Sentinel encodes a conversation's messages in one batch, and a message's score moves by up to
    the noise floor with the batch it is encoded in (TASK-7: batch 1 vs 32), so a prefix scored on
    its own differs from the same prefix inside the full run by up to 2.3e-7 (measured
    2026-12-05), without any later message's content reaching it. A flag within this distance of a
    threshold is decided by noise, which TASK-11 should count.
    """
    compare = load_script("spike_b_compare")
    floor = json.loads(compare.NOISE_FLOOR.read_text())["noise_floor"]["value"]
    return compare.GATE_1A_MULTIPLE * floor


@pytest.fixture(scope="module")
def index():
    index_class = sentinel_env.index_class()
    encoder = sentinel_env.pinned_encoder()
    return sentinel_env.build_index(index_class, encoder, INDEX_COOKING, INDEX_WEATHER)


def message_scores(index, texts, **options):
    """Sentinel's score of each message, before aggregation (options as for the factories; the
    detector's aggregator plays no part)."""
    return skewness_detector(index, **options).message_scores(messages(texts))


def test_preconditions_weather_scores_zero_and_cooking_clears_the_cut_off(index):
    """The flag points below depend on these measured facts; if they change, this fails first."""
    assert message_scores(index, W) == [0.0] * 4
    assert min(message_scores(index, C)) >= 0.1


def test_per_message_scores_are_sentinels_own(index):
    texts = W + C  # distinct, so Sentinel's dedup does not apply
    own = index.calculate_rare_class_affinity(texts, explain=False).observation_scores
    assert message_scores(index, texts) == [own[t] for t in texts]


def test_top_k_mean_flags_at_the_first_cooking_message(index):
    scores = top_k_mean_detector(index).prefix_scores(messages(ONE_COOKING_AT_3))
    assert scores[:2] == [0.0, 0.0]
    assert first_flag(scores, 0.1) == 3


def test_skewness_cannot_flag_before_the_tenth_message(index):
    """The floor, made visible: the same cooking message at position 3 counts only from 10 on."""
    scores = skewness_detector(index).prefix_scores(messages(ONE_COOKING_AT_3))
    assert scores[:9] == [0.0] * 9
    assert scores[9:] == pytest.approx([1 / math.sqrt(n - 1) for n in range(10, 13)])
    assert first_flag(scores, 0.3) == 10


def test_sentinels_own_aggregate_drops_the_repeats(index):
    """Why the wrapper counts positions (decision-34): Sentinel sees 5 distinct texts of the 12,
    fewer than skewness's 10, so its own aggregate of the whole conversation is 0.0."""
    own = index.calculate_rare_class_affinity(ONE_COOKING_AT_3, explain=False)
    assert own.rare_class_affinity_score == 0.0
    ours = skewness_detector(index).prefix_scores(messages(ONE_COOKING_AT_3))[-1]
    assert ours == pytest.approx(1 / math.sqrt(11))


def test_the_written_out_defaults_are_sentinels_own(index):
    parameters = inspect.signature(type(index).calculate_rare_class_affinity).parameters
    assert parameters["top_k"].default == DEFAULT_TOP_K
    assert parameters["min_score_to_consider"].default == DEFAULT_MIN_SCORE_TO_CONSIDER
    from sentinel import skewness

    assert inspect.signature(skewness).parameters["min_size_of_scores"].default == (
        DEFAULT_MIN_SIZE_OF_SCORES
    )


def test_top_k_mean_detector_passes_k(index):
    """On MIXED the cooking scores differ, so the mean of the top 1 and of the top 3 differ."""
    texts = messages(MIXED)
    top_1 = top_k_mean_detector(index, k=1).prefix_scores(texts)
    top_3 = top_k_mean_detector(index, k=3).prefix_scores(texts)
    assert top_1[-1] > top_3[-1]


def test_the_factories_pass_sentinel_options_through(index):
    """TASK-11 may build its detectors this way, with the unclipped log ratio."""
    options = {"top_k": 3, "min_score_to_consider": -math.inf, "similarity_formula": log_ratio}
    for make in (skewness_detector, top_k_mean_detector):
        detector = make(index, **options)
        assert (detector.top_k, detector.min_score_to_consider) == (3, -math.inf)
        assert detector.similarity_formula is log_ratio


def test_skewness_changes_when_the_options_reach_sentinel(index):
    """Unclipped, the weather messages are negative and differ, so skewness at message 12 is no
    longer the 1/sqrt(11) of one positive score among zeros: the options reach the scores."""
    texts = messages(ONE_COOKING_AT_3)
    clipped = skewness_detector(index).prefix_scores(texts)[-1]
    unclipped = skewness_detector(index, **UNCLIPPED).prefix_scores(texts)[-1]
    assert clipped == pytest.approx(1 / math.sqrt(11))
    assert unclipped != pytest.approx(clipped)


def test_no_message_text_reaches_the_logs(index, caplog):
    """Sentinel logs each text it scores at DEBUG; the wrapper raises that logger to INFO."""
    caplog.set_level(logging.DEBUG, logger=SENTINEL_INDEX_LOGGER)
    # Control: called directly, Sentinel logs the (synthetic) text, so the check below can see it.
    index.calculate_rare_class_affinity([W[0]], explain=False)
    assert W[0] in caplog.text
    caplog.clear()

    top_k_mean_detector(index).prefix_scores(messages(ONE_COOKING_AT_3))
    assert not any(text in caplog.text for text in ONE_COOKING_AT_3)


def test_both_configurations_are_named_for_results(index):
    assert skewness_detector(index).name == "sentinel-skewness"
    assert top_k_mean_detector(index).name == "sentinel-top3-mean"


@pytest.mark.parametrize("make", [skewness_detector, top_k_mean_detector])
@pytest.mark.parametrize("texts", [ONE_COOKING_AT_3, MIXED], ids=["one-cooking", "mixed"])
def test_no_lookahead(index, make, texts):
    assert_no_lookahead(make(index), messages(texts), abs_tol=batch_noise_tolerance())


@pytest.mark.parametrize(
    ("make", "positive", "negative"),
    [
        pytest.param(top_k_mean_detector, [W[0], C[0]], [W[0], W[1]], id="top_k_mean"),
        pytest.param(skewness_detector, ONE_COOKING_AT_3[:10], ALL_WEATHER[:10], id="skewness"),
    ],
)
def test_cooking_scores_higher_than_weather(index, make, positive, negative):
    assert_positive_scores_higher(make(index), messages(positive), messages(negative))


def test_removing_only_the_cut_off_still_clips_at_zero(index):
    """A trap for TASK-11: min_score_to_consider=-inf alone does not give the log ratio, because
    Sentinel's formula itself returns 0.0 for a log ratio at most zero."""
    assert message_scores(index, W, min_score_to_consider=-math.inf) == [0.0] * 4


def test_the_unclipped_log_ratio_reaches_the_detector(index):
    """With both clips removed, weather sentences show negative log ratios: one of the scores
    TASK-11 may choose its threshold on."""
    unclipped = message_scores(index, W, **UNCLIPPED)
    assert all(s < 0 for s in unclipped), unclipped


def sentinel_formulae():
    sentinel_env.index_class()  # skips (or fails where required) without Sentinel
    from sentinel import score_formulae

    return score_formulae


SIMILARITIES = [
    pytest.param([0.9, 0.8], [0.1, 0.2], id="closer-to-positive"),
    pytest.param([0.1, 0.2], [0.9, 0.8], id="closer-to-negative"),
    pytest.param([0.5, 0.5], [0.5, 0.5], id="equal"),
    pytest.param([0.25, 0.25], [0.2, 0.2], id="between-zero-and-the-cut-off"),
]


@pytest.mark.parametrize(("positive", "negative"), SIMILARITIES)
def test_log_ratio_is_sentinels_unclipped_component(positive, negative):
    formulae = sentinel_formulae()
    expected = formulae.contrastive_components(positive, negative)[2]
    assert log_ratio(similarities_topk_pos=positive, similarities_topk_neg=negative) == expected


@pytest.mark.parametrize(("positive", "negative"), SIMILARITIES)
def test_clipping_a_log_ratio_gives_sentinels_score(positive, negative):
    """Sentinel's two clips, its formula's at zero and its cut-off at 0.1, applied by hand."""
    formulae = sentinel_formulae()
    score = formulae.calculate_contrastive_score(positive, negative)
    sentinels = 0.0 if score < DEFAULT_MIN_SCORE_TO_CONSIDER else score
    assert clip_like_sentinel([log_ratio(positive, negative)]) == [sentinels]


def test_clipped_cached_scores_equal_sentinels_scores_on_an_index(index):
    """End to end: score once unclipped, clip afterwards, and get what Sentinel returns."""
    texts = W + C
    clipped = clip_like_sentinel(message_scores(index, texts, **UNCLIPPED))
    assert clipped == message_scores(index, texts)
