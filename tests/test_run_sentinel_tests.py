"""Tests for scripts/run_sentinel_tests.py: the pure logic and the git checkout, with no network.

The clone is exercised against a throwaway local repository standing in for GitHub. Running the
real suite against the real pin is verified by running the script, not here.
"""

import os
import re
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import load_script

REPO = Path(__file__).resolve().parents[1]
PIN = "1" * 40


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


def test_a_missing_sentinel_source_is_a_clear_error_not_a_keyerror(script, tmp_path):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text("[tool.uv.sources]\nother = { git = 'https://example.test/o' }\n")
    with pytest.raises(script.SentinelTestError, match="no .*sentinel"):
        script.read_pin(pyproject)


# --- the exit code ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("pytest_exit", "resolved", "expected"),
    [
        (0, PIN, 0),
        (1, PIN, 1),  # suite failed: pytest's own code passes through
        (5, PIN, 5),  # nothing collected
        (0, "f" * 40, 11),  # suite passed on an encoder that is not the pin
        (0, None, 11),  # the Hub name never resolved, so nothing proves the pin
        (1, "f" * 40, 1),  # a failing suite is reported first
    ],
)
def test_verdict(script, pytest_exit, resolved, expected):
    assert script.verdict(pytest_exit, resolved, PIN) == expected


@pytest.fixture
def stubbed_run(script, monkeypatch, tmp_path):
    """run() with everything outside its own logic replaced; returns a dict the test can adjust."""
    state = {"differences": [], "pytest_exit": 0, "resolved": PIN, "ran_suite": False}
    fake_encoder = SimpleNamespace(REPO_ID="org/enc", REVISION=PIN)

    def fake_run(command, cwd):
        state["ran_suite"] = True
        return subprocess.CompletedProcess(
            command, state["pytest_exit"], "....\n3 passed in 0.10s\n", ""
        )

    monkeypatch.setattr(script, "read_pin", lambda: ("https://example.test/s", "a" * 40))
    monkeypatch.setattr(script, "load_fetch_encoder", lambda: fake_encoder)
    monkeypatch.setattr(script, "ensure_checkout", lambda *args: None)
    monkeypatch.setattr(
        script,
        "probe",
        lambda python: {
            "sentinel_file": "/x/sentinel/__init__.py",
            "hub_cache": str(tmp_path),
            "versions": {"sentinel": "9"},
        },
    )
    monkeypatch.setattr(script, "tree_differences", lambda *args: state["differences"])
    monkeypatch.setattr(script, "resolved_encoder_revision", lambda *args: state["resolved"])
    monkeypatch.setattr(script, "_run", fake_run)
    return state


def test_run_passes_when_the_suite_passes_and_the_encoder_is_the_pin(script, stubbed_run, capsys):
    assert script.run(Path("python")) == 0
    out = capsys.readouterr().out
    assert "3 passed in 0.10s (exit 0)" in out
    assert "installed package == checkout" in out


def test_run_returns_the_suites_own_failure_code(script, stubbed_run):
    stubbed_run["pytest_exit"] = 1
    assert script.run(Path("python")) == 1


def test_run_fails_when_the_encoder_is_not_the_pin_even_though_tests_passed(
    script, stubbed_run, capsys
):
    stubbed_run["resolved"] = "f" * 40
    assert script.run(Path("python")) == script.EXIT_ENCODER_NOT_PINNED
    assert "does not describe environment A" in capsys.readouterr().err


def test_run_refuses_before_running_the_suite_when_the_install_differs(script, stubbed_run):
    stubbed_run["differences"] = ["io/index_io.py"]
    with pytest.raises(script.SentinelTestError, match=r"differs from the pinned checkout"):
        script.run(Path("python"))
    assert not stubbed_run["ran_suite"]


def test_main_maps_a_failed_precondition_to_its_own_exit_code(script, monkeypatch, capsys):
    def refuse(python):
        raise script.SentinelTestError("nope")

    monkeypatch.setattr(script, "run", refuse)
    monkeypatch.setattr("sys.argv", ["run_sentinel_tests.py"])
    assert script.main() == script.EXIT_PRECONDITION
    assert "FAIL: nope" in capsys.readouterr().err


def test_main_passes_a_relative_python_as_absolute_without_following_symlinks(
    script, monkeypatch, tmp_path
):
    """The suite runs from inside the checkout, so a relative path would point nowhere there; a
    venv's python is a symlink to the base interpreter, so resolving it would leave the venv."""
    seen = []
    monkeypatch.setattr(script, "run", lambda python: seen.append(python) or 0)
    monkeypatch.chdir(tmp_path)
    (tmp_path / "venv" / "bin").mkdir(parents=True)
    (tmp_path / "venv" / "bin" / "python").symlink_to(tmp_path / "base-python")
    monkeypatch.setattr("sys.argv", ["run_sentinel_tests.py", "--python", "venv/bin/python"])
    assert script.main() == 0
    assert seen == [tmp_path / "venv" / "bin" / "python"]


def test_a_missing_interpreter_is_reported_with_the_fix_not_a_traceback(script, tmp_path):
    with pytest.raises(script.SentinelTestError, match="cannot run"):
        script.probe(tmp_path / "no" / "such" / "python")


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
    assert script.tree_differences(a, b) == ["edited.py", "only_checkout.py", "only_installed.py"]


# --- which encoder revision did a bare Hub name resolve to? -------------------------------------


def test_resolved_encoder_revision_reads_the_main_ref(script, tmp_path):
    ref = tmp_path / "models--org--name" / "refs" / "main"
    ref.parent.mkdir(parents=True)
    ref.write_text("abc123\n")
    assert script.resolved_encoder_revision(tmp_path, "org/name") == "abc123"


def test_resolved_encoder_revision_is_none_when_never_downloaded(script, tmp_path):
    assert script.resolved_encoder_revision(tmp_path, "org/name") is None


# --- the checkout, against a local repository standing in for GitHub ---------------------------


@pytest.fixture(autouse=True)
def isolated_git_config(monkeypatch):
    """Ignore the contributor's git config (signing, hooks, templates) in these tests."""
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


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
    with pytest.raises(script.SentinelTestError, match="modified or untracked"):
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


def test_a_stale_checkout_with_local_edits_is_refused_not_deleted(script, origin, tmp_path):
    url, first, second = origin
    dest = tmp_path / "checkout"
    script.ensure_checkout(dest, url, first)
    (dest / "f.txt").write_text("my local work")
    with pytest.raises(script.SentinelTestError, match="modified or untracked"):
        script.ensure_checkout(dest, url, second)
    assert (dest / "f.txt").read_text() == "my local work"


def test_an_untracked_file_in_the_checkout_is_refused(script, origin, tmp_path):
    url, first, _second = origin
    dest = tmp_path / "checkout"
    script.ensure_checkout(dest, url, first)
    (dest / "conftest.py").write_text("# would change what the suite runs")
    with pytest.raises(script.SentinelTestError, match="modified or untracked"):
        script.ensure_checkout(dest, url, first)


def test_a_failed_fetch_leaves_nothing_behind_and_the_next_run_works(script, origin, tmp_path):
    url, first, _second = origin
    dest = tmp_path / "checkout"
    with pytest.raises(script.SentinelTestError, match="fetch"):
        script.ensure_checkout(dest, url, "0" * 40)  # a commit the remote does not have
    assert not dest.exists()
    assert list(tmp_path.glob("checkout.partial-*")) == []
    script.ensure_checkout(dest, url, first)
    assert git(dest, "rev-parse", "HEAD") == first


def test_an_existing_empty_directory_is_filled(script, origin, tmp_path):
    url, first, _second = origin
    dest = tmp_path / "checkout"
    dest.mkdir()
    script.ensure_checkout(dest, url, first)
    assert git(dest, "rev-parse", "HEAD") == first


def test_a_git_repository_with_no_commits_is_refused_not_deleted(script, origin, tmp_path):
    url, first, _second = origin
    dest = tmp_path / "somebody_elses_repo"
    dest.mkdir()
    git(dest, "init", "-q")
    (dest / "notes.txt").write_text("keep me")  # untracked, so the refusal fires first
    with pytest.raises(script.SentinelTestError):
        script.ensure_checkout(dest, url, first)
    assert (dest / "notes.txt").read_text() == "keep me"
