#!/usr/bin/env python3
"""Run Sentinel on PAN-2012 (TASK-11): build the index, probe the cost, score, then sweep; then
TASK-39's check against d1's evaluation subset.

Subcommands, run in this order in environment A (decision-76), offline, on the fastest device the
machine has (decision-96):

    HF_HUB_OFFLINE=1 UV_PROJECT_ENVIRONMENT=.venv-sentinel uv run python \\
        scripts/run_sentinel_pan2012.py index

* ``index``: carve out validation (decisions 72, 80, 103), drop leaked chats (decisions 73, 81),
  build the index from train predators' messages against every distinct benign text (decisions 71,
  82), and save it under ``artifacts/``.
* ``probe``: time scoring on a hash-ordered sample of validation, once conversation by
  conversation and once batched across conversations, and extrapolate both to the full run.
* ``score``: every distinct validation and test text once, batched; each conversation's per-message
  log ratios go to the private cache under ``results/private/`` (decision-74).
* ``sweep``: from the cache alone, the four configurations over the shared grid fixed before the
  run (decision-76), written to ``results/sentinel_pan2012_sweep.json`` (``docs/sweep-format.md``).
* ``check-sample``: TASK-39's step 1, once d1's run has stopped and before its test-read gate
  (decision-128): the realized subset from the d1 run folder's file names, swept uncapped at the
  full split's thresholds, and checked against the full-split file (decision-124). Writes the
  sweep and the check beside it, prints the verdict and exits 1 if it failed. ``--provisional``
  rehearses it read only on a run still going (``--d1-run`` at the live folder): it prints the
  verdict and writes nothing, so no rehearsal sweep exists to be mistaken for the real one
  (decision-128).
* ``subset``: TASK-39's steps 2 and 3, after the gate has opened: the left-out ids from d1's
  combined cache (decisions 118 and 122), the ``check-cap`` and ``comparison`` sweeps, and the
  whole check. Refuses before any sweep unless the committed step-1 check passed and was computed
  from the committed full-split and step-1 sweeps as they are now (decision-130).

Across the two scripts, TASK-39's check runs in this order: ``check-sample`` here once d1's run has
stopped, then commit its sweep and check (a failing check is never committed, decision-134), then
``scripts/d1_pan2012_results.py gate`` and ``open`` (TASK-13), then ``subset`` here with
``--d1-cache`` at the combined cache ``open`` wrote, then commit its three files. ``--d1-run`` and
``--d1-cache`` default to this checkout's ``results/private/``; point them at the run's folder
where it lives elsewhere.

The split lives in ``grooming_eval.data.splits``, the pins in ``grooming_eval.pins``, the sweep
loop in ``grooming_eval.evaluation`` and the settings, the index and the configurations in
``grooming_eval.sentinel_run``, for the tasks that reuse them (decision-98); this script reads the
data, reports progress and writes the files. ``sweep``, ``check-sample`` and ``subset`` write
committed files, which hold counts, rates, settings and digests (decision-40). Progress is counts,
timings and repo-relative paths: never text, ids, authors or absolute paths.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

import fetch_encoder  # the sibling script; its directory is on sys.path

from grooming_eval import d1_results
from grooming_eval.data import Conversation, Split
from grooming_eval.data.eval_subset import Group
from grooming_eval.data.hash_order import hash_order
from grooming_eval.data.pan2012 import Pan2012
from grooming_eval.data.splits import EvaluationSplit, evaluation_split
from grooming_eval.detectors.sentinel import SentinelDetector, per_position, scores_by_text
from grooming_eval.evaluation import (
    CHECK_CAP,
    CHECK_SAMPLE,
    COMPARISON,
    FULL_SPLIT,
    Configuration,
    Evaluation,
    Sampling,
    SweepFile,
    SweepMeta,
    read_sweep,
    subset_sampling,
    write_sweep,
)
from grooming_eval.pins import environment_pins
from grooming_eval.private_io import REPO_ROOT
from grooming_eval.sentinel_run import (
    CHECK_CAP_SWEEP_FILE,
    CHECK_SAMPLE_SWEEP_FILE,
    CLIP_CUT_OFF,
    NEAR_TOLERANCE_MULTIPLE,
    SCORER_OPTIONS,
    SUBSET_SWEEP_FILE,
    SWEEP_FILE,
    CachedConversation,
    IndexInputs,
    build_index,
    cache_provenance,
    fastest_device,
    fixed_settings,
    index_inputs,
    index_settings,
    load_index,
    noise_floor,
    read_cache,
    sentinel_sweep,
    sweep_meta,
    write_cache,
)
from grooming_eval.sentinel_subset import subset_order, subset_sweep
from grooming_eval.subset_check import (
    SUBSET_CHECK_FILE,
    SampleCheck,
    check_from_document,
    sample_check,
    subset_check,
    write_check,
)

if TYPE_CHECKING:
    from sentinel.sentinel_local_index import SentinelLocalIndex

DATA = REPO_ROOT / "data" / "pan2012"
INDEX_DIR = REPO_ROOT / "artifacts" / "sentinel" / "pan2012"
CACHE = REPO_ROOT / "results" / "private" / "sentinel_pan2012_message_scores.jsonl.gz"
SWEEP = REPO_ROOT / "results" / SWEEP_FILE
D1_RUN = REPO_ROOT / "results" / "private" / "d1_pan2012"  # TASK-13's run folder
EVAL_COUNTS = REPO_ROOT / "results" / "pan2012_eval_subset_counts.json"  # TASK-35
CHECK_SAMPLE_SWEEP = REPO_ROOT / "results" / CHECK_SAMPLE_SWEEP_FILE
SAMPLE_CHECK = d1_results.CHECK_SAMPLE  # one path: d1's gate checks this file (decision-130)
CHECK_CAP_SWEEP = REPO_ROOT / "results" / CHECK_CAP_SWEEP_FILE
COMPARISON_SWEEP = REPO_ROOT / "results" / SUBSET_SWEEP_FILE
SUBSET_CHECK = REPO_ROOT / "results" / SUBSET_CHECK_FILE
NOISE_FLOOR = REPO_ROOT / "results" / "sentinel_noise_floor.json"

CHUNK = 4096  # distinct texts per call to Sentinel: sets progress granularity, not the scores
PROBE_SALT = "grooming-eval/sentinel-probe/v1"
PROBE_CONVERSATIONS = 500  # batched path
PROBE_ONE_BY_ONE = 20  # conversation-by-conversation path: each call searches the whole index
PACKAGES = ("torch", "sentence-transformers", "transformers", "numpy")


# --- Shared by every step ----------------------------------------------------------------------


class Prepared(NamedTuple):
    """What every step derives from the dataset, the same way each time."""

    split: EvaluationSplit
    index: IndexInputs

    @property
    def held_out(self) -> tuple[Conversation, ...]:
        """Validation, then test: every conversation Sentinel scores."""
        return (*self.split.validation, *self.split.test)


def prepare(data: Path) -> Prepared:
    """The evaluation split (shared with every detector), then the index's inputs from it."""
    pan = Pan2012(data)
    split = evaluation_split(pan)
    return Prepared(split=split, index=index_inputs(split, pan.predators(Split.TRAIN)))


def settings() -> dict[str, object]:
    """``fixed_settings`` under the pinned encoder on the fastest device here, refused unless the
    encoder's files are at the pin."""
    if stale := fetch_encoder.files_not_at_revision():
        raise ValueError(f"encoder files {stale} are not at the pinned revision; fetch it again")
    return fixed_settings(encoder_revision=fetch_encoder.REVISION, device=fastest_device())


def texts_of(conversations: Sequence[Conversation]) -> Iterator[str]:
    return (m.text for c in conversations for m in c.messages)


def shown(path: Path) -> str:
    """``path`` as printed: repo-relative where it can be, else its name (no user directories)."""
    return str(path.relative_to(REPO_ROOT)) if path.is_relative_to(REPO_ROOT) else path.name


def say(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


# --- Steps -------------------------------------------------------------------------------------


def run_index(args: argparse.Namespace, root: Path) -> None:
    prepared = prepare(args.data)
    say(f"{prepared.split.carve_out_counts}\n{prepared.index.leakage}\n{prepared.index.texts}")
    start = time.perf_counter()
    build_index(
        prepared.index.texts,
        args.index_dir,
        encoder=fetch_encoder.DEST,
        settings=settings(),
        root=root,
    )
    say(f"index built and saved to {shown(args.index_dir)} in {time.perf_counter() - start:.0f} s")


@dataclass(frozen=True, slots=True, kw_only=True)
class Probe:
    """Timings of both ways of scoring on one sample, and how far their log ratios differ."""

    seconds_per_conversation: float  # one conversation per call to Sentinel
    seconds_per_text: float  # distinct texts batched across conversations
    max_difference: float  # largest |log ratio| difference over the one-by-one conversations


def probe(prepared: Prepared, index: SentinelLocalIndex) -> Probe:
    """Score the same hash-ordered validation sample both ways (batching changes only the
    encoder's batches, so the difference should sit within the noise floor, decision-35)."""
    by_id = {c.id: c for c in prepared.split.validation}
    sample = [by_id[i] for i in hash_order(PROBE_SALT, by_id)[:PROBE_CONVERSATIONS]]
    one_by_one = sample[:PROBE_ONE_BY_ONE]

    detector = SentinelDetector(index, aggregator=max, name="probe", **SCORER_OPTIONS)
    start = time.perf_counter()
    separate = [detector.message_scores(c.messages) for c in one_by_one]
    per_conversation = (time.perf_counter() - start) / len(one_by_one)

    start = time.perf_counter()
    scores = scores_by_text(index, texts_of(sample), chunk_size=CHUNK, **SCORER_OPTIONS)
    per_text = (time.perf_counter() - start) / len(scores)
    batched = [per_position([m.text for m in c.messages], scores) for c in one_by_one]
    return Probe(
        seconds_per_conversation=per_conversation,
        seconds_per_text=per_text,
        max_difference=max(
            abs(a - b)
            for s, t in zip(separate, batched, strict=True)
            for a, b in zip(s, t, strict=True)
        ),
    )


def run_probe(args: argparse.Namespace, root: Path) -> None:
    prepared = prepare(args.data)
    index = load_index(args.index_dir, expect=index_settings(settings(), prepared.index.texts))
    result = probe(prepared, index)
    held_out = prepared.held_out
    n_conversations = len(held_out)
    n_texts = len(set(texts_of(held_out)))
    say(
        f"one by one: {result.seconds_per_conversation:.2f} s per conversation x "
        f"{n_conversations:,} conversations = about "
        f"{result.seconds_per_conversation * n_conversations / 3600:.1f} h\n"
        f"batched: {result.seconds_per_text * 1000:.2f} ms per distinct text x {n_texts:,} "
        f"distinct texts = about {result.seconds_per_text * n_texts / 3600:.1f} h\n"
        f"largest log-ratio difference between the two on {PROBE_ONE_BY_ONE} conversations: "
        f"{result.max_difference:.2e}"
    )


def run_score(args: argparse.Namespace, root: Path) -> None:
    prepared = prepare(args.data)
    recorded = index_settings(settings(), prepared.index.texts)
    held_out = prepared.held_out
    index = load_index(args.index_dir, expect=recorded)
    start = time.perf_counter()

    def progress(done: int, total: int) -> None:
        elapsed = time.perf_counter() - start
        left = elapsed / done * (total - done)
        say(f"{done:,}/{total:,} distinct texts, {elapsed / 60:.1f} min, {left / 60:.0f} min left")

    scores = scores_by_text(
        index, texts_of(held_out), chunk_size=CHUNK, on_chunk=progress, **SCORER_OPTIONS
    )
    records = (
        CachedConversation.from_conversation(c, per_position([m.text for m in c.messages], scores))
        for c in held_out
    )
    provenance = cache_provenance(
        recorded,
        carve_out_counts=prepared.split.carve_out_counts,
        leakage_counts=prepared.index.leakage,
        pins=environment_pins(PACKAGES),
    )
    n = write_cache(records, args.cache, provenance=provenance, dataset=Pan2012.name, root=root)
    say(f"cached {n:,} conversations to {shown(args.cache)}")


class SweepInputs(NamedTuple):
    """What every sweep reads from the cache, the same way for the full split and the subset, so
    step 1's settings can equal the full split's (decision-124 point 3)."""

    records: list[CachedConversation]
    meta: SweepMeta
    near_tolerance: float


def cached_sweep_inputs(args: argparse.Namespace) -> SweepInputs:
    # No encoder is needed here, but the cache must come from this device class (decision-96).
    expected = fixed_settings(encoder_revision=fetch_encoder.REVISION, device=fastest_device())
    with read_cache(args.cache, expect=expected, dataset=Pan2012.name) as (provenance, records):
        records = list(records)
    floor = noise_floor(json.loads(args.noise_floor.read_text(encoding="utf-8")), provenance)
    meta = sweep_meta(
        provenance,
        dataset=Pan2012.name,
        extra={
            "noise_floor": floor,
            # Clipped scores jump at the cut-off (decision-97).
            "clip_cut_off": CLIP_CUT_OFF,
        },
    )
    return SweepInputs(records, meta, NEAR_TOLERANCE_MULTIPLE * floor)


def progress_reporter() -> Callable[[Configuration, int], None]:
    start = time.perf_counter()

    def progress(configuration: Configuration, n_rows: int) -> None:
        nonlocal start
        say(f"{configuration}: {n_rows} rows in {time.perf_counter() - start:.0f} s")
        start = time.perf_counter()

    return progress


def run_sweep(args: argparse.Namespace, root: Path) -> None:
    inputs = cached_sweep_inputs(args)
    sweep_file = sentinel_sweep(
        inputs.records,
        evaluation=FULL_SPLIT,  # the subset's evaluations are TASK-39's separate steps
        sampling=None,
        meta=inputs.meta,
        near_tolerance=inputs.near_tolerance,
        on_swept=progress_reporter(),
    )
    write_sweep(sweep_file, args.output)
    say(
        f"wrote {len(sweep_file.rows)} rows and {len(sweep_file.curves)} curves to "
        f"{shown(args.output)}"
    )


# --- TASK-39: the subset sweeps and the full-versus-subset check --------------------------------


def run_check_sample(args: argparse.Namespace, root: Path) -> None:
    """Step 1 (decisions 116, 124 and 128): ``sentinel_subset.subset_order``, then
    ``d1_results.recorded_provenance(run, order)`` as ``expect``, ``d1_results.realized_order``
    with it, a sampling with no exclusions, ``sentinel_subset.subset_sweep`` under
    ``CHECK_SAMPLE``, then ``subset_check.sample_check`` against the committed full split.
    Refuses unless d1's run has stopped (``d1_results.run_stopped``), except with
    ``--provisional``, which writes nothing. A check that fails is still written, so the failure
    is on record (decision-134), and the step exits 1."""
    inputs = cached_sweep_inputs(args)
    order = subset_order(inputs.records)
    expect = d1_results.recorded_provenance(args.d1_run, order)
    if not args.provisional and not d1_results.run_stopped(args.d1_run, order, expect=expect):
        raise SystemExit(
            "d1's run has not stopped; rehearse with --provisional, which writes nothing"
        )
    realized = d1_results.realized_order(args.d1_run, order, expect=expect)
    sampling = subset_sampling(
        json.loads(args.eval_counts.read_text(encoding="utf-8")),
        realized,
        unreadable=set(),  # step 1 keeps them (decision-116)
        failed=set(),
    )
    sweep_file = subset_sweep(
        inputs.records,
        realized,
        evaluation=CHECK_SAMPLE,
        sampling=sampling,
        meta=inputs.meta,
        near_tolerance=inputs.near_tolerance,
        on_swept=progress_reporter(),
    )
    check = sample_check(read_sweep(args.full), sweep_file)
    report(check)
    if args.provisional:
        say("provisional: nothing written")
    else:
        write_sweep(sweep_file, args.check_sample_sweep)
        write_check(check, args.check_sample)  # after the sweep, whose digest it records
        say(f"wrote {shown(args.check_sample_sweep)} and {shown(args.check_sample)}")
    if not check.passed:
        raise SystemExit(1)


def comparison_selection(
    records: Sequence[CachedConversation], *, d1_run: Path, d1_cache: Path, eval_counts: Path
) -> tuple[list[tuple[Group, str]], Sampling]:
    """The realized order d1 walked (from ``d1_run``'s file names) and the sampling of steps 2
    and 3, with d1's unreadable and failed ids (from its combined cache ``d1_cache``) left out:
    one place builds them, so every reader of the comparison records chooses them alike."""
    order = subset_order(records)
    expect = d1_results.recorded_provenance(d1_run, order)
    realized = d1_results.realized_order(d1_run, order, expect=expect)
    unreadable, failed = d1_results.left_out_union(d1_results.left_out_ids(d1_cache, expect=expect))
    sampling = subset_sampling(
        json.loads(eval_counts.read_text(encoding="utf-8")),
        realized,
        unreadable=unreadable,
        failed=failed,
    )
    return realized, sampling


def run_subset(args: argparse.Namespace, root: Path) -> None:
    """Steps 2 and 3: the left-out ids from d1's combined cache (``d1_results.left_out_ids``,
    which exists only once the gate has opened, decision-127), one sampling for both steps, the
    ``CHECK_CAP`` and ``COMPARISON`` sweeps, then the whole check (``subset_check.subset_check``)
    over the committed step-1 sweep and these two. First, before any sweep, refuses unless the
    committed step-1 check passed and was computed from the committed full-split and step-1 sweeps
    as they are now (their digests, decision-130), and step 1 still passes on them."""
    full, sample = read_sweep(args.full), read_sweep(args.check_sample_sweep)
    step_1 = sample_check(full, sample)  # before the sweeps, which take hours
    committed = check_from_document(json.loads(args.check_sample.read_text(encoding="utf-8")))
    digests = {
        "the full split": (args.full, committed.inputs.full_sha256),
        "step 1": (args.check_sample_sweep, committed.inputs.sample_sha256),
    }
    for name, (path, recorded) in digests.items():
        # The file's own bytes, so a sweep that does not read back byte for byte is caught too.
        if sha256(path.read_bytes()).hexdigest() != recorded:
            raise SystemExit(f"{name}'s sweep is not the one the committed check saw")
    report(step_1)
    if not (step_1.passed and committed.passed):
        raise SystemExit("step 1 does not pass, so nothing is written")
    inputs = cached_sweep_inputs(args)
    realized, sampling = comparison_selection(
        inputs.records, d1_run=args.d1_run, d1_cache=args.d1_cache, eval_counts=args.eval_counts
    )

    def swept(evaluation: Evaluation) -> SweepFile:
        return subset_sweep(
            inputs.records,
            realized,
            evaluation=evaluation,
            sampling=sampling,  # one sampling for both steps, so one left-out list
            meta=inputs.meta,
            near_tolerance=inputs.near_tolerance,
            on_swept=progress_reporter(),
        )

    capped, comparison = swept(CHECK_CAP), swept(COMPARISON)
    check = subset_check(full, sample, capped, comparison)
    write_sweep(capped, args.check_cap_sweep)
    write_sweep(comparison, args.comparison_sweep)
    write_check(check, args.subset_check)
    say(
        f"wrote {shown(args.check_cap_sweep)}, {shown(args.comparison_sweep)} and "
        f"{shown(args.subset_check)}"
    )


def report(check: SampleCheck) -> None:
    """Step 1's verdict as counts: no id, no row."""
    reported = [p for p in check.points if p.reported]
    failing = sum(not p.passed for p in reported)
    say(
        f"sample check {'passed' if check.passed else 'FAILED'}: {failing} of {len(reported)} "
        f"reported cells outside at z = {check.z:.3f} (family {check.family}), "
        f"{len(check.differences)} settings differ"
        + (" (below the floor)" if check.below_floor else "")
    )


# --- Command line ------------------------------------------------------------------------------


def resolved(value: str) -> Path:
    return Path(value).resolve()  # steps change directory to the repo root around Sentinel


def parser() -> argparse.ArgumentParser:
    data = argparse.ArgumentParser(add_help=False)
    data.add_argument("--data", type=resolved, default=DATA)
    data.add_argument("--index-dir", type=resolved, default=INDEX_DIR)
    cache = argparse.ArgumentParser(add_help=False)
    cache.add_argument("--cache", type=resolved, default=CACHE)

    main_parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    steps = main_parser.add_subparsers(required=True, metavar="step")
    for name, run, parents, summary in (
        ("index", run_index, [data], "carve out, check leakage, build and save the index"),
        ("probe", run_probe, [data], "time both ways of scoring on a validation sample"),
        ("score", run_score, [data, cache], "score every held-out text into the private cache"),
    ):
        steps.add_parser(name, parents=parents, help=summary).set_defaults(run=run)
    swept = argparse.ArgumentParser(add_help=False, parents=[cache])
    swept.add_argument("--noise-floor", type=resolved, default=NOISE_FLOOR)
    subset = argparse.ArgumentParser(add_help=False, parents=[swept])
    subset.add_argument("--full", type=resolved, default=SWEEP)  # the committed full split
    subset.add_argument("--d1-run", type=resolved, default=D1_RUN)
    subset.add_argument("--eval-counts", type=resolved, default=EVAL_COUNTS)
    subset.add_argument("--check-sample-sweep", type=resolved, default=CHECK_SAMPLE_SWEEP)
    subset.add_argument("--check-sample", type=resolved, default=SAMPLE_CHECK)
    sweep_step = steps.add_parser(
        "sweep", parents=[swept], help="sweep the grid from the cache into the committed file"
    )
    sweep_step.set_defaults(run=run_sweep)
    sweep_step.add_argument("--output", type=resolved, default=SWEEP)
    check_step = steps.add_parser(
        "check-sample", parents=[subset], help="TASK-39 step 1, before d1's test-read gate"
    )
    check_step.set_defaults(run=run_check_sample)
    check_step.add_argument("--provisional", action="store_true")
    subset_step = steps.add_parser(
        "subset", parents=[subset], help="TASK-39 steps 2 and 3, after the gate has opened"
    )
    subset_step.set_defaults(run=run_subset)
    subset_step.add_argument("--check-cap-sweep", type=resolved, default=CHECK_CAP_SWEEP)
    subset_step.add_argument("--comparison-sweep", type=resolved, default=COMPARISON_SWEEP)
    subset_step.add_argument("--subset-check", type=resolved, default=SUBSET_CHECK)
    subset_step.add_argument("--d1-cache", type=resolved, default=d1_results.COMBINED_CACHE)
    return main_parser


def main(argv: list[str] | None = None, *, root: Path = REPO_ROOT) -> int:
    """``root`` is the checkout whose private directories ``index`` and ``score`` may write to;
    tests pass their temporary directory."""
    args = parser().parse_args(argv)
    args.run(args, root)
    return 0


if __name__ == "__main__":
    sys.exit(main())
