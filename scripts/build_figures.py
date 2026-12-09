#!/usr/bin/env python3
"""Write the report's figures as SVG and PNG, from committed results only (decision-39).

    uv run --group notebooks python scripts/build_figures.py           # write report/figures/
    uv run --group notebooks python scripts/build_figures.py --check   # are the specs current?

Each figure in ``grooming_eval.figures.FIGURES`` is drawn from the committed Sentinel sweep at
slide size: the same chart the results page shows, so the report and the slides cite it by name.
Three files per figure:

- ``<name>.vl.json``: the Vega-Lite spec, the only one committed (decision-102);
- ``<name>.svg``: placed by Word and PowerPoint as a vector graphic;
- ``<name>.png``: three times the size, the fallback for anything that does not take SVG.

After a merge to main, the Pages workflow runs this script with ``--output site/figures`` and
publishes SVG and PNG with the results site, rendered in one place on Linux. ``--check`` compares
only the committed specs: plain JSON from Python, the same on any machine, so a pull request that
changes a figure shows the change in its diff and fails CI if the spec was not rebuilt.
"""

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SWEEP = REPO_ROOT / "results" / "sentinel_pan2012_sweep.json"
OUTPUT = REPO_ROOT / "report" / "figures"
PNG_SCALE = 3
"""A 640-pixel-wide figure becomes 1,920 pixels: sharp across a full-width slide."""
SPEC = "vl.json"


def specs(sweep_path: Path) -> dict[str, str]:
    """Each registered figure's Vega-Lite spec at slide size, as the text written to disk."""
    from grooming_eval.evaluation import read_sweep
    from grooming_eval.figures import FIGURES, SLIDE

    sweep = read_sweep(sweep_path)
    return {
        name: json.dumps(draw(sweep, width=SLIDE[0]).to_dict(), indent=1, sort_keys=True) + "\n"
        for name, draw in sorted(FIGURES.items())
    }


def build(sweep_path: Path, output: Path) -> list[Path]:
    """Write every registered figure to ``output``; return the paths written, in name order."""
    import vl_convert

    output.mkdir(parents=True, exist_ok=True)
    written = []
    for name, text in specs(sweep_path).items():
        spec = json.loads(text)
        svg, png, source = (output / f"{name}.{kind}" for kind in ("svg", "png", SPEC))
        svg.write_text(vl_convert.vegalite_to_svg(spec), "utf-8")
        png.write_bytes(vl_convert.vegalite_to_png(spec, scale=PNG_SCALE))
        source.write_text(text, "utf-8")
        written += [svg, png, source]
    return written


def check(sweep_path: Path, output: Path) -> list[str]:
    """What is out of date among the specs in ``output``: a figure's spec missing or stale, or a
    spec no registered figure makes. Rendered files are not looked at."""
    fresh = {f"{name}.{SPEC}": text for name, text in specs(sweep_path).items()}
    present = {p.name for p in output.glob(f"*.{SPEC}")}
    problems = [f"missing: {name}" for name in sorted(fresh.keys() - present)]
    problems += [f"not a registered figure: {name}" for name in sorted(present - fresh.keys())]
    problems += [
        f"stale: {name}"
        for name, text in fresh.items()
        if name in present and (output / name).read_text("utf-8") != text
    ]
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sweep", type=Path, default=SWEEP)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument(
        "--check", action="store_true", help="report what is out of date; write nothing"
    )
    args = parser.parse_args(argv)
    if args.check:
        problems = check(args.sweep, args.output)
        for problem in problems:
            print(problem)
        if problems:
            print("Rebuild: uv run --group notebooks python scripts/build_figures.py")
        return 1 if problems else 0
    for path in build(args.sweep, args.output):
        print(path.relative_to(REPO_ROOT) if path.is_relative_to(REPO_ROOT) else path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
