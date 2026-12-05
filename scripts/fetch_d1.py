#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["huggingface_hub>=1"]
# ///
"""Download d1-omni-600M at one exact Hub revision and check the local copy.

d1 ships its own Python (``trust_remote_code``), and ``modeling_d1.py`` loads its tokenizer from the
model's own ``name_or_path``. Loading by Hub name plus ``revision=`` would pin the model but let the
tokenizer resolve to the Hub's current head, and would fetch the code to run at load time. So we
download the snapshot at a fixed commit into ``artifacts/models/`` (git-ignored) and load by path:
the weights, the code and the tokenizer are then pinned together, and the code can be read before
anything executes it.

    uv run --no-project scripts/fetch_d1.py           # download (or repair), then check
    uv run --no-project scripts/fetch_d1.py --check   # check only; makes no network request

The check confirms that every file was recorded as downloaded from REVISION, that the five code
files still hash to what was reviewed, and that ``config.json`` names the entry points we expect. It
does **not** load the model or import its code: loading is what ``tests/test_d1_smoke.py`` does,
after the code has been reviewed (see docs/d1-environment.md). It never reads or prints chat data.

The ``huggingface_hub>=1`` pin mirrors the d1 environment; the download itself does not need it.
``scripts/fetch_encoder.py`` mirrors environment A the same way. Both pins are revisited after
Spike B (TASK-8).

``snapshot_problems()`` is the one definition of "the local copy is the pinned, reviewed one".
``check()``, ``tests/test_d1_smoke.py`` and ``scripts/time_d1.py`` all call it, so they cannot
drift apart.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import _hf_pin  # shared with fetch_encoder.py; the script's own directory is on sys.path

REPO_ROOT = Path(__file__).resolve().parents[1]

# Keep in sync with the README "Pinned third-party artifacts" table (tests/test_repo_hygiene.py
# fails if they differ).
REPO_ID = "LiquidAI/d1-omni-600M"
REVISION = "02b55d7076f15129e59ab3f94783f32c4b088674"
DEST = REPO_ROOT / "artifacts" / "models" / "d1-omni-600M"

# SHA-256 of the five code files as read in full on 2026-12-04 (docs/d1-environment.md, "Remote code
# review"). The download record cannot see a file edited after the download, and a re-fetch at
# another revision would change these, so the check fails if either happens. Code that executes with
# our permissions must not change without being read again: update these only after re-reading it.
CODE_SHA256 = {
    "audio.py": "c5ff09d52d6a079e79d0505c89dbd0582ba2bc9abf2b26595d8d5b1d0c347bdf",
    "encoder.py": "5f2e20319ee42a7367febf06c7653d7b3f9b28ef99a64cb9ec7739563dcfcffe",
    "modeling_d1.py": "2b71a5c909ec5d3aa6307378a41a0fd24af1e17d5c1c1f8d510582147051a686",
    "prompt.py": "a6b29a55ec8345f1fc1fdbfcc4b64d80d473dc4316f095a62c51cb6cce1194cf",
    "vision.py": "43ad71029f82e20fd26b97574627773d47639d7a3742c8b04fe5bf55f41c4c28",
}

# Everything in the repo: the weights, the tokenizer, and the five Python files that run on load.
# The LICENSE (LFM Open License v1.0) and README travel with the weights.
FILES = [
    ".gitattributes",
    "LICENSE",
    "README.md",
    "config.json",
    "model.safetensors",
    "tokenizer.json",
    "tokenizer_config.json",
    *CODE_SHA256,
]

# What config.json's auto_map must name: the entry points transformers imports from the code files.
EXPECTED_AUTO_MAP = {
    "AutoConfig": "modeling_d1.D1OmniConfig",
    "AutoModel": "modeling_d1.D1OmniModel",
}


def download() -> None:
    _hf_pin.download(REPO_ID, REVISION, DEST, FILES)


def files_not_at_revision() -> list[str]:
    """Files with no valid download record at REVISION (see ``_hf_pin`` for how that is decided)."""
    return _hf_pin.files_not_at_revision(DEST, REVISION, FILES)


def code_files_changed(directory: Path | None = None) -> list[str]:
    """Code files in ``directory`` (default: the snapshot) that are not the ones that were reviewed.

    Pass the directory of the module transformers actually executes to check that copy too.
    """
    directory = DEST if directory is None else directory
    changed = []
    for name, expected in CODE_SHA256.items():
        path = directory / name
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            changed.append(name)
    return changed


def auto_map() -> dict[str, str]:
    """The ``auto_map`` of the local ``config.json``: which code transformers will import."""
    config = json.loads((DEST / "config.json").read_text(encoding="utf-8"))
    return config.get("auto_map", {})


def snapshot_problems() -> list[str]:
    """What is wrong with the local copy, as messages; empty means it is the reviewed copy."""
    problems = []
    stale = files_not_at_revision()
    if stale:
        problems.append(
            f"{stale} missing or not downloaded from revision {REVISION}; run "
            "scripts/fetch_d1.py without --check (re-running repairs the copy)"
        )
    changed = code_files_changed()
    if changed:
        problems.append(
            f"{changed} differ from the reviewed code (CODE_SHA256); do not load the model: "
            "re-read the changes, then update the hashes"
        )
    try:
        found = auto_map()
    except (OSError, ValueError) as error:
        problems.append(f"config.json cannot be read: {error}")
    else:
        if found != EXPECTED_AUTO_MAP:
            problems.append(f"config.json auto_map is {found}, expected {EXPECTED_AUTO_MAP}")
    return problems


def check() -> int:
    """Verify the local copy with ``snapshot_problems``; it does not load or import the model."""
    problems = snapshot_problems()
    for problem in problems:
        print(f"FAIL: {problem}", file=sys.stderr)
    if problems:
        return 1

    print(f"OK: {REPO_ID}@{REVISION} is in {DEST.relative_to(REPO_ROOT)}")
    print(f"    {len(FILES)} files at the pinned revision; code matches the reviewed hashes")
    print("    not loaded or executed: run tests/test_d1_smoke.py after reviewing the code")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--check", action="store_true", help="skip the download and only verify the local copy"
    )
    args = parser.parse_args()
    if not args.check:
        download()
    return check()


if __name__ == "__main__":
    sys.exit(main())
