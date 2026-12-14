"""The freshness check the report's figure and diagram builds share.

Each build commits one text file per drawing (a figure's Vega-Lite spec, a diagram's SVG) and
fails CI when a committed file differs from a fresh one, so the check lives here once.
"""

from pathlib import Path


def out_of_date(fresh: dict[str, str], output: Path, pattern: str, noun: str) -> list[str]:
    """What is out of date in ``output`` against ``fresh`` (file name to text): a file missing or
    stale, or a file matching ``pattern`` that nothing registered makes (``noun`` names what
    should have made it). Sorted within each kind; files not matching ``pattern`` are ignored."""
    present = {p.name for p in output.glob(pattern)}
    problems = [f"missing: {name}" for name in sorted(fresh.keys() - present)]
    problems += [f"not a registered {noun}: {name}" for name in sorted(present - fresh.keys())]
    problems += [
        f"stale: {name}"
        for name, text in fresh.items()
        if name in present and (output / name).read_text("utf-8") != text
    ]
    return problems
