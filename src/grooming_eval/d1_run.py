"""A resumable d1 run over an ordered list of conversations (TASK-13; reused by TASK-15 for CONDA).

d1 is the slow step: every prefix of every conversation, all questions at once. This module runs it
in a fixed order and saves each finished conversation before the next starts, so a run that stops
(a crash, a sleep, the clock) loses at most the conversation in progress and resumes where it left
off (TASK-13 AC #4). It knows nothing about the alert rule: it saves every question's P(yes) at
every prefix, and ``combine`` is applied later to what was saved (docs/alert-rule.md).

Layout (decision-109): one file per conversation, ``<out_dir>/<id>.jsonl.gz``, written with
``private_io.write_records`` (atomic: a crash leaves only a ``.partial`` file, which is ignored).
Every file's header holds ``RUN_KIND``, ``RUN_SCHEMA`` and the run's provenance. Every
conversation in the order ends as one record of one ``Status``: scored; unreadable, a state over
d1's limit (decision-110); or failed, three failed attempts (decision-111). Each counts as done,
so the order has no gap.

Provenance: the settings that change what d1 computes (``SCORING_KEYS``) are derived from the
detector, the cap and the order themselves (``scoring_provenance``), so a resume check guards what
actually runs, not a label. The caller supplies only what those objects cannot know
(``CALLER_KEYS``: the d1 revision, device, dtype, question-set version, render name) and any
recorded-only keys (the code's commit, library and OS versions), which may differ between sessions.

Order and stopping: the caller passes the order (for PAN-2012, TASK-35's ``evaluation_order``) as
``(group, conversation)`` pairs. On start, the saved ids must be exactly the start of that order
(``realized``) and each in its group, or the run refuses. The run stops at the end of the order or
when the clock reaches ``stop_at``, whichever comes first (decision-106), checking the clock before
each conversation and never on a score. At the end of the order it retries failed conversations
once while the clock allows (decision-111). Only messages ``1..cap`` are read (decision-77), whole
(decision-108). One process per ``out_dir``: a lock file refuses a second.

Per-conversation output: everything this module writes goes under ``results/private/``. It logs
counts and throughput only, never a score or an id, so no test result is seen before the rule is
frozen (TASK-13 AC #2).
"""

import fcntl
import hashlib
import json
import math
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from pathlib import Path

from grooming_eval.data import Conversation, Split
from grooming_eval.data.eval_subset import PREFIX_CAP, realized
from grooming_eval.detectors.d1 import D1Detector, StateTooLong
from grooming_eval.private_io import (
    REPO_ROOT,
    differing,
    private_path,
    read_records,
    write_records,
)

RUN_KIND = "d1-answers"
RUN_SCHEMA = 1
ATTEMPTS = 3  # tries per conversation before it is recorded as failed (decision-111)
CONSECUTIVE_FAILURES = 5  # failed conversations in a row that stop the run: the machine, not data
LOCK_FILE = ".lock"  # in out_dir, held with fcntl.flock while a run writes there
SUFFIX = ".jsonl.gz"
PROGRESS_EVERY = 25  # conversations between progress lines

DERIVED_KEYS = frozenset(
    {
        "question_ids",  # from detector.questions, in order: the columns of p_yes
        "questions_sha256",  # of detector.questions as sent, so an edited question cannot pass
        "batch_size",
        "window",
        "max_state_tokens",
        "prefix_cap",
        "order_sha256",  # of every (group, id) in the order, so a changed order cannot pass
    }
)
CALLER_KEYS = frozenset({"question_set_version", "d1_revision", "device", "dtype", "render"})
SCORING_KEYS = DERIVED_KEYS | CALLER_KEYS
"""Provenance that changes what d1 computes: a resume refuses a saved file that differs on any of
them. Every other key is recorded in each file but may differ between sessions of one run, so a
fix to the runner itself does not strand saved work."""


def utc_now() -> datetime:
    return datetime.now(UTC)


class Status(StrEnum):
    SCORED = "scored"
    UNREADABLE = "unreadable"  # a state over d1's limit (decision-110): no answers
    FAILED = "failed"  # ATTEMPTS failed attempts (decision-111): no answers


@dataclass(frozen=True, slots=True, kw_only=True)
class D1Record:
    """One conversation's saved answers, with what the metrics need. No text, no authors.

    ``p_yes[n - 1][j]`` is question ``question_ids[j]``'s P(yes) after message ``n``;
    ``state_tokens[n - 1]`` and ``input_tokens[n - 1]`` are that state's two token counts
    (``PrefixResult``). All three have one entry per message up to the cap when ``status`` is
    scored, and are empty otherwise. ``group`` is the order's group as a string (PAN-2012 passes
    ``Group`` values; readers convert with ``Group(record.group)``). ``first_suspicious`` is as in
    ``sentinel_run.CachedConversation`` (TASK-28). ``attempts`` counts the tries that led to this
    record, the end-of-order retry included, so a resume never retries a conversation twice.
    """

    id: str
    group: str
    split: Split
    label: bool
    has_multiple_authors: bool
    first_suspicious: int | None
    status: Status
    p_yes: tuple[tuple[float, ...], ...]
    state_tokens: tuple[int, ...]
    input_tokens: tuple[int, ...]
    attempts: int = 1


class StopReason(StrEnum):
    END_OF_ORDER = "end-of-order"
    CLOCK = "clock"
    CONSECUTIVE_FAILURES = "consecutive-failures"


@dataclass(frozen=True, slots=True, kw_only=True)
class RunSummary:
    """What a call to ``run`` did, as counts only."""

    stop: StopReason
    already_done: int  # saved before this call
    scored: int  # saved by this call, scored (retries that succeeded included)
    unreadable: int  # saved by this call, unreadable
    failed: int  # failed records in out_dir when the call ended
    remaining: int  # in the order, not yet saved


def scoring_provenance(
    detector: D1Detector,
    order: Sequence[tuple[str, Conversation]],
    *,
    cap: int,
    caller: Mapping[str, object],
) -> dict[str, object]:
    """``caller`` with ``DERIVED_KEYS`` computed from ``detector``, ``cap`` and ``order``.

    Raises ``ValueError`` if ``caller`` lacks a ``CALLER_KEYS`` key, gives a ``DERIVED_KEYS`` value
    that disagrees with the computed one, or if ``detector.max_state_tokens`` is ``None`` (the
    length check off would let d1 cut states silently, against decision-110).
    """
    if missing := sorted(CALLER_KEYS - caller.keys()):
        raise ValueError(f"provenance lacks {missing}, which every d1 run records")
    if detector.max_state_tokens is None:
        raise ValueError("max_state_tokens is None: d1 would cut long states silently")
    derived = {
        "question_ids": list(detector.questions),
        "questions_sha256": _sha256(detector.questions),
        "batch_size": detector.batch_size,
        "window": detector.window,
        "max_state_tokens": detector.max_state_tokens,
        "prefix_cap": cap,
        "order_sha256": order_sha256([(group, c.id) for group, c in order]),
    }
    given = {k: caller[k] for k in DERIVED_KEYS & caller.keys()}
    if disagree := differing(_as_json(derived), given):
        raise ValueError(f"provenance disagrees with the detector, cap or order: {disagree}")
    return {**caller, **derived}


def record_path(out_dir: Path, conversation_id: str) -> Path:
    """Where one conversation's record lives. Raises ``ValueError`` on an id that is not a plain
    file name (a separator, a leading dot, empty), so an id can never write outside ``out_dir``."""
    if (
        not conversation_id
        or conversation_id.startswith(".")
        or Path(conversation_id).name != conversation_id
    ):
        raise ValueError(f"{conversation_id!r} is not a plain file name")
    return out_dir / f"{conversation_id}{SUFFIX}"


def saved(
    out_dir: Path, order: Sequence[tuple[str, Conversation]], *, expect: Mapping[str, object]
) -> dict[str, Status]:
    """Id -> status of every complete record in ``out_dir``; ``.partial`` files are ignored.

    Raises ``ValueError`` if a record's ``SCORING_KEYS`` differ from ``expect``'s (naming the
    keys), its file name and id disagree, its id is not in ``order``, or its group is not the one
    ``order`` gives it.
    """
    groups = {c.id: str(group) for group, c in order}
    return {cid: record.status for cid, record in _saved_records(out_dir, groups, expect).items()}


def score_conversation(
    conversation: Conversation, group: str, detector: D1Detector, *, cap: int = PREFIX_CAP
) -> D1Record:
    """One attempt at d1's answers for messages ``1..cap``: one ``prefix_results`` call.

    ``StateTooLong`` (raised before any model call) gives an unreadable record. Raises
    ``ValueError`` if the result is not usable: a count of results other than the prefix count, a
    question missing or not asked, or a P(yes) that is not finite or outside [0, 1]. Model errors
    propagate; ``run`` counts both as a failed attempt.
    """
    messages = conversation.messages[:cap]
    try:
        results = detector.prefix_results(messages)
    except StateTooLong:
        return _empty(conversation, group, Status.UNREADABLE)
    if len(results) != len(messages):
        raise ValueError(f"d1 returned {len(results)} results for {len(messages)} prefixes")
    asked = list(detector.questions)
    p_yes = []
    for result in results:
        if result.answers.keys() != set(asked):
            missing = sorted(set(asked) - result.answers.keys())
            extra = sorted(result.answers.keys() - set(asked))
            raise ValueError(f"questions missing {missing}, not asked {extra}")
        row = tuple(float(result.answers[q]["noul"]) for q in asked)
        for q, p in zip(asked, row, strict=True):
            if not math.isfinite(p):
                raise ValueError(f"{q}: P(yes) is not finite")
            if not 0.0 <= p <= 1.0:
                raise ValueError(f"{q}: P(yes) outside [0, 1]")
        p_yes.append(row)
    return D1Record(
        **_metadata(conversation, group),
        status=Status.SCORED,
        p_yes=tuple(p_yes),
        state_tokens=tuple(r.state_tokens for r in results),
        input_tokens=tuple(r.input_tokens for r in results),
    )


def run(
    order: Sequence[tuple[str, Conversation]],
    detector: D1Detector,
    out_dir: Path,
    *,
    provenance: Mapping[str, object],
    stop_at: datetime,
    cap: int = PREFIX_CAP,
    now: Callable[[], datetime] = utc_now,
    log: Callable[[str], None] = print,
    cleanup: Callable[[], None] = lambda: None,
    root: Path = REPO_ROOT,
) -> RunSummary:
    """Retry failed conversations saved by earlier sessions, then score ``order`` in order,
    saving each conversation before the next, until it ends or ``now() >= stop_at``; then retry
    this session's failed conversations, all while the clock allows (decision-126).

    Before any model call it raises ``ValueError`` if: ``stop_at`` or ``now()`` is not
    timezone-aware; ``out_dir`` is not under ``root``'s private directories; two ids in ``order``
    differ only in case (one file on a case-insensitive disk); ``scoring_provenance`` refuses; the
    saved records fail ``saved``; or they are not exactly the start of ``order`` (``realized``).
    It raises ``RuntimeError`` if another process holds ``out_dir``'s lock.

    A conversation gets ``ATTEMPTS`` tries, then a failed record, and one retry: at the start of
    the next session or at the end of the order, whichever comes first, so in a fresh process
    when a session ends before the order does. ``CONSECUTIVE_FAILURES`` failed conversations in a
    row stop the run, with no retry pass at the end; retries never count in that streak. Only
    conversations that reach the
    model count in that streak: a scored one resets it, an unreadable one neither adds to it nor
    resets it. The stop reason is ``CLOCK`` whenever the clock cut off planned work (conversations
    or the retry pass) and ``END_OF_ORDER`` only when the order and the retry pass both finished.
    ``log`` receives progress lines with counts, rates and an estimated finish, never a score, an
    id or any text of a conversation (error messages included). ``cleanup`` runs after every
    attempt, scored or failed (the PAN-2012 script frees MPS memory there); an error it raises
    stops the run rather than failing a conversation.
    """
    if stop_at.tzinfo is None or now().tzinfo is None:
        raise ValueError("stop_at and now() must be timezone-aware")
    out = private_path(out_dir, root=root)
    folded = [c.id.casefold() for _, c in order]
    if len(set(folded)) != len(folded):
        raise ValueError("two ids in the order are equal or differ only in case")
    for _, c in order:
        record_path(out, c.id)  # refuses an unsafe id before anything runs
    full_provenance = scoring_provenance(detector, order, cap=cap, caller=provenance)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / LOCK_FILE, "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError(f"another process holds the lock on {out}") from None
        session = _Session(
            order=order,
            detector=detector,
            out=out,
            provenance=full_provenance,
            stop_at=stop_at,
            cap=cap,
            now=now,
            log=log,
            cleanup=cleanup,
            root=root,
        )
        return session.run()


COMBINED_KIND = "d1-answers-combined"
COMBINED_SCHEMA = 1


def order_sha256(order: Sequence[tuple[str, str]]) -> str:
    """The hash ``scoring_provenance`` records as ``order_sha256``, from ``(group, id)`` pairs,
    so a reader can check an order without the conversations."""
    return _sha256([[str(group), cid] for group, cid in order])


def retry_pending(out_dir: Path, *, expect: Mapping[str, object]) -> bool:
    """Whether a failed record in ``out_dir`` is still due its end-of-order retry (decision-111):
    a resume could still change it. Reads only each record's status and attempts, and keeps no
    answer, so it reveals no result; it does open every record file, test ones included."""
    for path in _record_files(out_dir):
        with read_records(path, kind=RUN_KIND, schema=RUN_SCHEMA) as (found, rows):
            _check(path, found, expect)
            for row in rows:  # never a D1Record: status and attempts are all that is looked at
                if row["status"] == Status.FAILED and row["attempts"] <= ATTEMPTS:
                    return True
    return False


def combine_records(
    out_dir: Path,
    cache: Path,
    order: Sequence[tuple[str, str]],
    *,
    expect: Mapping[str, object],
    root: Path = REPO_ROOT,
) -> int:
    """Write every saved record of ``out_dir`` into one private cache file, in ``order``
    (decision-109, item 1), and return how many. Checks ``order`` against
    ``expect["order_sha256"]`` and the saved ids against ``realized`` first; refuses a ``cache``
    outside ``root``'s private directories. The cache keeps the run's provenance and holds
    answers, not scores, so it serves every rule. For PAN-2012, call it through the test-read gate
    (``grooming_eval.d1_results.combine_pan2012``); CONDA decides its own (decision-118)."""
    private_path(cache, root=root)  # refuse a public cache before reading anything
    if order_sha256(order) != expect.get("order_sha256"):
        raise ValueError("the order does not hash to the run's order_sha256")
    records = _saved_records(out_dir, {cid: str(group) for group, cid in order}, expect)
    finished = realized(order, set(records))
    return write_records(
        (record_to_json(records[cid]) for _, cid in finished),
        cache,
        kind=COMBINED_KIND,
        schema=COMBINED_SCHEMA,
        provenance={k: expect[k] for k in SCORING_KEYS},
        root=root,
    )


@contextmanager
def read_combined(
    cache: Path, *, expect: Mapping[str, object]
) -> Iterator[tuple[Mapping[str, object], Iterator[D1Record]]]:
    """``with read_combined(cache, expect=...) as (provenance, records):`` streaming the records
    ``combine_records`` wrote, in order, under the same provenance check as ``read_run``."""
    with read_records(cache, kind=COMBINED_KIND, schema=COMBINED_SCHEMA) as (found, rows):
        _check(cache, found, expect)
        yield {k: found[k] for k in SCORING_KEYS}, (record_from_json(row) for row in rows)


def saved_ids(out_dir: Path) -> frozenset[str]:
    """The ids with a complete record in ``out_dir``, from file names alone (the inverse of
    ``record_path``): no file is opened, so it reveals no status and no answer."""
    return frozenset(p.name.removesuffix(SUFFIX) for p in _record_files(out_dir))


def lock_free(out_dir: Path) -> bool:
    """Whether no process holds ``out_dir``'s run lock: ``True`` if there is no lock file, and a
    missing ``out_dir`` is not created. Takes the lock without waiting and gives it back at once,
    so a run starting at that instant refuses to start (TASK-13 Track B's gate, decision-118)."""
    path = out_dir / LOCK_FILE
    if not path.exists():
        return True
    with open(path) as lock:  # flock needs no write access, and reading creates nothing
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        fcntl.flock(lock, fcntl.LOCK_UN)
    return True


@contextmanager
def read_run(
    out_dir: Path, *, expect: Mapping[str, object], ids: Sequence[str] | None = None
) -> Iterator[tuple[Mapping[str, object], Iterator[D1Record]]]:
    """``with read_run(d, expect=...) as (provenance, records):``, streaming, like ``read_cache``.

    ``provenance`` is the run's ``SCORING_KEYS``, the same in every file (checked against
    ``expect``). Without ``ids``, records come in no particular order: a caller that needs the
    run's order rebuilds it and uses ``realized``. With ``ids``, only those ids' files are opened,
    in that order, the provenance comes from the first of them, and an id with no saved record is
    skipped; Track B's gate reads validation this way without opening a test file (decision-118).
    For the PAN-2012 run, read through ``grooming_eval.d1_results``, not this.
    """
    if ids is None:
        paths = _record_files(out_dir)
    else:
        paths = [p for p in (record_path(out_dir, cid) for cid in ids) if p.is_file()]
    provenance: Mapping[str, object] = {}
    if paths:  # the header alone, to hand back the provenance before any record is read
        with read_records(paths[0], kind=RUN_KIND, schema=RUN_SCHEMA) as (found, _):
            _check(paths[0], found, expect)
            provenance = {k: found[k] for k in SCORING_KEYS}
    elif ids is not None:  # nothing opened: the provenance the caller expects, as a file holds it
        provenance = _as_json({k: expect[k] for k in SCORING_KEYS})
    yield provenance, (_read_one(path, expect) for path in paths)


# --- Internals ---------------------------------------------------------------------------------


def _as_json(value):
    """``value`` as JSON reads it back (tuples as lists, mappings as dicts)."""
    return json.loads(json.dumps(value, default=dict))


def _sha256(value) -> str:
    text = json.dumps(value, sort_keys=True, separators=(",", ":"), default=dict)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _metadata(conversation: Conversation, group: str) -> dict[str, object]:
    """The fields every record has, whatever its status."""
    return {
        "id": conversation.id,
        "group": str(group),
        "split": conversation.split,
        "label": conversation.label,
        "has_multiple_authors": conversation.has_multiple_authors,
        "first_suspicious": min(conversation.suspicious or (), default=None),
    }


def _empty(conversation: Conversation, group: str, status: Status) -> D1Record:
    """An unreadable or failed record: metadata only, no answers."""
    return D1Record(
        **_metadata(conversation, group), status=status, p_yes=(), state_tokens=(), input_tokens=()
    )


def _record_files(out_dir: Path) -> list[Path]:
    """Complete records only: ``.partial`` files and the lock file never end in ``SUFFIX``."""
    if not out_dir.is_dir():
        return []
    return sorted(p for p in out_dir.glob(f"*{SUFFIX}") if not p.name.startswith("."))


def _check(path: Path, found: Mapping[str, object], expect: Mapping[str, object]) -> None:
    if changed := differing(found, {k: expect[k] for k in SCORING_KEYS}):
        raise ValueError(f"{path.name}: scoring provenance differs (found, expected): {changed}")


def record_to_json(record: D1Record) -> dict:
    """A record as a plain mapping, the form ``private_io.write_records`` saves."""
    return {
        "id": record.id,
        "group": record.group,
        "split": record.split.value,
        "label": record.label,
        "has_multiple_authors": record.has_multiple_authors,
        "first_suspicious": record.first_suspicious,
        "status": record.status.value,
        "attempts": record.attempts,
        "p_yes": [list(row) for row in record.p_yes],
        "state_tokens": list(record.state_tokens),
        "input_tokens": list(record.input_tokens),
    }


def record_from_json(value: Mapping) -> D1Record:
    """The inverse of ``record_to_json``."""
    return D1Record(
        id=value["id"],
        group=value["group"],
        split=Split(value["split"]),
        label=value["label"],
        has_multiple_authors=value["has_multiple_authors"],
        first_suspicious=value["first_suspicious"],
        status=Status(value["status"]),
        attempts=value["attempts"],
        p_yes=tuple(tuple(map(float, row)) for row in value["p_yes"]),
        state_tokens=tuple(value["state_tokens"]),
        input_tokens=tuple(value["input_tokens"]),
    )


def _saved_records(
    out_dir: Path, groups: Mapping[str, str], expect: Mapping[str, object]
) -> dict[str, D1Record]:
    """``saved``'s checks, keeping each record whole (the run needs ``attempts``). ``groups`` is
    the order's id -> group."""
    records = {}
    for path in _record_files(out_dir):
        record = _read_one(path, expect)
        if record.id not in groups:
            raise ValueError(f"{path.name}: {record.id} is not in the order")
        if record.group != groups[record.id]:
            raise ValueError(f"{path.name}: its group is not the one the order gives it")
        records[record.id] = record
    return records


def _retried(record: D1Record) -> bool:
    """A failed record that already had its end-of-order retry (decision-111)."""
    return record.attempts > ATTEMPTS


def _read_one(path: Path, expect: Mapping[str, object]) -> D1Record:
    with read_records(path, kind=RUN_KIND, schema=RUN_SCHEMA) as (found, rows):
        _check(path, found, expect)
        rows = list(rows)
    if len(rows) != 1:
        raise ValueError(f"{path.name}: holds {len(rows)} records, not 1")
    record = record_from_json(rows[0])
    if path.name != f"{record.id}{SUFFIX}":
        raise ValueError(f"{path.name}: holds the record of another conversation")
    return record


@dataclass(kw_only=True)
class _Session:
    """One call to ``run``, after its checks: the main pass, the retry pass and the counts."""

    order: Sequence[tuple[str, Conversation]]
    detector: D1Detector
    out: Path
    provenance: Mapping[str, object]
    stop_at: datetime
    cap: int
    now: Callable[[], datetime]
    log: Callable[[str], None]
    cleanup: Callable[[], None]
    root: Path
    records: dict[str, D1Record] = field(init=False)  # every saved record, by id
    main: dict[Status, int] = field(init=False)  # main-pass records saved this session
    retries: dict[Status, int] = field(init=False)  # retry outcomes this session
    started: datetime = field(init=False)

    def __post_init__(self) -> None:
        self.main = dict.fromkeys(Status, 0)
        self.retries = dict.fromkeys(Status, 0)
        self.started = self.now()

    def run(self) -> RunSummary:
        groups = {c.id: str(group) for group, c in self.order}
        self.records = _saved_records(self.out, groups, self.provenance)
        realized([(group, c.id) for group, c in self.order], set(self.records))
        already = len(self.records)
        self.log(
            f"d1 run: {already} of {len(self.order)} conversations saved earlier, "
            f"{len(self.order) - already} to go; stops at {self.stop_at.isoformat()}"
        )
        stop = (
            self._retry_pass()  # failed in an earlier process: retry in this fresh one
            or self._main_pass(already)
            or self._retry_pass()
            or StopReason.END_OF_ORDER
        )
        summary = RunSummary(
            stop=stop,
            already_done=already,
            scored=self.main[Status.SCORED] + self.retries[Status.SCORED],
            unreadable=self.main[Status.UNREADABLE],
            failed=sum(r.status is Status.FAILED for r in self.records.values()),
            remaining=len(self.order) - len(self.records),
        )
        self._progress()
        self.log(f"stopped ({stop.value}): {summary.failed} failed, {summary.remaining} left")
        return summary

    def _main_pass(self, already: int) -> StopReason | None:
        streak = 0
        for n, (group, conversation) in enumerate(self.order[already:], start=1):
            if self.now() >= self.stop_at:
                return StopReason.CLOCK
            record = self._score_with_attempts(conversation, group)
            self._save(record)
            self.main[record.status] += 1
            if record.status is Status.FAILED:
                streak += 1
            elif record.status is Status.SCORED:
                streak = 0  # an unreadable one says nothing about the machine (decision-111)
            if streak >= CONSECUTIVE_FAILURES:
                return StopReason.CONSECUTIVE_FAILURES
            if n % PROGRESS_EVERY == 0:
                self._progress()
        return None

    def _retry_pass(self) -> StopReason | None:
        """Each failed conversation not yet retried gets one more attempt (decision-126).
        ``CLOCK`` if the clock cut it off, else ``None``."""
        for group, conversation in self.order:
            record = self.records.get(conversation.id)
            if record is None or record.status is not Status.FAILED or _retried(record):
                continue
            if self.now() >= self.stop_at:
                return StopReason.CLOCK
            retry = self._try_once(conversation, group, "the retry")
            record = retry or _empty(conversation, group, Status.FAILED)
            self._save(replace(record, attempts=ATTEMPTS + 1))
            self.retries[record.status] += 1
        return None

    def _score_with_attempts(self, conversation: Conversation, group: str) -> D1Record:
        for attempt in range(1, ATTEMPTS + 1):
            if record := self._try_once(conversation, group, f"attempt {attempt} of {ATTEMPTS}"):
                return replace(record, attempts=attempt)
        return replace(_empty(conversation, group, Status.FAILED), attempts=ATTEMPTS)

    def _try_once(self, conversation: Conversation, group: str, what: str) -> D1Record | None:
        """One ``score_conversation``; ``None`` if it raised.

        Any ``Exception`` counts as a failed attempt: model errors, unusable results, and also a
        bug in this module, which then looks like a failing machine until the streak stops the
        run. ``BaseException`` (a crash, Ctrl-C) is not caught. Only the error's type is logged:
        its message can quote the state, which is chat.
        """
        try:
            return score_conversation(conversation, group, self.detector, cap=self.cap)
        except Exception as error:
            self.log(f"{what} failed ({type(error).__name__})")
            return None
        finally:
            self.cleanup()  # outside the except: its own error is not a failed attempt

    def _save(self, record: D1Record) -> None:
        write_records(
            [record_to_json(record)],
            record_path(self.out, record.id),
            kind=RUN_KIND,
            schema=RUN_SCHEMA,
            provenance=self.provenance,
            root=self.root,
        )
        self.records[record.id] = record

    def _progress(self) -> None:
        """Counts and a finish estimate. The rate counts only conversations that reached the
        model (scored or failed in the main pass): an unreadable one costs no model time."""
        now = self.now()
        done, total = len(self.records), len(self.order)
        hours = (now - self.started).total_seconds() / 3600
        reached = self.main[Status.SCORED] + self.main[Status.FAILED]
        rate = reached / hours if hours > 0 else 0.0
        eta = "unknown"
        if rate > 0 and done < total:
            eta = (now + timedelta(hours=(total - done) / rate)).isoformat(timespec="minutes")
        self.log(
            f"{done}/{total} saved; this session {self.main[Status.SCORED]} scored, "
            f"{self.main[Status.UNREADABLE]} unreadable, {self.main[Status.FAILED]} failed, "
            f"{self.retries[Status.SCORED]} of {sum(self.retries.values())} retries scored; "
            f"{rate:.0f} per hour; finish around {eta}"
        )
