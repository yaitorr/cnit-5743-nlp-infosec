"""Break Sentinel's PAN-2012 flags down by verbatim overlap with its index, length and authors,
and explain how its false-positive rates move from validation to test (TASK-38).

Reads TASK-11's per-message cache, the committed sweep's thresholds and the index's texts, which
are rebuilt from the data without encoding. Nothing is rescored. Run in environment B (or A),
which has Sentinel's aggregators:

    HF_HUB_OFFLINE=1 uv run --project envs/spike-b --locked \\
        python scripts/break_down_sentinel_pan2012.py --data data/pan2012

Writes the per-conversation rows under ``results/private/`` and the aggregates to
``results/sentinel_pan2012_breakdown.json``. The run fails unless the aggregates reproduce the
sweep's confusion counts (``sentinel_breakdown.reconcile``) and the rebuilt index matches the one
the sweep records. Only counts are printed: no text, author or conversation id.
"""

import argparse
import hashlib
import platform
import sys
from dataclasses import asdict
from pathlib import Path

import fetch_encoder

from grooming_eval.data import Split
from grooming_eval.data.pan2012 import Pan2012
from grooming_eval.data.splits import evaluation_split
from grooming_eval.evaluation import Slice, read_sweep
from grooming_eval.private_io import write_records
from grooming_eval.sentinel_breakdown import (
    ANALYSED,
    BAND_EDGES,
    BREAKDOWN_FILE,
    BREAKDOWN_SCHEMA,
    breakdown_document,
    facts,
    gap_by_mix,
    index_sides,
    point_key,
    recall_without_overlap,
    reconcile,
    tabulate,
    thresholds,
    write_breakdown,
)
from grooming_eval.sentinel_run import (
    SWEEP_FILE,
    fastest_device,
    fixed_settings,
    index_inputs,
    read_cache,
    sentinel_commit,
    texts_sha256,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA = REPO_ROOT / "data" / "pan2012"
CACHE = REPO_ROOT / "results" / "private" / "sentinel_pan2012_message_scores.jsonl.gz"
SWEEP = REPO_ROOT / "results" / SWEEP_FILE
OUTPUT = REPO_ROOT / "results" / BREAKDOWN_FILE
ROWS = REPO_ROOT / "results" / "private" / "sentinel_pan2012_breakdown_rows.jsonl.gz"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def say(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def environment() -> str:
    """The Python environment this run used, as a path from the repository root: for example
    ``envs/spike-b/.venv`` (B) or ``.venv-sentinel`` (A). Outside the repository, its directory
    name only, so no local path is committed."""
    prefix = Path(sys.prefix).resolve()
    try:
        return prefix.relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        return prefix.name


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--sweep", type=Path, default=SWEEP)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--rows", type=Path, default=ROWS)
    args = parser.parse_args()

    sweep = read_sweep(args.sweep)
    cut_offs = thresholds(sweep)

    say("rebuilding the evaluation split and the index's texts (no encoding)")
    pan = Pan2012(args.data)
    split = evaluation_split(pan)
    texts = index_inputs(split, pan.predators(Split.TRAIN)).texts
    recorded = sweep.meta.settings
    if (texts_sha256(texts.positive), texts_sha256(texts.negative)) != (
        recorded["harmful_texts_sha256"],
        recorded["benign_texts_sha256"],
    ):
        raise ValueError("the rebuilt index's texts differ from those the sweep records")
    sides = index_sides(texts)
    # Authors of the index side, the train conversations left after the carve-out (decision-103).
    index_authors = frozenset(m.author for c in split.index_side for m in c.messages)
    conversations = {c.id: c for c in (*split.validation, *split.test)}

    say("joining the cache with the split")
    expect = fixed_settings(encoder_revision=fetch_encoder.REVISION, device=fastest_device())
    with read_cache(args.cache, expect=expect, dataset=Pan2012.name) as (
        _provenance,
        records,
    ):
        rows = [
            facts(
                record,
                conversations[record.id],
                sides=sides,
                index_authors=index_authors,
                thresholds=cut_offs,
            )
            for record in records
        ]

    provenance = {"sweep_sha256": sha256(args.sweep), "cache_sha256": sha256(args.cache)}
    n_rows = write_records(
        (asdict(r) for r in rows),
        args.rows,
        kind="sentinel-breakdown-rows",
        schema=BREAKDOWN_SCHEMA,
        provenance=provenance,
    )
    say(f"wrote {n_rows} private rows")

    cells = tabulate(rows)
    reconcile(cells, sweep)
    say("the cells reproduce the sweep's confusion counts at every point, slice and anchor")

    keys = [point_key(p) for p in ANALYSED]
    meta = provenance | {
        "thresholds": cut_offs,
        "band_edges": list(BAND_EDGES),
        "n_harmful_only_texts": len(sides.harmful_only),
        "n_benign_texts": len(sides.benign),
        "n_index_authors": len(index_authors),
        "environment": environment(),
        "sentinel_commit": sentinel_commit(),
        "python": platform.python_version(),
    }
    document = breakdown_document(
        meta=meta,
        cells=cells,
        recall=[recall_without_overlap(cells, k, s) for k in keys for s in Slice],
        gaps=[gap_by_mix(cells, k, s) for k in keys for s in Slice],
    )
    write_breakdown(document, args.output)
    say(f"wrote {args.output.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
