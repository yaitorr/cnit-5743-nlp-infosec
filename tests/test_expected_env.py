"""The switch that turns a skipped environment-A test into a failure where A is expected."""

import pytest
from expected_env import REQUIRE_D1, REQUIRE_SENTINEL, skip_or_fail

SWITCHES = pytest.mark.parametrize("variable", [REQUIRE_SENTINEL, REQUIRE_D1])


def outcome(variable: str) -> str:
    """What ``skip_or_fail`` does, as a word.

    ``pytest.raises(pytest.fail.Exception)`` is not enough: a skip raised instead passes through it
    and marks the test itself as skipped, so a helper that never fails would look like a skipped
    test and not a broken one.
    """
    try:
        skip_or_fail("not here", variable)
    except pytest.fail.Exception as exc:
        assert "not here" in str(exc)
        assert f"{variable}=1" in str(exc)
        return "failed"
    except pytest.skip.Exception as exc:
        assert "not here" in str(exc)
        return "skipped"
    return "returned"


@SWITCHES
def test_it_skips_when_the_variable_is_not_set(monkeypatch, variable):
    monkeypatch.delenv(variable, raising=False)
    assert outcome(variable) == "skipped"


@SWITCHES
def test_it_fails_when_the_variable_is_one(monkeypatch, variable):
    monkeypatch.setenv(variable, "1")
    assert outcome(variable) == "failed"


@pytest.mark.parametrize("value", ["", "0", "true", "yes"])
def test_only_the_value_one_turns_it_on(monkeypatch, value):
    """The d1 switch is ``== "1"``; a looser reading would make "0" mean on."""
    monkeypatch.setenv(REQUIRE_SENTINEL, value)
    assert outcome(REQUIRE_SENTINEL) == "skipped"


def test_it_reads_the_variable_it_is_given(monkeypatch):
    """Both directions: another variable set to 1 switches it on, and the Sentinel one does not."""
    monkeypatch.delenv(REQUIRE_SENTINEL, raising=False)
    monkeypatch.setenv("SOME_OTHER_SWITCH", "1")
    assert outcome("SOME_OTHER_SWITCH") == "failed"
    monkeypatch.setenv(REQUIRE_SENTINEL, "1")
    monkeypatch.delenv("SOME_OTHER_SWITCH")
    assert outcome("SOME_OTHER_SWITCH") == "skipped"


def test_another_environments_switch_does_not_turn_it_on(monkeypatch):
    """GROOMING_REQUIRE_D1=1 is about the d1 environment and must not make Sentinel tests fail."""
    monkeypatch.delenv(REQUIRE_SENTINEL, raising=False)
    monkeypatch.setenv("GROOMING_REQUIRE_D1", "1")
    assert outcome(REQUIRE_SENTINEL) == "skipped"
