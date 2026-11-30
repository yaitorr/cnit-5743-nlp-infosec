"""Tiny synthetic corpus in the exact PAN-2012 on-disk layout. No real data, ever.

``SPEC`` describes a handful of conversations built to hit each rule in the dataset contract
(empties, double escaping, label mapping, flag boundaries). ``write_corpus`` serialises it with
the real directory and file names, so the loader is tested against the format it will meet.
"""

from dataclasses import dataclass, field
from pathlib import Path
from xml.sax.saxutils import escape

PAN = "pan12-sexual-predator-identification"
TRAIN_DIR = f"{PAN}-training-corpus-2012-05-01"
TEST_DIR = f"{PAN}-test-corpus-2012-05-21"
TRAIN_XML = f"{TRAIN_DIR}/{PAN}-training-corpus-2012-05-01.xml"
TRAIN_PREDATORS = f"{TRAIN_DIR}/{PAN}-training-corpus-predators-2012-05-01.txt"
TEST_XML = f"{TEST_DIR}/{PAN}-test-corpus-2012-05-17.xml"
TEST_PREDATORS = f"{TEST_DIR}/{PAN}-groundtruth-problem1.txt"
TEST_PROBLEM2 = f"{TEST_DIR}/{PAN}-groundtruth-problem2.txt"


@dataclass(frozen=True)
class RawConversation:
    id: str
    messages: list[tuple[str, str]]  # (author, text)
    lines: list[int] | None = None  # source line numbers; default 1..n, as in the real corpus


@dataclass(frozen=True)
class Corpus:
    train: list[RawConversation]
    test: list[RawConversation]
    train_predators: set[str]
    test_predators: set[str]
    problem2: dict[str, set[int]] = field(default_factory=dict)  # test only: id -> source lines


def lorem(n: int, author: str = "u") -> list[tuple[str, str]]:
    return [(author, f"synthetic message {i}") for i in range(1, n + 1)]


SPEC = Corpus(
    train=[
        # Positive: predator p1 among 7 messages, two authors (passes both flags).
        RawConversation("t-pos", [("p1" if i % 2 else "v1", f"train line {i}") for i in range(7)]),
        RawConversation("t-short", [("u1", "hi"), ("u2", "hello"), ("u1", "bye")]),
        # Exactly 6 messages from one author: meets the length flag, fails the author flag.
        RawConversation("t-single", lorem(6, "u3")),
        # Lines 2 and 3 are blank, so they are dropped and the rest renumbered 1, 2.
        RawConversation("t-gaps", [("u1", "first"), ("u2", ""), ("u1", "   \n "), ("u2", "last")]),
        # Test-split predator "p2" writing in a train conversation: predator lists are per split.
        RawConversation("t-cross", [("p2", "not a train predator"), ("u1", "hello")]),
    ],
    test=[
        # Positive with an empty message at line 3; problem-2 flags lines 2 and 5, which become
        # indices 2 and 4 after the empty line is dropped.
        RawConversation(
            "s-pos",
            [
                ("p2", "one"),
                ("v2", "two"),
                ("p2", ""),
                ("v2", "four"),
                ("p2", "five"),
                ("v2", "six"),
                ("p2", "seven"),
                ("v2", "eight"),
            ],
        ),
        # 5 non-empty + 1 empty: six lines in the file, but not "at least 6 messages".
        RawConversation("s-five", [*lorem(5, "u4"), ("u5", "")]),
        # Nothing but blanks: kept, with zero messages (flags, not deletions).
        RawConversation("s-allempty", [("u6", ""), ("u7", "  ")]),
        # Text that is a doubly escaped entity: blank only *after* cleaning, so it must go.
        RawConversation("s-entity", [("u8", "hello"), ("u9", "&nbsp;"), ("u8", "a &amp; b")]),
        # Source lines that are neither 1..n nor equal to position; problem-2 flags line 7.
        RawConversation("s-offset", lorem(3, "u10"), lines=[3, 7, 9]),
        RawConversation("s-one", [("u11", "just one")]),
        RawConversation("s-unicode", [("\u00fcser", "h\u00e9llo \u2713 na\u00efve")]),
        # Author ids are stripped before matching, so padding must not hide a predator.
        RawConversation("s-padded", [(" p2 ", "padded author")]),
        # Train-split predator "p1" writing in a test conversation: not a test predator.
        RawConversation("s-cross", [("p1", "not a test predator"), ("u12", "hello")]),
    ],
    train_predators={"p1"},
    test_predators={"p2"},
    problem2={"s-pos": {2, 5}, "s-offset": {7}},
)


def _xml(conversations: list[RawConversation]) -> str:
    out = ['<?xml version="1.0" encoding="UTF-8"?>', "<conversations>"]
    for conv in conversations:
        out.append(f'<conversation id="{conv.id}">')
        lines = conv.lines or range(1, len(conv.messages) + 1)
        for line, (author, text) in zip(lines, conv.messages, strict=True):
            out.append(
                f'<message line="{line}"><author>{author}</author><time>10:00</time>'
                f"<text>{escape(text)}</text></message>"
            )
        out.append("</conversation>")
    out.append("</conversations>")
    return "\r\n".join(out)  # the real corpus uses CRLF


def write_corpus(root: Path, corpus: Corpus = SPEC) -> Path:
    """Write ``corpus`` under ``root`` with PAN-2012's directory and file names."""
    files = {
        TRAIN_XML: _xml(corpus.train),
        TEST_XML: _xml(corpus.test),
        TRAIN_PREDATORS: "\n".join(sorted(corpus.train_predators)) + "\n",
        TEST_PREDATORS: "\n".join(sorted(corpus.test_predators)) + "\n",
        TEST_PROBLEM2: "".join(
            f"{cid}\t{line}\n" for cid, lines in corpus.problem2.items() for line in sorted(lines)
        ),
    }
    for relative, content in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="")
    return root
