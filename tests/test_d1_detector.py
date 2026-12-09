"""The d1 detector (TASK-9): questions asked over every prefix, answers combined into one score.

Two parts. The first runs everywhere, CI included: a stub model stands in for d1, so it checks only
the wrapper's own wiring (one request per prefix, the rendered states, batching, the combine rule),
not d1. The second runs where d1 and its pinned snapshot are installed (environment B), on CPU
float32, the reference configuration (decision 20), with neutral synthetic text.

The question set and the alert rule belong to TASK-12 and TASK-13, so the real-model tests use one
neutral question, "Is this conversation about cooking?", and take its P(yes) as the score. The flag
points below were measured on 2026-12-05 before the tests were written, and are recorded as
measured, not derived: d1's answer is a judgement of the whole state, with no formula to predict
it from.
"""

import d1_env
import pytest
from detector_contract import assert_no_lookahead, assert_positive_scores_higher
from fakes import make_messages as messages

from grooming_eval.detectors.d1 import (
    CONTEXT_POSITIONS,
    QUESTION_ROOM,
    D1Detector,
    StateTooLong,
    transcript,
)
from grooming_eval.harness import first_flag
from grooming_eval.synthetic_topics import HELD_OUT_COOKING, HELD_OUT_WEATHER

# --- The wrapper's own wiring, with a stub model (runs everywhere) -------------------------------


class StubModel:
    """Answers like ``system_one_batch``: each question's P(yes) is how often "flag" occurs.
    Its tokenizer, used by the length check, counts whitespace-separated words; ``usage`` reports
    that count per question, as d1 reports what it read."""

    def __init__(self):
        self.batches = []

    @staticmethod
    def tokenizer(text, add_special_tokens=True):
        return {"input_ids": text.split()}

    def system_one_batch(self, requests):
        self.batches.append(list(requests))
        results = []
        for state, questions in requests:
            answers = {name: {"type": "noul", "noul": state.count("flag")} for name in questions}
            usage = {"input_tokens": len(str(state).split()) * len(questions), "output_tokens": 0}
            results.append({"answers": answers, "usage": usage})
        return results


QUESTIONS = {"q": {"type": "noul", "instructions": "Is there a flag?"}}


def stub_detector(model=None, **options):
    settings = {
        "questions": QUESTIONS,
        "combine": lambda answers: answers["q"]["noul"],
        "render": lambda prefix: " ".join(m.text for m in prefix),
        "name": "stub",
    } | options
    return D1Detector(model or StubModel(), **settings)


def test_one_request_per_prefix_with_its_state_and_the_questions():
    detector = stub_detector()
    detector.prefix_scores(messages(["a", "flag", "b"]))
    assert detector.model.batches == [
        [("a", QUESTIONS), ("a flag", QUESTIONS), ("a flag b", QUESTIONS)]
    ]


def test_prefixes_are_sent_in_batches_of_batch_size_in_order():
    """Distinct scores within each batch, so an answer given to the wrong prefix shows."""
    detector = stub_detector(batch_size=2)
    scores = detector.prefix_scores(messages(["flag", "flag", "x", "flag", "flag"]))
    assert [len(batch) for batch in detector.model.batches] == [2, 2, 1]
    assert scores == [1.0, 2.0, 2.0, 3.0, 4.0]
    assert all(type(s) is float for s in scores)


def test_prefix_answers_are_d1s_answers_for_every_prefix_before_combining():
    """Each prefix's answer differs from its neighbours', so an answer given to the wrong prefix,
    or a state that reads ahead, shows."""
    detector = stub_detector(questions={"one": {}, "two": {}})
    answers = detector.prefix_answers(messages(["x", "flag", "flag"]))
    assert answers == [
        {name: {"type": "noul", "noul": count} for name in ("one", "two")} for count in (0, 1, 2)
    ]


def test_prefix_scores_are_the_combined_prefix_answers():
    """What a run saves (prefix_answers) is enough to recompute prefix_scores without d1."""
    detector = stub_detector()
    texts = messages(["flag", "x", "flag"])
    saved = detector.prefix_answers(texts)
    assert detector.prefix_scores(texts) == [float(detector.combine(a)) for a in saved]
    assert [float(detector.combine(a)) for a in saved] == [1.0, 1.0, 2.0]


def test_the_combine_rule_turns_answers_into_the_score():
    detector = stub_detector(
        questions={"one": {}, "two": {}},
        combine=lambda answers: answers["one"]["noul"] + 10 * answers["two"]["noul"],
    )
    assert detector.prefix_scores(messages(["flag"])) == [11.0]


def test_an_empty_conversation_is_not_sent_to_d1():
    detector = stub_detector()
    assert detector.prefix_scores(()) == []
    assert detector.model.batches == []


@pytest.mark.parametrize(
    ("options", "match"),
    [({"questions": {}}, "at least one question"), ({"batch_size": 0}, "batch_size")],
)
def test_settings_that_cannot_work_are_refused(options, match):
    with pytest.raises(ValueError, match=match):
        stub_detector(**options)


def test_the_stub_backed_wrapper_does_not_look_ahead():
    assert_no_lookahead(stub_detector(batch_size=2), messages(["flag", "x", "flag", "flag", "y"]))


def test_a_window_keeps_only_the_last_messages_of_each_state():
    detector = stub_detector(window=2)
    detector.prefix_scores(messages(["a", "b", "c", "d"]))
    states = [state for batch in detector.model.batches for state, _ in batch]
    assert states == ["a", "a b", "b c", "c d"]


def test_a_windowed_wrapper_does_not_look_ahead():
    assert_no_lookahead(stub_detector(window=2), messages(["flag", "x", "flag", "y", "z"]))


def test_a_window_below_one_message_is_refused():
    with pytest.raises(ValueError, match="window"):
        stub_detector(window=0)


def test_a_state_over_the_token_limit_fails_before_any_model_call():
    """d1 would cut the newest messages of a too-long state silently; the wrapper refuses first.
    The error names the position and the count, never the text. Batches of 2 put the long state
    in the second batch, so checking batch by batch would already have called the model."""
    detector = stub_detector(max_state_tokens=3, batch_size=2)
    with pytest.raises(ValueError, match=r"after message 4 is 4 tokens, over max_state_tokens=3"):
        detector.prefix_scores(messages(["zq-one", "two", "three", "four", "five"]))
    assert detector.model.batches == []


def test_a_window_keeps_long_conversations_under_the_token_limit():
    detector = stub_detector(max_state_tokens=3, window=3)
    assert len(detector.prefix_scores(messages(["w"] * 50))) == 50


def test_the_length_check_counts_json_states_as_d1_serialises_them():
    detector = stub_detector(render=lambda prefix: [m.text for m in prefix], max_state_tokens=2)
    # ["a", "b"] serialises to '["a", "b"]': two whitespace-separated words, so within the limit
    detector.prefix_scores(messages(["a", "b"]))
    with pytest.raises(ValueError, match="after message 3 is 3 tokens"):
        detector.prefix_scores(messages(["a", "b", "c"]))


class NoTokenizerModel(StubModel):
    @staticmethod
    def tokenizer(text, add_special_tokens=True):
        raise AssertionError("the length check ran")


def test_the_length_check_can_be_turned_off():
    detector = stub_detector(model=NoTokenizerModel(), max_state_tokens=None)
    assert detector.prefix_scores(messages(["a", "b"])) == [0.0, 0.0]
    assert [r.state_tokens for r in detector.prefix_results(messages(["a", "b"]))] == [None, None]


def test_prefix_results_pair_each_states_counts_with_its_answers_across_batches():
    """decision-109: state_tokens is the guard's count, input_tokens d1's usage, per prefix."""
    detector = stub_detector(batch_size=2)
    texts = ["a flag", "b", "c d flag", "e"]
    results = detector.prefix_results(messages(texts))
    states = [" ".join(texts[:n]) for n in range(1, len(texts) + 1)]
    assert [r.answers for r in results] == detector.prefix_answers(messages(texts))
    assert [r.state_tokens for r in results] == [detector.state_tokens(s) for s in states]
    assert [r.input_tokens for r in results] == [len(s.split()) * len(QUESTIONS) for s in states]


def test_a_state_too_long_is_a_typed_error_with_counts_and_no_text():
    detector = stub_detector(max_state_tokens=3)
    with pytest.raises(StateTooLong) as caught:
        detector.prefix_results(messages(["zq-one", "two", "three", "four"]))
    error = caught.value
    assert (error.position, error.tokens, error.limit) == (4, 4, 3)
    assert isinstance(error, ValueError)  # callers that caught ValueError still do
    assert "zq-one" not in str(error)


def test_transcript_numbers_speakers_by_first_appearance_and_hides_author_ids():
    convo = messages(["hello", "hi", "how are you", "fine"], authors=("u-9", "u-1", "u-9"))
    assert transcript(convo) == (
        "Speaker 1: hello\nSpeaker 2: hi\nSpeaker 1: how are you\nSpeaker 1: fine"
    )
    assert "u-9" not in transcript(convo)


# --- Real d1 on synthetic topics (environment B, CPU float32) ------------------------------------

W = HELD_OUT_WEATHER  # the same sentences as the Sentinel tests
C = HELD_OUT_COOKING
COOKING_CONVERSATION = {"type": "noul", "instructions": "Is this conversation about cooking?"}
THRESHOLD = 0.5
# Batched and single-call answers differ by at most 7e-6 on CPU float32 (docs/d1-environment.md);
# the smoke test allows 1e-4 for the same comparison, and so does the look-ahead check here.
BATCH_NOISE = 1e-4


@pytest.fixture(scope="module")
def model():
    snapshot = d1_env.pinned_snapshot()
    import torch
    from transformers import AutoModel

    with d1_env.refuse_network():
        loaded = AutoModel.from_pretrained(
            str(snapshot), trust_remote_code=True, dtype=torch.float32
        )
    return loaded.to("cpu").eval()


@pytest.fixture
def make_detector(model):
    """A d1 detector with the cooking question, built and used with the network refused (the
    tokenizer loads on first use)."""

    def make(model=model, **overrides):
        settings = {
            "questions": {"cooking": COOKING_CONVERSATION},
            "combine": lambda answers: answers["cooking"]["noul"],
            "render": transcript,
            "name": "d1-cooking",
        }
        return D1Detector(model, **(settings | overrides))

    with d1_env.refuse_network():
        yield make


@pytest.fixture
def detector(make_detector):
    """Batches of 4, so a 6-message conversation spans two batches and batch noise is exercised."""
    return make_detector(batch_size=4)


@pytest.mark.parametrize(
    ("texts", "flag"),
    [
        # measured 2026-12-05: 0.006 0.002 | 0.988 0.967
        pytest.param([W[0], C[0], C[1], C[2]], 3, id="one-weather-then-cooking"),
        # measured 2026-12-05: 0.006 0.007 0.006 | 0.996 0.988 0.985
        pytest.param([W[0], W[1], C[0], C[1], C[2], C[3]], 4, id="two-weather-then-cooking"),
        # measured 2026-12-05: 0.006 0.007 0.003 0.004
        pytest.param(list(W), None, id="weather-only"),
    ],
)
def test_flags_where_cooking_catches_up_with_weather(detector, texts, flag):
    """d1 flips once cooking lines are at least as many as weather lines, with a wide margin:
    every score before the flag is below 0.1 and every score from it on above 0.9."""
    scores = detector.prefix_scores(messages(texts))
    assert first_flag(scores, THRESHOLD) == flag
    cut = len(scores) if flag is None else flag - 1
    assert max(scores[:cut], default=0.0) < 0.1
    assert min(scores[cut:], default=1.0) > 0.9


def test_one_cooking_line_among_weather_does_not_flag(detector):
    """A measured property, pinned for TASK-12 and TASK-13 rather than required: the answer is a
    judgement of the whole conversation, so one on-topic message is diluted by the rest (0.006 at
    the cooking line, measured 2026-12-05). A single grooming message in a long benign chat may be
    diluted the same way; the questions and the alert rule have to be designed with that in mind."""
    scores = detector.prefix_scores(messages([W[0], W[1], C[0], W[2], W[3]]))
    assert max(scores) < 0.1


@pytest.mark.parametrize(
    "texts",
    [[C[1], W[0], W[1], C[2], W[2], W[3]], [W[0], W[1], C[0], C[1], C[2], C[3]]],
    ids=["cooking-first", "cooking-later"],
)
def test_no_lookahead(detector, texts):
    assert_no_lookahead(detector, messages(texts), abs_tol=BATCH_NOISE)


class CallCounter:
    """Wraps a model's ``system_one_batch`` and counts the calls."""

    def __init__(self, model):
        self.model, self.calls = model, 0

    def __getattr__(self, name):
        return getattr(self.model, name)

    def system_one_batch(self, requests):
        self.calls += 1
        return self.model.system_one_batch(requests)


def test_the_length_check_uses_d1s_tokenizer_before_any_model_call(make_detector, model):
    """With d1's real tokenizer and one prefix per batch, a state over a (deliberately tiny) limit
    is refused before the first call. Counts measured 2026-12-05: 19 tokens for the first
    transcript line, 35 for the first two."""
    counted = CallCounter(model)
    detector = make_detector(model=counted, max_state_tokens=20, batch_size=1)
    with pytest.raises(ValueError, match="after message 2 is 35 tokens, over max_state_tokens=20"):
        detector.prefix_scores(messages(list(W)))
    assert counted.calls == 0


def test_the_state_count_is_what_d1_reads_less_a_fixed_question(make_detector, model):
    """d1 reports the positions it read; less the wrapper's count of the state, what is left is
    the question and the delimiters, the same for every state length (32 for this question,
    measured 2026-12-05) and inside the room the default limit keeps for questions."""
    detector = make_detector()
    states = [transcript(messages(list(W[:n]))) for n in (1, 2, 4)]
    results = model.system_one_batch([(state, detector.questions) for state in states])
    overheads = {
        r["usage"]["input_tokens"] - detector.state_tokens(state)
        for r, state in zip(results, states, strict=True)
    }
    assert len(overheads) == 1, overheads
    assert 0 < overheads.pop() < QUESTION_ROOM


def test_the_context_size_is_d1s_own(model):
    """The length check's limit is written out in the wrapper; it must match the pinned model."""
    assert model.config.max_length == CONTEXT_POSITIONS


def test_cooking_scores_higher_than_weather(detector):
    assert_positive_scores_higher(detector, messages([C[0], C[1]]), messages([W[0], W[1]]))
