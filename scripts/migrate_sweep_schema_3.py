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
import json
from dataclasses import asdict
from pathlib import Path

from grooming_eval.evaluation import FULL_SPLIT, parse_sweep, write_sweep


def upgrade(document: dict) -> dict:
    """A schema-2 document as schema 3. Raises ``ValueError`` on any other schema."""
    if document.get("schema") != 2:
        raise ValueError(f"only schema 2 is upgraded, not schema {document.get('schema')!r}")
    evaluation = asdict(FULL_SPLIT)
    return document | {
        "schema": 3,
        "evaluation": evaluation,
        "sampling": None,
        "rows": [
            row
            | {
                "evaluation": evaluation,
                "population": {
                    "negatives": row["fp"] + row["tn"],
                    "positives": row["tp"] + row["fn"],
                },
            }
            for row in document["rows"]
        ],
        "curves": [curve | {"evaluation": evaluation} for curve in document["curves"]],
    }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", type=Path, help="a schema-2 sweep file, rewritten in place")
    path = parser.parse_args(argv).path
    document = json.loads(path.read_text(encoding="utf-8"))
    # Parsed (and so checked) in full before write_sweep replaces anything.
    write_sweep(parse_sweep(upgrade(document), source=str(path)), path)


if __name__ == "__main__":
    main()
