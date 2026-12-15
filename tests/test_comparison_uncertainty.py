"""``scripts/comparison_uncertainty.py`` (TASK-37 step 4): its refusals and its preflight report.

Reading the two private caches needs the data, so ``sentinel_input`` and ``d1_input`` are not run
here; what they call is tested on synthetic data in its own module (``sentinel_subset``,
``d1_pan2012_results``, ``run_sentinel_pan2012``). Everything the script decides on its own is
tested below: which committed files it accepts, that the rebuilt sample must be the committed one,
and that its report stops on a mismatch and shows counts, never an id.
"""

import re
from dataclasses import replace

import pytest
from subset_world import (
    CARVE_OUT,
    CONFIG,
    META,
    REALIZED_VALIDATION,
    SMALL_BOTH,
    TEST,
    an_input,
    comparison_sampling,
    subset_file,
)
from test_uncertainty import committed, paired

from grooming_eval.alert_rule import MAIN
from grooming_eval.evaluation import (
    CHECK_CAP,
    COMPARISON,
    Configuration,
    ReportedPoint,
    sweep_all,
)
from grooming_eval.private_io import REPO_ROOT
from scripts import load_script

script = load_script("comparison_uncertainty")
D1 = script.d1_pan2012_results.REPORTED[0].configuration


def reporting(*configurations):
    sweep = subset_file()
    points = tuple(
        ReportedPoint(configuration=c, max_fpr=rate)
        for c in configurations
        for rate in sweep.grid.max_fprs[:1]
    )
    return replace(sweep, meta=replace(sweep.meta, reported=points))


def test_the_one_reported_configuration_is_the_one_compared():
    assert script.reported_configuration(reporting(CONFIG), "Sentinel") == CONFIG


@pytest.mark.parametrize("count", [0, 2])
def test_a_sweep_that_does_not_report_exactly_one_configuration_is_refused(count):
    other = Configuration(detector="sentinel", score="unclipped", aggregator="mean")
    sweep = reporting(*(CONFIG, other)[:count])
    with pytest.raises(SystemExit, match=f"reports {count} configurations"):
        script.reported_configuration(sweep, "Sentinel")


# --- The committed files, before any cache is read ---


def sweep_file(configuration, *, sampling=None, validation=REALIZED_VALIDATION, fingerprint=None):
    """A comparison sweep reporting ``configuration`` at every target, recording ``fingerprint``
    as d1's sweep records its rule's (default: the frozen rule's)."""
    settings = {**META.settings, MAIN.name: fingerprint or MAIN.fingerprint()}
    reported = tuple(
        ReportedPoint(configuration=configuration, max_fpr=rate) for rate in SMALL_BOTH.max_fprs
    )
    return sweep_all(
        [an_input(validation, TEST, configuration)],
        meta=replace(META, settings=settings, reported=reported),
        grid=SMALL_BOTH,
        evaluation=COMPARISON,
        sampling=sampling or comparison_sampling(),
    )


def test_matching_committed_files_pass():
    script.check_committed(sweep_file(CONFIG), sweep_file(D1), MAIN.fingerprint())


@pytest.mark.parametrize(
    ("d1", "gate", "match"),
    [
        (
            dict(
                sampling=comparison_sampling(failed={REALIZED_VALIDATION[0].id}),
                validation=REALIZED_VALIDATION[1:],
            ),
            None,
            "different samplings",
        ),
        (dict(configuration=replace(D1, score="ablation")), None, "does not report"),
        (dict(fingerprint="f" * 64), None, "not computed with"),
        ({}, "e" * 64, "another rule"),
    ],
)
def test_committed_files_that_do_not_match_the_frozen_rule_or_each_other_are_refused(
    d1, gate, match
):
    """decision-152 item 3: d1's rows must be the frozen rule's, by configuration, by the
    fingerprint its sweep recorded and by the one the test-read gate was opened for."""
    d1_file = sweep_file(d1.pop("configuration", D1), **d1)
    with pytest.raises(SystemExit, match=match):
        script.check_committed(sweep_file(CONFIG), d1_file, gate or MAIN.fingerprint())


def test_a_sweep_from_another_step_is_refused():
    """Step 2 (``CHECK_CAP``) shares the comparison's sampling but not its thresholds."""
    reported = tuple(
        ReportedPoint(configuration=CONFIG, max_fpr=rate) for rate in SMALL_BOTH.max_fprs
    )
    step_2 = sweep_all(
        [an_input(CARVE_OUT, TEST, CONFIG)],
        meta=replace(META, reported=reported),
        grid=SMALL_BOTH,
        evaluation=CHECK_CAP,
        sampling=comparison_sampling(),
    )
    assert step_2.sampling == sweep_file(D1).sampling
    with pytest.raises(SystemExit, match="comparison step"):
        script.check_committed(step_2, sweep_file(D1), MAIN.fingerprint())


def test_a_rebuilt_input_that_is_missing_is_named():
    with pytest.raises(SystemExit, match="no rebuilt input"):
        script.only([an_input(REALIZED_VALIDATION, TEST, CONFIG)], D1)


# --- The rebuilt sample must be the committed one ---


@pytest.mark.parametrize("which", ["sentinel", "d1", "both"])
def test_a_rebuilt_sampling_other_than_the_committed_one_is_refused(monkeypatch, which):
    """The rebuilt samplings carry the realized ids' hashes and the populations: they must equal
    the committed sweep's, or the bootstrap would describe another sample than its sources."""
    committed_sampling = comparison_sampling()
    other = comparison_sampling(failed={REALIZED_VALIDATION[0].id})
    entry = an_input(REALIZED_VALIDATION, TEST, CONFIG)
    sentinel_sampling = other if which in ("sentinel", "both") else committed_sampling
    d1_sampling = other if which in ("d1", "both") else committed_sampling
    monkeypatch.setattr(script, "sentinel_input", lambda args, c: (entry, sentinel_sampling))
    monkeypatch.setattr(script, "d1_input", lambda args, order: (entry, d1_sampling))
    monkeypatch.setattr(script.run_d1_pan2012, "order_and_carve_out", lambda data: ([], None))
    sentinel = script.Committed(sweep=sweep_file(CONFIG), sha256="a" * 64)
    d1 = script.Committed(sweep=sweep_file(D1), sha256="b" * 64)
    args = script.parser().parse_args(["preflight"])
    with pytest.raises(SystemExit, match="not the committed sweeps' sample"):
        script.paired_sample(args, sentinel, d1)


# --- The preflight report ---

SYNTHETIC_ID = re.compile(r"\b[pnv]\d+-\d+\b")  # test_uncertainty.world's ids


def test_the_preflight_report_passes_on_the_committed_rows_and_shows_no_id(capsys):
    sample, inputs, sampling = paired(size=2, d1_recall=0.4, seed=5)
    script.report_preflight(
        sample, committed(inputs, sampling, "sentinel"), committed(inputs, sampling, "d1")
    )
    out = capsys.readouterr().err  # say() writes to stderr
    assert "reproduce both committed sweeps" in out
    assert "caught by both at 5% on the full slice" in out
    assert not SYNTHETIC_ID.search(out)


def test_the_preflight_report_stops_when_a_committed_row_differs(capsys):
    sample, inputs, sampling = paired(size=2, d1_recall=0.4, seed=5)
    d1 = committed(inputs, sampling, "d1")
    rows = tuple(replace(r, threshold=r.threshold + 1.0) for r in d1.rows)
    with pytest.raises(SystemExit, match="do not reproduce"):
        script.report_preflight(
            sample, committed(inputs, sampling, "sentinel"), replace(d1, rows=rows)
        )
    assert not SYNTHETIC_ID.search(capsys.readouterr().err)


def test_the_seed_and_output_are_the_ones_fixed_before_the_run():
    """A change detector, not a behaviour test: decision-152 item 3 records the seed, item 7
    names the committed file, so changing either must be a visible decision."""
    assert script.SEED == 37
    assert script.parser().parse_args(["run"]).output == (
        REPO_ROOT / "results" / "pan2012_comparison_uncertainty.json"
    )
