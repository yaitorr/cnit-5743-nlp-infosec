"""Hand-written neutral sentences for detector checks (TASK-5, TASK-6 and TASK-7).

Two topics that any working encoder separates, so a check can exercise plumbing without any real or
grooming-like text. Each sentence is unique, because Sentinel keys its scores by text.

The sentences live in the package, not in ``tests/``, so that tests, scripts and the Spike B
comparison in the other environment all import the identical code and therefore the identical texts.
"""

import random

COOKING = [
    "Simmer the onions until they turn golden brown.",
    "Whisk the eggs with a pinch of salt before baking.",
    "Add two cloves of garlic to the hot olive oil.",
    "Knead the dough for ten minutes and let it rise.",
    "Season the roasted chicken with rosemary and thyme.",
    "Stir the tomato sauce slowly over low heat.",
    "Slice the carrots thinly and fry them in butter.",
    "Preheat the oven and grease the baking tray.",
    "Fold the flour gently into the whipped cream.",
    "Boil the pasta until it is tender but firm.",
    "Marinate the fish in lemon juice and fresh herbs.",
    "Sprinkle grated cheese over the warm casserole.",
]
WEATHER = [
    "Heavy rain is expected across the valley tonight.",
    "A cold front will bring snow to the northern hills.",
    "Strong winds and thunderstorms are forecast for Friday.",
    "Morning fog should clear by noon with sunny skies.",
    "Temperatures will drop below freezing after sunset.",
    "A warm breeze and clear skies cover the coast today.",
    "Scattered showers will move east throughout the evening.",
    "The humidity stays high with a chance of lightning.",
    "Clouds thicken overnight and light drizzle begins at dawn.",
    "A heat wave pushes daytime highs above thirty degrees.",
    "Gusty winds may knock down branches on Saturday.",
    "Frost covers the fields before the sun comes up.",
]

# The longest generated text has this many sentences. Measured with the MiniLM tokenizer, that stays
# under the encoder's 256-token limit for the default seed, so nothing is truncated (24 sentences
# reached 268 tokens).
MAX_SENTENCES = 20


INDEX_SIZE = 8
"""How many sentences of each topic the detector tests put in an index; the rest are held out."""
INDEX_COOKING, HELD_OUT_COOKING = COOKING[:INDEX_SIZE], COOKING[INDEX_SIZE:]
INDEX_WEATHER, HELD_OUT_WEATHER = WEATHER[:INDEX_SIZE], WEATHER[INDEX_SIZE:]


def make_texts(n: int, seed: int = 0) -> list[str]:
    """``n`` unique, neutral texts of every length from one sentence to ``MAX_SENTENCES``.

    Built only from ``COOKING`` and ``WEATHER``. The lengths are spread evenly, so the set holds
    both very short and near-limit texts: a batch pads every text to its longest member, and that
    padding is where batch-size differences in an encoder's output come from. Each text mixes the
    two topics in its own random proportion, so scores against a cooking-vs-weather index spread
    across the range instead of all piling up at one end.

    The result depends only on ``n`` and ``seed`` (Python's ``random.Random``, fixed to Python 3.12
    here), so two environments given the same arguments get the same texts in the same order.
    Raises ``ValueError`` if ``n`` is below 1, and ``RuntimeError`` if ``n`` is so large that the
    short lengths cannot supply that many distinct texts.
    """
    if n < 1:
        raise ValueError(f"n must be at least 1, got {n}")
    rng = random.Random(seed)
    texts: list[str] = []
    seen: set[str] = set()
    for i in range(n):
        sentences = 1 + round(i * (MAX_SENTENCES - 1) / max(n - 1, 1))
        for _ in range(1000):
            share_cooking = rng.random()
            text = " ".join(
                rng.choice(COOKING if rng.random() < share_cooking else WEATHER)
                for _ in range(sentences)
            )
            if text not in seen:
                break
        else:
            raise RuntimeError(f"cannot make {n} distinct texts of {sentences} sentences")
        seen.add(text)
        texts.append(text)
    rng.shuffle(texts)
    return texts
