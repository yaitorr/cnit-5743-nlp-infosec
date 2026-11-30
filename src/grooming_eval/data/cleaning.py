"""Text cleaning shared by every loader, so Sentinel and d1 read identical text.

Deliberately minimal: undo escaping and normalise whitespace. Case and punctuation are left
alone because both detectors are sensitive to them and changing them is a modelling choice,
not hygiene. Loaders take the cleaner as a parameter, so the policy can be swapped (or turned
off with ``lambda text: text``) without touching loader code.
"""

import html
import re
from collections.abc import Callable
from html.entities import html5

type Cleaner = Callable[[str], str]

_WHITESPACE = re.compile(r"\s+")
_ENTITY = re.compile(r"&(?:#[0-9]+|#[xX][0-9a-fA-F]+|[A-Za-z][A-Za-z0-9]*);")


def _decode(match: re.Match[str]) -> str:
    """Decode one ``;``-terminated entity, leaving unknown names exactly as written.

    ``html.unescape`` is not safe to apply to arbitrary text: it decodes legacy names without
    a semicolon (``&not``, ``&para``) and, for an unknown name that ends in ``;``, the longest
    known prefix (``&notit;`` becomes ``¬it;``). Both rewrite ordinary text. Named entities are
    therefore decoded only when the whole name is a real one. Measured on PAN-2012, the plain
    ``html.unescape`` damaged about 0.01% of messages.
    """
    entity = match.group()
    if entity[1] == "#" or entity[1:] in html5:  # html5 keys end in ";" but lack the "&"
        return html.unescape(entity)
    return entity


def clean_text(text: str) -> str:
    """Decode leftover HTML entities, collapse whitespace runs to one space, and strip.

    The XML parser already decodes one level of entities; this decodes one more, because
    PAN-2012 text was escaped twice in the source (about 7% of messages are affected).
    ``\\s`` also matches the non-breaking space that ``&nbsp;`` decodes to.
    """
    return _WHITESPACE.sub(" ", _ENTITY.sub(_decode, text)).strip()
