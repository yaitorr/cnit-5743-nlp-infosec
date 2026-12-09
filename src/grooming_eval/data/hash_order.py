"""One stable, salted order over ids: the rule every sample in this project is drawn with.

The validation carve-out (decision-80) and the shared evaluation subset (decision-77) both rank by
``hash_order``, each with its own salt. SHA-256 gives the same order on every machine and in every
process, which Python's ``hash()`` (salted per process) does not; the salt names the draw, so a
different sample needs a new salt and a new decision.
"""

import hashlib
from collections import Counter
from collections.abc import Iterable


def _rank(salt: str, conversation_id: str) -> int:
    digest = hashlib.sha256(salt.encode("utf-8") + b"\0" + conversation_id.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big")


def hash_order(salt: str, ids: Iterable[str]) -> list[str]:
    """Rank ids by the first 8 bytes (big-endian) of SHA-256 over salt, a NUL byte and the id.

    Both strings are encoded as UTF-8. Ties, which need a 64-bit collision, are broken by the id.
    The result does not depend on the input order. Raises ``ValueError`` on a repeated id, since a
    conversation counted twice would bias the sample.
    """
    ids = list(ids)
    if repeated := sorted(cid for cid, n in Counter(ids).items() if n > 1):
        raise ValueError(f"repeated ids: {repeated[:5]}")
    return sorted(ids, key=lambda cid: (_rank(salt, cid), cid))
