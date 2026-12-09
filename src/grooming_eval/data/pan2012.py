"""PAN-2012 sexual-predator identification corpus behind the dataset contract.

What the loader does to each conversation, in this order:

1. read the messages of one ``<conversation>`` element;
2. clean every message's text (an injected ``Cleaner``);
3. drop messages that are blank *after* cleaning, and number the rest 1..n, keeping each
   message's source ``line``, so ``(conversation.id, message.line)`` finds it in the raw XML;
4. label the conversation positive if any author in the file's predator list wrote any
   message in it, including a message that was dropped;
5. in the test split, map the problem-2 "suspicious" source lines to the new message indices.

Conversations are never removed, including those with no non-empty message. A message with no
``<author>`` element gets the empty string as its author. Layout and counts:
``docs/pan2012-structure.md``; provenance: ``data/README.md``.
"""

from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

from grooming_eval.data.base import Conversation, Message, Split
from grooming_eval.data.cleaning import Cleaner, clean_text

PAN = "pan12-sexual-predator-identification"
TRAIN_DIR = f"{PAN}-training-corpus-2012-05-01"
TEST_DIR = f"{PAN}-test-corpus-2012-05-21"  # holds a test XML dated 05-17, as shipped


@dataclass(frozen=True, slots=True)
class _Files:
    xml: str
    predators: str  # problem-1 ground truth: one predator author id per line
    problem2: str | None  # problem-2 ground truth: "<conversation id>\t<line>"; test split only


_FILES = {
    Split.TRAIN: _Files(
        xml=f"{TRAIN_DIR}/{PAN}-training-corpus-2012-05-01.xml",
        predators=f"{TRAIN_DIR}/{PAN}-training-corpus-predators-2012-05-01.txt",
        problem2=None,
    ),
    Split.TEST: _Files(
        xml=f"{TEST_DIR}/{PAN}-test-corpus-2012-05-17.xml",
        predators=f"{TEST_DIR}/{PAN}-groundtruth-problem1.txt",
        problem2=f"{TEST_DIR}/{PAN}-groundtruth-problem2.txt",
    ),
}


def _read_lines(path: Path) -> list[str]:
    """Stripped, non-empty lines. A missing file raises instead of silently yielding no labels."""
    text = path.read_text(encoding="utf-8")
    return [stripped for line in text.splitlines() if (stripped := line.strip())]


def _read_problem2(path: Path) -> dict[str, set[int]]:
    flagged: dict[str, set[int]] = defaultdict(set)
    for number, row in enumerate(_read_lines(path), start=1):
        try:
            conversation_id, line = row.split("\t")
            flagged[conversation_id].add(int(line))
        except ValueError:
            raise ValueError(f"{path.name}, row {number}: expected '<id><TAB><line>'") from None
    return flagged


def _suspicious(
    conversation_id: str, messages: list[Message], flagged: dict[str, set[int]]
) -> frozenset[int]:
    """Translate problem-2 source lines into message indices (the position unit)."""
    index_of = {message.line: message.index for message in messages}
    try:
        return frozenset(index_of[line] for line in flagged.get(conversation_id, ()))
    except KeyError as missing:
        raise ValueError(
            f"conversation {conversation_id}: suspicious line {missing.args[0]} "
            "is not a kept message"
        ) from None


@dataclass(frozen=True, slots=True)
class Pan2012:
    """Loader for a PAN-2012 checkout laid out as in ``data/pan2012/``.

    ``conversations(split)`` checks the split and reads the (small) label files immediately,
    then returns a lazy generator over the XML, in the file's own order. Measured on the full
    corpus (2026-11-30): about 3.5 s for train and 8.6 s for test, and under 60 MB peak.
    Abandoning the generator early closes the file. The record is frozen so the cleaner cannot
    be swapped mid-run: every conversation of a run is cleaned the same way.
    """

    root: Path
    clean: Cleaner = clean_text

    name = "pan2012"

    def conversations(self, split: Split) -> Iterator[Conversation]:
        if split not in _FILES:
            raise ValueError(f"PAN-2012 has only train and test splits, not {split.value}")
        files = _FILES[split]
        predators = self._predator_ids(files.predators)
        flagged = _read_problem2(self.root / files.problem2) if files.problem2 else None
        xml = self.root / files.xml
        if not xml.is_file():
            raise FileNotFoundError(xml)
        return self._stream(split, xml, predators, flagged)

    def predators(self, split: Split) -> frozenset[str]:
        """The predator author ids of ``split``; only ``Split.TRAIN`` is served.

        Used to build Sentinel's index from train predators' messages (decision-71). Test's list is
        refused, so a test label can never reach an index or a threshold through this door. The ids
        are opaque author handles: never print, log or write them. Not part of ``DatasetLoader``:
        it is PAN-specific.
        """
        if split is not Split.TRAIN:
            raise ValueError(f"only train's predator list is served, not {split.value}'s")
        return frozenset(self._predator_ids(_FILES[split].predators))

    def _predator_ids(self, relative: str) -> set[str]:
        predators = set(_read_lines(self.root / relative))
        if not predators:
            raise ValueError(f"{relative}: no predator ids; check the data path")
        return predators

    def _stream(
        self,
        split: Split,
        xml: Path,
        predators: set[str],
        flagged: dict[str, set[int]] | None,
    ) -> Iterator[Conversation]:
        seen: set[str] = set()
        with xml.open("rb") as handle:
            root = None
            for event, element in ET.iterparse(handle, events=("start", "end")):
                if root is None:
                    root = element
                if event != "end" or element.tag != "conversation":
                    continue
                conversation = self._build(split, element, predators, flagged)
                if conversation.id in seen:
                    raise ValueError(f"duplicate conversation id {conversation.id}")
                seen.add(conversation.id)
                # Built conversations hold copies of the strings, so the parsed tree can go.
                # Clearing the root too keeps memory flat on the 394 MB test file.
                element.clear()
                root.clear()
                yield conversation
        # Checked after a full pass only: a partial read cannot know what it did not reach.
        if flagged is not None and (unknown := flagged.keys() - seen):
            raise ValueError(f"problem-2 names {len(unknown)} conversation ids not in the corpus")

    def _build(
        self,
        split: Split,
        element: ET.Element,
        predators: set[str],
        flagged: dict[str, set[int]] | None,
    ) -> Conversation:
        conversation_id = element.get("id")
        if not conversation_id:
            raise ValueError("a <conversation> has no id attribute")
        authors: set[str] = set()
        messages: list[Message] = []
        for raw in element.findall("message"):
            author = raw.findtext("author", default="").strip()
            authors.add(author)
            text = self.clean(raw.findtext("text", default=""))
            if not text.strip():  # the same blank rule Message enforces on construction
                continue
            try:
                line = int(raw.attrib["line"])
            except (KeyError, ValueError):
                raise ValueError(
                    f"conversation {conversation_id}: a message has no integer line attribute"
                ) from None
            messages.append(Message(index=len(messages) + 1, line=line, author=author, text=text))
        return Conversation(
            id=conversation_id,
            split=split,
            messages=tuple(messages),
            label=bool(authors & predators),
            suspicious=None if flagged is None else _suspicious(conversation_id, messages, flagged),
        )
