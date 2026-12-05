"""The runner that keeps the suite passing in environments A and B (decision-32)."""

import subprocess

import pytest

from scripts import load_script


@pytest.fixture(scope="module")
def script():
    return load_script("test_envs")


def test_a_runs_in_the_sentinel_venv_and_requires_sentinel(script):
    cmd, env = script.command("A", ["-q"])
    assert cmd[-2:] == ["pytest", "-q"] and "--locked" in cmd
    assert env["UV_PROJECT_ENVIRONMENT"] == ".venv-sentinel"
    assert env["GROOMING_REQUIRE_SENTINEL"] == "1"
    assert "GROOMING_REQUIRE_D1" not in env  # A has no d1; its d1 tests skip
    assert env["HF_HUB_OFFLINE"] == "1"


def test_b_runs_in_its_own_project_and_requires_both_detectors(script):
    cmd, env = script.command("B", [])
    assert cmd[cmd.index("--project") + 1] == "envs/spike-b"
    assert "UV_PROJECT_ENVIRONMENT" not in env  # B's environment is envs/spike-b/.venv
    assert env["GROOMING_REQUIRE_SENTINEL"] == env["GROOMING_REQUIRE_D1"] == "1"
    assert env["HF_HUB_OFFLINE"] == "1"


@pytest.fixture
def runs(script, monkeypatch):
    """Replace subprocess.run; ``runs.codes`` sets each environment's exit code, ``runs.calls``
    records (environment, command, env) in call order."""

    class Runs:
        codes = {"A": 0, "B": 0}
        calls = []

    def fake_run(cmd, cwd, env):
        name = "B" if "--project" in cmd else "A"
        Runs.calls.append((name, cmd, env))
        return subprocess.CompletedProcess(cmd, Runs.codes[name])

    monkeypatch.setattr(script.subprocess, "run", fake_run)
    Runs.calls = []
    return Runs


@pytest.mark.parametrize(
    "codes",
    [{"A": 0, "B": 1}, {"A": 1, "B": 0}, {"A": 0, "B": -9}, {"A": -11, "B": 0}],
    ids=["B fails", "A fails", "B killed", "A killed"],
)
def test_a_failure_or_crash_in_either_environment_fails_the_run(script, runs, codes):
    """Negative codes are signals (a pytest killed by OOM, say); max() alone would miss them."""
    runs.codes = codes
    assert script.main([]) != 0
    assert [name for name, _, _ in runs.calls] == ["A", "B"]  # both run, so both are seen


def test_both_passing_passes(script, runs):
    assert script.main([]) == 0


def test_one_environment_can_be_chosen_with_pytest_args(script, runs):
    assert script.main(["--env", "B", "--", "-k", "spike_b"]) == 0
    assert [name for name, _, _ in runs.calls] == ["B"]
    assert runs.calls[0][1][-2:] == ["-k", "spike_b"]


def test_an_environment_named_twice_runs_once(script, runs):
    script.main(["--env", "B", "--env", "B"])
    assert len(runs.calls) == 1


def test_the_runners_own_virtualenv_is_not_passed_on(script, runs, monkeypatch):
    """uv run --no-project gives the runner a throwaway venv; the child must not inherit it."""
    monkeypatch.setenv("VIRTUAL_ENV", "/tmp/throwaway")
    script.main(["--env", "A"])
    assert "VIRTUAL_ENV" not in runs.calls[0][2]
