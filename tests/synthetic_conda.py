"""Tiny synthetic CONDA in the real on-disk layout: three flat CSVs. No real data, ever.

``SPEC`` holds rows built to hit each loader rule: one match scattered across all three files and
listed out of order, same-second ties, a blank utterance, a match with only test rows, an empty
``playerId``. ``write_corpus`` writes them with CONDA's own file names and columns; the test file
has no label columns, as shipped.
"""

import csv
from dataclasses import dataclass
from pathlib import Path

LABEL_COLUMNS = ["intentClass", "slotClasses", "slotTokens"]
COLUMNS = ["Id", "matchId", "conversationId", "utterance", "chatTime", "playerSlot", "playerId"]


@dataclass(frozen=True)
class Row:
    file: str  # "train", "valid" or "test"
    id: int
    match: int
    time: int
    slot: int
    text: str
    labels: str = ""  # space-separated slot classes, as in slotClasses; ignored for test rows
    player: str = "7"
    conversation: str = "c"


SPEC = [
    # Match 20: scattered over all three files and listed out of Id order inside the train file.
    # Ids 102 and 101 share second 5 and 102 is written first, so only an Id tie-break orders them.
    # Two conversationIds ("a", "b"), still one conversation. Labelled tokens: 2 S of 6, no SEPA.
    Row("valid", 103, 20, 9, 1, "third", "S O", conversation="b"),
    Row("train", 105, 20, 15, 0, "   ", "O", conversation="b"),  # blank: dropped, line 105 skipped
    Row("train", 102, 20, 5, 1, "second", "O", conversation="a"),
    Row("train", 101, 20, 5, 0, "first", "S SEPA O", conversation="a"),
    Row("test", 104, 20, 12, 2, "fourth", conversation="b"),
    Row("valid", 106, 20, 18, 2, "sixth", "", player="", conversation="b"),  # no tokens or playerId
    # Match 3: a smaller matchId than 20, so it comes first. Lower Ids but later chatTimes than
    # match 20, so Id-vs-time agreement holds per match but not across the corpus. Reuses
    # conversationId "a" and slot 0 from match 20.
    Row("train", 10, 3, 100, 4, "pre-game", "D T", conversation="a"),
    Row("train", 11, 3, 101, 0, "go", "O", conversation="a"),
    # Match 7: only test rows, so no labelled token; negative chatTime (before the game); slot 0.
    Row("test", 50, 7, -5, 0, "only test"),
    Row("test", 51, 7, -2, 9, "still test"),
]


def write_corpus(root: Path, rows: list[Row] = SPEC) -> Path:
    """Write ``rows`` into ``root`` as CONDA_train/valid/test.csv; return ``root``."""
    for name in ("train", "valid", "test"):
        labelled = name != "test"
        header = COLUMNS + (LABEL_COLUMNS if labelled else [])
        with (root / f"CONDA_{name}.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(header)
            for row in (r for r in rows if r.file == name):
                cells = [
                    row.id,
                    row.match,
                    row.conversation,
                    row.text,
                    row.time,
                    row.slot,
                    row.player,
                ]
                if labelled:
                    classes = f"{row.labels} " if row.labels else ""  # trailing space, as shipped
                    tokens = " ".join(f"w ({label})," for label in row.labels.split())
                    cells += ["O", classes, tokens]
                writer.writerow(cells)
    return root
