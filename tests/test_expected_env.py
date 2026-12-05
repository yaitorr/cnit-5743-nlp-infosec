"""The switch that turns a skipped environment-A test into a failure where A is expected."""

import pytest
from expected_env import REQUIRE_SENTINEL, skip_or_fail


def test_it_skips_when_the_variable_is_not_set(monkeypatch):
    monkeypatch.delenv(REQUIRE_SENTINEL, raising=False)
    with pytest.raises(pytest.skip.Exception, match="not here"):
        skip_or_fail("not here", REQUIRE_SENTINEL)


def test_it_fails_when_the_variable_is_one(monkeypatch):
    monkeypatch.setenv(REQUIRE_SENTINEL, "1")
    with pytest.raises(pytest.fail.Exception, match=r"not here.*GROOMING_REQUIRE_SENTINEL=1"):
        skip_or_fail("not here", REQUIRE_SENTINEL)


@pytest.mark.parametrize("value", ["", "0", "true", "yes"])
def test_only_the_value_one_turns_it_on(monkeypatch, value):
    """The d1 switch is ``== "1"``; a looser reading would make "0" mean on."""
    monkeypatch.setenv(REQUIRE_SENTINEL, value)
    with pytest.raises(pytest.skip.Exception):
        skip_or_fail("not here", REQUIRE_SENTINEL)


def test_another_variable_does_not_switch_it_on(monkeypatch):
    """GROOMING_REQUIRE_D1=1 is about the d1 environment and must not make Sentinel tests fail."""
    monkeypatch.delenv(REQUIRE_SENTINEL, raising=False)
    monkeypatch.setenv("GROOMING_REQUIRE_D1", "1")
    with pytest.raises(pytest.skip.Exception):
        skip_or_fail("x", REQUIRE_SENTINEL)
