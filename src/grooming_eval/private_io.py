"""Per-conversation output: where it may be written, and the one file format it is written in.

**Where.** Only under ``results/private/`` or ``artifacts/``. Both are git-ignored, and
``tests/test_repo_hygiene.py`` fails if anything under them is tracked (AGENTS.md, decision-40).

**How.** ``write_records`` / ``read_records`` are the shared file mechanics for every
per-conversation file (the Sentinel cache, d1's per-prefix answers in TASK-13, the cascade's handoff
in TASK-18): gzipped JSON lines, strict JSON (no NaN or infinity), a header line naming the record
``kind``, its ``schema`` version and the run's ``provenance``, and an atomic replace on success.
Each task keeps its own record type and converts it to and from a plain mapping; only the mechanics
are shared. ``replacing`` gives the same atomic replace to committed files (the sweep).
"""

import gzip
import json
import os
import tempfile
from collections.abc import Iterable, Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PRIVATE_DIRS = ("results/private", "artifacts")


def is_private(path: Path, *, root: Path = REPO_ROOT) -> bool:
    """Whether ``path``, symlinks followed, lies under one of ``root``'s private directories.

    The private directories are resolved too, so one that is itself a symlink (a worktree sharing
    the main checkout's ``artifacts/``) still counts as private.
    """
    resolved = path.resolve()
    return any(resolved.is_relative_to((root / d).resolve()) for d in PRIVATE_DIRS)


def private_path(path: Path, *, root: Path = REPO_ROOT) -> Path:
    """``path`` resolved (symlinks followed), if it lies under one of ``root``'s private
    directories; otherwise ``ValueError``. Tests pass ``root=tmp_path``."""
    if not is_private(path, root=root):
        raise ValueError(
            f"{path} is outside the private directories ({', '.join(PRIVATE_DIRS)}); "
            "per-conversation output may only be written there"
        )
    return path.resolve()


@contextmanager
def replacing(path: Path) -> Iterator[Path]:
    """A temporary file beside ``path``, moved onto ``path`` only if the block finishes.

    A crash, a full disk or a refused value never leaves a truncated file that looks complete, and
    two runs writing the same target never share a temporary name.
    """
    descriptor, name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".partial")
    os.close(descriptor)
    partial = Path(name)
    try:
        yield partial
        partial.replace(path)
    finally:
        partial.unlink(missing_ok=True)


def write_committed(text: str, path: Path, *, what: str) -> None:
    """Write ``text`` to ``path``, a file meant to be committed (a sweep, a check): refused under
    a private directory anywhere on the path (``results/private`` or ``artifacts``, so the check
    holds outside this checkout too), and written through ``replacing``. ``what`` names the file in
    the refusal."""
    if any(is_private(path, root=ancestor) for ancestor in path.absolute().parents):
        raise ValueError(f"{path} is in a private directory; the {what} is meant to be committed")
    with replacing(path) as partial:
        partial.write_text(text, encoding="utf-8")


def write_records(
    records: Iterable[Mapping[str, object]],
    path: Path,
    *,
    kind: str,
    schema: int,
    provenance: Mapping[str, object],
    root: Path = REPO_ROOT,
) -> int:
    """Write ``records`` as gzipped JSON lines after a header; return how many were written.

    The header is ``{"kind", "schema", "provenance"}``. ``path`` must pass
    ``private_path(path, root=root)``; missing parent directories are created. Every line is strict
    JSON, so a NaN or an infinity raises (a record type that needs infinities encodes them itself).
    Written through ``replacing``: a refusal or a crash leaves no file that looks complete.
    """
    target = private_path(path, root=root)
    target.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with replacing(target) as partial, gzip.open(partial, "wt", encoding="utf-8") as handle:
        header = {"kind": kind, "schema": schema, "provenance": dict(provenance)}
        handle.write(_json_line(header))
        for record in records:
            handle.write(_json_line(record))
            n += 1
    return n


def read_header(path: Path) -> Mapping[str, object]:
    """The header line of a file ``write_records`` wrote: ``kind``, ``schema`` and ``provenance``.

    For a reader that accepts more than one schema and must know which it holds before reading.
    """
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        return json.loads(handle.readline())


@contextmanager
def read_records(
    path: Path, *, kind: str, schema: int
) -> Iterator[tuple[Mapping[str, object], Iterator[dict]]]:
    """``with read_records(p, kind=..., schema=...) as (provenance, records):``, streaming.

    Raises ``ValueError`` unless the header names ``kind`` and ``schema``, so one task's file is
    never read as another's. The file closes when the block ends, even if not every record was read.
    """
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        header = json.loads(handle.readline())
        found = (header.get("kind"), header.get("schema"))
        if found != (kind, schema):
            raise ValueError(f"{path}: holds kind and schema {found}, expected {(kind, schema)}")
        yield header["provenance"], (json.loads(line) for line in handle)


def _json_line(value: object) -> str:
    return json.dumps(value, allow_nan=False) + "\n"


def differing(recorded: Mapping[str, object], expect: Mapping[str, object]) -> dict:
    """``{key: (recorded, expected)}`` for every key of ``expect`` the record lacks or holds
    otherwise. ``expect`` is compared as JSON reads it back, so a tuple matches the list a file
    holds; a missing key never matches, even an expected ``None``."""
    missing = object()
    expected = json.loads(json.dumps(dict(expect)))
    return {
        k: (recorded.get(k), v)
        for k, v in sorted(expected.items())
        if recorded.get(k, missing) != v
    }
