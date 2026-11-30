#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["sentence-transformers<4", "numpy<2", "huggingface_hub<1"]
# ///
"""Download Sentinel's sentence encoder at one exact Hub revision and check the local copy.

Sentinel loads its encoder by name (``SentenceTransformer(name)``) and cannot take a ``revision``,
and a Hub name always resolves to the repo's current head. So we download the snapshot at a fixed
commit into ``artifacts/models/`` (git-ignored) and hand Sentinel that directory path instead.

    uv run --no-project scripts/fetch_encoder.py           # download (or repair), then check
    HF_HUB_OFFLINE=1 uv run --no-project scripts/fetch_encoder.py --check   # check only, no network

The check confirms that every file was recorded as downloaded from REVISION, that the model loads
from the local directory, and that it encodes one synthetic sentence to the expected shape. It does
not re-hash the weights. It never reads or prints chat data.

The dependency pins above are environment A's (``sentence-transformers<4``, ``numpy<2``, and the
``huggingface_hub<1`` that ``transformers<5`` needs) so the check runs in an ephemeral environment
and does not pre-empt ``uv sync --extra sentinel``.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

# Keep in sync with the README "Pinned third-party artifacts" table (tests/test_repo_hygiene.py
# fails if they differ).
REPO_ID = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
EMBEDDING_DIM = 384
DEST = REPO_ROOT / "artifacts" / "models" / "all-MiniLM-L6-v2"

# Only what SentenceTransformer needs. The repo also holds ONNX, OpenVINO, TensorFlow, Rust and
# pickled PyTorch copies of the same weights (about 1 GB); safetensors is the only format we load.
FILES = [
    "1_Pooling/config.json",
    "config.json",
    "config_sentence_transformers.json",
    "model.safetensors",
    "modules.json",
    "sentence_bert_config.json",
    "special_tokens_map.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "vocab.txt",
]

SYNTHETIC_TEXT = "This is a synthetic sentence used only to check the encoder's output shape."


def download() -> None:
    # huggingface_hub is imported inside functions so tests can import this module without it.
    from huggingface_hub import snapshot_download

    snapshot_download(REPO_ID, revision=REVISION, local_dir=DEST, allow_patterns=FILES)


def files_not_at_revision() -> list[str]:
    """Files with no valid download record at REVISION (missing, stale, or modified since).

    ``snapshot_download(local_dir=...)`` writes the commit it fetched each file from beside the
    files, so an older download or an edited REVISION is caught even though the model still loads.
    ``read_download_metadata`` also returns None for a file that is missing or newer than its
    record; that is huggingface_hub's behaviour, covered by the round-trip test in
    tests/test_repo_hygiene.py, and a modification time is not an integrity check.
    """
    from huggingface_hub.file_download import read_download_metadata

    stale = []
    for name in FILES:
        meta = read_download_metadata(DEST, name)
        if meta is None or meta.commit_hash != REVISION:
            stale.append(name)
    return stale


def check() -> int:
    """Verify the local copy is at REVISION, load it, and encode one synthetic string."""
    stale = files_not_at_revision()
    if stale:
        print(
            f"FAIL: {stale} missing or not downloaded from revision {REVISION}. "
            "Run without --check (re-running repairs the copy).",
            file=sys.stderr,
        )
        return 1

    # Imported here because sentence_transformers (and torch) are slow to import.
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(str(DEST), device="cpu")
    vector = model.encode(SYNTHETIC_TEXT, normalize_embeddings=True)
    if vector.shape != (EMBEDDING_DIM,):
        print(f"FAIL: expected shape ({EMBEDDING_DIM},), got {vector.shape}", file=sys.stderr)
        return 1

    print(f"OK: {REPO_ID}@{REVISION} loaded from {DEST.relative_to(REPO_ROOT)}")
    print(f"    embedding shape {vector.shape}, max sequence length {model.max_seq_length}")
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
