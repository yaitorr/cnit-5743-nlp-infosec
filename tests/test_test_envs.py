"""The runner that keeps the suite passing in environments A and B (decision-32)."""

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


def test_a_failure_in_either_environment_fails_the_run(script, monkeypatch):
    codes = {"A": 0, "B": 1}
    calls = []

    def fake_run(cmd, cwd, env):
        name = "B" if "--project" in cmd else "A"
        calls.append(name)
        return type("Done", (), {"returncode": codes[name]})()

    monkeypatch.setattr(script.subprocess, "run", fake_run)
    assert script.main([]) == 1
    assert calls == ["A", "B"]  # B still runs after A, so both results are seen


def test_one_environment_can_be_chosen(script, monkeypatch):
    calls = []
    monkeypatch.setattr(
        script.subprocess,
        "run",
        lambda cmd, cwd, env: calls.append(cmd) or type("Done", (), {"returncode": 0})(),
    )
    assert script.main(["--env", "B", "--", "-k", "spike_b"]) == 0
    assert len(calls) == 1 and calls[0][-2:] == ["-k", "spike_b"]
