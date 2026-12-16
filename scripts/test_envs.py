#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = []
# ///
"""Run the test suite in environment A and in the single environment B, and fail if either fails.

Until TASK-26 settles Spike B, work happens in B and A stays the reference (decision-32). A change
to src/, scripts/, tests/, a pyproject.toml, a uv.lock or .python-version must keep passing in both;
any other change needs only B (decision-181):

    uv run --no-project scripts/test_envs.py              # A, then B: code changes
    uv run --no-project scripts/test_envs.py --env B      # B only: everything else
    uv run --no-project scripts/test_envs.py --env B -- -k spike_b   # one environment, pytest args

Each run sets the switches that turn "package or model missing" skips into failures for the
detectors that environment is meant to have (Sentinel in A; Sentinel and d1 in B), and runs offline,
so a missing download fails loudly instead of fetching. Build the environments and fetch the models
first (README). CI does not run this: it has neither environment. Delete with TASK-27, when only one
environment is left.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

# name -> (command before pytest's arguments, environment variables for the run)
ENVIRONMENTS = {
    "A": (
        ["uv", "run", "--extra", "sentinel", "--locked", "pytest"],
        {"UV_PROJECT_ENVIRONMENT": ".venv-sentinel", "GROOMING_REQUIRE_SENTINEL": "1"},
    ),
    "B": (
        ["uv", "run", "--project", "envs/spike-b", "--locked", "pytest"],
        {"GROOMING_REQUIRE_SENTINEL": "1", "GROOMING_REQUIRE_D1": "1"},
    ),
}
COMMON = {"HF_HUB_OFFLINE": "1"}


def command(name: str, pytest_args: list[str]) -> tuple[list[str], dict[str, str]]:
    """The command line and the extra environment variables that test environment ``name``."""
    prefix, variables = ENVIRONMENTS[name]
    return [*prefix, *pytest_args], COMMON | variables


def status(code: int) -> str:
    return "ok" if code == 0 else f"FAILED ({code})"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--env", choices=sorted(ENVIRONMENTS), action="append")
    parser.add_argument("pytest_args", nargs="*", help="passed to pytest; put them after --")
    args = parser.parse_args(argv)

    results = {}
    for name in dict.fromkeys(args.env or ENVIRONMENTS):  # in order, each once
        cmd, variables = command(name, args.pytest_args or ["-q", "-rs"])
        print(f"\n=== environment {name}: {' '.join(cmd)}", flush=True)
        # Drop the runner's own throwaway venv, or uv warns that it is not the project environment.
        env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"} | variables
        results[name] = subprocess.run(cmd, cwd=REPO_ROOT, env=env).returncode

    print("\n" + "  ".join(f"{name}: {status(code)}" for name, code in results.items()))
    # Any non-zero code fails the run; a pytest killed by a signal returns a negative one.
    return int(any(results.values()))


if __name__ == "__main__":
    sys.exit(main())
