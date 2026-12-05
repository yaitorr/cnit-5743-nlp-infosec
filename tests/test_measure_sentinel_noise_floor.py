"""The batch-size noise-floor measurement (TASK-7).

The first two groups run everywhere: pure helpers, and the bookkeeping of ``measure`` on a fake
index whose outputs are chosen. The third needs environment A (the ``sentinel`` extra) and the
fetched, pinned encoder, and is skipped otherwise, like the smoke test. Where environment A is
expected, ``GROOMING_REQUIRE_SENTINEL=1`` turns those skips into failures:

    uv run --no-project scripts/fetch_encoder.py
    GROOMING_REQUIRE_SENTINEL=1 UV_PROJECT_ENVIRONMENT=.venv-sentinel uv run pytest -rs \
        tests/test_measure_sentinel_noise_floor.py

What the third group guards against is a measurement that cannot fail: if both "batch sizes" were
really the same, or the encoder were not on the device it claims, the difference would be exactly
zero and look like a wonderfully small noise floor.
"""

import dataclasses
import importlib.util
import math
from pathlib import Path

import numpy as np
import pytest
from expected_env import REQUIRE_SENTINEL, skip_or_fail

from grooming_eval.synthetic_topics import make_texts
from scripts import load_script

REPO = Path(__file__).resolve().parents[1]
MAX_SEQ_LENGTH = 256  # the encoder's limit, in tokens (artifacts/models/all-MiniLM-L6-v2)

# The two headline configurations (decision 20 mirrors them for d1) and the extra, labelled
# "not Sentinel's default": float16 needs a cast Sentinel does not make.
CONFIGS = [("cpu", "float32"), ("mps", "float32"), ("mps", "float16")]


@pytest.fixture(scope="module")
def script():
    return load_script("measure_sentinel_noise_floor")


# --- pure helpers: run in every environment -------------------------------------------------


def test_identical_arrays_differ_by_exactly_zero(script):
    a = [0.1, 0.5, 0.0]
    assert script.max_abs_difference(a, list(a)) == 0.0


def test_the_largest_gap_is_returned_whatever_its_sign(script):
    assert script.max_abs_difference([0.0, 0.4, 0.9], [0.1, 0.4, 0.3]) == pytest.approx(0.6)
    assert script.max_abs_difference([0.3], [0.9]) == pytest.approx(0.6)


def test_works_on_matrices_and_returns_a_plain_float(script):
    result = script.max_abs_difference(np.zeros((3, 4)), np.full((3, 4), -0.25))
    assert type(result) is float
    assert result == 0.25


def test_float16_inputs_are_compared_in_float64(script):
    """A float16 subtraction would round away a gap smaller than float16's own spacing."""
    a = np.array([1.0], dtype=np.float16)
    b = np.array([1.0 + 2**-10], dtype=np.float16)
    assert script.max_abs_difference(a, b) == pytest.approx(2**-10)


def test_arrays_of_different_shape_are_refused_not_broadcast(script):
    """NumPy would broadcast (3,) against (3, 1) and compare unrelated entries."""
    with pytest.raises(ValueError, match="shapes differ"):
        script.max_abs_difference(np.zeros(3), np.zeros((3, 1)))


def test_a_nan_is_not_hidden(script):
    """A NaN score must show up as NaN, never as a small number."""
    assert math.isnan(script.max_abs_difference([0.1, float("nan")], [0.1, 0.2]))


def test_a_measurement_is_immutable(script):
    m = script.Measurement("cpu", "float32", 1, 0.0, 0.0, 0.0, 0, 0.1, 0.0, 0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        m.n_texts = 2


def test_the_batch_sizes_are_the_ones_the_tolerances_document_names(script):
    """docs/spike-b-tolerances.md defines the floor as batch size 1 against 32."""
    assert script.BATCH_SIZES == (1, 32)


# --- the bookkeeping of measure(), on a fake index whose outputs are chosen: every environment ---


class FakeEncoder:
    """``encode`` returns one column holding ``base`` (a text's true log ratio).

    The texts in ``moved`` are shifted by ``shift`` at batch size 1: a batch-size effect we control.
    Every value moves by ``repeat_shift`` on the third call, the repeat control: run-to-run drift.
    ``batch_sizes`` records the order of the calls.
    """

    def __init__(self, base, moved=(), shift=0.0, repeat_shift=0.0):
        self.base, self.moved = np.array(base, dtype=float), set(moved)
        self.shift, self.repeat_shift = shift, repeat_shift
        self.batch_sizes = []

    def encode(self, texts, batch_size, show_progress_bar=False, **kwargs):
        self.batch_sizes.append(batch_size)
        column = self.base.copy()
        if batch_size == 1:
            for i in self.moved:
                column[i] += self.shift
        if len(self.batch_sizes) == 3:
            column += self.repeat_shift
        return column.reshape(-1, 1)


def clipped_log_ratio(similarities_topk_pos, similarities_topk_neg):
    """Sentinel's default formula for one similarity per class: the log ratio, clipped at zero."""
    return max(similarities_topk_pos[0] - similarities_topk_neg[0], 0.0)


class FakeIndex:
    """Scores a text by its embedding's only entry, like Sentinel: the formula, then the cut-off."""

    encoding_kwargs = {}

    def __init__(self, base, moved=(), shift=0.0, repeat_shift=0.0):
        self.sentence_model = FakeEncoder(base, moved, shift, repeat_shift)

    def calculate_rare_class_affinity(
        self,
        texts,
        sample_embeddings,
        explain,
        similarity_formula=clipped_log_ratio,
        min_score_to_consider=0.1,
    ):
        scores = {}
        for text, value in zip(texts, sample_embeddings[:, 0], strict=True):
            s = similarity_formula(
                similarities_topk_pos=[float(value)], similarities_topk_neg=[0.0]
            )
            scores[text] = s if s >= min_score_to_consider else 0.0
        return type("Result", (), {"observation_scores": scores})()


@pytest.fixture
def fake_script(script, monkeypatch):
    """The script with its Sentinel-backed log ratio swapped for one that needs no Sentinel.

    For one similarity per class that is what Sentinel's ``contrastive_components`` computes, up to
    rounding; the real function is checked against Sentinel in environment A below.
    """
    monkeypatch.setattr(
        script,
        "log_ratio",
        lambda similarities_topk_pos, similarities_topk_neg: (
            similarities_topk_pos[0] - similarities_topk_neg[0]
        ),
    )
    return script


def texts_of(n):
    return [f"text {i}" for i in range(n)]


def test_a_shift_above_the_threshold_is_the_difference_on_every_measure(fake_script):
    m = fake_script.measure(
        FakeIndex([0.5, 0.6], moved=[0], shift=0.02), texts_of(2), "cpu", "float32"
    )
    assert m.max_log_ratio_difference == pytest.approx(0.02)
    assert m.max_score_difference == pytest.approx(0.02)
    assert (m.n_threshold_flips, m.n_zero_scores) == (0, 0)
    assert m.repeat_log_ratio_difference == 0.0


def test_a_text_crossing_the_threshold_is_a_flip_and_makes_the_score_jump(fake_script):
    """0.0999 at batch 32 is cut to 0.0, but 0.1004 at batch 1 is not: a 0.1 jump from 5e-4.

    The text is not zero at batch size 1, so ``n_zero_scores`` (a batch-1 count) is 0, not the 1 it
    would be at batch size 32.
    """
    index = FakeIndex([0.0999, 0.5], moved=[0], shift=5e-4)
    m = fake_script.measure(index, texts_of(2), "cpu", "float32")
    assert m.n_threshold_flips == 1
    assert m.max_log_ratio_difference == pytest.approx(5e-4)
    assert m.max_score_difference == pytest.approx(0.1004)
    assert m.n_zero_scores == 0


def test_a_value_exactly_at_the_threshold_is_not_below_it(fake_script):
    """Sentinel cuts a score only when it is strictly below 0.1, so 0.099 and 0.1 are a flip."""
    m = fake_script.measure(
        FakeIndex([0.1, 0.5], moved=[0], shift=-1e-3), texts_of(2), "cpu", "float32"
    )
    assert m.n_threshold_flips == 1


def test_cut_off_texts_hide_their_noise_from_the_score_but_not_from_the_log_ratio(fake_script):
    m = fake_script.measure(
        FakeIndex([0.01, 0.5], moved=[0], shift=0.03), texts_of(2), "cpu", "float32"
    )
    assert m.max_score_difference == 0.0
    assert m.max_log_ratio_difference == pytest.approx(0.03)
    assert m.max_embedding_difference == pytest.approx(0.03)
    assert m.n_zero_scores == 1


def test_a_negative_log_ratio_is_not_a_flip_and_its_noise_is_still_seen(fake_script):
    """-0.05 and +0.05 both return 0.0, so no score changes and nothing crosses 0.1; but the log
    ratio moved by 0.1, which is exactly the noise the clip at zero would hide."""
    m = fake_script.measure(
        FakeIndex([-0.05, 0.5], moved=[0], shift=0.1), texts_of(2), "cpu", "float32"
    )
    assert m.n_threshold_flips == 0
    assert m.max_score_difference == 0.0
    assert m.max_log_ratio_difference == pytest.approx(0.1)
    assert m.n_zero_scores == 1


def test_the_margin_is_the_distance_of_the_closest_log_ratio_to_the_threshold(fake_script):
    m = fake_script.measure(FakeIndex([0.5, 0.098, 0.3]), texts_of(3), "cpu", "float32")
    assert m.min_threshold_margin == pytest.approx(0.002)


def test_the_margin_is_taken_at_batch_size_one(fake_script):
    """Only the moved text is the closest: 0.099 at batch 1 (margin 0.001), 0.098 at batch 32."""
    index = FakeIndex([0.5, 0.098, 0.3], moved=[1], shift=0.001)
    m = fake_script.measure(index, texts_of(3), "cpu", "float32")
    assert m.min_threshold_margin == pytest.approx(0.001)


def test_run_to_run_drift_is_reported_by_the_repeat_control_alone(fake_script):
    """The third call (the larger batch size again) drifts by 0.004; the compared runs do not."""
    index = FakeIndex([0.5, 0.6], repeat_shift=0.004)
    m = fake_script.measure(index, texts_of(2), "cpu", "float32")
    assert m.repeat_log_ratio_difference == pytest.approx(0.004)
    assert m.max_log_ratio_difference == 0.0
    assert m.max_score_difference == 0.0


def test_the_texts_are_encoded_at_the_small_size_then_the_large_one_twice(fake_script):
    index = FakeIndex([0.5, 0.6])
    fake_script.measure(index, texts_of(2), "cpu", "float32")
    small, large = fake_script.BATCH_SIZES
    assert index.sentence_model.batch_sizes == [small, large, large]


def test_duplicate_texts_are_refused(fake_script):
    """Sentinel keys its scores by text, so a duplicate would silently shrink the result."""
    with pytest.raises(ValueError, match="unique"):
        fake_script.measure(FakeIndex([0.5, 0.5]), ["same", "same"], "cpu", "float32")


# --- environment A: skipped elsewhere -------------------------------------------------------


@pytest.fixture(scope="module")
def index_class():
    # Skip only when sentinel is absent; a broken install must fail, not skip.
    if importlib.util.find_spec("sentinel") is None:
        skip_or_fail(
            "sentinel is not installed (build environment A: uv sync --extra sentinel)",
            REQUIRE_SENTINEL,
        )
    from sentinel.sentinel_local_index import SentinelLocalIndex

    return SentinelLocalIndex


@pytest.fixture(scope="module")
def encoder(index_class):
    """The pinned encoder as the repo-relative path Sentinel is given (decision 10)."""
    fetch = load_script("fetch_encoder")
    if not fetch.DEST.is_dir():
        skip_or_fail(
            "encoder not fetched: run `uv run --no-project scripts/fetch_encoder.py`",
            REQUIRE_SENTINEL,
        )
    stale = fetch.files_not_at_revision()
    assert not stale, f"{stale} not at pinned revision; re-run scripts/fetch_encoder.py"
    return str(fetch.DEST.relative_to(REPO))


@pytest.fixture(autouse=True)
def from_repo_root(monkeypatch):
    """Sentinel records the encoder as a relative path, which only resolves from the repo root."""
    monkeypatch.chdir(REPO)


def require_device(device):
    import torch

    if device == "mps" and not torch.backends.mps.is_available():
        pytest.skip("MPS is not available on this machine")


def test_generated_texts_fit_the_encoder_without_truncation(encoder):
    """If a text were truncated, two environments could agree while ignoring the end of it.

    Seed 0 is the one the measurement uses. The other seeds are a margin, not a guarantee: twenty
    sentences of the longest kind could in principle exceed 256 tokens.
    """
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(str(REPO / encoder))
    for seed in (0, 1, 2):
        longest = max(len(tokenizer(t)["input_ids"]) for t in make_texts(200, seed=seed))
        assert longest <= MAX_SEQ_LENGTH, (seed, longest)


@pytest.mark.parametrize(("device", "dtype"), CONFIGS)
def test_measure_reports_its_configuration_and_sane_numbers(
    script, index_class, encoder, device, dtype
):
    require_device(device)
    texts = make_texts(40, seed=0)
    index = script.build_index(index_class, encoder, device, dtype)

    m = script.measure(index, texts, device, dtype)

    assert (m.device, m.dtype, m.n_texts) == (device, dtype, 40)
    for value in (
        m.max_log_ratio_difference,
        m.max_score_difference,
        m.max_embedding_difference,
        m.repeat_log_ratio_difference,
    ):
        assert math.isfinite(value) and value >= 0.0
    assert m.n_threshold_flips == 0, "a flip would make the returned scores jump by about 0.1"
    assert 0 <= m.n_zero_scores < m.n_texts, "every score at 0.0 would hide the returned scores"
    assert m.repeat_log_ratio_difference == 0.0, "scoring the same batch twice must agree exactly"


def test_float16_noise_is_visible_and_not_a_suspiciously_exact_zero(script, index_class, encoder):
    """float16 is the config where batch size must show: if it reads zero, nothing was varied."""
    require_device("mps")
    index = script.build_index(index_class, encoder, "mps", "float16")
    m = script.measure(index, make_texts(40, seed=0), "mps", "float16")
    assert m.max_embedding_difference > 0.0
    assert m.max_log_ratio_difference > 0.0


@pytest.mark.parametrize(("device", "dtype"), CONFIGS)
def test_the_encoder_really_runs_on_the_requested_device_and_dtype(
    script, index_class, encoder, device, dtype
):
    """A config that silently falls back to another device would be measured as the wrong thing."""
    import torch

    require_device(device)
    index = script.build_index(index_class, encoder, device, dtype)
    parameter = next(index.sentence_model.parameters())
    assert parameter.device.type == device
    assert parameter.dtype == getattr(torch, dtype)


def test_measure_encodes_at_each_batch_size_in_turn(script, index_class, encoder, monkeypatch):
    """Mutation guard: an ignored batch size would give a difference of 0 that looks perfect."""
    index = script.build_index(index_class, encoder, "cpu", "float32")
    seen = []
    real_encode = index.sentence_model.encode

    def spy(sentences, *args, **kwargs):
        seen.append((len(sentences), kwargs.get("batch_size")))
        return real_encode(sentences, *args, **kwargs)

    monkeypatch.setattr(index.sentence_model, "encode", spy)
    texts = make_texts(40, seed=0)
    script.measure(index, texts, "cpu", "float32")

    small, large = script.BATCH_SIZES
    assert [batch_size for n, batch_size in seen if n == len(texts)] == [small, large, large]


def test_the_threshold_constant_is_the_one_sentinel_applies(script, index_class):
    """measure() relies on THRESHOLD to count flips; Sentinel's own default has to match it."""
    import inspect

    default = (
        inspect.signature(index_class.calculate_rare_class_affinity)
        .parameters["min_score_to_consider"]
        .default
    )
    assert default == script.THRESHOLD


def test_returned_scores_are_the_log_ratio_clipped_at_zero_then_cut_at_the_threshold(
    script, index_class, encoder
):
    """This is what makes the log ratio the same quantity Sentinel scores, not a lookalike."""
    index = script.build_index(index_class, encoder, "cpu", "float32")
    _, returned, ratio = script.score(index, make_texts(40, seed=0), 32)
    expected = np.where(ratio < script.THRESHOLD, 0.0, ratio)
    assert np.array_equal(returned, expected)


def test_log_ratios_are_distinct_and_include_negative_values(script, index_class, encoder):
    """The reason for using them: returned scores tie at 0.0 for every text below the cut-off."""
    index = script.build_index(index_class, encoder, "cpu", "float32")
    texts = make_texts(40, seed=0)
    _, returned, ratio = script.score(index, texts, 32)
    assert len(set(ratio.tolist())) == len(texts)
    assert (ratio < 0).any(), "a cooking-vs-weather index must score some texts below zero"
    assert (returned == 0).sum() > 1, "the returned scores must tie, or the log ratio adds nothing"


def test_score_matches_sentinels_own_scoring_path(script, index_class, encoder):
    """The docstring says ``score`` makes the same encode call the scorer makes internally."""
    index = script.build_index(index_class, encoder, "cpu", "float32")
    texts = make_texts(40, seed=0)
    ours = script.score(index, texts, 32)[1]
    result = index.calculate_rare_class_affinity(texts, explain=False)
    theirs = np.array([result.observation_scores[t] for t in texts])
    assert np.allclose(ours, theirs, atol=1e-6, rtol=0)


def test_a_batch_of_texts_differs_from_texts_scored_alone_only_by_noise(
    script, index_class, encoder
):
    """On CPU float32 batch size changes things by rounding error: about 1e-7, bounded at 1e-5."""
    index = script.build_index(index_class, encoder, "cpu", "float32")
    m = script.measure(index, make_texts(40, seed=0), "cpu", "float32")
    assert m.max_embedding_difference < 1e-5
    assert m.max_log_ratio_difference < 1e-5
    assert m.n_threshold_flips == 0
