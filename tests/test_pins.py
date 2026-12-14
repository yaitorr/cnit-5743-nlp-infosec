"""What every run that writes a sweep records about where it ran: short tokens, no paths."""

import sys
from importlib.metadata import version
from types import SimpleNamespace

import pytest

from grooming_eval.evaluation import TOKEN
from grooming_eval.pins import environment_pins


@pytest.mark.parametrize(
    ("prefix", "expected"),
    [
        pytest.param("/home/someone/repo/.venv-sentinel", "A", id="environment-A"),
        pytest.param("/home/someone/repo/envs/spike-b/.venv", "B", id="environment-B"),
        pytest.param("/home/someone/repo/.venv-d1", "d1", id="d1"),
        pytest.param("/home/someone/repo/.venv", "other", id="anything-else"),
    ],
)
def test_the_environment_is_named_from_the_interpreter_prefix(monkeypatch, prefix, expected):
    monkeypatch.setattr(sys, "prefix", prefix)
    pins = environment_pins(())
    assert pins["environment"] == expected
    assert not any("someone" in str(v) for v in pins.values())  # the path never leaks


def test_each_package_is_pinned_at_its_installed_version():
    pins = environment_pins(("pytest", "pluggy"))  # pluggy comes with pytest in every environment
    assert pins["pytest"] == version("pytest")
    assert pins["pluggy"] == version("pluggy")


def test_torch_threads_are_recorded_only_when_torch_is_pinned(monkeypatch):
    """The thread count changes float sums, so it is a pin where torch runs; elsewhere torch may
    not be installed at all. (A stand-in torch, so this runs without it.)"""
    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(get_num_threads=lambda: 3))
    monkeypatch.setattr("grooming_eval.pins.version", lambda name: f"{name}-1.0")
    assert environment_pins(("torch",))["torch_threads"] == 3
    assert "torch_threads" not in environment_pins(("pytest",))


def test_packages_may_come_from_a_generator():
    """Consumed once: checked for clashes and then pinned, so it is read into a tuple first."""
    assert environment_pins(name for name in ("pytest",))["pytest"] == version("pytest")


@pytest.mark.parametrize("name", ["python", "environment", "torch_threads"])
def test_a_package_named_like_a_fixed_pin_is_refused(name):
    with pytest.raises(ValueError, match="overwrite"):
        environment_pins((name,))


def test_every_pin_fits_a_sweep_meta():
    """A sweep refuses meta strings that are not short tokens (decision-81)."""
    pins = environment_pins(("pytest",))
    assert {"environment", "python", "platform", "pytest"} <= pins.keys()
    assert all(isinstance(v, int) or TOKEN.fullmatch(v) for v in pins.values())
