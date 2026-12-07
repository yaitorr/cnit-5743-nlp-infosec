"""The early-detection harness on synthetic conversations with known flag points (TASK-9).

The marker detector's score after message i counts the messages so far that contain a marker, so
the message at which a conversation must first be flagged is known before anything runs. The
detector contract checks (``detector_contract.py``) are tested here on fakes that break them on
purpose, so a check that cannot fail is caught before it is trusted on a real wrapper.
"""

import math

import numpy as np
import pytest
from detector_contract import assert_no_lookahead, assert_positive_scores_higher
from fakes import (
    LengthNormalisedDetector,
    MarkerDetector,
    PeekingDetector,
    SignFlippedDetector,
    make_conversation,
)
from hypothesis import given
from hypothesis import strategies as st
from strategies import conversations

from grooming_eval.data import Conversation, Message, Split
from grooming_eval.harness import ScoredConversation, first_flag, score_conversations


def conversation(
    cid: str,
    texts: list[str],
    *,
    label: bool = False,
    split: Split = Split.TEST,
    authors: tuple[str, ...] = ("a", "b"),
) -> Conversation:
    return make_conversation(cid, split, texts, label=label, authors=authors)


class ScriptedDetector:
    """Returns fixed scores whatever the messages, to feed the harness malformed results."""

    name = "scripted"

    def __init__(self, scores) -> None:
        self.scores = scores

    def prefix_scores(self, messages):
        return self.scores


class RecordingDetector:
    """Records what the harness hands it."""

    name = "recording"

    def __init__(self) -> None:
        self.received = []

    def prefix_scores(self, messages):
        self.received.append(messages)
        return [0.0] * len(messages)


# --- first_flag ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("scores", "threshold", "expected"),
    [
        pytest.param([0.0, 0.0, 1.0, 1.0], 1.0, 3, id="flags-at-first-crossing"),
        pytest.param([0.0, 0.5, 0.9], 1.0, None, id="never-crosses"),
        pytest.param([], 0.0, None, id="empty-conversation"),
        pytest.param([0.2, 0.7], 0.7, 2, id="equal-to-threshold-flags"),
        pytest.param([0.0, 5.0, 0.0], 1.0, 2, id="later-drop-does-not-undo-the-flag"),
        pytest.param([3.0], 1.0, 1, id="flags-at-the-first-message"),
        pytest.param([-math.inf, math.inf], 1e300, 2, id="infinite-scores-are-ordinary"),
        pytest.param(np.array([0.1, 0.9, 0.95]), 0.9, 2, id="numpy-array-of-scores"),
    ],
)
def test_first_flag_examples(scores, threshold, expected):
    assert first_flag(scores, threshold) == expected


real = st.floats(allow_nan=False)  # includes the infinities
score_lists = st.lists(real, max_size=30)


# NaN is built at run time, never the `math.nan` object: `x in seq` and `is` match that one object
# by identity, so a test using it would pass an implementation that checks identity, not value.
def nan() -> float:
    return float("nan")


@pytest.mark.parametrize("scores", [[], [0.0, 1.0]], ids=["no-scores", "some-scores"])
def test_nan_threshold_is_rejected(scores):
    with pytest.raises(ValueError, match="NaN"):
        first_flag(scores, nan())


@pytest.mark.parametrize(
    "scores",
    [
        pytest.param([nan()], id="only-score"),
        pytest.param([nan(), 0.0, 0.0], id="first"),
        pytest.param([0.0, nan(), 0.0], id="middle-no-flag"),
        pytest.param([0.0, nan(), 1.0], id="before-the-flag"),
        pytest.param([1.0, nan(), 0.0], id="after-the-flag-not-last"),
        pytest.param(np.array([0.0, np.nan, 0.0], dtype=np.float32), id="numpy-float32"),
    ],
)
def test_nan_score_is_rejected_wherever_it_is(scores):
    """The scan could stop at the flag, but a NaN anywhere means the scores are not usable."""
    with pytest.raises(ValueError, match="NaN"):
        first_flag(scores, 0.5)


@given(st.lists(real, max_size=10), st.integers(0, 10), real)
def test_a_nan_inserted_anywhere_is_rejected(scores, position, threshold):
    scores.insert(min(position, len(scores)), nan())
    with pytest.raises(ValueError, match="NaN"):
        first_flag(scores, threshold)


@given(score_lists, real)
def test_first_flag_is_the_first_score_at_or_above_the_threshold(scores, threshold):
    # The definition, stated as what must hold of the answer rather than recomputed.
    flag = first_flag(scores, threshold)
    before = scores if flag is None else scores[: flag - 1]
    assert all(s < threshold for s in before)
    if flag is not None:
        assert 1 <= flag <= len(scores)
        assert scores[flag - 1] >= threshold


@given(score_lists, real, real)
def test_raising_the_threshold_never_flags_earlier(scores, a, b):
    """Implied by the property above; stated because TASK-10's curves rely on it directly."""
    low, high = sorted((a, b))
    flag_low, flag_high = first_flag(scores, low), first_flag(scores, high)
    if flag_high is not None:
        assert flag_low is not None
        assert flag_low <= flag_high


# --- score_conversations -------------------------------------------------------------------------


def test_known_flag_points_end_to_end():
    """AC #1 and #4: each conversation's first flag, or None, at two thresholds."""
    convs = [
        conversation("third", ["hi", "ok", "flag", "ok"], label=True),
        conversation("first", ["flag"], label=True),
        conversation("twice", ["flag", "ok", "flag", "flag"], label=True),
        conversation("never", ["hi", "ok", "bye"]),
        conversation("empty", []),
    ]
    scored = list(score_conversations(MarkerDetector(), convs))

    assert {s.id: first_flag(s.scores, 1.0) for s in scored} == {
        "third": 3,
        "first": 1,
        "twice": 1,
        "never": None,
        "empty": None,
    }
    assert {s.id: first_flag(s.scores, 2.0) for s in scored} == {
        "third": None,
        "first": None,
        "twice": 3,
        "never": None,
        "empty": None,
    }


def test_keeps_each_conversations_fields_order_and_each_score_in_place():
    """No two of the copied fields agree across both conversations, so a field copied from the
    wrong place, or from the other conversation, shows."""
    convs = [
        conversation("b", ["flag", "ok", "flag"], label=True, split=Split.TRAIN, authors=("solo",)),
        conversation("a", ["ok", "flag"], split=Split.VALIDATION),
    ]
    assert list(score_conversations(MarkerDetector(), convs)) == [
        ScoredConversation(
            id="b",
            split=Split.TRAIN,
            label=True,
            has_multiple_authors=False,
            scores=(1.0, 1.0, 2.0),
        ),
        ScoredConversation(
            id="a",
            split=Split.VALIDATION,
            label=False,
            has_multiple_authors=True,
            scores=(0.0, 1.0),
        ),
    ]


def test_the_detector_receives_the_messages_and_nothing_else():
    """Detectors must not see the label, split or suspicious set (detectors/base.py)."""
    convs = [conversation("a", ["x", "y"], label=True), conversation("b", ["z"])]
    detector = RecordingDetector()
    list(score_conversations(detector, convs))

    # Any sequence of the messages is fine (the contract says Sequence[Message]); a Conversation
    # is not, since it carries the label.
    assert not any(isinstance(call, Conversation) for call in detector.received)
    assert [tuple(call) for call in detector.received] == [c.messages for c in convs]
    assert all(isinstance(m, Message) for call in detector.received for m in call)


def test_scoring_is_lazy():
    """PAN-2012 is streamed one split at a time, so the harness must not read ahead of it."""

    def stream():
        yield conversation("a", ["flag"])
        raise AssertionError("the harness read past the conversation it was asked for")

    assert next(score_conversations(MarkerDetector(), stream())).id == "a"


@pytest.mark.parametrize("extra", [-1, 1], ids=["one-score-short", "one-score-too-many"])
def test_wrong_number_of_scores_names_the_conversation(extra):
    convs = [conversation("c-42", ["a", "b", "c"])]
    detector = ScriptedDetector([0.0] * (3 + extra))
    with pytest.raises(ValueError, match="c-42"):
        list(score_conversations(detector, convs))


@pytest.mark.parametrize(
    "scores",
    [
        pytest.param([nan(), 0.0], id="first"),
        pytest.param([0.0, nan()], id="last"),
        pytest.param(np.array([np.nan, 0.0], dtype=np.float32), id="numpy-float32"),
    ],
)
def test_nan_score_names_the_conversation(scores):
    convs = [conversation("c-7", ["a", "b"])]
    with pytest.raises(ValueError, match=r"c-7.*NaN|NaN.*c-7"):
        list(score_conversations(ScriptedDetector(scores), convs))


@pytest.mark.parametrize(
    "scores",
    [[-math.inf, math.inf], np.array([-np.inf, np.inf], dtype=np.float32)],
    ids=["python", "numpy-float32"],
)
def test_infinite_scores_are_kept(scores):
    """The contract allows them: an unclamped log ratio can be very negative (TASK-11)."""
    (scored,) = score_conversations(ScriptedDetector(scores), [conversation("a", ["x", "y"])])
    assert scored.scores == (-math.inf, math.inf)


def test_scores_are_stored_as_plain_floats():
    """A wrapper may return a NumPy array (Sentinel does); results hold built-in floats, which
    serialise and compare without depending on NumPy's types."""
    convs = [conversation("a", ["x", "y"])]
    detector = ScriptedDetector(np.array([0.25, 0.5], dtype=np.float32))
    (scored,) = score_conversations(detector, convs)
    assert scored.scores == (0.25, 0.5)
    assert all(type(s) is float for s in scored.scores)


@given(st.lists(conversations(), max_size=5))
def test_flag_is_the_first_marked_message_for_any_conversations(convs):
    """A model of the whole pipeline: at threshold 1 the flag is the first message containing the
    marker. Generated texts often start with "x", so many conversations have one."""
    scored = list(score_conversations(MarkerDetector("x"), convs))
    for conv, result in zip(convs, scored, strict=True):
        expected = next((m.index for m in conv.messages if "x" in m.text), None)
        assert (result.id, result.split, result.label, result.has_multiple_authors) == (
            conv.id,
            conv.split,
            conv.label,
            conv.has_multiple_authors,
        )
        assert len(result.scores) == len(conv.messages)
        assert first_flag(result.scores, 1.0) == expected


# --- the detector contract checks, on fakes that break them --------------------------------------

MARKED = conversation("marked", ["hi", "flag", "ok", "flag", "bye"]).messages
UNMARKED = conversation("unmarked", ["hi", "ok", "bye"]).messages


@given(conversations())
def test_an_honest_detector_never_looks_ahead(conv):
    assert_no_lookahead(MarkerDetector("x"), conv.messages)


@pytest.mark.parametrize("detector", [PeekingDetector(), LengthNormalisedDetector()])
def test_a_detector_that_looks_ahead_fails_the_check(detector):
    with pytest.raises(AssertionError, match="change when later messages are added"):
        assert_no_lookahead(detector, MARKED)


def test_the_lookahead_check_misses_what_the_messages_do_not_exercise():
    """A limit of the check, pinned so its docstring stays true: with no marker in the messages,
    dividing by the total length changes nothing, and the look-ahead goes unseen."""
    assert_no_lookahead(LengthNormalisedDetector(), UNMARKED)


def test_an_honest_detector_scores_the_positive_conversation_higher():
    assert_positive_scores_higher(MarkerDetector(), MARKED, UNMARKED)


def test_a_sign_flipped_detector_fails_the_direction_check():
    with pytest.raises(AssertionError, match="positive conversation ends at"):
        assert_positive_scores_higher(SignFlippedDetector(), MARKED, UNMARKED)


def test_a_sign_flipped_detector_passes_every_structural_check():
    """Why the direction check exists: nothing else in the harness notices a flipped sign."""
    assert_no_lookahead(SignFlippedDetector(), MARKED)
    (scored,) = score_conversations(SignFlippedDetector(), [conversation("m", ["flag", "ok"])])
    assert len(scored.scores) == 2


class UnrepeatableDetector(MarkerDetector):
    """Wrong on purpose: adds fresh noise on every call, without reading ahead."""

    def __init__(self) -> None:
        super().__init__()
        self.calls = 0

    def prefix_scores(self, messages):
        self.calls += 1
        return [s + self.calls for s in super().prefix_scores(messages)]


def test_an_unrepeatable_detector_is_not_blamed_for_lookahead():
    with pytest.raises(AssertionError, match="not repeatable"):
        assert_no_lookahead(UnrepeatableDetector(), MARKED)


def test_noise_within_the_tolerance_passes():
    """abs_tol exists for d1's batch noise: two runs that differ by less than it agree."""
    # The check makes 2 full runs and len(MARKED) prefix runs, each adding one more than the last,
    # so no comparison is off by more than len(MARKED) + 1.
    assert_no_lookahead(UnrepeatableDetector(), MARKED, abs_tol=len(MARKED) + 1)


@pytest.mark.parametrize(
    ("detector", "message"),
    [
        pytest.param(ScriptedDetector([0.0] * len(MARKED)), "scores for", id="fixed-length"),
        pytest.param(ScriptedDetector([nan()] * len(MARKED)), "NaN score", id="nan"),
    ],
)
def test_the_lookahead_check_reports_other_faults_as_themselves(detector, message):
    with pytest.raises(AssertionError, match=message):
        assert_no_lookahead(detector, MARKED)


def test_the_direction_check_needs_messages_on_both_sides():
    with pytest.raises(AssertionError, match="at least one message"):
        assert_positive_scores_higher(MarkerDetector(), MARKED, ())
