from BaseClasses import Item, ItemClassification as IC, Location, Region, Tutorial
from worlds.AutoWorld import WebWorld, World
from worlds.LauncherComponents import Component, Type, components, launch

from . import data as D
from .options import Touhou15Options


def launch_client(*args):
    from .client import launch as run
    launch(run, name="Touhou 15 Client", args=args)


components.append(Component("Touhou 15 Client", func=launch_client, component_type=Type.CLIENT,
                            game_name=D.GAME, supports_uri=True))

WINS = {6: "Junko Defeated", D.EXTRA: "Hecatia Defeated"}


class Touhou15Item(Item):
    game = D.GAME


class Touhou15Location(Location):
    game = D.GAME


class Touhou15Web(WebWorld):
    tutorials = [Tutorial("Setup Guide", "How to play Touhou 15 in Archipelago.", "English",
                          "setup_en.md", "setup/en", ["PlayandTuto"])]


class Touhou15World(World):
    """Touhou Kanjuden ~ Legacy of Lunatic Kingdom, a bullet hell shooter by Team Shanghai Alice."""
    game = D.GAME
    web = Touhou15Web()
    options_dataclass = Touhou15Options
    options: Touhou15Options
    item_name_to_id = D.ITEM_IDS
    location_name_to_id = D.LOCATION_IDS
    item_name_groups = {"Characters": set(D.CHARACTERS)}

    def generate_early(self):
        if self.options.goal != "junko":
            self.options.extra_stage.value = 1

    def create_item(self, name):
        if name in D.FILLERS:
            kind = IC.filler
        elif name == D.POWER_ITEM:
            kind = IC.useful
        else:
            kind = IC.progression
        return Touhou15Item(name, kind, D.ITEM_IDS[name], self.player)

    def get_filler_item_name(self):
        return self.random.choice(D.FILLERS)

    def create_regions(self):
        menu = Region("Menu", self.player, self.multiworld)
        self.multiworld.regions.append(menu)
        for c, char in enumerate(D.CHARACTERS):
            for s in (*D.STAGES, D.EXTRA) if self.options.extra_stage else D.STAGES:
                region = Region(f"{char} {D.stage_name(s)}", self.player, self.multiworld)
                region.add_locations({n: D.LOCATION_IDS[n] for n in
                                      (D.reach_name(c, s), D.clear_name(c, s))}, Touhou15Location)
                if s in WINS:
                    event = Touhou15Location(self.player, f"{char} - {WINS[s]}", None, region)
                    event.place_locked_item(Touhou15Item(WINS[s], IC.progression, None, self.player))
                    region.locations.append(event)
                self.multiworld.regions.append(region)
                menu.connect(region, rule=self.stage_rule(char, s))

    def stage_rule(self, char, s):
        extra = s == D.EXTRA
        stages = 0 if extra else max(0, s - self.options.starting_stages.value)
        # later stages expect some resources; kept loose so that solo games can always be filled
        lives = max(0, s - 2 - self.options.starting_lives.value)
        bombs = int(s >= 5)
        need = {char: 1, D.STAGE_ITEM: stages, D.LIFE_ITEM: lives, D.BOMB_ITEM: bombs,
                D.EXTRA_ITEM: int(extra)}
        need = {k: v for k, v in need.items() if v}
        return lambda state: state.has_all_counts(need, self.player)

    def create_items(self):
        start = D.CHARACTERS[self.options.starting_character.value]
        self.multiworld.push_precollected(self.create_item(start))
        names = [c for c in D.CHARACTERS if c != start]
        # the first two stages have only four checks, so make sure one of them opens more
        self.multiworld.local_early_items[self.player][D.STAGE_ITEM] = 1
        names += [D.STAGE_ITEM] * (6 - self.options.starting_stages.value)
        names += [D.LIFE_ITEM] * min(D.LIFE_COUNT, 8 - self.options.starting_lives.value)
        names += [D.BOMB_ITEM] * D.BOMB_COUNT + [D.POWER_ITEM] * D.POWER_COUNT
        names += [D.EXTRA_ITEM] * self.options.extra_stage.value
        names += [self.get_filler_item_name() for _ in
                  range(len(self.multiworld.get_unfilled_locations(self.player)) - len(names))]
        self.multiworld.itempool += [self.create_item(n) for n in names]

    def set_rules(self):
        goal = self.options.goal_characters.value
        stages = {"junko": (6,), "hecatia": (D.EXTRA,)}.get(self.options.goal.current_key, (6, D.EXTRA))
        need = {WINS[s]: goal for s in stages}
        self.multiworld.completion_condition[self.player] = \
            lambda state: state.has_all_counts(need, self.player)

    def fill_slot_data(self):
        return self.options.as_dict("difficulty", "starting_stages", "starting_lives", "goal_characters",
                                    "death_link", "death_link_amnesty", "higher_difficulties", "extra_stage", "goal")
