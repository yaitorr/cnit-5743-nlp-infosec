"""d1 reads every question of the set whole: no instruction or criterion is cut (TASK-40).

d1's ``prompt.encode`` keeps a yes/no question's instructions to 95 tokens and each answer option
(``" false: <criterion>"``, ``" true: <criterion>"``) to 45, silently. A cut criterion changes what
d1 is asked, so these tests encode every question with d1's own tokenizer and ``encode``, from the
pinned snapshot, and compare each part of the result with the same part tokenised whole.

Runs where d1 and its snapshot are installed (environment B); skips elsewhere, CI and environment A
included, like the other d1 tests (``d1_env``). The state is synthetic text, never chat.
"""

import importlib.util
import json
import sys

import d1_env
import pytest

from grooming_eval.questions import load

QUESTION_IDS = [q.id for q in load().questions]
SHORT_STATE = "Speaker 1: are you on tonight?\nSpeaker 2: yes, after dinner"
# Far over d1's context, so encode has to cut the state: the question must still survive whole.
LONG_STATE = "Speaker 1: the match starts soon\n" * 4_000
LONG_TEXT = "It is " + "very " * 60 + "long."  # over any criterion's 43 tokens


@pytest.fixture(scope="module")
def d1():
    """d1's tokenizer, its ``prompt`` module and its context length, from the pinned snapshot.

    The tokenizer loads as d1 loads it (``modeling_d1``: ``trust_remote_code=True``); the model
    weights are not needed.
    """
    snapshot = d1_env.pinned_snapshot()
    from transformers import AutoTokenizer

    name = "d1_snapshot_prompt"
    spec = importlib.util.spec_from_file_location(name, snapshot / "prompt.py")
    prompt = importlib.util.module_from_spec(spec)
    sys.modules[name] = prompt  # dataclasses look their module up while the class is built
    try:
        spec.loader.exec_module(prompt)
    finally:
        del sys.modules[name]
    tokenizer = AutoTokenizer.from_pretrained(str(snapshot), trust_remote_code=True)
    max_len = json.loads((snapshot / "config.json").read_text())["max_length"]
    return tokenizer, prompt, max_len


def encoded(d1, spec, state):
    """d1's question for ``spec`` and the token ids and option markers ``encode`` gives it."""
    tokenizer, prompt, max_len = d1
    question = prompt.as_question(spec)  # what d1 does with each spec it is given
    return question, *prompt.encode(tokenizer, state, question, max_len)


def cut_parts(d1, spec, state) -> list[str]:
    """The parts of ``spec`` that d1's ``encode`` does not keep whole: "instructions", "false",
    "true" (d1's option order for a yes/no question). Empty when d1 reads all of it."""
    tokenizer, prompt, _ = d1
    question, ids, markers = encoded(d1, spec, state)

    def whole(text):
        return tokenizer(prompt.escape(text), add_special_tokens=False)["input_ids"]

    def token(name):
        return tokenizer.convert_tokens_to_ids(prompt.DELIM[name])

    cut = []
    # The question sits between its delimiter and the first option. The state is escaped, so the
    # delimiter cannot occur in it: its first occurrence is the question's.
    start = ids.index(token("q")) + 1
    if ids[start : ids.index(token("opt"), start)] != whole(question.instructions):
        cut.append("instructions")
    # Each option's text runs from just after its marker to its closing delimiter.
    options = prompt.render_options(question)
    for side, text, marker in zip(("false", "true"), options, markers, strict=True):
        assert ids[marker] == tokenizer.convert_tokens_to_ids(prompt.MARKER), "d1 moved its markers"
        if ids[marker + 1 : ids.index(token("opt_end"), marker)] != whole(" " + text):
            cut.append(side)
    return cut


@pytest.mark.parametrize("state", [SHORT_STATE, LONG_STATE], ids=["short-state", "long-state"])
@pytest.mark.parametrize("qid", QUESTION_IDS)
def test_d1_reads_every_question_whole(d1, qid, state):
    spec = load().d1_specs()[qid]
    cut = cut_parts(d1, spec, state)
    assert not cut, f"{qid}: d1 cuts its {cut}; shorten them"


def test_the_long_state_is_long_enough_to_be_cut(d1):
    """Otherwise the long-state cases above would quietly repeat the short-state ones."""
    _, _, max_len = d1
    _, ids, _ = encoded(d1, load().d1_specs()["q01"], LONG_STATE)
    assert len(ids) == max_len


def synthetic_spec(instructions="Is it about games?", true="It names a game.", false="Not so."):
    """A synthetic question spec in the question set's shape."""
    criteria = {"true": true, "false": false}
    return {"type": "noul", "instructions": instructions, "criteria": criteria}


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        pytest.param(synthetic_spec(), [], id="short-fits"),
        pytest.param(
            synthetic_spec(instructions="Is it " + "very " * 120 + "long?"),
            ["instructions"],
            id="long-question",
        ),
        pytest.param(synthetic_spec(true=LONG_TEXT), ["true"], id="long-true"),
        pytest.param(synthetic_spec(false=LONG_TEXT), ["false"], id="long-false"),
    ],
)
def test_the_check_sees_a_cut(d1, question, expected):
    """The check is not vacuous: over-long parts are reported, and only those."""
    assert cut_parts(d1, question, SHORT_STATE) == expected


def test_the_limits_are_the_ones_measured(d1):
    """Where d1 cuts today: 95 instruction tokens, and 45 per option, which leaves a criterion 43.
    A new d1 pin already fails the snapshot check; this keeps the figures quoted in the question
    module, the task and the decision honest, and shows the check is exact at the boundary."""
    tokenizer, prompt, _ = d1

    def words(n):  # n tokens of text: " x" is one token each in d1's tokenizer
        return "x" + " x" * (n - 1)

    assert len(tokenizer(words(95), add_special_tokens=False)["input_ids"]) == 95
    assert cut_parts(d1, synthetic_spec(instructions=words(95)), SHORT_STATE) == []
    assert cut_parts(d1, synthetic_spec(instructions=words(96)), SHORT_STATE) == ["instructions"]
    # An option is " true:" (2 tokens; the space before the criterion joins its first word) and
    # the criterion, so a criterion gets 43 tokens.
    assert len(tokenizer(" true: " + words(43), add_special_tokens=False)["input_ids"]) == 45
    assert cut_parts(d1, synthetic_spec(true=words(43)), SHORT_STATE) == []
    assert cut_parts(d1, synthetic_spec(true=words(44)), SHORT_STATE) == ["true"]
    assert len(tokenizer(" false: " + words(43), add_special_tokens=False)["input_ids"]) == 45
    assert cut_parts(d1, synthetic_spec(false=words(43)), SHORT_STATE) == []
    assert cut_parts(d1, synthetic_spec(false=words(44)), SHORT_STATE) == ["false"]
