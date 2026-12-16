"""Smoke test: Sentinel builds, saves, reloads and scores an index end to end (TASK-5).

This checks the plumbing of environment A, not detection quality. The two classes are neutral
topics (cooking vs. weather) that any working encoder separates, written by hand here: no real
chat, nothing grooming-like. It runs only where the ``sentinel`` extra is installed and the pinned
encoder has been fetched, and is skipped otherwise (CI never builds environment A). Where
environment A is expected, set ``GROOMING_REQUIRE_SENTINEL=1`` so a missing package or encoder
fails instead of skipping:

    uv run --no-project scripts/fetch_encoder.py
    GROOMING_REQUIRE_SENTINEL=1 UV_PROJECT_ENVIRONMENT=.venv-sentinel uv run pytest -rs \
        tests/test_sentinel_smoke.py

Sentinel zeroes every score below ``min_score_to_consider`` (0.1), so off-topic texts tie at exactly
0.0. The ordering assertions are therefore strict (``>``) and made on per-text scores; the aggregate
``rare_class_affinity_score`` is a skewness over the batch and says little on four texts.
"""

import json
from pathlib import Path

import pytest
import sentinel_env

from grooming_eval.compat import MISSING_ENCODER_PATH_ERRORS
from grooming_eval.synthetic_topics import (
    COOKING,
    HELD_OUT_COOKING,
    HELD_OUT_WEATHER,
    INDEX_COOKING,
    INDEX_SIZE,
    INDEX_WEATHER,
    WEATHER,
)

REPO = sentinel_env.REPO


EMBEDDING_DIM = 384
# The three files save() writes at the pinned commit. Key names below are spelled out, not imported
# from Sentinel, so a change to the saved format fails these tests instead of following silently.
SAVED_FILES = ["corpus.json", "embeddings.safetensors", "sentinel_local_index_config.json"]
NO_CORPUS = {"positive_corpus": None, "negative_corpus": None}


@pytest.fixture(scope="module")
def index_class():
    return sentinel_env.index_class()


@pytest.fixture(scope="module")
def encoder(index_class):  # after index_class, so a missing package is reported first
    return sentinel_env.pinned_encoder()


@pytest.fixture(autouse=True)
def from_repo_root(monkeypatch):
    """Sentinel records the encoder as a relative path, which only resolves from the repo root."""
    monkeypatch.chdir(REPO)


@pytest.fixture(scope="module")
def index(index_class, encoder):
    return sentinel_env.build_index(index_class, encoder, INDEX_COOKING, INDEX_WEATHER)


@pytest.fixture(scope="module")
def swapped_index(index_class, encoder):
    """Same sentences, opposite labels: the negative control for the ordering assertions."""
    return sentinel_env.build_index(index_class, encoder, INDEX_WEATHER, INDEX_COOKING)


def scores(idx, texts):
    """Per-text scores in input order. Sentinel keys them by text, so texts must be unique."""
    result = idx.calculate_rare_class_affinity(texts, explain=False)
    assert set(result.observation_scores) == set(texts)
    return [result.observation_scores[t] for t in texts]


def test_synthetic_texts_are_unique():
    """Scores are keyed by text, so a repeated sentence would silently shrink the result."""
    assert len(set(COOKING + WEATHER)) == len(COOKING) + len(WEATHER)


def test_index_holds_unit_length_embeddings_of_the_right_shape(index):
    assert tuple(index.positive_embeddings.shape) == (INDEX_SIZE, EMBEDDING_DIM)
    assert tuple(index.negative_embeddings.shape) == (INDEX_SIZE, EMBEDDING_DIM)
    for embeddings in (index.positive_embeddings, index.negative_embeddings):
        norms = embeddings.norm(dim=1)
        assert norms.tolist() == pytest.approx([1.0] * INDEX_SIZE, abs=1e-5)


def test_held_out_positive_class_outscores_held_out_negative_class(index):
    positive = scores(index, HELD_OUT_COOKING)
    negative = scores(index, HELD_OUT_WEATHER)
    assert min(positive) > max(negative), (positive, negative)
    assert min(positive) > 0, "positive-class texts should clear Sentinel's score threshold"


def test_swapping_the_index_labels_reverses_the_ordering(swapped_index):
    """Negative control: the scores come from the index, not from the texts alone."""
    cooking = scores(swapped_index, HELD_OUT_COOKING)
    weather = scores(swapped_index, HELD_OUT_WEATHER)
    assert min(weather) > max(cooking), (weather, cooking)


def test_saved_index_reloads_and_reproduces_scores(index, encoder, index_class, tmp_path):
    texts = HELD_OUT_COOKING + HELD_OUT_WEATHER
    index.save(str(tmp_path), encoder_model_name_or_path=encoder)

    # ratio=None keeps every saved negative; the default (5:1) would downsample at random.
    reloaded = index_class.load(str(tmp_path), negative_to_positive_ratio=None)

    assert scores(reloaded, texts) == pytest.approx(scores(index, texts), abs=1e-6)


def saved_corpus(path: Path) -> dict:
    return json.loads((path / "corpus.json").read_text(encoding="utf-8"))


def holds_any_text(path: Path, texts: list[str]) -> bool:
    """Whether any of ``texts`` appears verbatim, as UTF-8 bytes, in the file at ``path``.

    Meaningful only for ASCII texts with nothing JSON escapes (no quotes or backslashes), as the
    synthetic topics are: json.dump would escape anything else, and the search would miss it.
    """
    data = path.read_bytes()
    return any(text.encode("utf-8") in data for text in texts)


def test_saved_index_keeps_the_plaintext_corpus(index, encoder, tmp_path):
    """from_texts, with no negative ratio, keeps every input text and save() writes them to
    corpus.json and to no other file (TASK-29).

    This is the privacy-relevant fact: reading a saved index's text needs no attack. If Sentinel
    stops writing corpus.json, or writes the texts verbatim into another file, this fails, which is
    a prompt to re-read what an index retains before making any claim about it. Only local paths
    are tested; an S3 save writes the same three files. The config would hold text only if a caller
    put it in ``model_card``, which this index has none of.
    """
    index.save(str(tmp_path), encoder_model_name_or_path=encoder)
    assert sorted(p.name for p in tmp_path.iterdir()) == SAVED_FILES
    texts = INDEX_COOKING + INDEX_WEATHER
    assert saved_corpus(tmp_path) == {
        "positive_corpus": INDEX_COOKING,
        "negative_corpus": INDEX_WEATHER,
    }
    # Positive control for the byte search below: it finds every text in the file that has them.
    assert all(holds_any_text(tmp_path / "corpus.json", [text]) for text in texts)
    others = [tmp_path / name for name in SAVED_FILES if name != "corpus.json"]
    assert not any(holds_any_text(p, texts) for p in others)


def test_index_built_without_a_corpus_saves_nulls_and_clears_an_earlier_corpus(
    index, index_class, encoder, tmp_path
):
    """The constructor path keeps embeddings only, the case where inversion matters
    (docs/index-retention.md).

    corpus.json is still written, with nulls, so saving over a directory replaces its corpus and
    never leaves a stale one: the earlier save's text is gone.
    """
    index.save(str(tmp_path), encoder_model_name_or_path=encoder)
    assert saved_corpus(tmp_path) != NO_CORPUS  # there is text to clear

    embeddings_only = index_class(
        sentence_model=index.sentence_model,
        positive_embeddings=index.positive_embeddings,
        negative_embeddings=index.negative_embeddings,
        scale_fn=index.scale_fn,
    )
    assert embeddings_only.positive_corpus is None
    assert embeddings_only.negative_corpus is None
    embeddings_only.save(str(tmp_path), encoder_model_name_or_path=encoder)

    assert sorted(p.name for p in tmp_path.iterdir()) == SAVED_FILES
    assert saved_corpus(tmp_path) == NO_CORPUS
    files = [tmp_path / name for name in SAVED_FILES]
    assert not any(holds_any_text(p, INDEX_COOKING + INDEX_WEATHER) for p in files)


def test_saved_index_does_not_load_from_another_directory(
    index, encoder, index_class, tmp_path, monkeypatch
):
    """Decision 10: the saved encoder path is relative, so loading only works from the repo root.

    The exception type differs between environments A and B (``grooming_eval.compat``); either
    way the load is refused, which is what decision 10 needs."""
    saved = tmp_path / "index"
    index.save(str(saved), encoder_model_name_or_path=encoder)
    monkeypatch.chdir(tmp_path)
    with pytest.raises(MISSING_ENCODER_PATH_ERRORS, match="not found"):
        index_class.load(str(saved), negative_to_positive_ratio=None)
