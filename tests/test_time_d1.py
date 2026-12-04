"""The d1 timing script must stay importable without torch, like the other scripts (TASK-6)."""

from scripts import load_script


def test_time_script_imports_without_the_model_stack():
    """Heavy imports are deferred, so the default environment (no torch) can still load it."""
    module = load_script("time_d1")
    assert set(module.DEVICES) == {"cpu", "mps"}
