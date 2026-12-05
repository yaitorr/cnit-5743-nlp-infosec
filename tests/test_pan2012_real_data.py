"""Local-only check that the loader reproduces the TASK-2 aggregates on the real corpus.

Skipped when ``data/pan2012`` is absent (CI never has it). Asserts counts only and never prints
or compares chat text. The expected numbers come from the committed
``results/pan2012_structure.json``, so this fails if the loader and the TASK-2 inspection
script disagree about the corpus.

An identity cleaner is used on purpose: TASK-2 counted "empty" with a plain ``strip()``, so
only that setting is comparable. A second test shows the default cleaner changes no counts.
"""

import json
from pathlib import Path

import pytest

from grooming_eval.data import Split
from grooming_eval.data.pan2012 import Pan2012

REPO = Path(__file__).resolve().parents[1]
DATA = REPO / "data" / "pan2012"
EXPECTED = json.loads((REPO / "results" / "pan2012_structure.json").read_text())

pytestmark = pytest.mark.skipif(not DATA.is_dir(), reason="data/pan2012 is not available")


def aggregate(loader: Pan2012, split: Split) -> dict[str, int]:
    counts = dict.fromkeys(
        [
            "conversations",
            "messages",
            "positives",
            "no_messages",
            "suspicious_messages",
            "flagged_conversations",
        ],
        0,
    )
    for conv in loader.conversations(split):
        counts["conversations"] += 1
        counts["messages"] += len(conv.messages)
        counts["positives"] += conv.label
        counts["no_messages"] += not conv.messages
        if conv.suspicious:
            counts["suspicious_messages"] += len(conv.suspicious)
            counts["flagged_conversations"] += 1
    return counts


@pytest.fixture(scope="module")
def identity_counts() -> dict[Split, dict[str, int]]:
    loader = Pan2012(DATA, clean=lambda text: text)
    return {split: aggregate(loader, split) for split in (Split.TRAIN, Split.TEST)}


@pytest.mark.parametrize("split", [Split.TRAIN, Split.TEST])
def test_counts_match_task2(identity_counts, split):
    expected = EXPECTED[split.value]
    got = identity_counts[split]
    assert got["conversations"] == expected["conversations"]
    assert got["positives"] == expected["positive_conversations"]
    assert got["messages"] == expected["messages"] - expected["messages_with_empty_text"]
    assert got["no_messages"] == expected["conversations_with_no_nonempty_message"]


def test_problem2_labels_all_map_onto_kept_messages(identity_counts):
    # A flagged line on a dropped blank message would have raised while streaming.
    problem2 = EXPECTED["problem2_test"]
    assert identity_counts[Split.TEST]["suspicious_messages"] == problem2["suspicious_lines"]
    assert (
        identity_counts[Split.TEST]["flagged_conversations"]
        == problem2["conversations_with_suspicious_lines"]
    )
    assert identity_counts[Split.TRAIN]["suspicious_messages"] == 0


def test_default_cleaner_changes_no_counts(identity_counts):
    """Cleaning rewrites text (mostly entity decoding) but must not alter position or labels.

    Measured 2026-11-30 on this corpus: no message and no conversation is lost to cleaning, so
    the TASK-2 counts hold for the text the detectors see.
    """
    loader = Pan2012(DATA)  # default cleaner
    for split in (Split.TRAIN, Split.TEST):
        assert aggregate(loader, split) == identity_counts[split]
