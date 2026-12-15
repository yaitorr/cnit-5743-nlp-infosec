"""What every loader must satisfy, whatever the corpus.

Parametrised over the PAN-2012 and CONDA loaders (each reading a synthetic corpus) and an
in-memory fake. That the fake passes shows nothing here is PAN-2012-specific; a new loader gets
the same suite as its acceptance test by adding one fixture param. CONDA serves train empty (the
contract allows an empty split), so tests that need content use a split the loader populates.
"""

import pytest
from fakes import sample_loader
from synthetic_conda import write_corpus as write_conda
from synthetic_pan2012 import write_corpus

from grooming_eval.data import DatasetLoader, Split, only
from grooming_eval.data.conda import Conda
from grooming_eval.data.pan2012 import Pan2012

# Splits a loader serves empty by design; every other served split must have content here.
EMPTY_BY_DESIGN = {"conda": {Split.TRAIN}}


@pytest.fixture(params=["pan2012", "conda", "in-memory"])
def loader(request, tmp_path) -> DatasetLoader:
    if request.param == "pan2012":
        return Pan2012(write_corpus(tmp_path))
    if request.param == "conda":
        return Conda(write_conda(tmp_path))
    return sample_loader()


def populated(loader: DatasetLoader) -> Split:
    return next(
        s for s in (Split.TRAIN, Split.TEST) if s not in EMPTY_BY_DESIGN.get(loader.name, ())
    )


@pytest.mark.parametrize("split", [Split.TRAIN, Split.TEST])
def test_every_conversation_carries_the_requested_split(loader, split):
    convs = list(loader.conversations(split))
    if split in EMPTY_BY_DESIGN.get(loader.name, ()):
        assert convs == []
        return
    assert convs, "the fixture should have conversations in each split"
    assert {c.split for c in convs} == {split}


def test_ids_are_unique_within_and_across_splits(loader):
    ids = [c.id for s in (Split.TRAIN, Split.TEST) for c in loader.conversations(s)]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("split", [Split.TRAIN, Split.TEST])
def test_order_is_deterministic_across_passes(loader, split):
    first = [c.id for c in loader.conversations(split)]
    second = [c.id for c in loader.conversations(split)]
    assert first == second


@pytest.mark.parametrize("split", [Split.TRAIN, Split.TEST])
def test_conversations_returns_a_one_shot_iterator(loader, split):
    stream = loader.conversations(split)
    assert iter(stream) is stream


def test_validation_is_never_served_by_a_loader(loader):
    with pytest.raises(ValueError, match="validation"):
        loader.conversations(Split.VALIDATION)  # must fail at the call, not on first next()


def test_only_accepts_a_loaders_own_stream(loader):
    split = populated(loader)
    assert list(only(split, loader.conversations(split)))


def test_only_rejects_one_split_masquerading_as_another(loader):
    split = populated(loader)
    other = Split.TEST if split is Split.TRAIN else Split.TRAIN
    with pytest.raises(ValueError):
        list(only(other, loader.conversations(split)))


def test_loader_has_a_name(loader):
    assert isinstance(loader.name, str) and loader.name
