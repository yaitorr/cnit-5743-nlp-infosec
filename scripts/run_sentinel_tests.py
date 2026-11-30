#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = []
# ///
"""Run Sentinel's own test suite, at the pinned commit, against the installed package.

Sentinel does not ship its tests in the installed package, so this fetches the exact pinned commit
into ``artifacts/sentinel-src/`` (git-ignored) and runs the suite there with the Python of the
environment under test:

    uv run --no-project scripts/run_sentinel_tests.py
    uv run --no-project scripts/run_sentinel_tests.py --python path/to/other/venv/bin/python

Build the environment first (``UV_PROJECT_ENVIRONMENT=.venv-sentinel uv sync --extra sentinel``).
The first run needs network (the fetch, and the encoder if it is not in the Hugging Face cache).

Two properties are checked rather than assumed, because Sentinel's suite does not guarantee them:

* **Code under test.** Sentinel's ``conftest.py`` puts the checkout's ``src/`` first on
  ``sys.path``, so the suite exercises the checkout, not the installed package. We therefore
  require the two to be byte-identical; otherwise the result says nothing about the install.
* **Encoder.** The suite loads ``all-MiniLM-L6-v2`` by Hub name, which resolves to the Hub's current
  head, not our pin. We read the revision the Hugging Face cache resolved and fail if it is not the
  revision pinned in ``scripts/fetch_encoder.py``.

The pin is read from ``pyproject.toml`` (``[tool.uv.sources]``), the only place it is written. Only
the Python of the environment under test is a parameter, so the same script can be pointed at a
different environment later; package versions are reported, never asserted. Windows is untested.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CHECKOUT = REPO_ROOT / "artifacts" / "sentinel-src"
DEFAULT_PYTHON = (
    REPO_ROOT / ".venv-sentinel" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
)

REPORTED_PACKAGES = (
    "sentinel",
    "sentence-transformers",
    "transformers",
    "numpy",
    "torch",
    "pytest",
)

# Run with ``-I`` from outside the checkout so this finds the *installed* sentinel. The package
# names to report arrive as arguments.
PROBE = """
import importlib.metadata as md
import json
import sys

import sentinel
from huggingface_hub import constants

print(json.dumps({
    "sentinel_file": sentinel.__file__,
    "hub_cache": str(constants.HF_HUB_CACHE),
    "versions": {name: md.version(name) for name in sys.argv[1:]},
}))
"""


class SentinelTestError(RuntimeError):
    """A precondition of the run failed; the message says what to do."""


def read_pin(pyproject: Path = REPO_ROOT / "pyproject.toml") -> tuple[str, str]:
    """The Sentinel git URL and full commit SHA from ``[tool.uv.sources]``."""
    source = tomllib.loads(pyproject.read_text(encoding="utf-8"))["tool"]["uv"]["sources"][
        "sentinel"
    ]
    url, rev = source["git"], source["rev"]
    if not re.fullmatch(r"[0-9a-f]{40}", rev):
        raise SentinelTestError(f"pyproject.toml pins Sentinel at {rev!r}; expected a full SHA")
    return url, rev


def _git(*args: str, cwd: Path) -> str:
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if result.returncode:
        raise SentinelTestError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def ensure_checkout(dest: Path, url: str, rev: str) -> None:
    """Make ``dest`` a clean detached checkout of ``rev``, fetching only that commit.

    An existing checkout is reused when it is at ``rev`` with no modified tracked files. A stale one
    (another commit) is replaced; anything else in ``dest`` is left alone and reported, so a wrong
    path can never be deleted.
    """
    if (dest / ".git").is_dir():
        at_rev = _git("rev-parse", "HEAD", cwd=dest) == rev
        if at_rev and not _git("status", "--porcelain", "--untracked-files=no", cwd=dest):
            return
        if at_rev:
            raise SentinelTestError(f"{dest} has modified files; delete it and re-run")
        shutil.rmtree(dest)
    elif dest.exists() and any(dest.iterdir()):
        raise SentinelTestError(f"{dest} exists and is not a git checkout; delete it and re-run")

    dest.mkdir(parents=True, exist_ok=True)
    _git("init", "-q", cwd=dest)
    _git("remote", "add", "origin", url, cwd=dest)
    _git("fetch", "-q", "--depth", "1", "origin", rev, cwd=dest)
    _git("checkout", "-q", "--detach", "FETCH_HEAD", cwd=dest)
    if _git("rev-parse", "HEAD", cwd=dest) != rev:
        raise SentinelTestError(f"fetched {dest} is not at {rev}")


def _files(root: Path) -> dict[Path, Path]:
    return {
        p.relative_to(root): p
        for p in root.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    }


def tree_differences(installed: Path, checkout: Path) -> list[str]:
    """Files present in only one tree, or with different bytes (bytecode caches are ignored)."""
    a, b = _files(installed), _files(checkout)
    only_one_side = sorted(str(name) for name in a.keys() ^ b.keys())
    changed = sorted(
        str(name) for name in a.keys() & b.keys() if a[name].read_bytes() != b[name].read_bytes()
    )
    return only_one_side + changed


def parse_summary(output: str) -> dict[str, int]:
    """Counts from pytest's final line, e.g. ``114 passed, 3 warnings in 12.95s``; {} if absent."""
    for line in reversed(output.splitlines()):
        if re.search(r"\bin [\d.]+s\b", line):
            return {name: int(count) for count, name in re.findall(r"(\d+) (\w+)", line)}
    return {}


def probe(python: Path) -> dict:
    """Where the environment's ``sentinel`` is, its package versions, and its Hub cache."""
    result = subprocess.run(
        [str(python), "-I", "-c", PROBE, *REPORTED_PACKAGES],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    if result.returncode:
        raise SentinelTestError(
            f"could not import sentinel with {python}: {result.stderr.strip().splitlines()[-1:]}. "
            "Build the environment first: UV_PROJECT_ENVIRONMENT=.venv-sentinel "
            "uv sync --extra sentinel"
        )
    return json.loads(result.stdout)


def resolved_encoder_revision(hub_cache: Path, repo_id: str) -> str | None:
    """The commit the Hub cache's ``main`` ref points at, i.e. what a bare Hub name resolves to."""
    ref = hub_cache / f"models--{repo_id.replace('/', '--')}" / "refs" / "main"
    return ref.read_text(encoding="utf-8").strip() if ref.is_file() else None


def load_fetch_encoder():
    """scripts/ is not a package; the module defers its heavy imports, so loading is cheap."""
    spec = importlib.util.spec_from_file_location(
        "fetch_encoder", REPO_ROOT / "scripts" / "fetch_encoder.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(python: Path) -> int:
    url, rev = read_pin()
    encoder = load_fetch_encoder()

    ensure_checkout(CHECKOUT, url, rev)
    env = probe(python)
    installed = Path(env["sentinel_file"]).parent
    if differences := tree_differences(installed, CHECKOUT / "src" / "sentinel"):
        raise SentinelTestError(
            f"installed sentinel ({installed}) differs from the pinned checkout: {differences}. "
            "Re-sync the environment (uv sync --extra sentinel) so it matches the pin."
        )

    # -p no:cacheprovider keeps the checkout free of a .pytest_cache; Sentinel's pytest.ini applies.
    tests = subprocess.run(
        [str(python), "-m", "pytest", "-q", "-p", "no:cacheprovider"],
        cwd=CHECKOUT,
        capture_output=True,
        text=True,
    )
    print(tests.stdout, end="")
    print(tests.stderr, end="", file=sys.stderr)
    summary = parse_summary(tests.stdout)

    resolved = resolved_encoder_revision(Path(env["hub_cache"]), encoder.REPO_ID)
    print("\n--- Sentinel suite report")
    print(f"sentinel pin:        {rev} (installed copy byte-identical to checkout)")
    print(f"pytest result:       {summary or 'no summary line found'} (exit {tests.returncode})")
    print("versions:            " + ", ".join(f"{k} {v}" for k, v in env["versions"].items()))
    print(f"encoder (Hub name):  {encoder.REPO_ID} resolved to {resolved} (pin {encoder.REVISION})")

    if tests.returncode:
        return tests.returncode
    if resolved != encoder.REVISION:
        print(
            "FAIL: the suite ran against a different encoder revision than the pin; "
            "its result does not describe environment A.",
            file=sys.stderr,
        )
        return 2
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--python",
        type=Path,
        default=DEFAULT_PYTHON,
        help="Python of the environment under test (default: .venv-sentinel)",
    )
    try:
        return run(parser.parse_args().python)
    except SentinelTestError as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
