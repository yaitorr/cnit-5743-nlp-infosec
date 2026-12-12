"""The pre-run length check of d1's states (TASK-13 A1). All conversations are synthetic.

Tokens are counted as characters here, so a state's length is known without d1's tokenizer.
"""

import json

import pytest
from fakes import make_conversation

from grooming_eval.data import Split
from grooming_eval.data.eval_subset import PREFIX_CAP, TARGETS, Group
from grooming_eval.detectors.d1 import transcript
from scripts import load_script

check = load_script("check_d1_state_lengths")

LIMIT = 100
LONG = "y" * 200  # one message over LIMIT on its own
LONG_IDS = {"tp1", "tp3", "vn7", "tn9"}
N_TEST_NEG = TARGETS[Group.TEST_NEGATIVES]
N_VAL_NEG = TARGETS[Group.VALIDATION_NEGATIVES]


def test_the_last_state_is_the_first_50_messages_whole():
    conversation = make_conversation("c", Split.TEST, [f"m{i}" for i in range(1, 81)])
    state = check.last_state(conversation, transcript)
    lines = state.splitlines()
    assert len(lines) == PREFIX_CAP
    assert lines[0].endswith(": m1")
    assert lines[-1].endswith(f": m{PREFIX_CAP}")  # nothing past the cap, nothing windowed away


@pytest.fixture(scope="module")
def checked():
    def make(prefix, n, split, label):
        return [
            make_conversation(
                f"{prefix}{i}", split, [LONG if f"{prefix}{i}" in LONG_IDS else "x"], label=label
            )
            for i in range(n)
        ]

    conversations = (
        make("tp", 5, Split.TEST, True)
        + make("tn", N_TEST_NEG, Split.TEST, False)
        + make("vn", N_VAL_NEG, Split.VALIDATION, False)
        # Validation positives are not in the order: a long one must not be reported.
        + [make_conversation("vp0", Split.VALIDATION, [LONG], label=True)]
    )
    return check.length_report(conversations, len, limit=LIMIT)


def test_over_limit_is_counted_per_group_and_its_ids_returned(checked):
    report, over = checked
    groups = report["groups"]
    assert sorted(over) == sorted(LONG_IDS)
    assert groups[Group.TEST_POSITIVES.value]["over_limit"] == 2
    assert groups[Group.TEST_NEGATIVES.value]["over_limit"] == 1
    assert groups[Group.VALIDATION_NEGATIVES.value]["over_limit"] == 1


def test_only_the_order_is_counted(checked):
    report, _ = checked
    sizes = {g: s["conversations"] for g, s in report["groups"].items()}
    assert sizes == {
        Group.TEST_POSITIVES.value: 5,
        Group.TEST_NEGATIVES.value: N_TEST_NEG,
        Group.VALIDATION_NEGATIVES.value: N_VAL_NEG,
    }


def test_statistics_describe_the_lengths(checked):
    report, _ = checked
    short = len(transcript(make_conversation("s", Split.TEST, ["x"]).messages))
    long = len(transcript(make_conversation("l", Split.TEST, [LONG]).messages))
    negatives = report["groups"][Group.TEST_NEGATIVES.value]
    assert negatives["max"] == long
    assert negatives["median"] == negatives["p90"] == negatives["p99"] == short


def test_a_group_of_one_is_summarised():
    conversations = [make_conversation("tp0", Split.TEST, ["x"], label=True)]
    conversations += [make_conversation(f"tn{i}", Split.TEST, ["x"]) for i in range(N_TEST_NEG)]
    conversations += [
        make_conversation(f"vn{i}", Split.VALIDATION, ["x"]) for i in range(N_VAL_NEG)
    ]
    report, _ = check.length_report(conversations, len, limit=LIMIT)
    one = report["groups"][Group.TEST_POSITIVES.value]
    assert one["conversations"] == 1
    assert one["max"] == one["median"] == one["p99"]


def test_the_report_holds_no_conversation_id(checked):
    report, over = checked
    assert not any(cid in json.dumps(report) for cid in over)


def test_a_state_exactly_at_the_limit_is_not_over():
    at = make_conversation("tp0", Split.TEST, ["x"], label=True)
    limit = len(transcript(at.messages))
    conversations = [at]
    conversations += [make_conversation(f"tn{i}", Split.TEST, ["x"]) for i in range(N_TEST_NEG)]
    conversations += [
        make_conversation(f"vn{i}", Split.VALIDATION, ["x"]) for i in range(N_VAL_NEG)
    ]
    report, over = check.length_report(conversations, len, limit=limit)
    assert over == []
    assert report["groups"][Group.TEST_POSITIVES.value]["over_limit"] == 0


def test_percentiles_are_in_order():
    lengths = list(range(1, 101))
    conversations = [
        make_conversation(f"tp{n}", Split.TEST, ["y" * n], label=True) for n in lengths
    ]
    conversations += [make_conversation(f"tn{i}", Split.TEST, ["x"]) for i in range(N_TEST_NEG)]
    conversations += [
        make_conversation(f"vn{i}", Split.VALIDATION, ["x"]) for i in range(N_VAL_NEG)
    ]
    report, _ = check.length_report(
        conversations, lambda s: len(s) - len("Speaker 1: "), limit=1_000
    )
    positives = report["groups"][Group.TEST_POSITIVES.value]
    assert (positives["median"], positives["p90"], positives["p99"], positives["max"]) == (
        50,
        90,
        99,
        100,
    )
