"""``scripts/comparison_uncertainty.py`` (TASK-37 step 4): its refusals and its preflight report.

Reading the two private caches needs the data, so ``sentinel_input`` and ``d1_input`` are not run
here; what they call is tested on synthetic data in its own module (``sentinel_subset``,
``d1_pan2012_results``, ``run_sentinel_pan2012``). Everything the script decides on its own is
tested below: which committed files it accepts, that the rebuilt sample must be the committed one,
and that its report stops on a mismatch and shows counts, never an id.
"""

from dataclasses import replace
from functools import partial
from types import SimpleNamespace

import pytest
from paired_world import (
    SOURCES,
    SYNTHETIC_ID,
    committed,
    community_world,
    held_rate_point,
    held_world,
    join_shared_positives,
    paired,
)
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

from grooming_eval.alert_rule import MAIN
from grooming_eval.evaluation import (
    CHECK_CAP,
    COMPARISON,
    Configuration,
    ReportedPoint,
    Slice,
    sweep_all,
)
from grooming_eval.private_io import REPO_ROOT
from grooming_eval.uncertainty import Outcome, read_uncertainty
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


def rebuilt(monkeypatch, sentinel_sampling, d1_sampling):
    """``paired_sample`` with both detectors' inputs rebuilt from ``subset_world`` under the given
    samplings, and every kept conversation in an author group of its own."""
    entries = {
        "sentinel": an_input(REALIZED_VALIDATION, TEST, CONFIG),
        "d1": an_input(REALIZED_VALIDATION, TEST, D1),
    }
    kept = [r.id for r in (*REALIZED_VALIDATION, *TEST)]
    monkeypatch.setattr(
        script, "sentinel_input", lambda a, c: (entries["sentinel"], sentinel_sampling)
    )
    monkeypatch.setattr(script, "d1_input", lambda a, order: (entries["d1"], d1_sampling))
    monkeypatch.setattr(script.run_d1_pan2012, "order_and_carve_out", lambda data: ([], None))
    monkeypatch.setattr(
        script, "author_group_of", lambda conversations: {c: n for n, c in enumerate(kept)}
    )
    sentinel = script.Committed(sweep=sweep_file(CONFIG), sha256="a" * 64)
    d1 = script.Committed(sweep=sweep_file(D1), sha256="b" * 64)
    return script.paired_sample(script.parser().parse_args(["preflight"]), sentinel, d1)


def test_the_committed_sample_rebuilt_gives_a_paired_sample_and_its_sources(monkeypatch):
    """The positive control for the refusals below."""
    sample, sources = rebuilt(monkeypatch, comparison_sampling(), comparison_sampling())
    assert sample.sampling == comparison_sampling()
    assert (sources.sentinel_sweep_sha256, sources.d1_sweep_sha256) == ("a" * 64, "b" * 64)
    assert sources.d1_rule_fingerprint == MAIN.fingerprint()


@pytest.mark.parametrize("which", ["sentinel", "d1", "both"])
def test_a_rebuilt_sampling_other_than_the_committed_one_is_refused(monkeypatch, which):
    """The rebuilt samplings carry the realized ids' hashes and the populations: they must equal
    the committed sweep's, or the bootstrap would describe another sample than its sources."""
    other = comparison_sampling(failed={REALIZED_VALIDATION[0].id})
    sentinel_sampling = other if which in ("sentinel", "both") else comparison_sampling()
    d1_sampling = other if which in ("d1", "both") else comparison_sampling()
    with pytest.raises(SystemExit, match="not the committed sweeps' sample"):
        rebuilt(monkeypatch, sentinel_sampling, d1_sampling)


def test_main_checks_the_committed_files_before_reading_any_cache(monkeypatch):
    def read(cls, path):
        return cls(sweep_file(CONFIG if "sentinel" in path.name else D1), "a" * 64)

    monkeypatch.setattr(script.Committed, "read", classmethod(read))
    another_rule = SimpleNamespace(rule_fingerprint="e" * 64)  # a gate opened for another rule
    monkeypatch.setattr(script, "read_gate_file", lambda path: another_rule)

    def never(*args):
        raise AssertionError("a cache was read before the committed files were checked")

    monkeypatch.setattr(script, "paired_sample", never)
    with pytest.raises(SystemExit, match="another rule"):
        script.main(["preflight"])


# --- The preflight report ---


def mixed_world():
    """19 shared-catch author groups on the full slice, 12 on the flagged one (decision-158's
    cutoff of 15 between them); ``test_uncertainty``'s ``mixed`` fixture uses the same world."""
    return paired(groups=36, size=1, one_author_every=3, seed=2)


def test_the_preflight_report_passes_on_the_committed_rows_and_shows_no_id(capsys):
    sample, inputs, sampling = mixed_world()
    script.report_preflight(
        sample, committed(inputs, sampling, "sentinel"), committed(inputs, sampling, "d1")
    )
    err = capsys.readouterr().err  # say() writes to stderr
    lines = {
        s: next(x for x in err.splitlines() if f"on the {s} slice" in x)
        for s in ("full", "flagged")
    }
    assert "first-flag test runs" in lines["full"]
    assert "not testable" in lines["flagged"]
    assert "reproduce both committed sweeps" in err
    assert not SYNTHETIC_ID.search(err)


def test_run_writes_the_result_and_reports_a_test_that_cannot_run(monkeypatch, tmp_path, capsys):
    sample, *_ = mixed_world()
    monkeypatch.setattr(script, "bootstrap", partial(script.bootstrap, rounds=200))
    output = tmp_path / "uncertainty.json"
    script.run(sample, SOURCES, output)
    result = read_uncertainty(output)
    err = capsys.readouterr().err
    first = {t.slice: t for t in result.tests if t.outcome is Outcome.FIRST_FLAG}
    assert first[Slice.FULL].testable and not first[Slice.FLAGGED].testable
    flagged = first[Slice.FLAGGED].both_caught_groups
    assert f"flagged first_flag: not testable ({flagged} groups)" in err
    assert "full first_flag:" in err and "full first_flag: not testable" not in err
    assert not SYNTHETIC_ID.search(err)


def test_the_preflight_report_says_what_is_held_fixed(capsys):
    sample, inputs, sampling = held_world()
    script.report_preflight(
        sample, committed(inputs, sampling, "sentinel"), committed(inputs, sampling, "d1")
    )
    err = capsys.readouterr().err
    lines = {
        g: next(x for x in err.splitlines() if f" {g}: " in x)
        for g in ("test-positives", "test-negatives", "validation-negatives")
    }
    assert "40 conversations held fixed, the rest 40.0 effective" in lines["test-negatives"]
    assert "too few" not in lines["test-negatives"]
    assert all("none held fixed" in lines[g] for g in ("test-positives", "validation-negatives"))
    assert "1 author groups held fixed" in err
    assert not SYNTHETIC_ID.search(err)


def test_run_reports_each_tests_value_without_the_held_groups(monkeypatch, tmp_path, capsys):
    """In ``held_world`` every left-out difference is non-zero, and the false-flag one differs
    from the main estimate, so printing the estimate or 0 in its place shows."""
    sample, *_ = held_world()
    monkeypatch.setattr(script, "bootstrap", partial(script.bootstrap, rounds=100))
    script.run(sample, SOURCES, tmp_path / "uncertainty.json")
    result = read_uncertainty(tmp_path / "uncertainty.json")
    err = capsys.readouterr().err
    lines = {
        (t.slice, t.outcome): next(x for x in err.splitlines() if f" {t.slice} {t.outcome}:" in x)
        for t in result.tests
    }
    for t in result.tests:
        if t.without_held is not None:
            assert lines[t.slice, t.outcome].endswith(f"; {t.without_held:+.4f} without held")
    (false_flag,) = [
        t for t in result.tests if (t.slice, t.outcome) == (Slice.FULL, Outcome.FALSE_FLAG)
    ]
    assert f"{false_flag.without_held:+.4f}" != f"{false_flag.difference.estimate:+.4f}"


def test_run_says_when_the_left_out_first_flag_cannot_run(monkeypatch, tmp_path, capsys):
    """Shared-catch positive groups past 14 join the community: the main first-flag test runs,
    the left-out one does not, and the line says so with its group count, then gives the
    floor-adjusted difference (decision-166)."""
    sample, inputs, _ = community_world()
    monkeypatch.setattr(script, "bootstrap", partial(script.bootstrap, rounds=50))
    script.run(join_shared_positives(sample, inputs, keep=14), SOURCES, tmp_path / "u.json")
    err = capsys.readouterr().err
    line = next(x for x in err.splitlines() if " full first_flag: " in x)
    (test,) = [
        t
        for t in read_uncertainty(tmp_path / "u.json").tests
        if (t.slice, t.outcome) == (Slice.FULL, Outcome.FIRST_FLAG)
    ]
    f = test.floor_adjusted
    assert line.endswith(
        "; without held: not testable (14 groups); "
        f"{f.estimate:+.4f} [{f.low:+.4f}, {f.high:+.4f}] with d1 at the floor"
    )


def test_run_prints_each_full_slice_design_effect(monkeypatch, tmp_path, capsys):
    sample, *_ = held_world()
    monkeypatch.setattr(script, "bootstrap", partial(script.bootstrap, rounds=100))
    script.run(sample, SOURCES, tmp_path / "u.json")
    result = read_uncertainty(tmp_path / "u.json")
    lines = [x for x in capsys.readouterr().err.splitlines() if "design effect" in x]
    expected = [
        f"{p.configuration.detector} {p.estimand} at {p.max_fpr:.0%} on the full slice: "
        f"design effect {p.design_effect:.2f} over the resampled conversations"
        for p in result.points
        if p.count is not None and p.slice is Slice.FULL
    ]
    assert len(lines) == len(expected) == 2 * 2 * 2  # detectors, targets, rates
    assert all(line.endswith(e) for line, e in zip(lines, expected, strict=True))


def test_with_nothing_held_the_design_effect_is_over_every_conversation(
    monkeypatch, tmp_path, capsys
):
    sample, *_ = paired(groups=40, size=1, seed=2)
    monkeypatch.setattr(script, "bootstrap", partial(script.bootstrap, rounds=100))
    script.run(sample, SOURCES, tmp_path / "u.json")
    lines = [x for x in capsys.readouterr().err.splitlines() if "design effect" in x]
    assert len(lines) == 8
    assert not any("resampled" in line for line in lines)


@pytest.mark.parametrize(
    ("change", "says"),
    [
        (
            {},
            f"design effect {held_rate_point().design_effect:.2f} over the resampled conversations",
        ),
        (
            {"resampled_undefined_rounds": 7, "resampled_fixed": None},
            "design effect undefined in 7 rounds over the resampled conversations",
        ),
    ],
)
def test_the_design_effect_line_says_when_one_is_undefined(change, says):
    line = script.design_effect_line(held_rate_point(**change))
    assert line == f"sentinel recall at 5% on the full slice: {says}"


def test_the_preflight_report_says_when_a_sampling_group_is_too_few(capsys):
    """20 equal author groups of 2: none can be held, so the test negatives stay at 20."""
    sample, inputs, sampling = paired(groups=20, size=2, seed=4)
    script.report_preflight(
        sample, committed(inputs, sampling, "sentinel"), committed(inputs, sampling, "d1")
    )
    err = capsys.readouterr().err
    line = next(x for x in err.splitlines() if " test-negatives: " in x)
    assert line.endswith("20.0 effective, largest 2; none held fixed (too few for the bootstrap)")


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
