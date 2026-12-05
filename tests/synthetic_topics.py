"""Hand-written neutral sentences for the detector smoke tests (TASK-5 Sentinel, TASK-6 d1).

Two topics that any working encoder separates, so a smoke test can check plumbing without any
real or grooming-like text. Each sentence is unique, because Sentinel keys its scores by text.
"""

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
