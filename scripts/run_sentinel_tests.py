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
  head, not our pin. After the run we read the revision the Hugging Face cache's ``main`` ref
  points at and fail if it is not the revision pinned in ``scripts/fetch_encoder.py``. This reads
  the cache, not the process: it does not prove the suite loaded that copy in this run.

Exit codes: 0 pass; pytest's own code (1 failed, 2 interrupted, 5 none collected, ...) when the
suite fails; 10 a precondition failed (see the ``FAIL:`` line); 11 the suite passed but the encoder
is not the pin.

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
import tempfile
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


# Above 5, so they cannot be mistaken for pytest's exit codes (0-5) or argparse's usage error (2).
EXIT_PRECONDITION = 10
EXIT_ENCODER_NOT_PINNED = 11


class SentinelTestError(RuntimeError):
    """A precondition of the run failed; the message says what to do."""


def read_pin(pyproject: Path = REPO_ROOT / "pyproject.toml") -> tuple[str, str]:
    """The Sentinel git URL and full commit SHA from ``[tool.uv.sources]``."""
    try:
        source = tomllib.loads(pyproject.read_text(encoding="utf-8"))["tool"]["uv"]["sources"][
            "sentinel"
        ]
        url, rev = source["git"], source["rev"]
    except KeyError as missing:
        raise SentinelTestError(
            f"{pyproject} has no [tool.uv.sources].sentinel git/rev entry (missing {missing})"
        ) from None
    if not re.fullmatch(r"[0-9a-f]{40}", rev):
        raise SentinelTestError(f"pyproject.toml pins Sentinel at {rev!r}; expected a full SHA")
    return url, rev


def _run(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """Run a command, capturing UTF-8 output; a missing program is a precondition failure."""
    try:
        return subprocess.run(
            command, cwd=cwd, capture_output=True, encoding="utf-8", errors="replace"
        )
    except FileNotFoundError as error:
        raise SentinelTestError(f"cannot run {command[0]!r}: {error.strerror or error}") from None


def _git(*args: str, cwd: Path) -> str:
    result = _run(["git", *args], cwd)
    if result.returncode:
        raise SentinelTestError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def ensure_checkout(dest: Path, url: str, rev: str) -> None:
    """Make ``dest`` a clean detached checkout of ``rev``, fetching only that commit.

    A checkout already at ``rev`` is reused; one at another commit is replaced. Either way it must
    have no modified or untracked files (an extra ``conftest.py`` would change what the suite
    runs), or we refuse rather than delete or trust it. Anything in ``dest`` that is not a git
    checkout is left alone and reported. The fetch happens in a sibling directory that is renamed
    into place only on success, so a failed fetch never leaves a half-made checkout behind.
    """
    if (dest / ".git").is_dir():
        if _git("status", "--porcelain", cwd=dest):
            raise SentinelTestError(f"{dest} has modified or untracked files; delete it and re-run")
        if _git("rev-parse", "HEAD", cwd=dest) == rev:
            return
        shutil.rmtree(dest)
    elif dest.exists() and any(dest.iterdir()):
        raise SentinelTestError(f"{dest} exists and is not a git checkout; delete it and re-run")

    dest.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f"{dest.name}.partial-", dir=dest.parent))
    try:
        _git("init", "-q", cwd=staging)
        _git("remote", "add", "origin", url, cwd=staging)
        _git("fetch", "-q", "--depth", "1", "origin", rev, cwd=staging)
        _git("checkout", "-q", "--detach", "FETCH_HEAD", cwd=staging)
        if _git("rev-parse", "HEAD", cwd=staging) != rev:
            raise SentinelTestError(f"fetched commit is not {rev}")
        if dest.is_dir():  # an empty directory; rename cannot replace it on Windows
            dest.rmdir()
        staging.rename(dest)
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def _files(root: Path) -> dict[Path, Path]:
    return {
        p.relative_to(root): p
        for p in root.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    }


def tree_differences(installed: Path, checkout: Path) -> list[str]:
    """Files present in only one tree, or with different bytes (bytecode caches are ignored)."""
    a, b = _files(installed), _files(checkout)
    one_sided = a.keys() ^ b.keys()
    changed = {name for name in a.keys() & b.keys() if a[name].read_bytes() != b[name].read_bytes()}
    return sorted(str(name) for name in one_sided | changed)


def probe(python: Path) -> dict:
    """Where the environment's ``sentinel`` is, its package versions, and its Hub cache."""
    result = _run([str(python), "-I", "-c", PROBE, *REPORTED_PACKAGES], REPO_ROOT)
    if result.returncode:
        reason = result.stderr.strip().splitlines()[-1:] or ["no output"]
        raise SentinelTestError(
            f"probing {python} failed ({reason[0]}). Build the environment first: "
            "UV_PROJECT_ENVIRONMENT=.venv-sentinel uv sync --extra sentinel"
        )
    return json.loads(result.stdout)


def resolved_encoder_revision(hub_cache: Path, repo_id: str) -> str | None:
    """The commit the Hub cache's ``main`` ref points at, i.e. what a bare Hub name resolves to."""
    ref = hub_cache / f"models--{repo_id.replace('/', '--')}" / "refs" / "main"
    return ref.read_text(encoding="utf-8").strip() if ref.is_file() else None


def load_fetch_encoder():
    """scripts/ is not a package; the module defers its heavy imports, so loading is cheap.

    This repeats ``tests/scripts.py:load_script`` on purpose: a script must not import from tests/.
    """
    spec = importlib.util.spec_from_file_location(
        "fetch_encoder", REPO_ROOT / "scripts" / "fetch_encoder.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verdict(pytest_exit: int, resolved: str | None, pinned: str) -> int:
    """The script's exit code: the suite's own failure first, then the encoder pin."""
    if pytest_exit:
        return pytest_exit
    return 0 if resolved == pinned else EXIT_ENCODER_NOT_PINNED


def run(python: Path) -> int:
    url, rev = read_pin()
    encoder = load_fetch_encoder()

    ensure_checkout(CHECKOUT, url, rev)
    env = probe(python)
    installed = Path(env["sentinel_file"]).parent
    if differences := tree_differences(installed, CHECKOUT / "src" / "sentinel"):
        raise SentinelTestError(
            f"installed sentinel ({installed}) differs from the pinned checkout: {differences}. "
            "Re-sync the environment (uv sync --extra sentinel) so it matches the pin; if it "
            "already does, the build may add or omit files (a packaging difference)."
        )

    # -p no:cacheprovider keeps the checkout free of a .pytest_cache; Sentinel's pytest.ini applies.
    tests = _run([str(python), "-m", "pytest", "-q", "-p", "no:cacheprovider"], CHECKOUT)
    print(tests.stdout, end="")
    print(tests.stderr, end="", file=sys.stderr)
    last_line = (tests.stdout.strip().splitlines() or ["(no output)"])[-1]

    resolved = resolved_encoder_revision(Path(env["hub_cache"]), encoder.REPO_ID)
    print("\n--- Sentinel suite report")
    print(f"sentinel pin:        {rev}; installed package == checkout")
    print(f"pytest result:       {last_line} (exit {tests.returncode})")
    print("versions:            " + ", ".join(f"{k} {v}" for k, v in env["versions"].items()))
    print(f"encoder (Hub cache): main ref after run is {resolved} (pin {encoder.REVISION})")

    code = verdict(tests.returncode, resolved, encoder.REVISION)
    if code == EXIT_ENCODER_NOT_PINNED:
        print(
            "FAIL: the Hub cache's main ref for the encoder is not the pin, so the suite may have "
            "run against a different encoder revision; its result does not describe environment A.",
            file=sys.stderr,
        )
    return code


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
    # Absolute, because the suite runs from inside the Sentinel checkout, where a relative path
    # would not resolve. Not resolve(): a venv's python is a symlink, and following it would
    # leave the venv for the base interpreter.
    try:
        return run(parser.parse_args().python.absolute())
    except SentinelTestError as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return EXIT_PRECONDITION


if __name__ == "__main__":
    sys.exit(main())
