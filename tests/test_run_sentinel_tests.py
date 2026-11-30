"""Tests for scripts/run_sentinel_tests.py: the pure logic and the git checkout, with no network.

The clone is exercised against a throwaway local repository standing in for GitHub. Running the
real suite against the real pin is verified by running the script, not here.
"""

import re
import subprocess
from pathlib import Path

import pytest

from scripts import load_script

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def script():
    return load_script("run_sentinel_tests")


# --- the pin -----------------------------------------------------------------------------------


def test_pin_is_a_full_sha_and_matches_the_readme(script):
    url, rev = script.read_pin()
    assert url.startswith("https://github.com/Roblox/Sentinel")
    assert re.fullmatch(r"[0-9a-f]{40}", rev)

    readme = (REPO / "README.md").read_text(encoding="utf-8")
    section = readme.split("## Pinned third-party artifacts", 1)[1].split("\n## ", 1)[0]
    rows = [
        line for line in section.splitlines() if line.startswith("|") and "Roblox Sentinel" in line
    ]
    assert len(rows) == 1
    assert re.findall(r"`([0-9a-f]{40})`", rows[0]) == [rev]


def test_a_branch_name_is_not_accepted_as_the_pin(script, tmp_path):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        '[tool.uv.sources]\nsentinel = { git = "https://example.test/s", rev = "main" }\n'
    )
    with pytest.raises(script.SentinelTestError, match="full SHA"):
        script.read_pin(pyproject)


# --- reading pytest's output -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("output", "expected"),
    [
        ("....\n114 passed, 3 warnings in 5.55s\n", {"passed": 114, "warnings": 3}),
        (
            "FAILED tests/test_x.py::test_a - 3 passed earlier\n"
            "1 failed, 113 passed, 2 skipped in 12.00s\n",
            {"failed": 1, "passed": 113, "skipped": 2},
        ),
        ("2 errors in 0.31s\n", {"errors": 2}),
        ("no tests ran in 0.01s\n", {}),
        ("Traceback ... something crashed before pytest could summarise\n", {}),
    ],
)
def test_parse_summary(script, output, expected):
    assert script.parse_summary(output) == expected


# --- is the installed package the code the suite tested? ----------------------------------------


def make_tree(root: Path, files: dict[str, str]) -> Path:
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)
    return root


def test_identical_trees_have_no_differences(script, tmp_path):
    files = {"__init__.py": "a", "io/index_io.py": "b"}
    a = make_tree(tmp_path / "a", files)
    b = make_tree(tmp_path / "b", files)
    assert script.tree_differences(a, b) == []


def test_bytecode_caches_are_ignored(script, tmp_path):
    a = make_tree(tmp_path / "a", {"m.py": "x"})
    b = make_tree(tmp_path / "b", {"m.py": "x", "__pycache__/m.cpython-312.pyc": "junk"})
    assert script.tree_differences(a, b) == []


def test_changed_and_one_sided_files_are_reported(script, tmp_path):
    a = make_tree(tmp_path / "a", {"same.py": "x", "edited.py": "old", "only_installed.py": "y"})
    b = make_tree(tmp_path / "b", {"same.py": "x", "edited.py": "new", "only_checkout.py": "z"})
    assert script.tree_differences(a, b) == ["only_checkout.py", "only_installed.py", "edited.py"]


# --- which encoder revision did a bare Hub name resolve to? -------------------------------------


def test_resolved_encoder_revision_reads_the_main_ref(script, tmp_path):
    ref = tmp_path / "models--org--name" / "refs" / "main"
    ref.parent.mkdir(parents=True)
    ref.write_text("abc123\n")
    assert script.resolved_encoder_revision(tmp_path, "org/name") == "abc123"


def test_resolved_encoder_revision_is_none_when_never_downloaded(script, tmp_path):
    assert script.resolved_encoder_revision(tmp_path, "org/name") is None


# --- the checkout, against a local repository standing in for GitHub ---------------------------


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.test", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


@pytest.fixture
def origin(tmp_path):
    """A repository with two commits; returns (url, first_sha, second_sha)."""
    repo = tmp_path / "origin"
    repo.mkdir()
    git(repo, "init", "-q")
    # GitHub serves any commit by SHA; a plain local repository only does when told to.
    git(repo, "config", "uploadpack.allowAnySHA1InWant", "true")
    (repo / "f.txt").write_text("one")
    git(repo, "add", ".")
    git(repo, "commit", "-q", "-m", "one")
    first = git(repo, "rev-parse", "HEAD")
    (repo / "f.txt").write_text("two")
    git(repo, "commit", "-q", "-am", "two")
    return repo.as_uri(), first, git(repo, "rev-parse", "HEAD")


def test_checkout_lands_on_the_pinned_commit_not_the_branch_tip(script, origin, tmp_path):
    url, first, _second = origin
    dest = tmp_path / "checkout"
    script.ensure_checkout(dest, url, first)
    assert git(dest, "rev-parse", "HEAD") == first
    assert (dest / "f.txt").read_text() == "one"


def test_an_existing_checkout_at_the_pin_is_reused_without_the_network(script, origin, tmp_path):
    url, first, _second = origin
    dest = tmp_path / "checkout"
    script.ensure_checkout(dest, url, first)
    script.ensure_checkout(dest, "file:///does/not/exist", first)  # would fail if it fetched
    assert git(dest, "rev-parse", "HEAD") == first


def test_a_checkout_at_another_commit_is_replaced(script, origin, tmp_path):
    url, first, second = origin
    dest = tmp_path / "checkout"
    script.ensure_checkout(dest, url, first)
    script.ensure_checkout(dest, url, second)
    assert git(dest, "rev-parse", "HEAD") == second
    assert (dest / "f.txt").read_text() == "two"


def test_a_modified_checkout_is_refused_rather_than_trusted(script, origin, tmp_path):
    url, first, _second = origin
    dest = tmp_path / "checkout"
    script.ensure_checkout(dest, url, first)
    (dest / "f.txt").write_text("tampered")
    with pytest.raises(script.SentinelTestError, match="modified files"):
        script.ensure_checkout(dest, url, first)
    assert (dest / "f.txt").read_text() == "tampered"  # nothing was deleted


def test_a_directory_that_is_not_a_checkout_is_never_deleted(script, origin, tmp_path):
    url, first, _second = origin
    dest = tmp_path / "somewhere_else"
    dest.mkdir()
    (dest / "precious.txt").write_text("keep me")
    with pytest.raises(script.SentinelTestError, match="not a git checkout"):
        script.ensure_checkout(dest, url, first)
    assert (dest / "precious.txt").read_text() == "keep me"
