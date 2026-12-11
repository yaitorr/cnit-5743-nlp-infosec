"""The test-read gate in front of the PAN-2012 d1 run's test records (decision-118).

decision-106 forbids reading any PAN-2012 test result before the run stops, TASK-13 AC #2 requires
the rule frozen first, and TASK-39 AC #3 requires its sample check before any d1 test result is
read. The run's per-conversation files mix validation and test records, so for PAN-2012 this
module is the way to read them:

- ``validation_records`` opens only the files of the order's validation ids, at any time.
- ``open_gate`` checks the gate's conditions and returns a ``GatePass`` bound to one run folder
  and one order; ``test_records`` and ``combine_pan2012`` require it and refuse a gate opened for
  another folder or order. Python cannot forbid building a ``GatePass`` by hand; the point is that
  no code path reads a test record without passing through ``open_gate``. A test checks that no
  other module reads the PAN-2012 run folder with ``d1_run.read_run``.

The gate's conditions: (1) the run has stopped as decision-106 means it: its lock is free, and
either the clock is past ``STOP_AT`` or every id in the order is saved with no failed record still
due its end-of-order retry (a crash frees the lock too, so the lock alone is not a stop); (2) the
rule's fingerprint equals the gate file's; (3) the gate file records that TASK-39's step-1 check
was reported, which a team member attests; (4) the committed check document still hashes to the
SHA-256 the gate file records (decision-130). The gate file is committed
(``results/d1_pan2012_test_gate.json``): who opened the test set, when, and under which rule.

Once the gate has opened, ``combine_pan2012`` writes the run into one private cache
(``d1_run.combine_records``); TASK-17, TASK-18 and TASK-28 read that cache with
``d1_run.read_combined``, needing no live gate, since the cache exists only once the gate opened.

Orders are ``(group, id)`` pairs, as ``evaluation_order`` gives them, and must hash to the run's
``order_sha256``: a truncated or altered order is refused before any file is opened.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Final
from zoneinfo import ZoneInfo

from grooming_eval.alert_rule import AlertRule
from grooming_eval.d1_run import D1Record, utc_now
from grooming_eval.data.eval_subset import Group
from grooming_eval.private_io import REPO_ROOT

STOP_AT: Final = datetime(2026, 12, 14, 12, tzinfo=ZoneInfo("America/New_York"))
"""The PAN-2012 run's clock stop (decision-106). ``scripts/run_d1_pan2012.py`` uses this one."""

GATE_FILE: Final = REPO_ROOT / "results" / "d1_pan2012_test_gate.json"
GATE_SCHEMA: Final = 1
CHECK_SAMPLE: Final = REPO_ROOT / "results" / "sentinel_pan2012_check_sample.json"
"""TASK-39's committed step-1 check document; it records the SHA-256 of both Sentinel sweeps, so
its own hash covers all three files (decision-130)."""
COMBINED_CACHE: Final = REPO_ROOT / "results" / "private" / "d1_pan2012_answers.jsonl.gz"
"""Where ``combine_pan2012`` writes the PAN-2012 run by default; TASK-39 reads it from here."""
VALIDATION_GROUPS: Final = frozenset({Group.VALIDATION_NEGATIVES})
TEST_GROUPS: Final = frozenset({Group.TEST_POSITIVES, Group.TEST_NEGATIVES})
"""Every group in an order must be in one of the two sets; an unknown group is refused."""


class GateClosed(RuntimeError):
    """``open_gate`` refused. The message lists every unmet condition, never a score or an id."""


@dataclass(frozen=True, slots=True, kw_only=True)
class GateFile:
    """The committed record that the test set may be opened.

    ``rule_fingerprint`` and ``rule_commit`` name the frozen rule (decision-117's freeze);
    ``sample_check`` is ``"reported"`` once TASK-39's step-1 check is reported and any gap beyond
    its intervals investigated; ``check_sample_sha256`` is the SHA-256 hex of ``CHECK_SAMPLE`` as
    attested (decision-130); ``attested_by`` is the team member's GitHub handle, ``attested_on``
    the date. No conversation data.
    """

    rule_fingerprint: str
    rule_commit: str
    sample_check: str
    check_sample_sha256: str
    attested_by: str
    attested_on: date


@dataclass(frozen=True, slots=True, kw_only=True)
class GatePass:
    """Proof that ``open_gate`` passed, for one run folder (resolved) and one order (its hash),
    under one rule. Only ``open_gate`` makes one."""

    out_dir: Path
    order_sha256: str
    rule_fingerprint: str
    opened_at: datetime


def write_gate_file(gate: GateFile, path: Path = GATE_FILE) -> None:
    """Write ``gate`` as JSON with ``GATE_SCHEMA``. Refuses a path with a private directory
    anywhere on it, as ``write_sweep`` does (the file is meant to be committed), and a
    ``sample_check`` other than ``"reported"``."""
    raise NotImplementedError


def read_gate_file(path: Path = GATE_FILE) -> GateFile:
    """Read a gate file. Raises ``FileNotFoundError`` if there is none, ``ValueError`` on another
    schema or a missing field."""
    raise NotImplementedError


def run_stopped(
    out_dir: Path,
    order: Sequence[tuple[Group, str]],
    *,
    expect: Mapping[str, object],
    now: Callable[[], datetime] = utc_now,
) -> bool:
    """Whether the run writing ``out_dir`` has stopped as decision-106 means it:
    ``d1_run.lock_free`` and either ``now() >= STOP_AT`` or every id in ``order`` is saved and
    ``d1_run.retry_pending`` is false. Checks ``order`` against ``expect`` first."""
    raise NotImplementedError


def open_gate(
    out_dir: Path,
    order: Sequence[tuple[Group, str]],
    *,
    expect: Mapping[str, object],
    rule: AlertRule,
    gate_file: Path = GATE_FILE,
    check_sample: Path = CHECK_SAMPLE,
    now: Callable[[], datetime] = utc_now,
) -> GatePass:
    """Check decision-118's conditions and return a ``GatePass``, or raise ``GateClosed`` naming
    every one that fails: the run has not stopped, no gate file, a fingerprint other than
    ``rule``'s, a sample check not reported, a ``check_sample`` that is missing or does not hash to
    the gate file's ``check_sample_sha256`` (decision-130). Raises ``ValueError`` first if
    ``order`` does not hash to ``expect["order_sha256"]`` or holds a group in neither set."""
    raise NotImplementedError


def recorded_provenance(out_dir: Path, order: Sequence[tuple[Group, str]]) -> Mapping[str, object]:
    """The run's ``SCORING_KEYS``, read from the header of the first saved validation id in
    ``order`` (file names do not say which ids are validation, and decision-118 allows opening
    only validation files before the gate), so a reader that has no ``D1Detector`` (TASK-39's
    Sentinel steps) can pass the run's own provenance as ``expect``. Then checks that ``order``
    hashes to the recorded ``order_sha256``. Raises ``ValueError`` if no validation id is saved
    yet, or the order does not match.

    What it does not protect: an ``expect`` read from the run checks only that the run's files
    agree with one another, not that the run is the configuration meant. d1's own readers build
    ``expect`` from the detector and question set (``d1_run.scoring_provenance``). The order is
    still checked, because the caller rebuilds it from TASK-35's data, not from the run."""
    raise NotImplementedError


def realized_order(
    out_dir: Path, order: Sequence[tuple[Group, str]], *, expect: Mapping[str, object]
) -> list[tuple[Group, str]]:
    """The part of ``order`` the run has saved, from the record files' names alone: no record is
    opened, test or validation, so it reveals no status and no answer and may run before the gate
    (decision-128; TASK-39's step 1 keeps every realized conversation, decision-116).

    Checks ``order`` against ``expect["order_sha256"]`` and its groups, as every reader here does,
    then lists the ids that have a complete file (``d1_run._record_files``'s rule: names ending in
    ``.jsonl.gz`` and not starting with a dot, so the lock and ``.partial`` files are skipped) and
    returns ``realized(order, ids)``. Every status is a file, so names give the realized order
    but never a status: a failed record may later be replaced by its retry. Raises ``ValueError``
    where those checks fail.
    """
    raise NotImplementedError


def left_out_ids(
    cache: Path, *, expect: Mapping[str, object]
) -> Mapping[Group, tuple[frozenset[str], frozenset[str]]]:
    """Each group's ``(unreadable, failed)`` ids from the combined cache ``combine_pan2012`` wrote,
    which exists only once the gate has opened (decision-127): the one private list both
    detectors' subset sweeps leave out (decision-122), read here once for both, keeping no answer.
    Raises ``ValueError`` where ``d1_run.read_combined`` does; its messages give counts, never
    ids."""
    raise NotImplementedError


def validation_records(
    out_dir: Path, order: Sequence[tuple[Group, str]], *, expect: Mapping[str, object]
) -> list[D1Record]:
    """The saved records of the run's realized validation ids, in order.

    Checks ``order`` against ``expect["order_sha256"]`` and its groups, then which ids have a file
    (by name, opening none), and that they are the start of ``order`` (``realized``). Opens only
    validation files, through ``d1_run.read_run(ids=...)``. Raises ``ValueError`` where those
    checks fail, where ``read_run`` does, and if a record's group or split is not validation.
    """
    raise NotImplementedError


def test_records(
    out_dir: Path,
    order: Sequence[tuple[Group, str]],
    *,
    expect: Mapping[str, object],
    gate: GatePass,
) -> list[D1Record]:
    """The saved records of the run's realized test ids, in order. Raises ``GateClosed`` for a
    ``gate`` opened for another folder or order, before opening any file. Same checks as
    ``validation_records``, for test."""
    raise NotImplementedError


def combine_pan2012(
    out_dir: Path,
    cache: Path,
    order: Sequence[tuple[Group, str]],
    *,
    expect: Mapping[str, object],
    gate: GatePass,
    root: Path = REPO_ROOT,
) -> int:
    """``d1_run.combine_records`` for the PAN-2012 run, behind the gate (decision-118): raises
    ``GateClosed`` for a ``gate`` opened for another folder or order. Returns how many records the
    cache holds."""
    raise NotImplementedError
