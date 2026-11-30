"""Smoke test: Sentinel builds, saves, reloads and scores an index end to end (TASK-5).

This checks the plumbing of environment A, not detection quality. The two classes are neutral
topics (cooking vs. weather) that any working encoder separates, written by hand here: no real
chat, nothing grooming-like. It runs only where the ``sentinel`` extra is installed and the pinned
encoder has been fetched, and is skipped otherwise (CI never builds environment A):

    uv run --no-project scripts/fetch_encoder.py
    UV_PROJECT_ENVIRONMENT=.venv-sentinel uv run pytest -rs tests/test_sentinel_smoke.py

Sentinel zeroes every score below ``min_score_to_consider`` (0.1), so off-topic texts tie at exactly
0.0. The ordering assertions are therefore strict (``>``) and made on per-text scores; the aggregate
``rare_class_affinity_score`` is a skewness over the batch and says little on four texts.
"""

import importlib.util
from pathlib import Path

import pytest

from scripts import load_script

REPO = Path(__file__).resolve().parents[1]

COOKING = [
    "Simmer the onions until they turn golden brown.",
    "Whisk the eggs with a pinch of salt before baking.",
    "Add two cloves of garlic to the hot olive oil.",
    "Knead the dough for ten minutes and let it rise.",
    "Season the roasted chicken with rosemary and thyme.",
    "Stir the tomato sauce slowly over low heat.",
    "Slice the carrots thinly and fry them in butter.",
    "Preheat the oven and grease the baking tray.",
    "Fold the flour gently into the whipped cream.",
    "Boil the pasta until it is tender but firm.",
    "Marinate the fish in lemon juice and fresh herbs.",
    "Sprinkle grated cheese over the warm casserole.",
]
WEATHER = [
    "Heavy rain is expected across the valley tonight.",
    "A cold front will bring snow to the northern hills.",
    "Strong winds and thunderstorms are forecast for Friday.",
    "Morning fog should clear by noon with sunny skies.",
    "Temperatures will drop below freezing after sunset.",
    "A warm breeze and clear skies cover the coast today.",
    "Scattered showers will move east throughout the evening.",
    "The humidity stays high with a chance of lightning.",
    "Clouds thicken overnight and light drizzle begins at dawn.",
    "A heat wave pushes daytime highs above thirty degrees.",
    "Gusty winds may knock down branches on Saturday.",
    "Frost covers the fields before the sun comes up.",
]
N_INDEX = 8  # the first N_INDEX sentences of each class go into the index, the rest are held out
INDEX_COOKING, HELD_OUT_COOKING = COOKING[:N_INDEX], COOKING[N_INDEX:]
INDEX_WEATHER, HELD_OUT_WEATHER = WEATHER[:N_INDEX], WEATHER[N_INDEX:]

EMBEDDING_DIM = 384


@pytest.fixture(scope="module")
def fetch_script():
    return load_script("fetch_encoder")


@pytest.fixture(scope="module")
def index_class():
    # Skip only when sentinel is absent. A broken install (say a missing torch) must fail here;
    # importorskip would turn that into a skip.
    if importlib.util.find_spec("sentinel") is None:
        pytest.skip("sentinel is not installed (build environment A: uv sync --extra sentinel)")
    from sentinel.sentinel_local_index import SentinelLocalIndex

    return SentinelLocalIndex


@pytest.fixture(scope="module")
def encoder(fetch_script, index_class):
    """The pinned encoder as the repo-relative path Sentinel is given (decision 10).

    Missing is a skip (nothing to test yet); present at the wrong revision is a failure, so the
    smoke test can never pass against an encoder other than the pinned one.
    """
    if not fetch_script.DEST.is_dir():
        pytest.skip("encoder not fetched: run `uv run --no-project scripts/fetch_encoder.py`")
    stale = fetch_script.files_not_at_revision()
    assert not stale, f"{stale} not at pinned revision; re-run scripts/fetch_encoder.py"
    return str(fetch_script.DEST.relative_to(REPO))


@pytest.fixture(autouse=True)
def from_repo_root(monkeypatch):
    """Sentinel records the encoder as a relative path, which only resolves from the repo root."""
    monkeypatch.chdir(REPO)


def build_index(index_class, encoder, positive, negative):
    # Module-scoped fixtures run before the function-scoped autouse chdir, so change directory here.
    with pytest.MonkeyPatch.context() as mp:
        mp.chdir(REPO)
        return index_class.from_texts(positive, negative, model_name=encoder)


@pytest.fixture(scope="module")
def index(index_class, encoder):
    return build_index(index_class, encoder, INDEX_COOKING, INDEX_WEATHER)


@pytest.fixture(scope="module")
def swapped_index(index_class, encoder):
    """Same sentences, opposite labels: the negative control for the ordering assertions."""
    return build_index(index_class, encoder, INDEX_WEATHER, INDEX_COOKING)


def scores(idx, texts):
    """Per-text scores in input order. Sentinel keys them by text, so texts must be unique."""
    result = idx.calculate_rare_class_affinity(texts, explain=False)
    assert set(result.observation_scores) == set(texts)
    return [result.observation_scores[t] for t in texts]


def test_synthetic_texts_are_unique():
    """Scores are keyed by text, so a repeated sentence would silently shrink the result."""
    assert len(set(COOKING + WEATHER)) == len(COOKING) + len(WEATHER)


def test_index_holds_unit_length_embeddings_of_the_right_shape(index):
    assert tuple(index.positive_embeddings.shape) == (N_INDEX, EMBEDDING_DIM)
    assert tuple(index.negative_embeddings.shape) == (N_INDEX, EMBEDDING_DIM)
    for embeddings in (index.positive_embeddings, index.negative_embeddings):
        norms = embeddings.norm(dim=1)
        assert norms.tolist() == pytest.approx([1.0] * N_INDEX, abs=1e-5)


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


def test_saved_index_keeps_the_plaintext_corpus(index, encoder, tmp_path):
    """from_texts keeps the corpus and save() writes it out: the privacy-relevant fact for TASK-16.

    If Sentinel stops writing corpus.json this fails, which is a prompt to re-read what an index
    retains before making any claim about it.
    """
    index.save(str(tmp_path), encoder_model_name_or_path=encoder)
    saved = sorted(p.name for p in tmp_path.iterdir())
    assert saved == [
        "corpus.json",
        "embeddings.safetensors",
        "sentinel_local_index_config.json",
    ]
    corpus = (tmp_path / "corpus.json").read_text(encoding="utf-8")
    assert INDEX_COOKING[0] in corpus


def test_saved_index_does_not_load_from_another_directory(
    index, encoder, index_class, tmp_path, monkeypatch
):
    """Decision 10: the saved encoder path is relative, so loading only works from the repo root."""
    saved = tmp_path / "index"
    index.save(str(saved), encoder_model_name_or_path=encoder)
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ValueError, match="not found"):
        index_class.load(str(saved), negative_to_positive_ratio=None)
