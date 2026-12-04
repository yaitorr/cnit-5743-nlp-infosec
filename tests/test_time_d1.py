"""The d1 timing script: importable without the model stack, and its pure helpers (TASK-6)."""

import pytest

from scripts import load_script


@pytest.fixture
def time_d1():
    return load_script("time_d1")


def test_script_imports_without_the_model_stack(time_d1):
    """Heavy imports are deferred, so the default environment (no torch) can still load it."""
    assert set(time_d1.DEVICES) == {"cpu", "mps"}


def test_time_ms_discards_the_warm_up_calls(time_d1):
    calls = []
    times = time_d1.time_ms(lambda: calls.append(1), repeats=4)
    assert len(calls) == time_d1.WARMUP + 4
    assert len(times) == 4
    assert all(t >= 0 for t in times)


def test_fmt_reports_median_min_and_max(time_d1):
    assert time_d1.fmt([3.0, 1.0, 2.0]) == "2.0 | 1.0 | 3.0"


def result(time_d1, answers):
    return time_d1.DeviceResult(
        load_s=1.0, answers=answers, batch_gap=0.0, lengths=[], batch_ms_per_text=[1.0]
    )


def test_agreement_reports_the_gap_and_agreeing_decisions(time_d1, capsys):
    cpu = result(time_d1, [0.9, 0.2])
    mps = result(time_d1, [0.8, 0.25])
    time_d1.report_agreement({"cpu": cpu, "mps": mps})
    out = capsys.readouterr().out
    assert "1.00e-01" in out  # the largest gap, |0.9 - 0.8|
    assert "agree on every text" in out


def test_agreement_flags_a_decision_that_differs(time_d1, capsys):
    cpu = result(time_d1, [0.9, 0.49])
    mps = result(time_d1, [0.9, 0.51])  # a tiny gap that crosses the 0.5 line
    time_d1.report_agreement({"cpu": cpu, "mps": mps})
    assert "DIFFER" in capsys.readouterr().out


def test_agreement_says_so_when_only_one_device_ran(time_d1, capsys):
    time_d1.report_agreement({"cpu": result(time_d1, [0.9])})
    assert "Not made" in capsys.readouterr().out
