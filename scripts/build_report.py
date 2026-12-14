#!/usr/bin/env python3
"""Export the final report's draft, report/report.md, to PDF or Word.

    uv run --no-project scripts/build_report.py              # PDF, through LuaLaTeX
    uv run --no-project scripts/build_report.py --to docx    # Word, styled by reference.docx

Writes dist/<today>_ytorresv_CNIT-57400_final-report.<pdf|docx>, as AGENTS.md names deliverables,
unless --output says otherwise. Standard library only, like doctor.py, so it needs no project
environment: only pandoc, and for the PDF a TeX distribution with lualatex.

Both formats share report/pandoc/common.yaml (citations from report/references.bib in APA 7);
pdf.yaml or docx.yaml is stacked on top of it. pandoc picks the writer from the output's extension.

The build is reproducible: SOURCE_DATE_EPOCH, which pandoc and LuaTeX read for the timestamps they
would otherwise take from the clock, defaults to the last commit's time, so rebuilding the same
commit gives the same file. (The engine is LuaLaTeX, not XeLaTeX, because xdvipdfmx gives embedded
font subsets random name prefixes on every run.)
"""

from __future__ import annotations

import argparse
import datetime
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "report"
SOURCE = REPORT / "report.md"
DEFAULTS = REPORT / "pandoc"

# What each format needs besides pandoc. rsvg-convert is how pandoc places an SVG in a PDF; it is
# required only once the draft embeds one.
TOOLS = {"pdf": ["lualatex"], "docx": []}
INSTALL_HINT = (
    "Install pandoc (brew install pandoc, or winget install JohnMacFarlane.Pandoc) and, for the "
    "PDF, TinyTeX; see report/README.md."
)


def default_output(fmt: str) -> Path:
    today = datetime.date.today().isoformat()
    return ROOT / "dist" / f"{today}_ytorresv_CNIT-57400_final-report.{fmt}"


def source_date_epoch() -> str:
    """An already-set SOURCE_DATE_EPOCH wins; otherwise the last commit's time, else now."""
    if epoch := os.environ.get("SOURCE_DATE_EPOCH"):
        return epoch
    result = subprocess.run(
        ["git", "log", "-1", "--format=%ct"], cwd=ROOT, capture_output=True, text=True
    )
    if result.returncode == 0 and result.stdout.strip():
        return result.stdout.strip()
    return str(int(datetime.datetime.now().timestamp()))


def missing_tools(fmt: str) -> list[str]:
    needed = ["pandoc", *TOOLS[fmt]]
    if fmt == "pdf" and ".svg" in SOURCE.read_text(encoding="utf-8"):
        needed.append("rsvg-convert")
    return [tool for tool in needed if shutil.which(tool) is None]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--to", choices=sorted(TOOLS), default="pdf", help="default: pdf")
    parser.add_argument(
        "--output", type=Path, help="default: dist/<today>_ytorresv_CNIT-57400_final-report.<to>"
    )
    args = parser.parse_args(argv)

    if missing := missing_tools(args.to):
        print(f"build_report: {', '.join(missing)} not found. {INSTALL_HINT}", file=sys.stderr)
        return 1

    output = (args.output or default_output(args.to)).resolve()
    if output.suffix != f".{args.to}":
        parser.error(f"--output must end in .{args.to}, since pandoc picks the writer from it")
    output.parent.mkdir(parents=True, exist_ok=True)

    command = [
        "pandoc",
        "--defaults", DEFAULTS / "common.yaml",
        "--defaults", DEFAULTS / f"{args.to}.yaml",
        SOURCE,
        "--output", output,
    ]  # fmt: skip
    env = os.environ | {"SOURCE_DATE_EPOCH": source_date_epoch()}
    result = subprocess.run(command, cwd=ROOT, env=env)
    if result.returncode == 0:
        print(f"build_report: wrote {output.relative_to(ROOT, walk_up=True)}")
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
