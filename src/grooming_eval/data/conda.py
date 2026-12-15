"""CONDA (Dota 2 game chat) behind the dataset contract, as non-grooming chat only (TASK-15).

CONDA is not a grooming corpus: every conversation is labelled negative, and the whole corpus is
served as ``Split.TEST``. ``Split.TRAIN`` is served empty, because CONDA has no part in Sentinel's
index or in any threshold; those come from PAN-2012.

What the loader does, in this order:

1. read all three CSV files (``CONDA_train.csv``, ``CONDA_valid.csv``, ``CONDA_test.csv``). CONDA's
   own split scatters one match's utterances across the three files, so a whole match needs all of
   them;
2. group utterances by ``matchId``: one conversation per match (decision-168: CONDA's own
   ``conversationId`` units are mostly shorter than the 10 messages Sentinel needs to score). The
   conversation id is the decimal form of the integer ``matchId``, for ``slang()`` as well;
3. order each match's utterances by the integer ``Id`` and use it as each message's ``line``, so
   ``(conversation.id, message.line)`` finds the raw row. On the real corpus a match's ``Id`` values
   are contiguous, so, as for PAN-2012, a gap in ``line`` is an utterance dropped as blank; and
   ``Id`` order agrees with ``chatTime`` order in every match and breaks every same-second tie.
   CONDA does not document ``Id``, so the loader checks that agreement within each match and
   refuses a match where it fails;
4. clean every utterance (an injected ``Cleaner``), drop those blank after cleaning, and number the
   rest 1..n as ``index``;
5. set each message's author to ``"<matchId>:<playerSlot>"``. ``playerSlot`` is an integer on every
   real row; ``playerId`` is ignored (empty or 0 on some rows, and no question here needs to
   follow an account across matches).

Conversations are never removed, including a match with no non-empty utterance. Matches are
yielded in ascending integer ``matchId`` order.

Game-slang labels are not on ``Conversation``: they are a grouping for the false-positive analysis,
not an input to any detector, and only CONDA has them. ``Conda.slang()`` returns them per match.
Provenance and counts: ``data/README.md``.
"""

import csv
import hashlib
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from itertools import groupby, pairwise
from operator import attrgetter
from pathlib import Path

from grooming_eval.data.base import Conversation, Message, Split
from grooming_eval.data.cleaning import Cleaner, clean_text

FILES = ("CONDA_train.csv", "CONDA_valid.csv", "CONDA_test.csv")
LABELLED_FILES = ("CONDA_train.csv", "CONDA_valid.csv")  # the test file ships without labels
REPOSITORY = "usydnlp/CONDA"
COMMIT = "3fb90675f881079c85c1de1f25df1bf8d521194f"  # usydnlp/CONDA, as data/README.md records
SHA256 = {
    "CONDA_train.csv": "fe7b18d19deae8c5a465163247dc929baea643f381e7f28596fec0b1559bddcd",
    "CONDA_valid.csv": "4ed5b3eee87131014cdd373fe0303bc57c246cf10c5b864f08bd1ef8306d4949",
    "CONDA_test.csv": "487eb6bc8336c5d5bea1ebad593f59b9f157209d987537572d99930ab01518af",
}
"""The files ``Conda`` reads, as downloaded on 2026-12-15 (data/README.md)."""


def source(root: Path) -> dict[str, object]:
    """``{"repository", "commit", "sha256": {file: digest}}`` for the copy under ``root``, for a
    cache's or a result's provenance (decision-168). Raises ``FileNotFoundError`` on a missing
    file and ``ValueError`` naming each file whose digest differs from ``SHA256``: results are
    reported only for the copy the README records. ``Conda`` itself reads any copy, so a script
    calls this before it scores."""
    _check_files(root)
    found = {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in FILES}
    if differ := sorted(name for name in FILES if found[name] != SHA256[name]):
        raise ValueError(f"CONDA under {root.name} differs from the recorded copy: {differ}")
    return {"repository": REPOSITORY, "commit": COMMIT, "sha256": found}


SLOT_LABELS = frozenset({"C", "D", "O", "P", "S", "T"})  # CONDA's token classes
SEPARATOR = "SEPA"  # marks a break inside an utterance; not a token, so never counted
SLANG = "S"


@dataclass(frozen=True, slots=True)
class SlangCount:
    """A match's game-slang tokens among its labelled tokens.

    Counted from ``slotClasses`` on every row of the train and valid files, including a row whose
    utterance ``conversations()`` drops as blank: the share describes the match's chat as CONDA's
    annotators labelled it, independent of the cleaner (decision-168). Test rows carry no
    labels and add nothing. ``labelled`` excludes separators, so ``slang / labelled`` is a share
    of words.
    """

    slang: int
    labelled: int

    @property
    def share(self) -> float | None:
        """``slang / labelled``, or ``None`` when the match has no labelled token."""
        return self.slang / self.labelled if self.labelled else None


@dataclass(frozen=True, slots=True)
class _Row:
    """One CSV row, keys parsed. ``classes`` is ``None`` for a test-file row (no labels)."""

    id: int
    match: int
    time: int
    slot: int
    text: str = field(repr=False)
    classes: tuple[str, ...] | None


def _integer(row: dict[str, str], column: str, where: str) -> int:
    try:
        return int(row[column])
    except ValueError:
        raise ValueError(f"{where}: {column} is not an integer") from None


def _check_files(root: Path) -> None:
    for name in FILES:
        if not (root / name).is_file():
            raise FileNotFoundError(root / name)


def _read_rows(root: Path) -> list[_Row]:
    """Every row of the three files, keys checked. Missing files raise before any is read."""
    _check_files(root)
    rows: list[_Row] = []
    seen: set[int] = set()
    for name in FILES:
        with (root / name).open(newline="", encoding="utf-8") as handle:
            for number, raw in enumerate(csv.DictReader(handle), start=2):  # line 1 is the header
                where = f"{name}, line {number}"
                row = _Row(
                    id=_integer(raw, "Id", where),
                    match=_integer(raw, "matchId", where),
                    time=_integer(raw, "chatTime", where),
                    slot=_integer(raw, "playerSlot", where),
                    text=raw["utterance"],
                    classes=tuple(raw["slotClasses"].split()) if name in LABELLED_FILES else None,
                )
                if row.id in seen:
                    raise ValueError(f"duplicate Id {row.id} ({where})")
                seen.add(row.id)
                rows.append(row)
    return rows


def _by_match(rows: list[_Row]) -> dict[int, list[_Row]]:
    """Rows grouped by match, in ascending match order, each match in ascending ``Id`` order."""
    ordered = sorted(rows, key=attrgetter("match", "id"))
    return {match: list(group) for match, group in groupby(ordered, key=attrgetter("match"))}


@dataclass(frozen=True, slots=True)
class Conda:
    """Loader for the three CONDA CSV files laid out flat in ``data/conda/``.

    ``conversations(split)`` checks the split and that every file exists at the call, for
    ``TRAIN`` too (a wrong root fails loudly whichever split is asked for); ``TRAIN`` then returns
    an empty iterator without parsing, and ``TEST`` parses and checks the whole corpus. The corpus
    is small (about 4 MB), so it is read whole.
    """

    root: Path
    clean: Cleaner = clean_text

    name = "conda"

    def conversations(self, split: Split) -> Iterator[Conversation]:
        """All matches as negative TEST conversations; TRAIN is empty; VALIDATION raises.

        Raises ``FileNotFoundError`` if a CSV is missing, and ``ValueError`` for a duplicate ``Id``
        (the message names it), a non-integer ``Id``, ``matchId``, ``chatTime`` or ``playerSlot``
        (the message names the column), or a match whose ``Id`` order disagrees with its
        ``chatTime`` order (the message says ``match <id>``); all at the call, not on the first
        ``next()``.
        """
        if split not in (Split.TRAIN, Split.TEST):
            raise ValueError(f"CONDA serves only train (empty) and test, not {split.value}")
        _check_files(self.root)
        if split is Split.TRAIN:
            return iter(())
        matches = _by_match(_read_rows(self.root))
        return iter([self._build(match, rows) for match, rows in matches.items()])

    def slang(self) -> Mapping[str, SlangCount]:
        """Each match's slang count, keyed by conversation id; every match has an entry.

        Reads all three files, so a match whose utterances are all in the test file still gets an
        entry (with ``labelled == 0``). Raises ``FileNotFoundError`` if a CSV is missing, and
        ``ValueError`` for a label outside ``SLOT_LABELS`` and ``SEPARATOR``.
        """
        counts: dict[str, SlangCount] = {}
        for match, rows in _by_match(_read_rows(self.root)).items():
            labels = [label for row in rows for label in row.classes or ()]
            if unknown := set(labels) - SLOT_LABELS - {SEPARATOR}:
                raise ValueError(f"match {match}: unknown slot label(s) {sorted(unknown)}")
            words = [label for label in labels if label != SEPARATOR]
            counts[str(match)] = SlangCount(slang=words.count(SLANG), labelled=len(words))
        return counts

    def _build(self, match: int, rows: list[_Row]) -> Conversation:
        if any(a.time > b.time for a, b in pairwise(rows)):
            raise ValueError(f"match {match}: Id order disagrees with chatTime order")
        messages: list[Message] = []
        for row in rows:
            text = self.clean(row.text)
            if not text.strip():  # the same blank rule Message enforces on construction
                continue
            author = f"{match}:{row.slot}"
            messages.append(Message(index=len(messages) + 1, line=row.id, author=author, text=text))
        return Conversation(id=str(match), split=Split.TEST, messages=tuple(messages), label=False)
