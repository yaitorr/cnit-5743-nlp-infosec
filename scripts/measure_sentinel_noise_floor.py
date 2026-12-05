#!/usr/bin/env python3
"""Measure Sentinel's batch-size noise floor in environment A (TASK-7, Spike B step 0).

Spike B's tolerances are multiples of the numerical noise floor (docs/spike-b-tolerances.md), so
the floor is measured first. One index scores the same fixed, synthetic texts at batch size 1 and at
batch size 32; any difference between the two sets of scores is numerical noise, because the texts,
the index and the model are identical. ``noise_floor`` is the largest absolute difference of the
*log ratio* (Sentinel's contrastive score before it is clipped at zero and before its 0.1 cut-off),
on CPU float32 (see docs/spike-b-tolerances.md for why).

Run it in environment A, offline, once the encoder is fetched:

    HF_HUB_OFFLINE=1 UV_PROJECT_ENVIRONMENT=.venv-sentinel uv run python \\
        scripts/measure_sentinel_noise_floor.py

Only aggregates are written (``results/sentinel_noise_floor.json``). The texts are generated from
neutral cooking and weather sentences (``grooming_eval.synthetic_topics.make_texts``); no chat data
is read.
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
from dataclasses import asdict, dataclass
from importlib.metadata import version
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULT = REPO_ROOT / "results" / "sentinel_noise_floor.json"

SEED = 0
N_TEXTS = 200
BATCH_SIZES = (1, 32)
BUILD_BATCH_SIZE = 256  # the index is built once per configuration, at Sentinel's own default

# (device, dtype). The first two keep the float32 Sentinel loads (on the CPU, or on the accelerator
# that Sentinel picks by default on this Mac); float16 on MPS needs a cast Sentinel never makes, so
# it is an extra row, marked ``"dtype_is_sentinels": false`` in the result. On MPS only the encoder
# runs on the accelerator: the index tensors, and so the similarity search, stay on the CPU.
CONFIGS = (("cpu", "float32"), ("mps", "float32"), ("mps", "float16"))
EXTRA_CONFIGS = {("mps", "float16")}
# The configuration whose floor is ``noise_floor`` in the result (decision 22 in Backlog).
GATE_CONFIG = ("cpu", "float32")
# Sentinel sets every score below this to exactly 0.0 (``min_score_to_consider``), so a returned
# score is discontinuous here. A test checks the value against Sentinel's own behaviour.
THRESHOLD = 0.1
PACKAGES = ("torch", "sentence-transformers", "transformers", "numpy", "sentinel")


@dataclass(frozen=True)
class Measurement:
    """What one configuration (device and dtype) gave when the same texts were scored twice.

    Differences are absolute and compare batch size ``BATCH_SIZES[0]`` with ``BATCH_SIZES[1]``.
    ``max_log_ratio_difference`` is ``noise_floor`` for the configuration. The log ratio is the
    score Sentinel computes before it clips it at zero and before its ``THRESHOLD`` cut-off: it is
    continuous, can be negative, and has a distinct value for every text, so no text's noise is
    hidden. The rest are diagnostics that say what Sentinel's returned scores hide:

    - ``max_score_difference``: on the scores Sentinel returns. Not ``noise_floor``: it is zero for
      every text whose log ratio is below ``THRESHOLD``, and a flip makes it jump by about
      ``THRESHOLD``.
    - ``max_embedding_difference``: on the raw embeddings, before any scoring.
    - ``n_threshold_flips``: texts on one side of ``THRESHOLD`` at one batch size and on the other
      at the other. Each makes ``max_score_difference`` jump by about ``THRESHOLD``, however
      small the noise, because the returned score is discontinuous there.
    - ``min_threshold_margin``: how close any text's log ratio came to ``THRESHOLD`` (at batch
      size 1). A margin near ``max_log_ratio_difference`` means a flip was near.
    - ``n_zero_scores``: texts whose returned score is exactly 0.0 at batch size 1. They add
      nothing to ``max_score_difference`` however noisy their embeddings are.
    - ``repeat_log_ratio_difference``: the same texts scored twice at the same batch size
      (``BATCH_SIZES[1]``). Anything above zero is run-to-run nondeterminism, not batch-size noise.
    """

    device: str
    dtype: str
    n_texts: int
    max_log_ratio_difference: float
    max_score_difference: float
    max_embedding_difference: float
    n_threshold_flips: int
    min_threshold_margin: float
    repeat_log_ratio_difference: float
    n_zero_scores: int


def max_abs_difference(a, b) -> float:
    """Largest absolute elementwise difference of two equally shaped arrays, as a float.

    Raises ``ValueError`` on different shapes, because NumPy would broadcast them and report a
    difference that compares unrelated entries.
    """
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    if a.shape != b.shape:
        raise ValueError(f"shapes differ: {a.shape} vs {b.shape}")
    return float(np.max(np.abs(a - b)))


def log_ratio(similarities_topk_pos, similarities_topk_neg) -> float:
    """Sentinel's contrastive score for one text before it is clipped at zero.

    Passed to ``calculate_rare_class_affinity`` as its ``similarity_formula`` (which calls it with
    these keyword names), so the scorer's own top-k search produces the inputs. It is the third
    value of Sentinel's ``contrastive_components``, the one its explanations report.
    """
    from sentinel.score_formulae import contrastive_components

    return contrastive_components(similarities_topk_pos, similarities_topk_neg)[2]


def build_index(index_class, encoder: str, device: str, dtype: str):
    """A Sentinel index whose encoder runs on ``device`` in ``dtype``.

    Cooking is the positive class and weather the negative (as in the smoke test), so the index has
    24 examples. The steps are the ones ``SentinelLocalIndex.from_texts`` takes (load the encoder
    with its scaling function, embed each class with normalised embeddings, then the constructor),
    except that the encoder is loaded with ``use_cache=False``: Sentinel otherwise keeps one model
    per path in a module-level cache, so moving it to another device or dtype would change the
    model every later index in the process silently shares. The index embeddings come from the same
    configuration as the texts scored against them.
    """
    import torch
    from sentinel.embeddings.sbert import get_sentence_transformer_and_scaling_fn
    from sentinel.sentinel_local_index import DEFAULT_ENCODING_KWARGS

    from grooming_eval.synthetic_topics import COOKING, WEATHER

    model, scale_fn = get_sentence_transformer_and_scaling_fn(encoder, use_cache=False)
    model = model.to(device=device, dtype=getattr(torch, dtype))
    kwargs = dict(DEFAULT_ENCODING_KWARGS)

    def embed(texts):
        return torch.tensor(
            model.encode(texts, batch_size=BUILD_BATCH_SIZE, show_progress_bar=False, **kwargs)
        )

    return index_class(
        sentence_model=model,
        positive_embeddings=embed(COOKING),
        negative_embeddings=embed(WEATHER),
        encoding_additional_kwargs=kwargs,
        scale_fn=scale_fn,
        positive_corpus=list(COOKING),
        negative_corpus=list(WEATHER),
    )


def score(index, texts: list[str], batch_size: int):
    """(embeddings, scores, log ratios) of ``texts`` against ``index`` at ``batch_size``.

    The texts are encoded here, with the index's own encoding options plus the batch size, and the
    embeddings are handed to Sentinel's scorer. That is the same encode call the scorer makes
    internally, done once so the embeddings and both sets of scores come from the same pass. The
    scores are what Sentinel returns; the log ratios come from the same scorer with the log ratio as
    its formula and its cut-off switched off.
    """
    embeddings = index.sentence_model.encode(
        texts, batch_size=batch_size, show_progress_bar=False, **index.encoding_kwargs
    )

    def scores(**options):
        result = index.calculate_rare_class_affinity(
            texts, sample_embeddings=embeddings, explain=False, **options
        )
        return np.array([result.observation_scores[t] for t in texts])

    return (
        embeddings,
        scores(),
        scores(similarity_formula=log_ratio, min_score_to_consider=-np.inf),
    )


def measure(index, texts: list[str], device: str, dtype: str) -> Measurement:
    """Score ``texts`` against ``index`` at each batch size in ``BATCH_SIZES``, compare.

    The larger batch size is scored a second time as a control: same texts, same batch size, so
    whatever differs is run-to-run nondeterminism, which is not a batch-size effect. Raises
    ``ValueError`` if the texts are not unique, because Sentinel keys its scores by text.
    """
    if len(set(texts)) != len(texts):
        raise ValueError("texts must be unique: Sentinel keys scores by text")
    small, large = BATCH_SIZES
    emb_small, scores_small, ratio_small = score(index, texts, small)
    emb_large, scores_large, ratio_large = score(index, texts, large)
    _, _, ratio_again = score(index, texts, large)
    return Measurement(
        device=device,
        dtype=dtype,
        n_texts=len(texts),
        max_log_ratio_difference=max_abs_difference(ratio_small, ratio_large),
        max_score_difference=max_abs_difference(scores_small, scores_large),
        max_embedding_difference=max_abs_difference(emb_small, emb_large),
        n_threshold_flips=int(np.sum((ratio_small < THRESHOLD) != (ratio_large < THRESHOLD))),
        min_threshold_margin=float(np.min(np.abs(ratio_small - THRESHOLD))),
        repeat_log_ratio_difference=max_abs_difference(ratio_large, ratio_again),
        n_zero_scores=int(np.sum(scores_small == 0.0)),
    )


def environment() -> dict:
    """Versions and machine, so a number can be traced to what produced it."""
    import torch
    from fetch_encoder import REVISION  # the sibling script; its directory is on sys.path

    return {
        "packages": {name: version(name) for name in PACKAGES},
        "encoder_revision": REVISION,
        "python": platform.python_version(),
        "platform": f"{platform.system()} {platform.release()} {platform.machine()}",
        "torch_threads": torch.get_num_threads(),
        "mps_available": bool(torch.backends.mps.is_available()),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--output", type=Path, default=RESULT)
    parser.add_argument("--seed", type=int, default=SEED, help="seed of the generated texts")
    args = parser.parse_args(argv)

    import torch
    from fetch_encoder import DEST
    from sentinel.sentinel_local_index import SentinelLocalIndex

    from grooming_eval.synthetic_topics import make_texts

    texts = make_texts(N_TEXTS, seed=args.seed)
    measurements, skipped = [], []
    for device, dtype in CONFIGS:
        if device == "mps" and not torch.backends.mps.is_available():
            print(f"skipping {device} {dtype}: MPS is not available", file=sys.stderr)
            skipped.append({"device": device, "dtype": dtype})
            continue
        index = build_index(SentinelLocalIndex, str(DEST), device, dtype)
        m = measure(index, texts, device, dtype)
        measurements.append(
            {**asdict(m), "dtype_is_sentinels": (device, dtype) not in EXTRA_CONFIGS}
        )
        print(
            f"{device:>3} {dtype:<8} noise_floor {m.max_log_ratio_difference:.3e}  "
            f"returned score {m.max_score_difference:.3e}  "
            f"embedding {m.max_embedding_difference:.3e}  "
            f"repeat {m.repeat_log_ratio_difference:.3e}  flips {m.n_threshold_flips}  "
            f"margin {m.min_threshold_margin:.3e}  zero scores {m.n_zero_scores}/{m.n_texts}"
        )

    gate_row = next((r for r in measurements if (r["device"], r["dtype"]) == GATE_CONFIG), None)
    result = {
        "seed": args.seed,
        "n_texts": N_TEXTS,
        "batch_sizes": list(BATCH_SIZES),
        "index_build_batch_size": BUILD_BATCH_SIZE,
        **environment(),
        "noise_floor": gate_row
        and {
            "value": gate_row["max_log_ratio_difference"],
            "device": gate_row["device"],
            "dtype": gate_row["dtype"],
            "quantity": "log ratio",
        },
        "measurements": measurements,
        "skipped_configs": skipped,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
