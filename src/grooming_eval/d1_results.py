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
was reported, which a team member attests; (4) the committed check document records a passing
step-1 check (decision-134, ``require_passing_check``) and still hashes to the SHA-256 the gate
file records (decision-130). ``open_gate`` is where these are enforced: the gate command checks
(4) before it writes a gate file, but a gate file written any other way is only stopped here.
The gate file is committed (``results/d1_pan2012_test_gate.json``): who opened the test set,
when, and under which rule.

Once the gate has opened, ``combine_pan2012`` writes the run into one private cache
(``d1_run.combine_records``); TASK-17, TASK-18 and TASK-28 read that cache with
``d1_run.read_combined``, needing no live gate, since the cache exists only once the gate opened.

Orders are ``(group, id)`` pairs, as ``evaluation_order`` gives them, and must hash to the run's
``order_sha256``: a truncated or altered order is refused before any file is opened.
"""

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, fields
from datetime import date, datetime
from fractions import Fraction
from pathlib import Path
from typing import Final
from zoneinfo import ZoneInfo

from grooming_eval import d1_run
from grooming_eval.alert_rule import AlertRule
from grooming_eval.d1_run import D1Record, Status, utc_now
from grooming_eval.data import Split
from grooming_eval.data.eval_subset import Group, realized
from grooming_eval.private_io import REPO_ROOT, is_private, read_records
from grooming_eval.questions import load as load_questions
from grooming_eval.report import Rate
from grooming_eval.subset_check import SampleCheck, check_from_document

STOP_AT: Final = datetime(2026, 12, 14, 12, tzinfo=ZoneInfo("America/New_York"))
"""The PAN-2012 run's clock stop (decision-106). ``scripts/run_d1_pan2012.py`` uses this one."""

GATE_FILE: Final = REPO_ROOT / "results" / "d1_pan2012_test_gate.json"
SWEEP_FILE: Final = REPO_ROOT / "results" / "d1_pan2012_sweep.json"
AGE_SHARE_FILE: Final = REPO_ROOT / "results" / "d1_pan2012_age_share.json"
"""The committed test read: the sweep and q01's share per group. The results page reads both."""
QUESTION_SHARE_FILE: Final = REPO_ROOT / "results" / "d1_pan2012_question_share.json"
"""The post-hoc check of each question's yes share per group, run after the test read (TASK-13)."""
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


def read_question_share(path: Path = QUESTION_SHARE_FILE) -> dict[str, dict[str, Rate]]:
    """Question id -> group -> how many scored conversations its highest P(yes) reached yes on,
    for exactly the shipped question set.

    The file stores each share rounded to 4 decimals, not the count. A count below 10,000 is the
    only one that rounds back to its share, so it is recovered exactly; a larger group, or a share
    no count rounds to, is refused rather than plotted from a guess."""
    document = json.loads(path.read_text(encoding="utf-8"))
    shipped = {q.id for q in load_questions().questions}
    if set(document["questions"]) != shipped:
        raise ValueError(f"{path.name} covers other questions than the shipped set")
    shares: dict[str, dict[str, Rate]] = {}
    for question, groups in document["questions"].items():
        shares[question] = {}
        for group, values in groups.items():
            n, share = values["n_scored"], values["share_highest_yes"]
            k = round(share * n)
            if not 0 < n < 10_000 or round(k / n, 4) != share:
                raise ValueError(f"{question} {group}: no count of {n:,} rounds to {share}")
            shares[question][group] = Rate(k, n)
    return shares


SATURATION: Final = Fraction(4, 5)
"""The share of both harmless groups at or above which a question says yes on almost everything."""


@dataclass(frozen=True, slots=True)
class QuestionFindings:
    """What the post-hoc question-share check shows, as question ids in the set's order. Each
    criterion is descriptive and was chosen after the test read (TASK-13); nothing here tests a
    hypothesis or changes the frozen rule."""

    alert_driving: tuple[str, ...]
    """The questions that drive alerts."""
    alert_not_higher: tuple[str, ...]
    """Of those, the ones that say yes no more often on grooming than on harmless test chats."""
    separating: tuple[str, ...]
    """Yes on grooming beyond both harmless groups' Wilson intervals, however small the gap."""
    test_only: tuple[str, ...]
    """Beyond harmless test chats' interval, but no more often than on validation chats, where
    the thresholds are set."""
    saturated: tuple[str, ...]
    """Yes on at least ``SATURATION`` of both harmless groups, and no more often on grooming than
    on harmless test chats."""
    validation_higher: tuple[str, ...]
    """Yes more often on harmless validation chats than on harmless test chats."""


def question_findings(shares: Mapping[str, Mapping[str, Rate]]) -> QuestionFindings:
    """``QuestionFindings`` from ``read_question_share``'s shares, which are each question's
    highest answer over a chat's prefixes."""
    roles = {q.id: q.role for q in load_questions().questions}
    pos, test, val = Group.TEST_POSITIVES, Group.TEST_NEGATIVES, Group.VALIDATION_NEGATIVES

    def share(question: str, group: Group) -> Fraction:
        rate = shares[question][group]
        return Fraction(rate.k, rate.n)

    def above(question: str, harmless: Group) -> bool:
        return shares[question][pos].wilson()[0] > shares[question][harmless].wilson()[1]

    alert_driving = tuple(q for q in roles if roles[q] == "alert-driving")
    return QuestionFindings(
        alert_driving=alert_driving,
        alert_not_higher=tuple(q for q in alert_driving if share(q, pos) <= share(q, test)),
        separating=tuple(q for q in roles if above(q, test) and above(q, val)),
        test_only=tuple(q for q in roles if above(q, test) and share(q, pos) <= share(q, val)),
        saturated=tuple(
            q
            for q in roles
            if min(share(q, test), share(q, val)) >= SATURATION and share(q, pos) <= share(q, test)
        ),
        validation_higher=tuple(q for q in roles if share(q, val) > share(q, test)),
    )


def write_gate_file(gate: GateFile, path: Path = GATE_FILE) -> None:
    """Write ``gate`` as JSON with ``GATE_SCHEMA``. Refuses a path with a private directory
    anywhere on it, as ``write_sweep`` does (the file is meant to be committed), and a
    ``sample_check`` other than ``"reported"``."""
    if any(is_private(path, root=ancestor) for ancestor in path.absolute().parents):
        raise ValueError(
            f"{path} is in a private directory; the gate file is meant to be committed"
        )
    if gate.sample_check != "reported":
        raise ValueError(f"sample_check is {gate.sample_check!r}, not 'reported'")
    document = {"schema": GATE_SCHEMA, **asdict(gate), "attested_on": gate.attested_on.isoformat()}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def read_gate_file(path: Path = GATE_FILE) -> GateFile:
    """Read a gate file. Raises ``FileNotFoundError`` if there is none, ``ValueError`` on another
    schema or a missing field."""
    document = json.loads(path.read_text(encoding="utf-8"))
    if document.get("schema") != GATE_SCHEMA:
        raise ValueError(f"{path.name}: schema {document.get('schema')!r}, expected {GATE_SCHEMA}")
    names = [f.name for f in fields(GateFile)]
    if missing := [n for n in names if n not in document]:
        raise ValueError(f"{path.name}: lacks {', '.join(missing)}")
    values = {n: document[n] for n in names}
    return GateFile(**values | {"attested_on": date.fromisoformat(values["attested_on"])})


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
    _check_order(order, expect)
    if not d1_run.lock_free(out_dir):
        return False
    if now() >= STOP_AT:
        return True
    if not {cid for _, cid in order} <= d1_run.saved_ids(out_dir):
        return False  # not all saved: no file needs opening to know the run has not stopped
    return not d1_run.retry_pending(out_dir, expect=expect)


def require_passing_check(data: bytes, name: str) -> None:
    """Raise ``ValueError`` unless ``data``, the check document ``name``'s bytes, records a
    passing step-1 check: a ``SampleCheck`` in ``subset_check``'s current format
    (``CHECK_SCHEMA``) whose verdict is a pass (decision-134). ``check_from_document`` recomputes
    the verdict from the counts, so a stored verdict edited by hand is refused. The message names
    ``name`` and the reason, never an id or a path.

    The caller hashes the same ``data`` it checked, so a rerun that replaces the file between the
    check and the hash cannot be attested. A change to the document's format closes a gate
    attested under the old one, until step 1 is rerun and attested again."""
    try:
        check = check_from_document(json.loads(data))
    except (ValueError, ArithmeticError, RecursionError) as unreadable:
        raise ValueError(
            f"the check document {name} is not a readable check: {unreadable}"
        ) from None
    if not isinstance(check, SampleCheck):
        raise ValueError(f"the check document {name} is not step 1's sample check")
    if not check.passed:
        raise ValueError(f"the check document {name} records a failed check (decision-134)")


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
    ``rule``'s, a sample check not reported, a check document (``check_sample``) that is missing,
    does not record a passing step-1 check (decision-134), or does not hash to the gate file's
    ``check_sample_sha256`` (decision-130). Raises
    ``ValueError`` first if ``order`` does not hash to ``expect["order_sha256"]`` or holds a group
    in neither set."""
    _check_order(order, expect)
    unmet = []
    if not run_stopped(out_dir, order, expect=expect, now=now):
        unmet.append("the run has not stopped (decision-106)")
    try:
        gate = read_gate_file(gate_file)
    except FileNotFoundError:
        gate = None
        unmet.append(f"no gate file at {gate_file.name}")
    except (ValueError, TypeError) as unreadable:  # TypeError: a field of the wrong JSON type
        gate = None
        unmet.append(f"the gate file {gate_file.name} is unreadable: {unreadable}")
    if gate is not None:
        if gate.rule_fingerprint != rule.fingerprint():
            unmet.append(f"the gate file's rule fingerprint is not {rule.name}'s")
        if gate.sample_check != "reported":
            unmet.append("the gate file does not record the sample check as reported")
    if not check_sample.is_file():
        unmet.append(f"no check document at {check_sample.name} (decision-130)")
    else:
        data = check_sample.read_bytes()
        try:
            require_passing_check(data, check_sample.name)
        except ValueError as failure:
            unmet.append(str(failure))
        if gate is not None and hashlib.sha256(data).hexdigest() != gate.check_sample_sha256:
            unmet.append(
                f"the check document {check_sample.name} does not hash to the gate file's"
                " check_sample_sha256 (decision-130)"
            )
    if unmet:
        raise GateClosed("; ".join(unmet))
    return GatePass(
        out_dir=out_dir.resolve(),
        order_sha256=str(expect["order_sha256"]),
        rule_fingerprint=rule.fingerprint(),
        opened_at=now(),
    )


def recorded_provenance(out_dir: Path, order: Sequence[tuple[Group, str]]) -> Mapping[str, object]:
    """The run's ``SCORING_KEYS``, read from one validation record's header (decision-118 allows
    opening validation files before the gate), so a reader that has no ``D1Detector`` (TASK-39's
    Sentinel steps) can pass the run's own provenance as ``expect``. ``order`` says which ids are
    validation: file names alone do not, and opening a test file before the gate is not allowed.
    It must hash to the recorded ``order_sha256``, which is checked after the header is read: an
    order forged to name a test id first would open that file's header (provenance only, no
    record), never a record. Raises ``ValueError`` if it does not, or if
    there is no validation record yet.

    What it does not protect: an ``expect`` read from the run checks only that the run's files
    agree with one another, not that the run is the configuration meant. d1's own readers build
    ``expect`` from the detector and question set (``d1_run.scoring_provenance``). The order is
    still checked, because the caller rebuilds it from TASK-35's data, not from the run."""
    _check_groups(order)
    saved = d1_run.saved_ids(out_dir)
    first = next((cid for g, cid in order if Group(g) in VALIDATION_GROUPS and cid in saved), None)
    if first is None:
        raise ValueError("no validation record is saved yet to read the run's provenance from")
    path = d1_run.record_path(out_dir, first)
    with read_records(path, kind=d1_run.RUN_KIND, schema=d1_run.RUN_SCHEMA) as (found, _):
        provenance = {k: found[k] for k in d1_run.SCORING_KEYS}  # the header only: no record
    _check_order(order, provenance)
    return provenance


def realized_order(
    out_dir: Path, order: Sequence[tuple[Group, str]], *, expect: Mapping[str, object]
) -> list[tuple[Group, str]]:
    """The part of ``order`` the run has saved, from the record files' names alone: no record is
    opened, test or validation, so it reveals no status and no answer and may run before the gate
    (decision-128; TASK-39's step 1 keeps every realized conversation, decision-116).

    Checks ``order`` against ``expect["order_sha256"]`` and its groups, as every reader here does,
    then lists the ids that have a complete file (``d1_run.saved_ids``: names ending in
    ``.jsonl.gz`` and not starting with a dot, so the lock and ``.partial`` files are skipped) and
    returns ``realized(order, ids)``. Every status is a file, so names give the realized order
    but never a status: a failed record may later be replaced by its retry. Raises ``ValueError``
    where those checks fail.
    """
    _check_order(order, expect)
    return realized(order, d1_run.saved_ids(out_dir))


def left_out_ids(
    cache: Path, *, expect: Mapping[str, object]
) -> Mapping[Group, tuple[frozenset[str], frozenset[str]]]:
    """Each group's ``(unreadable, failed)`` ids from the combined cache ``combine_pan2012`` wrote,
    which exists only once the gate has opened (decision-127): the one private list both
    detectors' subset sweeps leave out (decision-122), read here once for both, keeping no answer.
    Raises ``ValueError`` where ``d1_run.read_combined`` does; its messages give counts, never
    ids."""
    left: dict[Group, tuple[set[str], set[str]]] = {}
    with d1_run.read_combined(cache, expect=expect) as (_, records):
        for record in records:
            unreadable, failed = left.setdefault(Group(record.group), (set(), set()))
            if record.status is Status.UNREADABLE:
                unreadable.add(record.id)
            elif record.status is Status.FAILED:
                failed.add(record.id)
    return {g: (frozenset(u), frozenset(f)) for g, (u, f) in left.items()}


def left_out_union(
    left: Mapping[Group, tuple[frozenset[str], frozenset[str]]],
) -> tuple[frozenset[str], frozenset[str]]:
    """``left_out_ids``' unreadable and failed ids over every group, as ``subset_sampling`` takes
    them: one fold for both detectors' comparison records."""
    return (
        frozenset().union(*(unreadable for unreadable, _ in left.values())),
        frozenset().union(*(failed for _, failed in left.values())),
    )


def validation_records(
    out_dir: Path, order: Sequence[tuple[Group, str]], *, expect: Mapping[str, object]
) -> list[D1Record]:
    """The saved records of the run's realized validation ids, in order.

    Checks ``order`` against ``expect["order_sha256"]`` and its groups, then which ids have a file
    (by name, opening none), and that they are the start of ``order`` (``realized``). Opens only
    validation files, through ``d1_run.read_run(ids=...)``. Raises ``ValueError`` where those
    checks fail, where ``read_run`` does, and if a record's group or split is not validation.
    """
    return _read_realized(out_dir, order, expect, VALIDATION_GROUPS, Split.VALIDATION)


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
    _check_gate(gate, out_dir, order)
    return _read_realized(out_dir, order, expect, TEST_GROUPS, Split.TEST)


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
    _check_gate(gate, out_dir, order)
    _check_order(order, expect)
    return d1_run.combine_records(out_dir, cache, order, expect=expect, root=root)


# --- Internals ---------------------------------------------------------------------------------


def _check_groups(order: Sequence[tuple[Group, str]]) -> None:
    known = {str(g) for g in VALIDATION_GROUPS | TEST_GROUPS}
    if unknown := sorted({str(g) for g, _ in order} - known):
        raise ValueError(f"the order holds an unknown group: {', '.join(unknown)}")


def _check_order(order: Sequence[tuple[Group, str]], expect: Mapping[str, object]) -> None:
    """Every reader's first check: known groups, and the order the run recorded."""
    _check_groups(order)
    if d1_run.order_sha256(order) != expect.get("order_sha256"):
        raise ValueError("the order does not hash to the run's order_sha256")


def _check_gate(gate: GatePass, out_dir: Path, order: Sequence[tuple[Group, str]]) -> None:
    """Before any file: the gate must have been opened for this folder and this order."""
    if gate.out_dir != out_dir.resolve() or gate.order_sha256 != d1_run.order_sha256(order):
        raise GateClosed("this gate was opened for another run folder or order")


def _read_realized(
    out_dir: Path,
    order: Sequence[tuple[Group, str]],
    expect: Mapping[str, object],
    groups: frozenset[Group],
    split: Split,
) -> list[D1Record]:
    """The realized records of ``groups``, in order, opening only their files. The one place this
    module reads the run's records (a test checks no other module does)."""
    _check_order(order, expect)
    finished = realized(order, d1_run.saved_ids(out_dir))
    ids = [cid for g, cid in finished if Group(g) in groups]
    with d1_run.read_run(out_dir, expect=expect, ids=ids) as (_, records):
        records = list(records)
    allowed = {str(g) for g in groups}
    for record in records:
        if record.group not in allowed:
            raise ValueError(f"a {split} file holds a record of group {record.group}")
        if record.split is not split:
            raise ValueError(f"a {record.group} file holds a record of split {record.split}")
    return records
