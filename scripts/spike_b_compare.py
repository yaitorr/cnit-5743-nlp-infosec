#!/usr/bin/env python3
"""Spike B (TASK-8): score fixed texts with Sentinel in one environment, then compare two runs.

Two steps, because environments A and B cannot be loaded into one process:

    # 1. In each environment, on the same machine, offline (writes artifacts/spike-b/<label>.npz)
    HF_HUB_OFFLINE=1 UV_PROJECT_ENVIRONMENT=.venv-sentinel uv run python \\
        scripts/spike_b_compare.py score --label A
    HF_HUB_OFFLINE=1 UV_PROJECT_ENVIRONMENT=.venv-spike-b uv run --project envs/spike-b python \\
        scripts/spike_b_compare.py score --label B

    # 2. In either environment (needs only numpy and scipy)
    uv run python scripts/spike_b_compare.py compare

``score`` builds the same index as the noise-floor measurement (TASK-7) and records, for the same
generated texts, the three levels of decision-23: token ids, raw embeddings and log ratios, plus
the returned scores and the conditions the run was made under. ``compare`` refuses to compare two
runs whose conditions differ (docs/spike-b-tolerances.md, "Comparison conditions"), then reports
each level and evaluates gates 1a and 1b against the committed ``noise_floor``.

The per-text arrays stay under ``artifacts/`` (git-ignored); only the aggregate comparison is
committed, to ``results/spike_b_gates_1.json``. Texts are reported by index, never by content.
They are synthetic (``grooming_eval.synthetic_topics.make_texts``); no chat data is read.

LAYER 2 CONTRACT (TASK-8): signatures and docstrings only; bodies are written in a later layer.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
RUNS = REPO_ROOT / "artifacts" / "spike-b"
RESULT = REPO_ROOT / "results" / "spike_b_gates_1.json"
NOISE_FLOOR = REPO_ROOT / "results" / "sentinel_noise_floor.json"

SEED = 0
N_TEXTS = 200
DEVICE, DTYPE = "cpu", "float32"  # the configuration noise_floor was measured on (decision-24)
BATCH_SIZE = 32  # one of the two batch sizes of the noise floor, so its noise is already known
TORCH_THREADS = 4  # what the noise-floor run had (results/sentinel_noise_floor.json)

GATE_1A_MULTIPLE = 10  # gate 1a: max |log-ratio difference| <= 10 x noise_floor
GATE_1B_MIN_SPEARMAN = 0.999  # gate 1b: Spearman rank correlation of log ratios >= 0.999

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


class ConditionMismatch(ValueError):
    """Raised when two runs differ in a condition that must be held identical."""


def conditions_mismatch(a: dict, b: dict) -> dict[str, tuple]:
    """``{key: (a value, b value)}`` for each ``CONDITION_KEYS`` entry that differs or is absent."""
    raise NotImplementedError


def compare(a: Run, b: Run, noise_floor: float) -> Comparison:
    """Compare two runs level by level and evaluate gates 1a and 1b.

    Raises ``ConditionMismatch`` (naming the keys) if ``conditions_mismatch`` is non-empty, and
    ``ValueError`` if the runs do not cover the same number of texts. Gate 1a passes when the
    maximum absolute log-ratio difference is at most ``GATE_1A_MULTIPLE * noise_floor``; gate 1b
    when the Spearman correlation of the log ratios is at least ``GATE_1B_MIN_SPEARMAN``. A NaN
    anywhere fails the gate it reaches rather than passing silently.
    """
    raise NotImplementedError


def score_run(label: str, seed: int = SEED) -> Run:
    """Score ``make_texts(N_TEXTS, seed)`` with Sentinel in the current environment.

    Sets ``torch.set_num_threads(TORCH_THREADS)``, builds the index with the noise-floor script's
    ``build_index`` on ``DEVICE``/``DTYPE``, tokenizes with the encoder's own tokenizer and
    truncation, and scores once at ``BATCH_SIZE`` with that script's ``score``, so A and B run the
    exact code that measured the floor.
    """
    raise NotImplementedError


def save_run(run: Run, path: Path) -> None:
    """Write ``run`` as ``.npz`` (arrays) with its conditions as JSON inside, no pickling."""
    raise NotImplementedError


def load_run(path: Path) -> Run:
    """Read a run written by ``save_run``."""
    raise NotImplementedError


def main(argv: list[str] | None = None) -> int:
    raise NotImplementedError


if __name__ == "__main__":
    sys.exit(main())
