#!/usr/bin/env python3
"""Write the report's explanatory diagrams as SVG and PNG, from committed results only.

    uv run --group notebooks python scripts/build_diagrams.py           # write report/diagrams/
    uv run --group notebooks python scripts/build_diagrams.py --check   # are the SVGs current?

Each diagram in ``grooming_eval.diagrams.DIAGRAMS`` is drawn as SVG text from the results it names.
Two files per diagram:

- ``<name>.svg``: the drawing itself, committed (it is plain text, the same on any machine), and
  placed by Word and PowerPoint as a vector graphic;
- ``<name>.png``: three times the size, rendered with vl-convert, the fallback for anything that
  does not take SVG. Not committed.

After a merge to main, the Pages workflow runs this script with ``--output site/diagrams`` and
publishes both with the results site, beside the report's figures. ``--check`` compares only the
committed SVGs, so a pull request that changes a diagram shows the change in its diff and fails CI
if the SVG was not rebuilt. The results notebook does not show the diagrams.
"""

import argparse
import sys
from pathlib import Path

from _freshness import out_of_date

REPO_ROOT = Path(__file__).resolve().parents[1]
OUTPUT = REPO_ROOT / "report" / "diagrams"
PNG_SCALE = 3
"""A 1,200-pixel-wide diagram becomes 3,600 pixels: sharp on a printed page or a full slide."""


def drawings(root: Path) -> dict[str, str]:
    """Each registered diagram's SVG, drawn from the results under ``root``, by file name."""
    from grooming_eval.diagrams import DIAGRAMS

    return {f"{name}.svg": diagram.svg(root) for name, diagram in sorted(DIAGRAMS.items())}


def build(root: Path, output: Path) -> list[Path]:
    """Write every registered diagram to ``output``; return the paths written, in name order."""
    import vl_convert

    output.mkdir(parents=True, exist_ok=True)
    written = []
    for name, svg_text in drawings(root).items():
        svg = output / name
        png = svg.with_suffix(".png")
        svg.write_text(svg_text, "utf-8")
        png.write_bytes(vl_convert.svg_to_png(svg_text, scale=PNG_SCALE))
        written += [svg, png]
    return written


def check(root: Path, output: Path) -> list[str]:
    """What is out of date among the SVGs in ``output``: a diagram's SVG missing or stale, or an
    SVG no registered diagram makes. PNGs are not looked at."""
    fresh = drawings(root)
    return out_of_date(fresh, output, "*.svg", "diagram")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument(
        "--check", action="store_true", help="report what is out of date; write nothing"
    )
    args = parser.parse_args(argv)
    if args.check:
        problems = check(REPO_ROOT, args.output)
        for problem in problems:
            print(problem)
        if problems:
            print("Rebuild: uv run --group notebooks python scripts/build_diagrams.py")
        return 1 if problems else 0
    for path in build(REPO_ROOT, args.output):
        print(path.relative_to(REPO_ROOT) if path.is_relative_to(REPO_ROOT) else path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
