#!/usr/bin/env python3
"""Spike B (TASK-8): score fixed texts with Sentinel in one environment, then compare two runs.

Two steps, because environments A and B cannot be loaded into one process:

    # 1. In each environment, on the same machine, offline (writes artifacts/spike-b/<label>.npz)
    HF_HUB_OFFLINE=1 UV_PROJECT_ENVIRONMENT=.venv-sentinel uv run --extra sentinel --locked \\
        python scripts/spike_b_compare.py score --label A
    HF_HUB_OFFLINE=1 uv run --project envs/spike-b --locked \\
        python scripts/spike_b_compare.py score --label B

    # 2. In any environment of the repo (needs only numpy and scipy)
    uv run python scripts/spike_b_compare.py compare

Environment B lives at ``envs/spike-b/.venv`` (uv's default for that project).

``score`` builds the same index as the noise-floor measurement (TASK-7) and records, for the same
generated texts, the three levels of decision-23: token ids, raw embeddings and log ratios, plus
the returned scores and the conditions the run was made under. ``compare`` refuses to compare two
runs whose conditions differ (docs/spike-b-tolerances.md, "Comparison conditions"), or whose
conditions differ from the ones ``noise_floor`` was measured under, then reports
each level and evaluates gates 1a and 1b against the committed ``noise_floor``.

The per-text arrays stay under ``artifacts/`` (git-ignored); only the aggregate comparison is
committed, to ``results/spike_b_gates_1.json``. Texts are reported by index, never by content.
They are synthetic (``grooming_eval.synthetic_topics.make_texts``); no chat data is read.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import sys
from dataclasses import asdict, dataclass
from importlib.metadata import version
from pathlib import Path

import fetch_encoder  # sibling scripts; a script's own directory is on sys.path
import measure_sentinel_noise_floor as floor
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
RUNS = REPO_ROOT / "artifacts" / "spike-b"
RESULT = REPO_ROOT / "results" / "spike_b_gates_1.json"
NOISE_FLOOR = REPO_ROOT / "results" / "sentinel_noise_floor.json"

SEED, N_TEXTS = floor.SEED, floor.N_TEXTS  # the noise floor's texts
DEVICE, DTYPE = "cpu", "float32"  # the configuration noise_floor was measured on (decision-24)
BATCH_SIZE = 32  # one of the two batch sizes of the noise floor, so its noise is already known
# What the noise-floor run had. Recorded as torch reports it after setting it, so the record shows
# the setting took, not that two machines agree; main() checks it against the floor's own record.
TORCH_THREADS = 4

GATE_1A_MULTIPLE = 10  # gate 1a: max |log-ratio difference| <= 10 x noise_floor
GATE_1B_MIN_SPEARMAN = 0.999  # gate 1b: Spearman rank correlation of log ratios >= 0.999

ARRAY_FIELDS = ("token_ids", "n_tokens", "embeddings", "log_ratios", "scores")
# Recorded in every run; the last three are the libraries under test.
PACKAGES = (*floor.PACKAGES, "tokenizers")

# Held identical between A and B; a run that differs on any of these is not compared.
# sentence-transformers, transformers and tokenizers are not here: they are what Spike B tests.
CONDITION_KEYS = (
    "torch",
    "numpy",
    "sentinel",
    "device",
    "dtype",
    "encoder_revision",
    "texts_sha256",
    "seed",
    "batch_size",
    "torch_threads",
    "platform",
    "python",
)
# The run conditions results/sentinel_noise_floor.json records, by that file's own key. A run made
# under other conditions would be judged against a floor that does not describe it.
FLOOR_CONDITION_KEYS = ("torch", "numpy", "sentinel", "encoder_revision", "seed")
FLOOR_MACHINE_KEYS = ("platform", "python", "torch_threads")


@dataclass(frozen=True)
class Run:
    """One environment's outputs on the fixed texts, row ``i`` of every array being text ``i``.

    ``token_ids`` is padded with -1 to the longest text, with ``n_tokens`` the true lengths, so the
    run saves as plain arrays (no pickled objects). ``conditions`` holds every ``CONDITION_KEYS``
    entry plus the versions under test, for the record.
    """

    label: str
    token_ids: np.ndarray  # (n_texts, max_tokens), int64, -1 padded
    n_tokens: np.ndarray  # (n_texts,), int64
    embeddings: np.ndarray  # (n_texts, dim), float32, as the encoder returned them
    log_ratios: np.ndarray  # (n_texts,), float64
    scores: np.ndarray  # (n_texts,), float64, what Sentinel returns
    conditions: dict


@dataclass(frozen=True)
class Comparison:
    """A versus B at each level of decision-23, and the two gates.

    ``first_differing_level`` is ``"token ids"``, ``"embeddings"``, ``"log ratios"`` or ``None``,
    the first level at which the runs are not identical (exact equality, no tolerance); it
    attributes a gate failure and never changes a verdict. Indices name texts, never content.
    """

    n_texts: int
    texts_with_different_token_ids: list[int]
    max_embedding_difference: float
    max_log_ratio_difference: float
    max_score_difference: float
    spearman_log_ratio: float
    noise_floor: float
    gate_1a_limit: float
    gate_1a_pass: bool
    gate_1b_pass: bool
    first_differing_level: str | None


def texts_digest(texts: list[str]) -> str:
    """SHA-256 of the texts joined by newlines (the golden digest of test_synthetic_topics.py)."""
    return hashlib.sha256("\n".join(texts).encode()).hexdigest()


class ConditionMismatch(ValueError):
    """Raised when two runs differ in a condition that must be held identical."""


def conditions_mismatch(a: dict, b: dict) -> dict[str, tuple]:
    """``{key: (a value, b value)}`` for each ``CONDITION_KEYS`` entry that differs or is absent."""
    return {
        key: (a.get(key), b.get(key))
        for key in CONDITION_KEYS
        if key not in a or key not in b or a[key] != b[key]
    }


def different_token_ids(a: Run, b: Run) -> list[int]:
    """Indices of texts whose token sequences differ (length or any id), ignoring padding width."""
    return [
        i
        for i, (n_a, n_b) in enumerate(zip(a.n_tokens, b.n_tokens, strict=True))
        if not np.array_equal(a.token_ids[i, :n_a], b.token_ids[i, :n_b])  # unequal lengths too
    ]


def compare(a: Run, b: Run, noise_floor: float) -> Comparison:
    """Compare two runs level by level and evaluate gates 1a and 1b.

    Raises ``ConditionMismatch`` (naming the keys) if ``conditions_mismatch`` is non-empty, and
    ``ValueError`` if the runs share a label or do not cover the same number of texts. Gate 1a
    passes when the maximum absolute log-ratio difference is at most
    ``GATE_1A_MULTIPLE * noise_floor``; gate 1b when the Spearman correlation of the log ratios is
    at least ``GATE_1B_MIN_SPEARMAN``. A NaN
    anywhere fails the gate it reaches rather than passing silently.
    """
    from scipy.stats import spearmanr  # scipy arrives through scikit-learn in every environment

    if a.label == b.label:
        raise ValueError(f"both runs are labelled {a.label!r}")
    if mismatch := conditions_mismatch(a.conditions, b.conditions):
        raise ConditionMismatch(f"conditions differ, not comparing: {mismatch}")
    if len(a.log_ratios) != len(b.log_ratios):
        raise ValueError(f"{len(a.log_ratios)} texts vs {len(b.log_ratios)}")

    token_diffs = different_token_ids(a, b)
    log_ratio_diff = floor.max_abs_difference(a.log_ratios, b.log_ratios)
    spearman = float(spearmanr(a.log_ratios, b.log_ratios).statistic)
    limit = GATE_1A_MULTIPLE * noise_floor
    levels = (
        ("token ids", not token_diffs),
        ("embeddings", np.array_equal(a.embeddings, b.embeddings)),
        ("log ratios", np.array_equal(a.log_ratios, b.log_ratios)),
    )
    return Comparison(
        n_texts=len(a.log_ratios),
        texts_with_different_token_ids=token_diffs,
        max_embedding_difference=floor.max_abs_difference(a.embeddings, b.embeddings),
        max_log_ratio_difference=log_ratio_diff,
        max_score_difference=floor.max_abs_difference(a.scores, b.scores),
        spearman_log_ratio=spearman,
        noise_floor=noise_floor,
        gate_1a_limit=limit,
        gate_1a_pass=log_ratio_diff <= limit,  # False for NaN
        gate_1b_pass=spearman >= GATE_1B_MIN_SPEARMAN,  # False for NaN
        first_differing_level=next((name for name, same in levels if not same), None),
    )


def encoder_inputs(model, texts: list[str]) -> dict:
    """What ``model.encode`` feeds the network for ``texts``.

    sentence-transformers 6 encodes through ``preprocess`` (its ``tokenize`` is a deprecated alias
    that calls it); version 3 has no ``preprocess`` and encodes through ``tokenize``.
    """
    return (model.preprocess if hasattr(model, "preprocess") else model.tokenize)(texts)


def score_run(label: str, seed: int = SEED) -> Run:
    """Score ``make_texts(N_TEXTS, seed)`` with Sentinel in the current environment.

    Sets ``torch.set_num_threads(TORCH_THREADS)``, builds the index with the noise-floor script's
    ``build_index`` on ``DEVICE``/``DTYPE``, and scores once at ``BATCH_SIZE`` with that script's
    ``score``, so A and B run the exact code that measured the floor. Token ids come from the step
    ``encode`` runs (``encoder_inputs``), so they include whatever that library version does to the
    text first (sentence-transformers 3 strips it; 6 does not).
    """
    import torch
    from sentinel.sentinel_local_index import SentinelLocalIndex

    from grooming_eval.synthetic_topics import make_texts

    torch.set_num_threads(TORCH_THREADS)
    texts = make_texts(N_TEXTS, seed=seed)
    index = floor.build_index(SentinelLocalIndex, str(fetch_encoder.DEST), DEVICE, DTYPE)
    model = index.sentence_model
    features = encoder_inputs(model, texts)
    mask = features["attention_mask"].numpy().astype(bool)
    n_tokens = mask.sum(axis=1).astype(np.int64)
    token_ids = np.where(mask, features["input_ids"].numpy(), -1).astype(np.int64)
    embeddings, scores, log_ratios = floor.score(index, texts, BATCH_SIZE)
    return Run(
        label=label,
        token_ids=token_ids,
        n_tokens=n_tokens,
        embeddings=np.asarray(embeddings, dtype=np.float32),
        log_ratios=np.asarray(log_ratios, dtype=np.float64),
        scores=np.asarray(scores, dtype=np.float64),
        conditions={
            **{name: version(name) for name in PACKAGES},
            "device": DEVICE,
            "dtype": DTYPE,
            "encoder_revision": fetch_encoder.REVISION,
            "texts_sha256": texts_digest(texts),
            "seed": seed,
            "batch_size": BATCH_SIZE,
            "torch_threads": torch.get_num_threads(),
            "platform": f"{platform.system()} {platform.release()} {platform.machine()}",
            "python": platform.python_version(),
        },
    )


def save_run(run: Run, path: Path) -> None:
    """Write ``run`` as ``.npz`` (arrays) with its conditions as JSON inside, no pickling."""
    path.parent.mkdir(parents=True, exist_ok=True)
    arrays = {field: getattr(run, field) for field in ARRAY_FIELDS}
    np.savez(
        path, label=np.str_(run.label), conditions=np.str_(json.dumps(run.conditions)), **arrays
    )


def load_run(path: Path) -> Run:
    """Read a run written by ``save_run``."""
    with np.load(path, allow_pickle=False) as archive:
        return Run(
            label=str(archive["label"]),
            conditions=json.loads(str(archive["conditions"])),
            **{field: archive[field] for field in ARRAY_FIELDS},
        )


def floor_mismatch(run: Run, floor_record: dict) -> dict[str, tuple]:
    """Conditions of ``run`` that differ from those ``noise_floor`` was measured under."""
    measured = {
        **{key: floor_record["packages"].get(key) for key in FLOOR_CONDITION_KEYS[:3]},
        **{key: floor_record.get(key) for key in FLOOR_CONDITION_KEYS[3:] + FLOOR_MACHINE_KEYS},
        "device": floor_record["noise_floor"]["device"],
        "dtype": floor_record["noise_floor"]["dtype"],
    }
    return {
        key: (value, run.conditions.get(key))
        for key, value in measured.items()
        if run.conditions.get(key) != value
    }


def json_safe(value):
    """NaN as ``null``: JSON has no NaN, and a NaN must be reported, not crash the report."""
    return None if isinstance(value, float) and math.isnan(value) else value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    score = commands.add_parser("score", help="score the texts in this environment")
    score.add_argument("--label", required=True, help="A or B; names the output file")
    score.add_argument("--seed", type=int, default=SEED)
    score.add_argument("--output", type=Path, help="default: artifacts/spike-b/<label>.npz")
    comp = commands.add_parser("compare", help="compare two runs, evaluate gates 1a and 1b")
    comp.add_argument("--a", type=Path, default=RUNS / "A.npz")
    comp.add_argument("--b", type=Path, default=RUNS / "B.npz")
    comp.add_argument("--output", type=Path, default=RESULT)
    args = parser.parse_args(argv)

    if args.command == "score":
        output = args.output or RUNS / f"{args.label}.npz"
        save_run(score_run(args.label, seed=args.seed), output)
        print(f"wrote {output}")
        return 0

    a, b = load_run(args.a), load_run(args.b)
    floor_record = json.loads(NOISE_FLOOR.read_text())
    if mismatch := floor_mismatch(a, floor_record):
        raise ConditionMismatch(f"runs not made under the noise floor's conditions: {mismatch}")
    c = compare(a, b, floor_record["noise_floor"]["value"])
    result = {
        "comparison": {key: json_safe(value) for key, value in asdict(c).items()},
        "gate_1b_min_spearman": GATE_1B_MIN_SPEARMAN,
        "conditions": {a.label: a.conditions, b.label: b.conditions},
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(
        f"gate 1a {'PASS' if c.gate_1a_pass else 'FAIL'}: max |log-ratio diff| "
        f"{c.max_log_ratio_difference:.3e} (limit {c.gate_1a_limit:.3e})\n"
        f"gate 1b {'PASS' if c.gate_1b_pass else 'FAIL'}: Spearman {c.spearman_log_ratio:.7f}\n"
        f"first differing level: {c.first_differing_level}; "
        f"texts with different token ids: {len(c.texts_with_different_token_ids)}; "
        f"max embedding diff {c.max_embedding_difference:.3e}; "
        f"max returned-score diff {c.max_score_difference:.3e}\n"
        f"wrote {args.output}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
