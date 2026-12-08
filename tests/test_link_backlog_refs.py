"""scripts/link_backlog_refs.py: each file's definitions for Backlog labels stay current."""

import subprocess
from pathlib import Path

import pytest

from scripts import load_script

links = load_script("link_backlog_refs")


@pytest.fixture
def backlog(tmp_path: Path) -> Path:
    """Two decisions, a task numbered past 9, and an archived task."""
    for name in (
        "decisions/decision-5 - Old-title.md",
        "decisions/decision-10 - Later.md",
        "tasks/task-13 - Run-d1.md",
        "archive/tasks/task-2 - Explore-data.md",
    ):
        (tmp_path / "backlog" / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / "backlog" / name).write_text("---\n---\n")
    return tmp_path / "backlog"


def link(backlog: Path, text: str, at: str = "docs/page.md") -> str:
    return links.link(text, backlog.parent / at, links.backlog_files(backlog))


def split(linked: str) -> tuple[str, list[str]]:
    """The prose before the generated block, and the block's definitions."""
    body, _, block = linked.partition(links.MARKER)
    return body.rstrip(), [line for line in block.splitlines() if line]


def test_each_label_gets_a_definition_relative_to_the_file(backlog):
    body, definitions = split(link(backlog, "[TASK-13] follows [decision-5].\n"))

    assert body == "[TASK-13] follows [decision-5]."
    assert definitions == [
        "[decision-5]: <../backlog/decisions/decision-5 - Old-title.md>",
        "[TASK-13]: <../backlog/tasks/task-13 - Run-d1.md>",
    ]


def test_paths_are_relative_from_the_repo_root_and_from_nested_folders(backlog):
    _, at_root = split(link(backlog, "[decision-5]\n", at="README.md"))
    _, nested = split(link(backlog, "[decision-5]\n", at="docs/references/README.md"))

    assert at_root == ["[decision-5]: <backlog/decisions/decision-5 - Old-title.md>"]
    assert nested == ["[decision-5]: <../../backlog/decisions/decision-5 - Old-title.md>"]


def test_definitions_are_sorted_by_number_and_written_once_per_id(backlog):
    _, definitions = split(
        link(backlog, "[decision-10], [Decision-5], [decision-5] and [TASK-2]\n")
    )

    assert [d.split("]")[0] + "]" for d in definitions] == [
        "[decision-5]",
        "[decision-10]",
        "[TASK-2]",
    ]


@pytest.mark.parametrize(
    "text",
    [
        "A bare decision-5 or TASK-13 is not a label.\n",
        "An inline link [decision-5](elsewhere.md) has its own destination.\n",
        "A full reference [decision-5][other] names another label.\n",
        "Code `[TASK-13]` is an example.\n",
        "```\n[TASK-13]\n```\n",
        "~~~~\n```\n[TASK-13]\n```\n~~~~\n",
        "> ```\n> [TASK-13]\n> ```\n",
        "Para.\n\n    [TASK-13] indented code\n",
        "<!-- [TASK-13] -->\n",
    ],
    ids=[
        "bare id",
        "inline link",
        "full reference",
        "code span",
        "fence",
        "nested fence",
        "fence in a quote",
        "indented code",
        "HTML comment",
    ],
)
def test_text_without_shortcut_labels_in_prose_is_returned_unchanged(backlog, text):
    assert link(backlog, text) == text


def test_a_label_after_a_fence_is_still_defined(backlog):
    _, definitions = split(link(backlog, "```\ncode\n```\n\n[TASK-13]\n"))
    assert definitions == ["[TASK-13]: <../backlog/tasks/task-13 - Run-d1.md>"]


def test_prose_is_never_changed(backlog):
    text = "Line one, [decision-5].\n\n- [TASK-13] item\n"
    body, _ = split(link(backlog, text))
    assert body == text.rstrip()


def test_linking_twice_changes_nothing(backlog):
    once = link(backlog, "[decision-5] and [TASK-13].\n")
    assert link(backlog, once) == once


def test_a_renamed_file_updates_its_definition(backlog):
    """Backlog renames a file when its title is edited; rerunning follows the rename."""
    before = link(backlog, "[decision-5]\n")
    old = backlog / "decisions/decision-5 - Old-title.md"
    old.rename(old.with_name("decision-5 - New-title.md"))

    assert split(link(backlog, before))[1] == [
        "[decision-5]: <../backlog/decisions/decision-5 - New-title.md>"
    ]


def test_removing_a_label_drops_its_definition(backlog):
    linked = link(backlog, "[decision-5] and [TASK-13]\n")
    _, definitions = split(link(backlog, linked.replace(" and [TASK-13]", "", 1)))
    assert definitions == ["[decision-5]: <../backlog/decisions/decision-5 - Old-title.md>"]


def test_removing_the_last_label_drops_the_whole_block(backlog):
    linked = link(backlog, "Intro.\n\n[decision-5]\n")
    unlinked = linked.replace("[decision-5]", "decision five", 1)
    assert link(backlog, unlinked) == "Intro.\n\ndecision five\n"


def test_the_marker_shown_in_a_fence_does_not_truncate_the_file(backlog):
    text = f"How it works:\n\n```\n{links.MARKER}\n```\n\n[TASK-13]\n"
    linked = link(backlog, text)

    assert linked.startswith(text)
    assert linked.endswith("\n[TASK-13]: <../backlog/tasks/task-13 - Run-d1.md>\n")
    assert link(backlog, linked) == linked


def test_a_label_with_no_backlog_file_is_an_error(backlog):
    with pytest.raises(links.BacklogLinkError, match="decision-99"):
        link(backlog, "[decision-99]\n")


def test_two_files_with_the_same_id_are_an_error(backlog):
    (backlog / "archive/decisions").mkdir(parents=True)
    (backlog / "archive/decisions/decision-5 - Stale-copy.md").write_text("")
    with pytest.raises(links.BacklogLinkError, match="decision-5"):
        links.backlog_files(backlog)


@pytest.mark.parametrize(
    ("prose", "label"),
    [
        ("Two remain, [TASK-13]: it waits.", "[TASK-13]"),
        ("A collapsed reference, [TASK-13][].", "[TASK-13]"),
        ("An unpaired `backtick.\n\n[TASK-13] here\n\nand ` later.", "[TASK-13]"),
        ("*see [TASK-13]* for more", "[TASK-13]"),
        ("| task | note |\n|---|---|\n| [TASK-13] | open |", "[TASK-13]"),
        ("> Quoted: [TASK-13].", "[TASK-13]"),
    ],
    ids=[
        "colon mid-line",
        "collapsed reference",
        "unpaired backtick",
        "emphasis",
        "table cell",
        "blockquote",
    ],
)
def test_labels_easy_to_miss_are_still_defined(backlog, prose, label):
    _, definitions = split(link(backlog, prose + "\n"))
    assert [d.split(":")[0] for d in definitions] == [label]


@pytest.mark.parametrize(
    "text",
    [
        "[TASK-13]: done\n",
        "- [TASK-13]: done\n",
        "Intro.\n\n[decision-5]: <../somewhere.md>\n",
    ],
    ids=["line starting with a label", "list item starting with a label", "pasted definition"],
)
def test_a_backlog_definition_written_by_hand_is_an_error(backlog, text):
    """It would shadow the generated one, and as a list item it renders as an empty bullet."""
    with pytest.raises(links.BacklogLinkError, match="defined above the generated block"):
        link(backlog, text)


@pytest.mark.parametrize(
    "text",
    ["See [the plan [TASK-13]](https://example.org).\n", "An image ![TASK-13] is not a link.\n"],
    ids=["inside link text", "image"],
)
def test_labels_that_a_definition_would_change_are_left_alone(backlog, text):
    assert link(backlog, text) == text


@pytest.mark.parametrize("separator", ["\x0c", "\u2028", "\x85"])
def test_unusual_line_breaks_above_the_block_never_cut_prose(backlog, separator):
    text = f"Page{separator}break.\n\nKeep [TASK-13].\n\nFinal paragraph.\n"
    once = link(backlog, text)
    assert link(backlog, once) == once
    assert "Final paragraph." in once


def test_two_generated_blocks_are_an_error(backlog):
    linked = link(backlog, "[decision-5]\n")
    with pytest.raises(links.BacklogLinkError, match="more than one generated block"):
        link(backlog, linked.replace("\n" + links.MARKER, "\nMore.\n\n" + links.MARKER) + linked)


def test_a_marker_moved_into_a_quote_leaves_its_definitions_as_an_error(backlog):
    """Not recognised as the block, its definitions would be kept and never follow a rename."""
    linked = link(backlog, "[decision-5]\n").replace(links.MARKER, "> " + links.MARKER)
    with pytest.raises(links.BacklogLinkError, match="defined above the generated block"):
        link(backlog, linked)


def test_a_leading_zero_is_an_error(backlog):
    """[TASK-013] would get a definition for [TASK-13], which does not match it."""
    with pytest.raises(links.BacklogLinkError, match=r"\[TASK-13\], not \[TASK-013\]"):
        link(backlog, "[TASK-013]\n")


@pytest.mark.parametrize(
    "after",
    ["\n## Added later\n\nMore [TASK-13].\n", "\nA note.\n", "\n[brief]: https://example.org\n"],
    ids=["new section", "a line of prose", "another definition"],
)
def test_text_below_the_block_is_an_error_not_a_second_block(backlog, after):
    linked = link(backlog, "[decision-5]\n")
    with pytest.raises(links.BacklogLinkError, match="below the generated block"):
        link(backlog, linked + after)


@pytest.mark.parametrize(
    "variant",
    [lambda t: t.replace(">\n", ">  \n"), lambda t: t.rstrip("\n")],
    ids=["trailing spaces", "no final newline"],
)
def test_a_block_with_harmless_whitespace_is_still_recognised(backlog, variant):
    linked = link(backlog, "[decision-5]\n")
    assert link(backlog, variant(linked)) == linked


@pytest.fixture
def repo(backlog: Path) -> Path:
    """A git repo around ``backlog``: ``markdown_files`` asks git what is in the working tree."""
    subprocess.run(["git", "init", "-q"], cwd=backlog.parent, check=True)
    return backlog.parent


def test_markdown_files_include_new_files_and_skip_backlog_and_ignored_ones(repo):
    (repo / "docs").mkdir()
    (repo / "docs/new.md").write_text("untracked, not yet added\n")
    (repo / "notes.txt").write_text("not markdown\n")
    (repo / ".gitignore").write_text("private/\n")
    (repo / "private").mkdir()
    (repo / "private/secret.md").write_text("ignored\n")

    assert links.markdown_files(repo) == [repo / "docs/new.md"]


def test_check_reports_stale_files_without_writing_them(repo, capsys):
    page = repo / "page.md"
    page.write_text("[decision-5]\n")

    assert links.main(["--check"], repo=repo) == 1
    assert page.read_text() == "[decision-5]\n"
    assert "page.md" in capsys.readouterr().out

    assert links.main([], repo=repo) == 0
    assert links.MARKER in page.read_text()
    assert links.main(["--check"], repo=repo) == 0


def test_an_unknown_label_fails_the_run_with_a_message(repo, capsys):
    page = repo / "page.md"
    page.write_text("[TASK-99]\n")

    assert links.main([], repo=repo) == 1
    assert "task-99" in capsys.readouterr().err
    assert page.read_text() == "[TASK-99]\n"


def test_every_markdown_file_in_the_repo_is_current():
    """Repo-wide. If it fails, run: uv run --no-project scripts/link_backlog_refs.py"""
    stale = links.stale_files()
    assert not stale, f"Stale Backlog links in {sorted(str(p) for p in stale)}"
