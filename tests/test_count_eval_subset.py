"""The committed counts of the evaluation subset (TASK-35). All conversations are synthetic."""

import json
import re

import pytest
from fakes import make_conversation

from grooming_eval.data import Conversation, Message, Split
from grooming_eval.data.eval_subset import FLOOR, SUBSET_VERSION, Group
from scripts import load_script

counts = load_script("count_eval_subset")

P, TN, VN = Group.TEST_POSITIVES, Group.TEST_NEGATIVES, Group.VALIDATION_NEGATIVES


def conversation(cid, authors):
    """One message per entry of ``authors``, by that author."""
    messages = tuple(
        Message(index=i, line=i, author=a, text="x") for i, a in enumerate(authors, start=1)
    )
    return Conversation(id=cid, split=Split.TEST, messages=messages, label=False)


def test_prefixes_under_the_cap_count_at_most_50_per_conversation():
    conversations = [conversation(f"c{n}", ["a"] * n) for n in (3, 50, 51, 120)]
    assert counts.tally(conversations) == {
        "conversations": 4,
        "messages": 3 + 50 + 51 + 120,
        "prefixes_under_cap": 3 + 50 + 50 + 50,
        "conversations_over_cap": 2,
    }


def test_the_flagged_slice_is_judged_on_the_whole_conversation():
    late_second_author = conversation("late", ["a"] * 50 + ["b", "a"] * 5)
    two_authors = conversation("both", ["a", "b"] * 30)
    too_short = conversation("short", ["a", "b"] * 2)
    one_author = conversation("alone", ["a"] * 60)
    result = counts.by_slice([late_second_author, two_authors, too_short, one_author])
    assert result["full"]["conversations"] == 4
    assert result["flagged"]["conversations"] == 2
    # Only the conversation whose second author speaks after message 50 would leave the slice if
    # it were judged on the capped prefix.
    assert result["flagged_with_one_author_under_cap"] == 1


def test_the_floor_point_is_where_the_last_negative_group_reaches_the_floor(monkeypatch):
    monkeypatch.setattr(counts, "FLOOR", 2)
    order = [(P, "p1"), (TN, "t1"), (VN, "v1"), (TN, "t2"), (P, "p2"), (VN, "v2"), (TN, "t3")]
    assert counts.floor_length(order) == 6


def test_an_order_that_never_reaches_the_floor_is_refused(monkeypatch):
    monkeypatch.setattr(counts, "FLOOR", 2)
    with pytest.raises(ValueError, match="floor"):
        counts.floor_length([(P, "p1"), (TN, "t1"), (TN, "t2"), (VN, "v1")])


@pytest.fixture(scope="module")
def result():
    def make(prefix, n, split, label):
        return [make_conversation(f"{prefix}{i}", split, ["x"], label=label) for i in range(n)]

    return counts.subset_counts(
        make("tp", 5, Split.TEST, True)
        + make("tn", 7_400, Split.TEST, False)
        + make("vn", 7_350, Split.VALIDATION, False)
        + make("vp", 3, Split.VALIDATION, True)
    )


def test_population_target_and_floor_are_counted_per_group(result):
    full = {g: {point: result["groups"][g.value][point]["full"]["conversations"]
                for point in ("population", "target", "floor")} for g in Group}  # fmt: skip
    # Positives advance with the negatives: when both negative groups reach half their target,
    # positives 1 to 3 of 5 (shares 0, 1/5 and 2/5) are done, and the 4th (3/5) is not.
    assert full[P] == {"population": 5, "target": 5, "floor": 3}
    assert full[TN] == {"population": 7_400, "target": 7_300, "floor": FLOOR}
    assert full[VN] == {"population": 7_350, "target": 7_300, "floor": FLOOR}  # no positives
    assert result["order_length"] == {
        "target": 5 + 7_300 + 7_300,
        "floor": sum(full[g]["floor"] for g in Group),
    }


def test_the_output_holds_no_conversation_id(result):
    strings = []

    def walk(value):
        if isinstance(value, dict):
            strings.extend(value)
            for v in value.values():
                walk(v)
        elif isinstance(value, str):
            strings.append(value)

    walk(json.loads(json.dumps(result)))
    assert not [s for s in strings if re.search(r"(tp|tn|vn|vp)\d", s)]
    assert SUBSET_VERSION in strings
