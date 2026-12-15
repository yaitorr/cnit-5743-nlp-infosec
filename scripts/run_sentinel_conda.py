#!/usr/bin/env python3
"""Score CONDA with Sentinel and count its false flags (TASK-15, decisions 168 and 169).

Two steps, in environment A, where PAN-2012 was scored (``check_cache`` refuses a CONDA cache
whose environment, library versions or device differ from the sweep's), offline:

    HF_HUB_OFFLINE=1 UV_PROJECT_ENVIRONMENT=.venv-sentinel uv run python \\
        scripts/run_sentinel_conda.py score

* ``score``: check the CONDA copy against the one ``data/README.md`` records, rebuild PAN-2012's
  index texts and load the saved index, score every distinct CONDA text once, batched, and write
  each match's per-message log ratios to the private cache under ``results/private/``.
* ``tabulate``: flag every match at the committed PAN-2012 sweep's thresholds
  (``sentinel_breakdown.thresholds``), after ``check_cache`` has checked the cache against the
  sweep and the CONDA copy; write the per-match rows under ``results/private/`` and the counts to
  ``results/sentinel_conda_false_flags.json``. This is the first read of CONDA's scores.

Reuses ``run_sentinel_pan2012``'s split, index inputs and settings, so the index is the one that
scored PAN-2012. Progress is counts, timings and repo-relative paths: never text, ids, authors or
absolute paths.
"""

from __future__ import annotations

import argparse
import sys
import time
from dataclasses import asdict
from pathlib import Path

import break_down_sentinel_pan2012 as breakdown_script  # sibling scripts, on sys.path
import fetch_encoder
import run_sentinel_pan2012 as pan_script

from grooming_eval.data import Conversation, Split
from grooming_eval.data.conda import Conda, source
from grooming_eval.detectors.sentinel import per_position, scores_by_text
from grooming_eval.evaluation import read_sweep
from grooming_eval.pins import environment_pins
from grooming_eval.private_io import REPO_ROOT, write_records
from grooming_eval.sentinel_breakdown import index_sides, thresholds
from grooming_eval.sentinel_conda import (
    FILE,
    SCHEMA,
    check_cache,
    conda_cache_provenance,
    false_flags_document,
    false_flags_meta,
    match_facts,
    tabulate,
    texts_on_index,
    write_false_flags,
)
from grooming_eval.sentinel_run import (
    SCORER_OPTIONS,
    SWEEP_FILE,
    CachedConversation,
    fastest_device,
    fixed_settings,
    index_settings,
    load_index,
    read_cache,
    texts_sha256,
    write_cache,
)

CONDA = REPO_ROOT / "data" / "conda"
CACHE = REPO_ROOT / "results" / "private" / "sentinel_conda_message_scores.jsonl.gz"
ROWS = REPO_ROOT / "results" / "private" / "sentinel_conda_rows.jsonl.gz"
SWEEP = REPO_ROOT / "results" / SWEEP_FILE
OUTPUT = REPO_ROOT / "results" / FILE
DATASET = Conda.name

say, shown, texts_of = pan_script.say, pan_script.shown, pan_script.texts_of


def matches(conda: Path) -> list[Conversation]:
    return list(Conda(conda).conversations(Split.TEST))


def run_score(args: argparse.Namespace, root: Path) -> None:
    found = source(args.conda)  # before anything is scored: only the recorded copy
    prepared = pan_script.prepare(args.data)
    recorded = index_settings(pan_script.settings(), prepared.index.texts)
    index = load_index(args.index_dir, expect=recorded)
    conversations = matches(args.conda)
    on_index = texts_on_index(conversations, index_sides(prepared.index.texts))
    say(f"{len(conversations):,} matches; texts on the index: {on_index}")
    start = time.perf_counter()

    def progress(done: int, total: int) -> None:
        say(f"{done:,}/{total:,} distinct texts, {(time.perf_counter() - start) / 60:.1f} min")

    scores = scores_by_text(
        index,
        texts_of(conversations),
        chunk_size=pan_script.CHUNK,
        on_chunk=progress,
        **SCORER_OPTIONS,
    )
    records = (
        CachedConversation.from_conversation(c, per_position([m.text for m in c.messages], scores))
        for c in conversations
    )
    provenance = conda_cache_provenance(
        recorded,
        carve_out_counts=prepared.split.carve_out_counts,
        source=found,
        on_index=on_index,
        pins=environment_pins(pan_script.PACKAGES),
    )
    n = write_cache(records, args.cache, provenance=provenance, dataset=DATASET, root=root)
    say(f"cached {n:,} matches to {shown(args.cache)}")


def run_tabulate(args: argparse.Namespace, root: Path) -> None:
    sweep = read_sweep(args.sweep)
    cut_offs = thresholds(sweep)
    found = source(args.conda)

    say("rebuilding PAN-2012's index texts (no encoding)")
    texts = pan_script.prepare(args.data).index.texts
    recorded = sweep.meta.settings
    if (texts_sha256(texts.positive), texts_sha256(texts.negative)) != (
        recorded["harmful_texts_sha256"],
        recorded["benign_texts_sha256"],
    ):
        raise ValueError("the rebuilt index's texts differ from those the sweep records")
    sides = index_sides(texts)
    conda = Conda(args.conda)
    by_id = {c.id: c for c in conda.conversations(Split.TEST)}
    slang = conda.slang()

    say("joining the cache with the matches")
    expect = fixed_settings(encoder_revision=fetch_encoder.REVISION, device=fastest_device())
    with read_cache(args.cache, expect=expect, dataset=DATASET) as (provenance, records):
        check_cache(provenance, sweep=sweep.meta, source=found)
        rows = [
            match_facts(r, by_id[r.id], slang[r.id], sides=sides, thresholds=cut_offs)
            for r in records
        ]
    if missing := len(by_id.keys() - {r.id for r in rows}):
        raise ValueError(f"the cache lacks {missing} of CONDA's matches")

    digests = {
        "sweep_sha256": breakdown_script.sha256(args.sweep),
        "cache_sha256": breakdown_script.sha256(args.cache),
    }
    n_rows = write_records(
        (asdict(r) | {"band": r.band, "in_flagged_slice": r.in_flagged_slice} for r in rows),
        args.rows,
        kind="sentinel-conda-rows",
        schema=SCHEMA,
        provenance=digests,
        root=root,
    )
    say(f"wrote {n_rows:,} private rows to {shown(args.rows)}")
    meta = false_flags_meta(
        source=found, thresholds=cut_offs, environment=breakdown_script.environment(), **digests
    )
    write_false_flags(false_flags_document(meta=meta, cells=tabulate(rows)), args.output, root=root)
    say(f"wrote {shown(args.output)}")


def resolved(value: str) -> Path:
    return Path(value).resolve()


def parser() -> argparse.ArgumentParser:
    inputs = argparse.ArgumentParser(add_help=False)
    inputs.add_argument("--data", type=resolved, default=pan_script.DATA)  # PAN-2012
    inputs.add_argument("--conda", type=resolved, default=CONDA)
    inputs.add_argument("--cache", type=resolved, default=CACHE)

    main_parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    steps = main_parser.add_subparsers(required=True, metavar="step")
    score = steps.add_parser("score", parents=[inputs], help="score CONDA into the private cache")
    score.add_argument("--index-dir", type=resolved, default=pan_script.INDEX_DIR)
    score.set_defaults(run=run_score)
    count = steps.add_parser("tabulate", parents=[inputs], help="count false flags, commit them")
    count.add_argument("--sweep", type=resolved, default=SWEEP)
    count.add_argument("--rows", type=resolved, default=ROWS)
    count.add_argument("--output", type=resolved, default=OUTPUT)
    count.set_defaults(run=run_tabulate)
    return main_parser


def main(argv: list[str] | None = None, *, root: Path = REPO_ROOT) -> int:
    """``root`` is the checkout whose private directories the steps may write to; tests pass
    their temporary directory."""
    args = parser().parse_args(argv)
    args.run(args, root)
    return 0


if __name__ == "__main__":
    sys.exit(main())
