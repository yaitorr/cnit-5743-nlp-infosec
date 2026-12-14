"""One bibliography, kept in step with the notes on it and with the report that cites it.

docs/references/references.bib holds every citation; docs/references/README.md holds the notes on
each source under its key; report/report.md cites by key (decision-147). These checks need no
pandoc, so they run in CI, which has none: the build would also stop on a missing key, but only on
a machine that builds the report.

They check that the three files agree, not that an entry is correct: that rests on starting from
the publisher's BibTeX and on reading the rendered reference list.

The citation parser approximates pandoc's citation syntax. Where pandoc is installed, the known
answers below are also checked against pandoc itself, so a case where the two disagree fails.
"""

import json
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
BIB = REPO / "docs" / "references" / "references.bib"
NOTES = REPO / "docs" / "references" / "README.md"
REPORT = REPO / "report" / "report.md"

# BibTeX entry types that are not references; BibTeX reads entry types without regard to case.
NOT_ENTRIES = {"comment", "preamble", "string"}
ENTRY = re.compile(r"^\s*@(\w+)\s*[{(]\s*([^,\s]+)\s*,", re.MULTILINE)
NOTE_KEY = re.compile(r"^- \*\*Key:\*\* `([^`]+)`$", re.MULTILINE)

# What pandoc does not read as citations: HTML comments, fenced code, code spans, autolinks and
# link targets. Each is matched lazily, so text between two of them stays prose.
NOT_PROSE = re.compile(
    r"<!--.*?-->"
    r"|^[ \t]*(`{3,}|~{3,}).*?^[ \t]*\1"
    r"|`[^`\n]*`"
    r"|<[a-z][\w+.-]*:[^>\s]*>"
    r"|\]\([^)\s]*",
    re.DOTALL | re.MULTILINE | re.IGNORECASE,
)
# "@" not after a word character or a backslash, then a key in braces, or a key that starts with a
# letter, digit or underscore and takes punctuation only between two of those.
CITATION = re.compile(r"(?<![\w\\])@(?:\{([^{}\s]+)\}|(\w(?:[:.#$%&+?<>~/-](?=\w)|\w)*))")


def bib_keys(text: str) -> list[str]:
    return [key for kind, key in ENTRY.findall(text) if kind.lower() not in NOT_ENTRIES]


def note_keys(text: str) -> list[str]:
    return NOTE_KEY.findall(text)


def cited_keys(markdown: str) -> set[str]:
    return {braced or bare for braced, bare in CITATION.findall(NOT_PROSE.sub(" ", markdown))}


def repeated(keys: list[str]) -> list[str]:
    return sorted(key for key, count in Counter(keys).items() if count > 1)


BIB_KEYS = bib_keys(BIB.read_text(encoding="utf-8"))
NOTE_KEYS = note_keys(NOTES.read_text(encoding="utf-8"))
REPORT_TEXT = REPORT.read_text(encoding="utf-8")


# The parsers, on text whose answer is known, so a check below cannot pass by finding nothing.


def test_bib_keys_skip_comments_strings_and_preambles_in_any_case():
    text = (
        "% a comment line\n@misc{commented,\n}\n"
        "@string{acl,\n  x}\n"
        "@Comment{noted,\n}\n"
        "@PREAMBLE{pre,\n}\n"
        "@InProceedings{vogt2021early,\n  title = {T},\n}\n"
        "  @article( ringenberg2022scoping ,\n  title = {T},\n)\n"
    )
    assert bib_keys(text) == ["commented", "vogt2021early", "ringenberg2022scoping"]


def test_note_keys_read_only_a_whole_key_line():
    text = (
        "### Vogt (2021)\n\n- **Key:** `vogt2021early`\n"
        "- **Used for:** see - **Key:** `inline2020` in prose.\n"
        "  - **Key:** `nested2020`\n"
    )
    assert note_keys(text) == ["vogt2021early"]


def test_repeated_names_each_key_used_more_than_once():
    assert repeated(["a", "b", "a", "c", "b", "a"]) == ["a", "b"]
    assert repeated(["a", "b"]) == []


CITATION_CASES = [
    ("As @vogt2021early show.", {"vogt2021early"}),
    ("Before [@vogt2021early; @an2025revisiting, p. 3].", {"vogt2021early", "an2025revisiting"}),
    ("Before [-@vogt2021early].", {"vogt2021early"}),
    ("Ends a sentence, @vogt2021early.", {"vogt2021early"}),
    ("Inner punctuation: @smith:2020.a x.", {"smith:2020.a"}),
    ("Doubled punctuation: @a--b x.", {"a"}),
    ("Braced: @{an:2025} and [-@{odd/key}].", {"an:2025", "odd/key"}),
    ("Write to team@example.org.", set()),
    (r"A literal \@vogt2021early.", set()),
    ("Code: `@vogt2021early`.", set()),
    ("<!-- @vogt2021early\n@an2025revisiting -->", set()),
    ("<!-- a -->\n\n@vogt2021early x\n\n<!-- b -->", {"vogt2021early"}),
    ("```\n@vogt2021early\n```\n", set()),
    ("```\na\n```\n\n@vogt2021early x\n\n```\nb\n```\n", {"vogt2021early"}),
    ("A [profile](https://example.org/@handle) and <https://example.org/@other>.", set()),
]


@pytest.mark.parametrize(("markdown", "expected"), CITATION_CASES)
def test_cited_keys_follow_pandocs_citation_syntax(markdown, expected):
    assert cited_keys(markdown) == expected


def pandoc_keys(markdown: str) -> set[str]:
    ast = subprocess.run(
        ["pandoc", "--from", "markdown", "--to", "json"],
        input=markdown,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    keys: set[str] = set()

    def walk(node):
        if isinstance(node, dict):
            if node.get("t") == "Cite":
                keys.update(citation["citationId"] for citation in node["c"][0])
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(json.loads(ast))
    return keys


@pytest.mark.skipif(shutil.which("pandoc") is None, reason="pandoc is not installed")
@pytest.mark.parametrize(("markdown", "expected"), CITATION_CASES)
def test_the_known_answers_are_pandocs(markdown, expected):
    assert pandoc_keys(markdown) == expected


# The committed files.


def test_bib_keys_are_unique():
    assert BIB_KEYS, "references.bib: no entries found"
    assert not (twice := repeated(BIB_KEYS)), f"references.bib: keys used twice: {twice}"


def test_each_source_has_one_section_of_notes():
    assert not (twice := repeated(NOTE_KEYS)), f"README.md: keys with two sections: {twice}"


def test_every_source_has_a_bib_entry_and_notes():
    in_bib, in_notes = set(BIB_KEYS), set(NOTE_KEYS)
    assert in_notes == in_bib, (
        f"in references.bib with no notes: {sorted(in_bib - in_notes)}; "
        f"notes with no references.bib entry: {sorted(in_notes - in_bib)}"
    )


def test_every_citation_in_the_report_is_in_the_bib():
    # Passes trivially while the draft cites nothing; the cases above test the parser itself.
    missing = cited_keys(REPORT_TEXT) - set(BIB_KEYS)
    assert not missing, f"report.md cites keys references.bib lacks: {sorted(missing)}"
