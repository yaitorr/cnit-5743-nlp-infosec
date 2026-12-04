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
    HF_HUB_OFFLINE=1 uv run --no-project scripts/fetch_d1.py --check   # check only, no network

The check confirms that every file was recorded as downloaded from REVISION and that ``config.json``
names the remote-code entry points we expect. It does **not** load the model or import its code, and
it does not re-hash the weights: loading is what ``tests/test_d1_smoke.py`` does, after the code has
been reviewed (see docs/d1-environment.md). It never reads or prints chat data.

The ``huggingface_hub>=1`` pin mirrors the d1 environment and the model-loading check that will
follow; the download itself does not need it. ``scripts/fetch_encoder.py`` mirrors environment A the
same way. Both pins are revisited after Spike B (TASK-8).
"""

from __future__ import annotations

import argparse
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

# Everything in the repo: the weights, the tokenizer, and the five Python files that run on load.
# The LICENSE (LFM Open License v1.0) and README travel with the weights.
CODE_FILES = ["audio.py", "encoder.py", "modeling_d1.py", "prompt.py", "vision.py"]
FILES = [
    ".gitattributes",
    "LICENSE",
    "README.md",
    "config.json",
    "model.safetensors",
    "tokenizer.json",
    "tokenizer_config.json",
    *CODE_FILES,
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


def auto_map() -> dict[str, str]:
    """The ``auto_map`` of the local ``config.json``: which code transformers will import."""
    config = json.loads((DEST / "config.json").read_text(encoding="utf-8"))
    return config.get("auto_map", {})


def check() -> int:
    """Verify the local copy is at REVISION and still names only the entry points we reviewed."""
    stale = files_not_at_revision()
    if stale:
        print(
            f"FAIL: {stale} missing or not downloaded from revision {REVISION}. "
            "Run without --check (re-running repairs the copy).",
            file=sys.stderr,
        )
        return 1

    found = auto_map()
    if found != EXPECTED_AUTO_MAP:
        print(
            f"FAIL: config.json auto_map is {found}, expected {EXPECTED_AUTO_MAP}", file=sys.stderr
        )
        return 1

    print(f"OK: {REPO_ID}@{REVISION} is in {DEST.relative_to(REPO_ROOT)}")
    print(f"    {len(FILES)} files recorded at the pinned revision; code files: {CODE_FILES}")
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
