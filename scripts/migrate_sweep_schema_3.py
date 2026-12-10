"""Rewrite a schema-2 sweep file at schema 3 (decision-114), reading no data.

Schema 2 held full-split rows only, so every row and curve gets ``FULL_SPLIT`` (the whole test
split, thresholds on all validation negatives, no prefix cap), every row a ``population`` equal to
its own counts (``tp + fn`` positives, ``fp + tn`` negatives), and the file ``sampling: null``.
Nothing else changes: thresholds, counts and rates are copied as they are. The upgraded document
is parsed by ``read_sweep``'s own parser and written by ``write_sweep``, so it passes every check
a new file passes and its keys come out in the order future writes use.

    uv run python scripts/migrate_sweep_schema_3.py results/sentinel_pan2012_sweep.json
"""

import argparse
from pathlib import Path


def upgrade(document: dict) -> dict:
    """A schema-2 document as schema 3. Raises ``ValueError`` on any other schema."""
    raise NotImplementedError


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", type=Path, help="a schema-2 sweep file, rewritten in place")
    parser.parse_args(argv)
    raise NotImplementedError


if __name__ == "__main__":
    main()
