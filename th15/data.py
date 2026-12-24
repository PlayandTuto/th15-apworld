"""Shared names, ids and numbers. No Archipelago imports, so it can be tested alone."""
GAME = "Touhou Kanjuden ~ Legacy of Lunatic Kingdom"
BASE_ID = 1500000

CHARACTERS = ["Reimu", "Marisa", "Sanae", "Reisen"]  # order used by the game
BOSSES = ["Seiran", "Ringo", "Doremy", "Sagume", "Clownpiece", "Junko", "Hecatia"]
STAGES = range(1, 7)
EXTRA = 7           # stage number used by the game
EXTRA_DIFFICULTY = 4

STAGE_ITEM = "Progressive Stage"
EXTRA_ITEM = "Extra Stage"
LIFE_ITEM = "+1 Starting Life"
BOMB_ITEM = "+1 Starting Bomb"
POWER_ITEM = "+1.00 Starting Power"
FILL_LIFE, FILL_BOMB, FILL_POWER = "Extra Life", "Extra Bomb", "Full Power"
FILLERS = [FILL_LIFE, FILL_BOMB, FILL_POWER]

BASE_BOMBS = 1
LIFE_COUNT, BOMB_COUNT, POWER_COUNT = 6, 4, 3

ITEM_IDS = {n: BASE_ID + i for i, n in enumerate(
    CHARACTERS + [STAGE_ITEM, LIFE_ITEM, BOMB_ITEM, POWER_ITEM] + FILLERS + [EXTRA_ITEM], 1)}


def stage_name(s):
    return "Extra" if s == EXTRA else f"Stage {s}"


def reach_name(c, s):
    return f"{CHARACTERS[c]} - {stage_name(s)} - Reach {BOSSES[s - 1]}"


def clear_name(c, s):
    return f"{CHARACTERS[c]} - {stage_name(s)} - Clear"


LOCATION_IDS = {}
for _c in range(4):
    for _s in (*STAGES, EXTRA):
        LOCATION_IDS[reach_name(_c, _s)] = BASE_ID + 1000 + _c * 100 + _s * 2
        LOCATION_IDS[clear_name(_c, _s)] = BASE_ID + 1001 + _c * 100 + _s * 2
