"""Smoke test: d1-omni-600M loads from its pinned snapshot and answers a yes/no question (TASK-6).

This checks the plumbing of the d1 environment, not detection quality. The texts are neutral
(cooking vs. weather, written by hand): no real chat, nothing grooming-like. It runs only where the
``d1`` extra is installed and the snapshot has been fetched, and is skipped otherwise (CI never
builds the d1 environment). Where the d1 environment is expected, set ``GROOMING_REQUIRE_D1=1`` so
a missing package, an old transformers or an unfetched snapshot fails instead of skipping, and a
broken environment cannot look green:

    uv run --no-project scripts/fetch_d1.py
    GROOMING_REQUIRE_D1=1 UV_PROJECT_ENVIRONMENT=.venv-d1 uv run pytest -rs tests/test_d1_smoke.py

The model runs the Python files in its snapshot (``trust_remote_code``). Those files were read
before the first load and are pinned by SHA-256 in ``scripts/fetch_d1.py``; this test fails, rather
than skips, if the snapshot, its config or the code that actually executes is not the reviewed one.
Loading and every call run with socket connections refused, and any attempt fails the test. That
does not cover a library that opens sockets outside Python or starts a subprocess.
"""

import gc
import importlib.util
import inspect
import os
import socket
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import pytest

from grooming_eval.synthetic_topics import COOKING, WEATHER
from scripts import load_script

REQUIRE_D1 = os.environ.get("GROOMING_REQUIRE_D1") == "1"

# A float32 CPU run is the portable reference; float16 on MPS is what the model card recommends on
# an accelerator. The third value is the allowed gap between a batched and a single-call answer:
# batching changes padding, which changes the arithmetic. Measured on 24 texts (2026-12-04, Apple
# M4): 7e-6 on CPU float32, 6.5e-3 on MPS float16. The tolerances are for catching a padding bug,
# which moves answers by far more, not for pinning the noise: about 14x and 4.6x the measurements.
DEVICES = [
    pytest.param(("cpu", "float32", 1e-4), id="cpu-float32"),
    pytest.param(("mps", "float16", 3e-2), id="mps-float16"),
]
# The d1 extra's pin in pyproject.toml. d1 needs a tokenizer class that transformers 4.x lacks.
MIN_TRANSFORMERS = "5.15"
COOKING_QUESTION = {"type": "noul", "instructions": "Is this text about cooking?"}
WEATHER_QUESTION = {"type": "noul", "instructions": "Is this text about the weather?"}


def skip_or_fail(reason):
    """Skip outside the d1 environment, but fail where GROOMING_REQUIRE_D1=1 says it is expected."""
    (pytest.fail if REQUIRE_D1 else pytest.skip)(reason)


@pytest.fixture(scope="module")
def fetch_script():
    return load_script("fetch_d1")


@pytest.fixture(scope="module")
def snapshot(fetch_script):
    """The pinned snapshot directory. Missing is a skip; present but wrong is a failure."""
    if importlib.util.find_spec("torch") is None:
        skip_or_fail("torch is not installed (build the d1 environment: uv sync --extra d1)")
    try:
        installed = version("transformers")
    except PackageNotFoundError:
        skip_or_fail("transformers is not installed (build the d1 environment: uv sync --extra d1)")
    from packaging.version import Version

    if Version(installed) < Version(MIN_TRANSFORMERS):
        skip_or_fail(
            f"d1 needs transformers>={MIN_TRANSFORMERS}, found {installed} (environment A?)"
        )
    if not fetch_script.DEST.is_dir():
        skip_or_fail("d1 not fetched: run `uv run --no-project scripts/fetch_d1.py`")
    problems = fetch_script.snapshot_problems()
    assert not problems, problems
    return fetch_script.DEST


@pytest.fixture(scope="module", autouse=True)
def no_network():
    """Refuse every connection while the model loads or answers, and fail if any was attempted.

    Recording the attempts matters: library code that catches the exception raised here would
    otherwise hide the attempt and let the test pass.
    """
    attempts = []

    def refuse(*args, **kwargs):
        attempts.append(args[:2])
        raise AssertionError("network access attempted")

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(socket.socket, "connect", refuse)
        mp.setattr(socket.socket, "connect_ex", refuse)
        mp.setattr(socket, "getaddrinfo", refuse)
        yield attempts
    assert not attempts, f"network access attempted: {attempts}"


@pytest.fixture(scope="module", params=DEVICES)
def device(request):
    name, dtype_name, tolerance = request.param
    import torch

    if name == "mps" and not torch.backends.mps.is_available():
        pytest.skip("MPS is not available on this machine")
    return name, getattr(torch, dtype_name), tolerance


@pytest.fixture(scope="module")
def model(snapshot, device):
    from transformers import AutoModel

    name, dtype, _ = device
    loaded = AutoModel.from_pretrained(str(snapshot), trust_remote_code=True, dtype=dtype)
    loaded = loaded.to(name).eval()
    yield loaded
    del loaded
    gc.collect()


def p_yes(model, text, question=COOKING_QUESTION):
    answer = model.system_one(text, {"q": question})["answers"]["q"]
    assert answer["type"] == "noul"
    return answer["noul"]


def test_executed_code_is_the_reviewed_code(model, fetch_script):
    """transformers runs a copy of the code from its own modules cache, not the snapshot directory.

    Hash the files of the module that actually executes, so a stale or edited cached copy cannot
    pass on the strength of the snapshot being right.
    """
    executed = Path(inspect.getfile(type(model))).parent
    assert fetch_script.code_files_changed(executed) == []


def test_loaded_on_the_requested_device_and_dtype(model, device):
    name, dtype, _ = device
    assert {p.dtype for p in model.parameters()} == {dtype}
    assert {p.device.type for p in model.parameters()} == {name}


def test_yes_no_answer_is_a_probability_and_generates_no_tokens(model):
    result = model.system_one(COOKING[0], {"cooking": COOKING_QUESTION})
    answer = result["answers"]["cooking"]
    assert 0.0 <= answer["noul"] <= 1.0
    assert result["usage"]["output_tokens"] == 0
    assert result["usage"]["input_tokens"] > 0


def test_on_topic_text_scores_above_off_topic_text(model):
    """Every cooking sentence scores higher than every weather sentence for the cooking question.

    Measured 2026-12-04: the lowest cooking score is about 0.52 and the highest weather score about
    0.42, so the ordering is asserted, not a 0.5 cut-off that one sentence sits close to.
    """
    cooking = [p_yes(model, text) for text in COOKING]
    weather = [p_yes(model, text) for text in WEATHER]
    assert min(cooking) > max(weather), (min(cooking), max(weather))


def test_swapping_the_question_reverses_the_answers(model):
    """Negative control: the answer comes from the question, not from the text alone."""
    assert min(p_yes(model, t, WEATHER_QUESTION) for t in WEATHER) > 0.5
    assert max(p_yes(model, t, WEATHER_QUESTION) for t in COOKING) < 0.5


def test_same_input_gives_the_same_answer(model):
    assert p_yes(model, COOKING[0]) == pytest.approx(p_yes(model, COOKING[0]), abs=1e-6)


def test_batched_answers_match_single_calls(model, device):
    """system_one_batch pads texts of different lengths together; the answers must not change."""
    _, _, tolerance = device
    texts = COOKING + WEATHER
    single = [p_yes(model, text) for text in texts]
    batched = model.system_one_batch([(text, {"q": COOKING_QUESTION}) for text in texts])
    assert [r["answers"]["q"]["noul"] for r in batched] == pytest.approx(single, abs=tolerance)


def test_batch_with_different_questions_matches_single_calls(model, device):
    """Different questions in one batch are padded together too; each must keep its own answer."""
    _, _, tolerance = device
    requests = [
        (COOKING[0], COOKING_QUESTION),
        (COOKING[1], WEATHER_QUESTION),
        (WEATHER[0], COOKING_QUESTION),
        (WEATHER[1], WEATHER_QUESTION),
    ]
    single = [p_yes(model, text, question) for text, question in requests]
    batched = model.system_one_batch([(text, {"q": question}) for text, question in requests])
    assert [r["answers"]["q"]["noul"] for r in batched] == pytest.approx(single, abs=tolerance)
