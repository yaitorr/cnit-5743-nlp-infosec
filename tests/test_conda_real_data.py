"""Local-only check that the CONDA loader accounts for every row of the real corpus.

Skipped when ``data/conda`` is absent (CI never has it). Asserts counts, ids and column names only;
never prints or compares chat text. The loader is checked against a plain ``csv`` pass over the
same files and against the totals recorded in ``data/README.md``.
"""

import csv
from pathlib import Path

import pytest
from synthetic_conda import COLUMNS, LABEL_COLUMNS

from grooming_eval.data import Split
from grooming_eval.data.conda import FILES, LABELLED_FILES, SEPARATOR, SLANG, Conda

REPO = Path(__file__).resolve().parents[1]
DATA = REPO / "data" / "conda"
MATCHES = 1921  # data/README.md, "CONDA provenance"; update both together
UTTERANCES = 44869

pytestmark = pytest.mark.skipif(not DATA.is_dir(), reason="data/conda is not available")


def read(name: str) -> tuple[list[str], list[dict[str, str]]]:
    with (DATA / name).open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        return list(reader.fieldnames or []), list(reader)


@pytest.fixture(scope="module")
def raw_rows() -> list[dict[str, str]]:
    return [row for name in FILES for row in read(name)[1]]


@pytest.fixture(scope="module")
def conversations():
    return list(Conda(DATA).conversations(Split.TEST))


@pytest.mark.parametrize("name", FILES)
def test_headers_match_the_synthetic_fixture(name):
    expected = COLUMNS + (LABEL_COLUMNS if name in LABELLED_FILES else [])
    assert read(name)[0] == expected


def test_totals_match_the_data_readme(raw_rows, conversations):
    assert len(raw_rows) == UTTERANCES
    assert len(conversations) == MATCHES


def test_messages_are_exactly_the_non_blank_rows_addressed_by_id(raw_rows, conversations):
    # Raw whitespace, not the cleaner: the default cleaner blanks no row that has text
    # (TASK-15 notes), so a difference here means the loader dropped or kept the wrong rows.
    expected = {(r["matchId"], int(r["Id"])) for r in raw_rows if r["utterance"].strip()}
    got = {(c.id, m.line) for c in conversations for m in c.messages}
    assert got == expected


def test_each_match_has_contiguous_ids(raw_rows):
    """Why a gap in ``Message.line`` means a dropped blank row, as for PAN-2012 (conda.py)."""
    ids: dict[str, list[int]] = {}
    for row in raw_rows:
        ids.setdefault(row["matchId"], []).append(int(row["Id"]))
    assert all(max(v) - min(v) + 1 == len(v) for v in ids.values())


def test_slang_totals_match_a_plain_count(conversations):
    labels = [
        label
        for name in LABELLED_FILES
        for row in read(name)[1]
        for label in row["slotClasses"].split()
        if label != SEPARATOR
    ]
    counts = Conda(DATA).slang()
    assert counts.keys() == {c.id for c in conversations}
    assert sum(c.slang for c in counts.values()) == labels.count(SLANG)
    assert sum(c.labelled for c in counts.values()) == len(labels)
