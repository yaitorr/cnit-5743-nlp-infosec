"""The split every detector is evaluated on: train's index side, the carved-out validation, test.

TASK-11 builds it for Sentinel; TASK-13 (d1) and TASK-18 (the cascade) take the same one, so all
three choose thresholds on the same validation and report on the same test.
"""

import pytest
from fakes import InMemoryLoader, make_conversation

from grooming_eval.data import Split
from grooming_eval.data.splits import evaluation_split
from grooming_eval.data.validation import carve_out

TRAIN_IDS = {f"tr-{k}" for k in range(40)}


def loader():
    """Forty train chats with their own authors (so the carve-out has forty groups) and three
    test chats."""
    train = [
        make_conversation(
            f"tr-{k}", Split.TRAIN, ["x"] * 3, label=k < 10, authors=(f"a{k}", f"b{k}")
        )
        for k in range(40)
    ]
    test = [make_conversation(f"te-{k}", Split.TEST, ["y"] * 2) for k in range(3)]
    return InMemoryLoader({Split.TRAIN: train, Split.TEST: test})


@pytest.fixture
def split():
    return evaluation_split(loader())


def test_train_is_cut_in_two_without_overlap_or_loss(split):
    index_ids = {c.id for c in split.index_side}
    validation_ids = {c.id for c in split.validation}
    assert validation_ids and index_ids  # not vacuous: both sides hold chats
    assert index_ids.isdisjoint(validation_ids)
    assert index_ids | validation_ids == TRAIN_IDS


def test_train_is_carved_out_at_the_shared_share_and_salt(split):
    """One carve-out for every detector (decision-72): a drifted share or salt would differ."""
    expected = carve_out(loader().conversations(Split.TRAIN))
    assert (split.index_side, split.validation, split.carve_out_counts) == (
        expected.index_side,
        expected.validation,
        expected.counts,
    )


def test_each_part_carries_its_own_split(split):
    assert {c.split for c in split.index_side} == {Split.TRAIN}
    assert {c.split for c in split.validation} == {Split.VALIDATION}
    assert {c.split for c in split.test} == {Split.TEST}


def test_test_is_loaded_whole_in_the_loaders_order(split):
    assert [c.id for c in split.test] == ["te-0", "te-1", "te-2"]


def test_the_repr_shows_counts_not_conversations(split):
    """Tens of thousands of chats must not reach a log or a test diff through ``repr``."""
    shown = repr(split)
    assert "tr-" not in shown and "te-" not in shown


def test_a_loader_with_an_empty_train_is_refused():
    """CONDA serves train empty by design (TASK-15); it must never become an evaluation split."""
    empty_train = InMemoryLoader({Split.TEST: [make_conversation("te-0", Split.TEST, ["y"])]})
    with pytest.raises(ValueError, match="empty"):
        evaluation_split(empty_train)
