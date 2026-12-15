"""``scripts/comparison_uncertainty.py`` (TASK-37 step 4): what it checks before reading a cache.

The steps themselves read both private caches, so they run only on a machine with the data; the
library they call (``uncertainty.preflight``, ``sweep_mismatches``, ``bootstrap``) and each
detector's record choice (``sentinel_subset.subset_records``, ``d1_pan2012_results``) are tested
on synthetic data in their own modules.
"""

from dataclasses import replace

import pytest
from subset_world import CONFIG, subset_file

from grooming_eval.evaluation import Configuration, ReportedPoint
from scripts import load_script

script = load_script("comparison_uncertainty")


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


def test_the_seed_and_output_are_fixed_in_code():
    """decision-152 item 3 records the seed; item 7 names the committed file."""
    args = script.parser().parse_args(["run"])
    assert script.SEED == 37
    assert args.output.name == "pan2012_comparison_uncertainty.json"
    assert args.output.parent.name == "results"
