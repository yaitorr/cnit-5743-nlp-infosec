#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12,<3.13"
# ///
"""Export the final report's draft, report/report.md, to PDF or Word.

    uv run --no-project scripts/build_report.py              # PDF, through LuaLaTeX
    uv run --no-project scripts/build_report.py --to docx    # Word, styled by reference.docx

Writes dist/<today>_baughm16-ytorresv_CNIT-57400_final-report.<pdf|docx>, as AGENTS.md names
joint deliverables.
Standard library only, like doctor.py, so it needs no project environment: only pandoc, and for
the PDF a TeX distribution with lualatex (and rsvg-convert once the draft places an SVG figure).

Both formats share report/pandoc/common.yaml (citations from docs/references/references.bib in
APA 7); pdf.yaml or docx.yaml is stacked on top of it. pandoc picks the writer from the output's
extension.
"""

from __future__ import annotations

import argparse
import datetime
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "report" / "report.md"
DEFAULTS = ROOT / "report" / "pandoc"

# The formats --to offers, and the tools each needs besides pandoc.
TOOLS_BY_FORMAT = {"pdf": ["lualatex"], "docx": []}
INSTALL_HINT = "Install them as report/README.md shows under 'Tools'."


def output_path(fmt: str) -> Path:
    today = datetime.date.today().isoformat()
    return ROOT / "dist" / f"{today}_baughm16-ytorresv_CNIT-57400_final-report.{fmt}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--to", choices=sorted(TOOLS_BY_FORMAT), default="pdf", help="default: pdf")
    args = parser.parse_args(argv)

    needed = ["pandoc", *TOOLS_BY_FORMAT[args.to]]
    if missing := [tool for tool in needed if shutil.which(tool) is None]:
        print(f"build_report: {', '.join(missing)} not found. {INSTALL_HINT}", file=sys.stderr)
        return 1

    output = output_path(args.to)
    output.parent.mkdir(exist_ok=True)
    command = [
        "pandoc",
        "--defaults", DEFAULTS / "common.yaml",
        "--defaults", DEFAULTS / f"{args.to}.yaml",
        SOURCE,
        "--output", output,
    ]  # fmt: skip
    result = subprocess.run(command, cwd=ROOT)
    shown = output.relative_to(ROOT)
    if result.returncode != 0:
        # pandoc writes the file before it fails on a warning (fail-if-warnings in common.yaml),
        # so remove it rather than leave a broken export where a good one is expected.
        output.unlink(missing_ok=True)
        print(
            f"build_report: failed; {shown} not written. See pandoc's output above.",
            file=sys.stderr,
        )
        return result.returncode
    print(f"build_report: wrote {shown}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
