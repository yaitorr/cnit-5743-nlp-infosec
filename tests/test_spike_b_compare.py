"""Spike B's comparison of Sentinel in environment A and in the single environment B (TASK-8).

The first groups run everywhere: ``compare`` and its helpers on hand-made runs whose differences
are chosen, so each gate and each level of decision-23 is shown to fail when it should. The last
group needs Sentinel and the fetched encoder, and runs in environment A and in B:

    GROOMING_REQUIRE_SENTINEL=1 UV_PROJECT_ENVIRONMENT=.venv-sentinel uv run pytest -rs \
        tests/test_spike_b_compare.py

What these tests guard against is a comparison that cannot fail: conditions that are not checked,
a gate that passes on NaN, a level that is reported identical because it was never compared, or a
run that does not survive the trip through disk.
"""

import dataclasses
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
import pytest
from expected_env import REQUIRE_SENTINEL, skip_or_fail
from test_synthetic_topics import GOLDEN_SHA256

from grooming_eval.compat import encoder_inputs
from grooming_eval.synthetic_topics import make_texts
from scripts import load_script

REPO = Path(__file__).resolve().parents[1]
FLOOR = 4.381e-7  # a realistic noise_floor; the tests do not depend on its exact value
N = 50


@pytest.fixture(scope="module")
def script():
    return load_script("spike_b_compare")


def conditions(script, **changes):
    base = {key: f"same-{key}" for key in script.CONDITION_KEYS}
    base |= {"sentence-transformers": "3.4.1", "transformers": "4.57.6"}
    return base | changes


def make_run(script, label="A", seed=0, **changes):
    """A run of ``N`` texts with distinct, spread log ratios (some negative, like Sentinel's)."""
    rng = np.random.default_rng(seed)
    n_tokens = rng.integers(5, 30, size=N)
    token_ids = np.full((N, 30), -1, dtype=np.int64)
    for i, n in enumerate(n_tokens):
        token_ids[i, :n] = rng.integers(100, 30_000, size=n)
    log_ratios = np.linspace(-1.0, 1.0, N) + rng.normal(0, 1e-3, size=N)
    fields = dict(
        label=label,
        token_ids=token_ids,
        n_tokens=n_tokens.astype(np.int64),
        embeddings=rng.normal(size=(N, 8)).astype(np.float32),
        log_ratios=log_ratios,
        scores=np.where(log_ratios >= 0.1, log_ratios, 0.0),
        conditions=conditions(script),
    )
    return script.Run(**(fields | changes))


def with_changes(run, **changes):
    return dataclasses.replace(run, **changes)


# --- the constants are the ones the tolerances document fixes ----------------------------------


def test_gates_and_conditions_are_the_documented_ones(script):
    assert script.GATE_1A_MULTIPLE == 10
    assert script.GATE_1B_MIN_SPEARMAN == 0.999
    assert (script.DEVICE, script.DTYPE) == ("cpu", "float32")
    assert script.BATCH_SIZE in load_script("measure_sentinel_noise_floor").BATCH_SIZES


def test_the_libraries_under_test_are_not_held_fixed(script):
    """If they were, A and B could never be compared: they differ in exactly these."""
    under_test = {"sentence-transformers", "transformers", "tokenizers"}
    assert not under_test & set(script.CONDITION_KEYS)


def test_run_settings_match_the_noise_floor_run(script):
    """The floor was measured at these settings; comparing at others would not inherit it."""
    floor = json.loads(script.NOISE_FLOOR.read_text())
    assert script.TORCH_THREADS == floor["torch_threads"]
    assert script.SEED == floor["seed"] and script.N_TEXTS == floor["n_texts"]


def test_the_texts_digest_is_the_golden_one(script):
    assert script.texts_digest(make_texts(200, seed=0)) == GOLDEN_SHA256


def test_the_texts_digest_sees_order_and_content(script):
    texts = make_texts(10, seed=0)
    assert script.texts_digest(texts) != script.texts_digest(texts[::-1])
    assert script.texts_digest(texts) != script.texts_digest([texts[0] + " "] + texts[1:])


# --- conditions --------------------------------------------------------------------------------


def test_identical_conditions_have_no_mismatch(script):
    assert script.conditions_mismatch(conditions(script), conditions(script)) == {}


@pytest.mark.parametrize("key", ["torch", "texts_sha256", "batch_size", "torch_threads"])
def test_a_differing_condition_is_named_with_both_values(script, key):
    a, b = conditions(script), conditions(script, **{key: "other"})
    assert script.conditions_mismatch(a, b) == {key: (f"same-{key}", "other")}


def test_a_missing_condition_is_a_mismatch_not_a_pass(script):
    a, b = conditions(script), conditions(script)
    del b["encoder_revision"]
    assert set(script.conditions_mismatch(a, b)) == {"encoder_revision"}


def test_a_condition_neither_run_recorded_is_still_a_mismatch(script):
    """Absent on both sides is not 'held identical': nothing shows it was held at all."""
    a, b = conditions(script), conditions(script)
    del a["platform"], b["platform"]
    assert script.conditions_mismatch(a, b) == {"platform": (None, None)}


def test_libraries_under_test_may_differ(script):
    a = conditions(script)
    b = conditions(script, transformers="5.23.0", **{"sentence-transformers": "6.3.0"})
    assert script.conditions_mismatch(a, b) == {}


def test_compare_refuses_runs_made_under_different_conditions(script):
    a = make_run(script)
    b = with_changes(a, label="B", conditions=conditions(script, torch_threads=8))
    with pytest.raises(script.ConditionMismatch, match="torch_threads"):
        script.compare(a, b, FLOOR)


def test_compare_refuses_runs_of_different_length(script):
    a = make_run(script)
    b = with_changes(a, label="B", log_ratios=a.log_ratios[:-1], scores=a.scores[:-1])
    with pytest.raises(ValueError, match=f"{N} texts vs {N - 1}") as refused:
        script.compare(a, b, FLOOR)
    assert not isinstance(refused.value, script.ConditionMismatch)


def test_compare_refuses_two_runs_with_the_same_label(script):
    """The report keys conditions by label; a shared label would silently drop one run's."""
    a = make_run(script)
    with pytest.raises(ValueError, match="both runs are labelled"):
        script.compare(a, a, FLOOR)


# --- levels and gates --------------------------------------------------------------------------


def test_identical_runs_pass_both_gates_and_no_level_differs(script):
    a = make_run(script)
    c = script.compare(a, with_changes(a, label="B"), FLOOR)
    assert c.texts_with_different_token_ids == []
    assert c.max_embedding_difference == 0.0
    assert c.max_log_ratio_difference == 0.0
    assert c.max_score_difference == 0.0
    assert c.spearman_log_ratio == pytest.approx(1.0)
    assert c.gate_1a_pass and c.gate_1b_pass
    assert c.first_differing_level is None
    assert c.n_texts == N
    assert c.noise_floor == FLOOR
    assert c.gate_1a_limit == pytest.approx(10 * FLOOR)


def test_a_log_ratio_shift_within_the_limit_passes_1a(script):
    a = make_run(script)
    b = with_changes(a, label="B", log_ratios=a.log_ratios + 9 * FLOOR)
    c = script.compare(a, b, FLOOR)
    assert c.max_log_ratio_difference == pytest.approx(9 * FLOOR)
    assert c.gate_1a_pass


def test_a_shift_exactly_at_the_limit_passes_1a_because_the_gate_says_at_most(script):
    a = make_run(script)
    log_ratios = a.log_ratios.copy()
    log_ratios[7] = 0.0
    a = with_changes(a, log_ratios=log_ratios)
    limit = 10 * FLOOR
    b_ratios = log_ratios.copy()
    b_ratios[7] = limit  # 0.0 + limit is exact in float64
    c = script.compare(a, with_changes(a, label="B", log_ratios=b_ratios), FLOOR)
    assert c.max_log_ratio_difference == limit
    assert c.gate_1a_pass


def test_one_text_just_over_the_limit_fails_1a(script):
    a = make_run(script)
    b_ratios = a.log_ratios.copy()
    b_ratios[13] += 11 * FLOOR
    c = script.compare(a, with_changes(a, label="B", log_ratios=b_ratios), FLOOR)
    assert not c.gate_1a_pass
    assert c.gate_1b_pass  # one tiny shift does not reorder spread values
    assert c.first_differing_level == "log ratios"


def test_the_largest_difference_counts_whatever_its_sign(script):
    a = make_run(script)
    b_ratios = a.log_ratios.copy()
    b_ratios[3] -= 20 * FLOOR
    b_ratios[4] += 5 * FLOOR
    c = script.compare(a, with_changes(a, label="B", log_ratios=b_ratios), FLOOR)
    assert c.max_log_ratio_difference == pytest.approx(20 * FLOOR)


def test_a_reordering_fails_1b_even_when_1a_is_not_the_question(script):
    a = make_run(script)
    b = with_changes(a, label="B", log_ratios=a.log_ratios[::-1].copy())
    c = script.compare(a, b, FLOOR)
    assert not c.gate_1b_pass
    assert c.spearman_log_ratio < 0


def test_1b_uses_ranks_so_a_monotone_rescaling_passes_1b(script):
    a = make_run(script)
    b = with_changes(a, label="B", log_ratios=np.exp(a.log_ratios))
    c = script.compare(a, b, FLOOR)
    assert c.gate_1b_pass and not c.gate_1a_pass


def ranked_run(script, n):
    """A run of ``n`` texts with log ratios 0, 1, ..., n - 1, so ranks are easy to reason on."""
    return with_changes(
        make_run(script),
        token_ids=np.zeros((n, 1), dtype=np.int64),
        n_tokens=np.ones(n, dtype=np.int64),
        embeddings=np.zeros((n, 2), dtype=np.float32),
        log_ratios=np.arange(n, dtype=np.float64),
        scores=np.zeros(n),
    )


def swap_first_two(run):
    ratios = run.log_ratios.copy()
    ratios[[0, 1]] = ratios[[1, 0]]
    return with_changes(run, label="B", log_ratios=ratios)


@pytest.mark.parametrize(("n", "passes"), [(20, False), (200, True)])
def test_1b_sits_where_spearman_crosses_0_999(script, n, passes):
    """One swap of neighbours makes Spearman 1 - 12 / (n^3 - n): 0.99850 for 20 texts (fails),
    0.9999985 for 200 (passes). So the gate is on the right side of 0.999 in both directions."""
    a = ranked_run(script, n)
    c = script.compare(a, swap_first_two(a), FLOOR)
    assert c.spearman_log_ratio == pytest.approx(1 - 12 / (n**3 - n))
    assert c.gate_1b_pass is passes


@pytest.mark.parametrize("where", ["a", "b"])
def test_a_nan_log_ratio_fails_both_gates(script, where):
    """The NaN replaces a 0.0, so a comparer that turned NaN into 0 would see identical runs."""
    a = ranked_run(script, 200)
    nan = a.log_ratios.copy()
    assert nan[0] == 0.0
    nan[0] = np.nan
    b = with_changes(a, label="B")
    if where == "a":
        a = with_changes(a, log_ratios=nan)
    else:
        b = with_changes(b, log_ratios=nan)
    c = script.compare(a, b, FLOOR)
    assert not c.gate_1a_pass
    assert not c.gate_1b_pass


def test_differing_token_ids_are_reported_by_index_and_come_first(script):
    a = make_run(script)
    ids = a.token_ids.copy()
    ids[[2, 40], 0] += 1
    emb = a.embeddings.copy()
    emb[2] += 1e-3
    c = script.compare(a, with_changes(a, label="B", token_ids=ids, embeddings=emb), FLOOR)
    assert c.texts_with_different_token_ids == [2, 40]
    assert c.first_differing_level == "token ids"


def test_a_different_length_is_a_token_id_difference_even_if_the_padding_hides_it(script):
    a = make_run(script)
    n_tokens = a.n_tokens.copy()
    n_tokens[5] -= 1
    ids = a.token_ids.copy()
    ids[5, n_tokens[5]] = -1
    c = script.compare(a, with_changes(a, label="B", token_ids=ids, n_tokens=n_tokens), FLOOR)
    assert c.texts_with_different_token_ids == [5]


def test_an_extra_token_in_b_is_a_token_id_difference(script):
    """B's text has every token of A's plus one more: equal on A's length, different overall."""
    a = make_run(script)
    i = int(np.argmin(a.n_tokens))  # shorter than the padding width, so there is room
    ids, n_tokens = a.token_ids.copy(), a.n_tokens.copy()
    ids[i, n_tokens[i]] = 101
    n_tokens[i] += 1
    c = script.compare(a, with_changes(a, label="B", token_ids=ids, n_tokens=n_tokens), FLOOR)
    assert c.texts_with_different_token_ids == [i]


def test_runs_padded_to_different_widths_compare_on_their_tokens(script):
    """B's longest text decides its padding width; extra padding is not a tokenizer change."""
    a = make_run(script)
    wider = np.full((N, a.token_ids.shape[1] + 4), -1, dtype=np.int64)
    wider[:, : a.token_ids.shape[1]] = a.token_ids
    c = script.compare(a, with_changes(a, label="B", token_ids=wider), FLOOR)
    assert c.texts_with_different_token_ids == []
    assert c.first_differing_level is None


def test_embeddings_are_the_first_level_when_token_ids_agree(script):
    a = make_run(script)
    emb = a.embeddings.copy()
    emb[9, 3] += 2e-7
    c = script.compare(a, with_changes(a, label="B", embeddings=emb), FLOOR)
    assert c.first_differing_level == "embeddings"
    # float32 rounds the 2e-7 step, so the expected value is the step float32 actually took
    assert c.max_embedding_difference == float(emb[9, 3]) - float(a.embeddings[9, 3])


def test_embeddings_of_different_width_are_refused_not_broadcast(script):
    a = make_run(script)
    wider = np.zeros((N, a.embeddings.shape[1] + 1), dtype=np.float32)
    with pytest.raises(ValueError, match="shapes differ"):
        script.compare(a, with_changes(a, label="B", embeddings=wider), FLOOR)


def test_a_nan_embedding_counts_as_a_difference_even_in_both_runs(script):
    """NaN never equals NaN: a broken embedding must not read as 'identical'."""
    a = make_run(script)
    emb = a.embeddings.copy()
    emb[0, 0] = np.nan
    a = with_changes(a, embeddings=emb)
    c = script.compare(a, with_changes(a, label="B"), FLOOR)
    assert c.first_differing_level == "embeddings"
    assert math.isnan(c.max_embedding_difference)


def test_constant_log_ratios_fail_1b_rather_than_pass(script):
    """Spearman is undefined (NaN) without spread; that is no evidence of agreement."""
    a = make_run(script)
    a = with_changes(a, log_ratios=np.zeros(N))
    with pytest.warns(Warning):
        c = script.compare(a, with_changes(a, label="B"), FLOOR)
    assert not c.gate_1b_pass


def test_the_level_attributes_but_never_changes_a_verdict(script):
    """A tokenizer change that leaves log ratios within the limit still passes 1a."""
    a = make_run(script)
    ids = a.token_ids.copy()
    ids[0, 0] += 1
    c = script.compare(a, with_changes(a, label="B", token_ids=ids), FLOOR)
    assert c.first_differing_level == "token ids"
    assert c.gate_1a_pass and c.gate_1b_pass


def test_returned_scores_are_reported_but_gate_nothing(script):
    a = make_run(script)
    scores = a.scores.copy()
    scores[-1] += 0.1  # a cut-off flip: a cliff in the returned score
    c = script.compare(a, with_changes(a, label="B", scores=scores), FLOOR)
    assert c.max_score_difference == pytest.approx(0.1)
    assert c.gate_1a_pass and c.gate_1b_pass
    assert c.first_differing_level is None  # scores follow from log ratios; not a level


def test_a_comparison_is_immutable(script):
    a = make_run(script)
    c = script.compare(a, with_changes(a, label="B"), FLOOR)
    with pytest.raises(dataclasses.FrozenInstanceError):
        c.gate_1a_pass = False


# --- a run survives the trip through disk ------------------------------------------------------


def test_a_saved_run_loads_back_identical(script, tmp_path):
    run = make_run(script, conditions={"torch": "2.15.0", "torch_threads": 4, "seed": 0})
    path = tmp_path / "A.npz"
    script.save_run(run, path)
    back = script.load_run(path)
    assert back.label == run.label
    assert back.conditions == run.conditions
    for field in ("token_ids", "n_tokens", "embeddings", "log_ratios", "scores"):
        original, loaded = getattr(run, field), getattr(back, field)
        assert loaded.dtype == original.dtype, field
        np.testing.assert_array_equal(loaded, original, err_msg=field)


def test_a_saved_run_holds_no_pickled_objects(script, tmp_path):
    path = tmp_path / "A.npz"
    script.save_run(make_run(script), path)
    with np.load(path, allow_pickle=False) as archive:
        assert set(archive.files) >= set(script.ARRAY_FIELDS) | {"label", "conditions"}
        for key in archive.files:
            assert archive[key].dtype != object, key  # loading it would need pickle
        assert archive["conditions"].dtype.kind == "U"


def test_a_loaded_run_compares_cleanly_with_one_still_in_memory(script, tmp_path):
    """Condition values must survive JSON with their types, or A-from-disk vs A would mismatch."""
    run = make_run(script, conditions=conditions(script, seed=0, torch_threads=4, batch_size=32))
    script.save_run(run, tmp_path / "A.npz")
    c = script.compare(script.load_run(tmp_path / "A.npz"), with_changes(run, label="B"), FLOOR)
    assert c.first_differing_level is None


# --- the command line: what gets committed --------------------------------------------------


def floor_record(script):
    return json.loads(script.NOISE_FLOOR.read_text())


def floor_conditions(script, **changes):
    """Conditions that match the committed noise-floor record, as a real run in A would have."""
    record = floor_record(script)
    return (
        conditions(
            script,
            **{key: record["packages"][key] for key in ("torch", "numpy", "sentinel")},
            encoder_revision=record["encoder_revision"],
            seed=record["seed"],
            platform=record["platform"],
            python=record["python"],
            torch_threads=record["torch_threads"],
            device="cpu",
            dtype="float32",
        )
        | changes
    )


def run_compare(script, tmp_path, a, b):
    script.save_run(a, tmp_path / "A.npz")
    script.save_run(b, tmp_path / "B.npz")
    out = tmp_path / "out.json"
    argv = ["compare", "--a", str(tmp_path / "A.npz"), "--b", str(tmp_path / "B.npz")]
    assert script.main([*argv, "--output", str(out)]) == 0
    return json.loads(out.read_text())


def test_the_report_uses_the_committed_noise_floor_and_records_both_gates(script, tmp_path):
    a = make_run(script, conditions=floor_conditions(script))
    b = with_changes(a, label="B", log_ratios=a.log_ratios + 1e-6)
    report = run_compare(script, tmp_path, a, b)
    value = floor_record(script)["noise_floor"]["value"]
    comparison = report["comparison"]
    assert comparison["noise_floor"] == value
    assert comparison["gate_1a_limit"] == pytest.approx(10 * value)
    assert comparison["gate_1a_pass"] is True and comparison["gate_1b_pass"] is True
    assert report["gate_1b_min_spearman"] == 0.999
    assert set(report["conditions"]) == {"A", "B"}


def test_a_nan_is_reported_as_null_and_fails_its_gates_instead_of_crashing(script, tmp_path):
    a = make_run(script, conditions=floor_conditions(script))
    nan = a.log_ratios.copy()
    nan[0] = np.nan
    report = run_compare(script, tmp_path, a, with_changes(a, label="B", log_ratios=nan))
    comparison = report["comparison"]
    assert comparison["max_log_ratio_difference"] is None
    assert comparison["spearman_log_ratio"] is None
    assert comparison["gate_1a_pass"] is False and comparison["gate_1b_pass"] is False


@pytest.mark.parametrize("key", ["platform", "torch_threads", "encoder_revision", "torch"])
def test_runs_not_made_under_the_noise_floors_conditions_are_refused(script, tmp_path, key):
    """A and B can agree with each other on another machine; the floor still would not apply."""
    a = make_run(script, conditions=floor_conditions(script, **{key: "elsewhere"}))
    with pytest.raises(script.ConditionMismatch, match=key):
        run_compare(script, tmp_path, a, with_changes(a, label="B"))


# --- with Sentinel (environment A or B): skipped elsewhere -------------------------------------


@pytest.fixture(scope="module")
def run(script):
    if importlib.util.find_spec("sentinel") is None:
        skip_or_fail("sentinel is not installed (environment A or B)", REQUIRE_SENTINEL)
    fetch = load_script("fetch_encoder")
    if not fetch.DEST.is_dir():
        skip_or_fail(
            "encoder not fetched: run `uv run --no-project scripts/fetch_encoder.py`",
            REQUIRE_SENTINEL,
        )
    return script.score_run("test")


def test_a_run_records_every_held_condition_at_the_fixed_settings(script, run):
    assert set(script.CONDITION_KEYS) <= set(run.conditions)
    assert run.conditions["device"] == "cpu" and run.conditions["dtype"] == "float32"
    assert run.conditions["batch_size"] == script.BATCH_SIZE
    assert run.conditions["torch_threads"] == script.TORCH_THREADS
    assert run.conditions["texts_sha256"] == GOLDEN_SHA256
    for library in ("sentence-transformers", "transformers", "tokenizers"):
        assert run.conditions[library], library


def test_a_run_has_one_row_per_text(script, run):
    n = script.N_TEXTS
    assert run.n_tokens.shape == (n,) and run.token_ids.shape[0] == n
    assert run.embeddings.shape[0] == run.log_ratios.shape[0] == run.scores.shape[0] == n
    assert run.embeddings.dtype == np.float32


def test_token_ids_are_the_encoders_own_untruncated_tokens(script, run):
    """The recorded ids are what the encoder's tokenize gives each text alone, padding is -1 only
    past each text's length, and no text reached the encoder's limit (so none was cut)."""
    from sentinel.sentinel_local_index import SentinelLocalIndex

    index = load_script("measure_sentinel_noise_floor").build_index(
        SentinelLocalIndex, str(load_script("fetch_encoder").DEST), "cpu", "float32"
    )
    model = index.sentence_model
    texts = make_texts(script.N_TEXTS, seed=script.SEED)
    for i in (0, int(np.argmax(run.n_tokens)), script.N_TEXTS - 1):
        alone = encoder_inputs(model, [texts[i]])["input_ids"][0].tolist()
        assert run.token_ids[i, : run.n_tokens[i]].tolist() == alone, i
    for i, n in enumerate(run.n_tokens):
        assert (run.token_ids[i, :n] >= 0).all() and (run.token_ids[i, n:] == -1).all()
    assert run.n_tokens.max() < model.max_seq_length


def test_log_ratios_are_the_noise_floor_scripts_at_the_same_batch_size(script, run):
    """Same code path as TASK-7: the floor transfers only if the quantity is computed alike."""
    import torch
    from sentinel.sentinel_local_index import SentinelLocalIndex

    floor_script = load_script("measure_sentinel_noise_floor")
    fetch = load_script("fetch_encoder")
    torch.set_num_threads(script.TORCH_THREADS)
    index = floor_script.build_index(SentinelLocalIndex, str(fetch.DEST), "cpu", "float32")
    embeddings, scores, log_ratios = floor_script.score(
        index, make_texts(script.N_TEXTS, seed=script.SEED), script.BATCH_SIZE
    )
    np.testing.assert_array_equal(run.embeddings, embeddings)
    np.testing.assert_array_equal(run.log_ratios, log_ratios)
    np.testing.assert_array_equal(run.scores, scores)


def test_scoring_twice_in_one_environment_gives_an_identical_run(script, run):
    """The control: A against A must show nothing at any level, or a gate result means nothing."""
    again = script.score_run("again")
    c = script.compare(run, again, FLOOR)
    assert c.first_differing_level is None
    assert c.gate_1a_pass and c.gate_1b_pass
