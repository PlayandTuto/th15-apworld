import asyncio
import json
import os
import shutil
import time

import Utils
from CommonClient import (ClientCommandProcessor, CommonContext, get_base_parser, gui_enabled,
                          logger, server_loop)
from NetUtils import ClientStatus

from . import data as D
from .memory import Game
from .process import Process, find_pid

CLOSED = ("The game was closed before the client. To get your own unlocks back: start the game, "
          "wait until this client finds it, close the client, then close the game.")
ID_TO_ITEM = {v: k for k, v in D.ITEM_IDS.items()}
GIVES = {D.FILL_LIFE: "life", D.FILL_BOMB: "bomb", D.FILL_POWER: "power"}


class Commands(ClientCommandProcessor):
    def _cmd_unlocks(self):
        """Show what you can currently use in Touhou 15."""
        ctx = self.ctx
        if not ctx.slot_data:
            self.output("Not connected.")
            return
        lives, bombs, power = ctx.start_values()
        self.output("Characters: " + ", ".join(D.CHARACTERS[c] for c in ctx.characters()))
        extra = "" if not ctx.slot_data.get("extra_stage") else \
            " + Extra" if ctx.count(D.EXTRA_ITEM) else " (Extra locked)"
        self.output(f"Stages: 1-{ctx.max_stage()}{extra} | Lives {lives} | Bombs {bombs} | Power {power / 100:.2f}")


    def _cmd_goal(self):
        """Show your goal and how close you are."""
        ctx = self.ctx
        if not ctx.slot_data:
            self.output("Not connected.")
            return
        need = ctx.slot_data["goal_characters"]
        diff = ("Easy", "Normal", "Hard", "Lunatic")[ctx.slot_data["difficulty"]]
        if ctx.slot_data.get("higher_difficulties"):
            diff += " or higher"
        for s in ctx.goal_stages():
            how = "Extra Start" if s == D.EXTRA else f"Practice Start on {diff}"
            beaten = ctx.beaten(s)
            self.output(f"Goal: clear {D.stage_name(s)} in {how} with {need} character(s). "
                        f"Done: {len(beaten)}/{need}" + (f" ({', '.join(beaten)})" if beaten else ""))


    def _cmd_deathlink(self, active=""):
        """Turn DeathLink on or off: /deathlink on, /deathlink off. Alone, it shows the state."""
        ctx = self.ctx
        if not ctx.slot_data:
            self.output("Not connected.")
            return
        on = {"on": True, "true": True, "off": False, "false": False}.get(active.lower())
        if on is None:
            self.output("DeathLink is " + ("ON" if "DeathLink" in ctx.tags else "OFF")
                        + ". Use /deathlink on or /deathlink off.")
            return
        ctx.saved[ctx.link_key()] = on
        ctx.save()
        Utils.async_start(ctx.update_death_link(on), name="DeathLink")
        self.output("DeathLink is now " + ("ON." if on else "OFF."))


    def _cmd_deathlink_amnesty(self, value=""):
        """Send only every Nth of your deaths (0-10; 0 or 1 sends all). Alone, it shows the state."""
        ctx = self.ctx
        if not ctx.slot_data:
            self.output("Not connected.")
            return
        if value:
            if not value.isdecimal() or int(value) > 10:
                self.output("Use a number from 0 to 10.")
                return
            ctx.saved[ctx.amnesty_key()] = int(value)
            ctx.save()
            ctx.forgiven = 0
        n = ctx.amnesty()
        self.output("Every death is sent." if n < 2 else
                    f"Only every {n}. death is sent. Deaths counted so far: {ctx.forgiven}/{n}.")


class Context(CommonContext):
    game = D.GAME
    items_handling = 0b111
    command_processor = Commands

    def __init__(self, server, password):
        super().__init__(server, password)
        self.slot_data = {}
        self.link = None       # Game while attached
        self.hold = False      # stage already cleared: keep fillers for the next run
        self.must_die = False  # a DeathLink is waiting to hit
        self.linked_death = False  # the next death came from DeathLink, do not send it back
        self.last_deaths = None
        self.forgiven = 0      # own deaths since the last one that was sent
        self.snap = None       # original Practice flags of this player
        self.store = Utils.user_path("th15_client.json")
        try:
            with open(self.store, encoding="utf-8") as f:
                self.saved = json.load(f)
        except (OSError, ValueError):
            self.saved = {}

    async def server_auth(self, password_requested=False):
        if password_requested and not self.password:
            await super().server_auth(password_requested)
        await self.get_username()
        await self.send_connect()

    def on_package(self, cmd, args):
        if cmd == "Connected":
            self.slot_data = args["slot_data"]
            on = self.saved.get(self.link_key(), bool(self.slot_data.get("death_link", 0)))
            Utils.async_start(self.update_death_link(on), name="DeathLink")
            logger.info("DeathLink is " + ("ON" if on else "OFF") + ". Use /deathlink on or /deathlink off to change it.")

    def on_deathlink(self, data):
        super().on_deathlink(data)
        self.must_die = True

    def make_gui(self):
        ui = super().make_gui()
        ui.base_title = "Archipelago Touhou 15 Client"
        return ui

    # --- received items ---
    def count(self, name):
        return sum(i.item == D.ITEM_IDS[name] for i in self.items_received)

    def characters(self):
        return [c for c, n in enumerate(D.CHARACTERS) if self.count(n)]

    def max_stage(self):
        return min(6, self.slot_data["starting_stages"] + self.count(D.STAGE_ITEM))

    def start_values(self):
        return (min(8, self.slot_data["starting_lives"] + self.count(D.LIFE_ITEM)),
                min(8, D.BASE_BOMBS + self.count(D.BOMB_ITEM)),
                min(400, 100 + 100 * self.count(D.POWER_ITEM)))

    def goal_stages(self):
        return {1: [D.EXTRA], 2: [6, D.EXTRA]}.get(self.slot_data.get("goal", 0), [6])

    def difficulties(self):
        d = self.slot_data["difficulty"]
        return range(d, 4) if self.slot_data.get("higher_difficulties") else [d]

    def extra_characters(self):
        return self.characters() if self.count(D.EXTRA_ITEM) else []

    def beaten(self, stage):
        # Only clears seen in the game. The server also marks locations as checked when
        # another player collects their items or an admin sends them, and that is not a win.
        done = self.saved.get(self.cleared_key(), [])
        return [n for c, n in enumerate(D.CHARACTERS) if D.LOCATION_IDS[D.clear_name(c, stage)] in done]

    # --- small state file ---
    def save(self):
        tmp = self.store + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.saved, f)
        os.replace(tmp, self.store)

    def link_key(self):
        return f"deathlink/{self.server_seed_name}/{self.team}/{self.slot}"

    def amnesty_key(self):
        return f"amnesty/{self.server_seed_name}/{self.team}/{self.slot}"

    def amnesty(self):
        return self.saved.get(self.amnesty_key(), self.slot_data.get("death_link_amnesty", 0))

    def cleared_key(self):
        return f"cleared/{self.server_seed_name}/{self.team}/{self.slot}"

    def record_clears(self, cleared):
        done = self.saved.setdefault(self.cleared_key(), [])
        new = [i for i in (D.LOCATION_IDS[D.clear_name(c, s)] for c, s in cleared) if i not in done]
        if new:
            done += new
            self.save()

    def used_key(self):
        return f"used/{self.server_seed_name}/{self.team}/{self.slot}"

    # --- attaching ---
    def attach(self):
        pid = find_pid()
        if pid is None:
            return False
        proc = Process(pid)
        g = Game(proc)
        try:
            if not g.is_supported():
                raise RuntimeError("This th15.exe is not v1.00b, so it is not supported.")
            if not g.score_ready():
                proc.close()
                return False
            if not g.patches_known():
                raise RuntimeError("Another tool has changed the game code. Close it (e.g. thprac) "
                                   "and restart the game.")
            # A leftover snapshot means the last session ended without restoring.
            if "snapshot" not in self.saved:
                self.backup_score()
                self.saved["snapshot"] = g.snapshot()
                self.saved.pop("extra", None)
            if self.slot_data.get("extra_stage") and "extra" not in self.saved:
                self.saved["extra"] = g.extra_snapshot()
            self.save()
        except BaseException:
            proc.close()
            raise
        self.snap = self.saved["snapshot"]
        g.clear_flags()
        self.link = g
        return True

    def backup_score(self):
        src = os.path.join(os.environ.get("APPDATA", ""), "ShanghaiAlice", "th15", "scoreth15.dat")
        if not os.path.isfile(src):
            raise RuntimeError(f"Could not find your save to back it up: {src}")
        dst = f"{src}.ap-{time.strftime('%Y%m%d-%H%M%S')}.bak"
        shutil.copy2(src, dst)
        logger.info(f"Save backed up to {dst}")

    def detach(self, restore=True):
        g, self.link = self.link, None
        if g is None:
            return
        try:
            if restore:
                g.restore_code()
                if g.restore_table(self.snap):
                    if "extra" in self.saved:
                        g.restore_extra(self.saved.pop("extra"))
                    del self.saved["snapshot"]
                    self.save()
                    logger.info("Touhou 15 restored to your own unlocks. You can close the game now.")
                    return
            logger.warning(CLOSED)
        except OSError:
            logger.warning(CLOSED)
        finally:
            g.p.close()

    # --- one step of the loop ---
    async def step(self):
        g = self.link
        if not g.score_ready():  # the game is loading or closing
            return
        practice = {(c, d, s) for c in self.characters() for d in self.difficulties()
                    for s in range(1, self.max_stage() + 1)}
        extra = self.extra_characters() if self.slot_data.get("extra_stage") else []
        allowed = practice | {(c, D.EXTRA_DIFFICULTY, D.EXTRA) for c in extra}
        g.set_start(*self.start_values())
        run = g.poll()
        cleared = g.sync_table(practice)
        if self.slot_data.get("extra_stage"):
            cleared += [(c, D.EXTRA) for c in g.sync_extra(extra)]
        self.record_clears(cleared)
        found = [name(c, s) for c, s in cleared for name in (D.reach_name, D.clear_name)]
        if found:
            self.hold = True
        elif run is None or g.before_boss():
            self.hold = False
        if run in allowed:
            if g.boss_fight():
                found.append(D.reach_name(run[0], run[2]))
            if g.playing() and not self.hold:
                self.give_fillers(g)
        await self.death_link_step(g, run)
        new = {D.LOCATION_IDS[n] for n in found} - self.locations_checked
        if new:
            self.locations_checked |= new
            await self.check_locations(new)
        need = self.slot_data["goal_characters"]
        if all(len(self.beaten(s)) >= need for s in self.goal_stages()) and not self.finished_game:
            self.finished_game = True
            await self.send_msgs([{"cmd": "StatusUpdate", "status": ClientStatus.CLIENT_GOAL}])

    async def death_link_step(self, g, run):
        if run is None:  # menu: nobody to kill, forget it
            self.must_die = self.linked_death = False
            self.last_deaths = None
            return
        deaths = g.deaths()
        died = self.last_deaths is not None and deaths > self.last_deaths
        if self.last_deaths is not None and deaths < self.last_deaths:
            self.linked_death = False  # the stage was restarted
        self.last_deaths = deaths
        if died:
            if self.linked_death:
                self.linked_death = False
            elif "DeathLink" in self.tags:
                self.must_die = False  # both died at once
                self.forgiven += 1
                if self.forgiven < self.amnesty():
                    logger.info(f"DeathLink: {self.forgiven}/{self.amnesty()}, not sent yet.")
                    return
                self.forgiven = 0
                where = f"by {D.BOSSES[run[2] - 1]}" if g.boss_fight() else f"on {D.stage_name(run[2])}"
                await self.send_death(f"{self.player_names[self.slot]} was shot down {where} (Touhou 15)")
        if self.must_die and self.hold:
            self.must_die = False
        elif self.must_die and not self.linked_death and g.playing() and g.kill():
            self.must_die, self.linked_death = False, True

    def give_fillers(self, g):
        queue = [n for n in (ID_TO_ITEM.get(i.item) for i in self.items_received) if n in GIVES]
        key = self.used_key()
        used = self.saved.get(key, 0)
        if used < len(queue):  # one per step
            g.give(GIVES[queue[used]])
            self.saved[key] = used + 1
            self.save()
            logger.info(f"Received in game: {queue[used]}")


async def watcher(ctx):
    waiting, last_error = False, None
    try:
        while not ctx.exit_event.is_set():
            ready = ctx.server and ctx.slot and ctx.slot_data
            try:
                if not ready:
                    ctx.detach()
                elif ctx.link is None:
                    if ctx.attach():
                        logger.info("Touhou 15 found. Play in Practice Start"
                                    + (" and Extra Start." if ctx.slot_data.get("extra_stage") else "."))
                        waiting, last_error = False, None
                    elif not waiting:
                        logger.info("Waiting for Touhou 15 (th15.exe)...")
                        waiting = True
                else:
                    await ctx.step()
            except (OSError, RuntimeError) as e:
                if ctx.link is not None:  # detach tells the player what to do
                    ctx.detach(restore=find_pid() is not None)
                elif str(e) != last_error:
                    last_error = str(e)
                    logger.error(f"Touhou 15: {e}" + (
                        " (run the client as administrator if the game is)"
                        if isinstance(e, PermissionError) else ""))
            await asyncio.sleep(0.1 if ctx.link else 1)
    finally:
        ctx.detach()


def launch(*args):
    async def main():
        parsed = get_base_parser(description="Touhou 15 Client").parse_args(args)
        ctx = Context(parsed.connect, parsed.password)
        ctx.server_task = asyncio.create_task(server_loop(ctx), name="ServerLoop")
        if gui_enabled:
            ctx.run_gui()
        ctx.run_cli()
        task = asyncio.create_task(watcher(ctx), name="Touhou15Watcher")
        await ctx.exit_event.wait()
        await task
        await ctx.shutdown()

    Utils.init_logging("Touhou15Client", exception_logger="Client")
    if os.name != "nt":
        logger.warning("The Touhou 15 client only works on Windows.")
    import colorama
    colorama.just_fix_windows_console()
    asyncio.run(main())
    colorama.deinit()
