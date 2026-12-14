"""One bibliography, kept in step with the notes on it and with the report that cites it.

docs/references/references.bib holds every citation; docs/references/README.md holds the notes on
each source under its key; report/report.md cites by key (decision-147). These checks need no
pandoc, so they run in CI, which has none: the build would also stop on a missing key, but only on
a machine that builds the report.

They check that the three files agree, not that an entry is correct: that rests on starting from
the publisher's BibTeX and on reading the rendered reference list.
"""

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
BIB = REPO / "docs" / "references" / "references.bib"
NOTES = REPO / "docs" / "references" / "README.md"
REPORT = REPO / "report" / "report.md"

# BibTeX entry types that are not references.
NOT_ENTRIES = {"comment", "preamble", "string"}
ENTRY = re.compile(r"^@(\w+)\s*\{\s*([^,\s]+)\s*,", re.MULTILINE)
NOTE_KEY = re.compile(r"^- \*\*Key:\*\* `([^`]+)`$", re.MULTILINE)

# What pandoc does not read as Markdown citations: HTML comments, fenced code and code spans.
NOT_PROSE = re.compile(r"<!--.*?-->|^(```|~~~).*?^\1|`[^`\n]*`", re.DOTALL | re.MULTILINE)
# pandoc's citation key: "@" not preceded by a word character or a backslash, then a key that
# starts and ends with a letter, digit or underscore, with punctuation allowed only inside it.
CITATION = re.compile(r"(?<![\w\\])@(\w(?:[\w:.#$%&+?<>~/-]*\w)?)")


def bib_keys(text: str) -> list[str]:
    return [key for kind, key in ENTRY.findall(text) if kind.lower() not in NOT_ENTRIES]


def note_keys(text: str) -> list[str]:
    return NOTE_KEY.findall(text)


def cited_keys(markdown: str) -> set[str]:
    return set(CITATION.findall(NOT_PROSE.sub("", markdown)))


# The parsers, on text whose answer is known, so a check below cannot pass by finding nothing.


def test_bib_keys_skip_comments_strings_and_preambles():
    text = (
        "% a comment line @misc{fake,\n"
        "@string{acl = {ACL}}\n"
        "@Comment{nothing here}\n"
        "@InProceedings{vogt2021early,\n  title = {T},\n}\n"
        "@article{ ringenberg2022scoping ,\n  title = {T},\n}\n"
    )
    assert bib_keys(text) == ["vogt2021early", "ringenberg2022scoping"]


def test_note_keys_read_only_the_key_line():
    text = "### Vogt (2021)\n\n- **Key:** `vogt2021early`\n- **Used for:** see `other2020x`.\n"
    assert note_keys(text) == ["vogt2021early"]


@pytest.mark.parametrize(
    ("markdown", "expected"),
    [
        ("As @vogt2021early show.", {"vogt2021early"}),
        (
            "Shown before [@vogt2021early; @an2025revisiting, p. 3].",
            {"vogt2021early", "an2025revisiting"},
        ),
        ("Shown before [-@vogt2021early].", {"vogt2021early"}),
        ("Ends a sentence, @vogt2021early.", {"vogt2021early"}),
        ("Inner punctuation: @smith:2020.a.", {"smith:2020.a"}),
        ("Write to team@example.org.", set()),
        (r"A literal \@ sign.", set()),
        ("Code: `@vogt2021early`.", set()),
        ("<!-- @vogt2021early -->", set()),
        ("```\n@vogt2021early\n```\n", set()),
    ],
)
def test_cited_keys_follow_pandocs_citation_syntax(markdown, expected):
    assert cited_keys(markdown) == expected


# The committed files.


def test_bib_keys_are_unique():
    keys = bib_keys(BIB.read_text(encoding="utf-8"))
    assert keys, "references.bib: no entries found"
    duplicates = sorted({key for key in keys if keys.count(key) > 1})
    assert not duplicates, f"references.bib: keys used more than once: {duplicates}"


def test_every_source_has_a_bib_entry_and_notes():
    in_bib = bib_keys(BIB.read_text(encoding="utf-8"))
    in_notes = note_keys(NOTES.read_text(encoding="utf-8"))
    assert len(in_notes) == len(set(in_notes)), "README.md: a key has two sections"
    assert sorted(in_notes) == sorted(in_bib), (
        f"in references.bib with no notes: {sorted(set(in_bib) - set(in_notes))}; "
        f"notes with no references.bib entry: {sorted(set(in_notes) - set(in_bib))}"
    )


def test_every_citation_in_the_report_is_in_the_bib():
    missing = cited_keys(REPORT.read_text(encoding="utf-8")) - set(
        bib_keys(BIB.read_text(encoding="utf-8"))
    )
    assert not missing, f"report.md cites keys references.bib lacks: {sorted(missing)}"
