"""Synthetic d1 runs for TASK-13 Track B's tests: records written straight to a run folder.

No model and no chat: a record is a few P(yes) rows. ``write_run`` saves records the way
``d1_run.run`` does (one file each, the run's provenance in every header), so the readers and the
gate are tested on the layout the real run leaves. ``opened`` records every gzip file opened, so a
test can show a test record was never read.
"""

import fcntl
import gzip
import json
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path

from grooming_eval import d1_run
from grooming_eval.alert_rule import QUESTION_IDS
from grooming_eval.d1_run import D1Record, Status, record_path, record_to_json
from grooming_eval.data import Split
from grooming_eval.data.eval_subset import Group
from grooming_eval.evaluation import Configuration, Slice
from grooming_eval.private_io import write_records
from grooming_eval.subset_check import (
    Inputs,
    PointCheck,
    SampleCheck,
    SubsetCheck,
    bonferroni_z,
    check_document,
)

QIDS = QUESTION_IDS
BACKGROUND = 0.1  # every answer of a plain row; q01 (age) is 0 unless set

SPLIT_LABEL = {
    Group.TEST_POSITIVES: (Split.TEST, True),
    Group.TEST_NEGATIVES: (Split.TEST, False),
    Group.VALIDATION_NEGATIVES: (Split.VALIDATION, False),
}


def row(**answers: float) -> tuple[float, ...]:
    """One prefix's P(yes) in ``QIDS`` order: ``BACKGROUND`` everywhere, q01 at 0, then
    ``answers`` (for example ``row(q06=0.9, q01=1.0)``)."""
    values = {q: BACKGROUND for q in QIDS} | {"q01": 0.0} | answers
    if unknown := values.keys() - set(QIDS):
        raise ValueError(f"not a question: {sorted(unknown)}")
    return tuple(values[q] for q in QIDS)


def record(
    cid: str,
    group: Group,
    rows: Sequence[Sequence[float]] = (),
    *,
    status: Status = Status.SCORED,
    attempts: int = 1,
    first_suspicious: int | None = None,
    multiple_authors: bool = True,
    split: Split | None = None,
) -> D1Record:
    """A record of ``group`` (split and label follow from it unless ``split`` overrides). A scored
    record defaults to one plain row; any other status has no rows."""
    default_split, label = SPLIT_LABEL[group]
    if status is Status.SCORED:
        rows = tuple(tuple(r) for r in rows) or (row(),)
    else:
        rows = ()
    return D1Record(
        id=cid,
        group=str(group),
        split=split or default_split,
        label=label,
        has_multiple_authors=multiple_authors,
        first_suspicious=first_suspicious,
        status=status,
        p_yes=tuple(rows),
        state_tokens=tuple(10 * n for n in range(1, len(rows) + 1)),
        input_tokens=tuple(100 * n for n in range(1, len(rows) + 1)),
        attempts=attempts,
    )


def order_of(records: Sequence[D1Record]) -> list[tuple[Group, str]]:
    return [(Group(r.group), r.id) for r in records]


def provenance(order: Sequence[tuple[Group, str]], **changes) -> dict[str, object]:
    """Every ``SCORING_KEYS`` value a run records, for ``order``. The order's hash is computed the
    way ``scoring_provenance`` computes it, independently of ``order_sha256``."""
    values = {
        "question_ids": list(QIDS),
        "questions_sha256": "q" * 64,
        "batch_size": 1,
        "window": None,
        "max_state_tokens": 15_360,
        "prefix_cap": 50,
        "order_sha256": d1_run._sha256([[str(g), cid] for g, cid in order]),
        "question_set_version": 4,
        "d1_revision": "rev-1",
        "device": "mps",
        "dtype": "float16",
        "render": "transcript",
    }
    assert values.keys() == d1_run.SCORING_KEYS
    return values | changes


def run_dir(root: Path) -> Path:
    return root / "results" / "private" / "d1-run"


def write_run(
    out: Path,
    records: Sequence[D1Record],
    order: Sequence[tuple[Group, str]],
    *,
    root: Path,
    expect: dict | None = None,
) -> dict[str, object]:
    """Save ``records`` into ``out`` as the runner would, under ``order``'s provenance (or
    ``expect``); return that provenance."""
    expect = expect or provenance(order)
    for r in records:
        write_records(
            [record_to_json(r)],
            record_path(out, r.id),
            kind=d1_run.RUN_KIND,
            schema=d1_run.RUN_SCHEMA,
            provenance=expect,
            root=root,
        )
    return expect


@contextmanager
def held_lock(out: Path) -> Iterator[None]:
    """Hold the run's lock as a live run does."""
    out.mkdir(parents=True, exist_ok=True)
    with open(out / d1_run.LOCK_FILE, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def poison(out: Path, ids) -> None:
    """Overwrite each id's record file with bytes no reader can parse, keeping its name: a reader
    that opens one fails loudly, whatever route it reads by, while file-name checks still see it."""
    for cid in ids:
        record_path(out, cid).write_bytes(b"not a record")


class Opened:
    """The names of every gzip file opened for reading while installed (``install`` with
    ``monkeypatch``). Writes, such as a test's own ``write_run``, are not reads and are left out."""

    def __init__(self) -> None:
        self.names: list[str] = []

    def install(self, monkeypatch) -> "Opened":
        real = gzip.open

        def spy(filename, mode="rb", *args, **kwargs):
            if not set(mode) & set("wax"):
                self.names.append(Path(filename).name)
            return real(filename, mode, *args, **kwargs)

        monkeypatch.setattr(gzip, "open", spy)
        return self

    def ids(self) -> set[str]:
        return {name.removesuffix(d1_run.SUFFIX) for name in self.names}


def check_sample_bytes(*, passed: bool = True, whole: bool = False) -> bytes:
    """A step-1 check document as TASK-39 commits it (schema 2, written as ``write_check``
    writes): one reported cell where every positive was reached. It passes when the sample's
    false-positive rate matches the full split's; ``passed=False`` puts the full split's rate
    outside the sample's interval, as a failing rerun would (decision-124). ``whole=True`` wraps
    it in the whole check, steps 2 and 3 included, which is not step 1's document. Counts only."""
    config = Configuration(detector="sentinel", score="clipped", aggregator="skewness")
    point = PointCheck(
        configuration=config,
        max_fpr=0.05,
        slice=Slice.FULL,
        reported=True,
        all_positives_reached=True,
        full_tp=8,
        full_n_positives=10,
        full_fp=5,
        full_n_negatives=100,
        sample_tp=8,
        sample_n_positives=10,
        sample_fp=5 if passed else 30,
        sample_n_negatives=100,
        full_precision=8 / 13,
        sample_precision=8 / 13 if passed else 8 / 38,
        z=bonferroni_z(1),
    )
    check: SampleCheck | SubsetCheck = SampleCheck(
        inputs=Inputs(
            full_sha256="0" * 64,
            sample_sha256="1" * 64,
            capped_sha256=None,
            comparison_sha256=None,
            realized={Group.TEST_POSITIVES: 10},
            realized_ids_sha256={Group.TEST_POSITIVES: "2" * 64},
        ),
        differences=(),
        points=(point,),
        below_floor=False,
    )
    if whole:
        check = SubsetCheck(sample=check, cap_change=(), threshold_change=(), excluded={})
    # write_check's encoding, without its path
    return (json.dumps(check_document(check), indent=2, allow_nan=False) + "\n").encode()
