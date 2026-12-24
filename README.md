# Touhou 15 for Archipelago

[Polska wersja](README_PL.md)

An unofficial [Archipelago](https://archipelago.gg) world and client for
**Touhou Kanjuden ~ Legacy of Lunatic Kingdom** (Touhou 15).

> **Beta.** Tested in real games: unlocks, starting resources, Stages 1 to 4, reaching Hecatia,
> multiplayer and DeathLink. Clearing Stages 5, 6 and the Extra Stage has only been tested in an emulator.
> Please [report](../../issues) what works and what does not.

## What is randomized

You play **Practice Start**, and **Extra Start** once you find it.

| Items | Checks |
|---|---|
| Characters, stages, Extra Stage | Reach the boss of each stage with each character |
| Starting lives, bombs and power | Clear each stage with each character |
| Extra life, extra bomb, full power (during play) | The same two for the Extra Stage |

That is 48 checks, or 56 with the Extra Stage. The goal is Stage 6, the Extra Stage, or both,
with 1 to 4 characters.

## Setup

You need Windows, [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6.4 or newer,
and your own copy of Touhou 15 **v1.00b**. The game is not included.

1. Download `th15.apworld` and `Touhou15.yaml` from [Releases](../../releases).
2. Double-click `th15.apworld` and restart the Archipelago Launcher.
3. Edit the YAML (at least `name`), put it in the `Players` folder and click **Generate**.
4. Upload the zip from the `output` folder to [archipelago.gg/uploads](https://archipelago.gg/uploads)
   and create a room.
5. Start the game, open **Touhou 15 Client** in the Launcher and connect to the room.

## Client commands

| Command | What it does |
|---|---|
| `/unlocks` | Shows your characters, stages and starting resources |
| `/goal` | Shows your goal and progress |
| `/deathlink on`, `/deathlink off` | Switches DeathLink |
| `/deathlink_amnesty 3` | Sends only every third of your deaths |

## Your save

While connected, the client changes the unlocks held in the game's memory, and puts your own back when it closes.
**Close the client first, then the game.** If you closed the game first: start it again, connect, close the client,
then close the game.

Before changing anything, the client also copies your save to
`%APPDATA%\ShanghaiAlice\th15\scoreth15.dat.ap-<date>.bak`.

## Known limits

- Progress towards your goal is stored on your computer, so finish a room on the same one you started it on.
- Pointdevice Mode and normal games do not send checks.
- Lives, bombs or power received during play may show on screen only after their next change.
- Tools that change the same parts of the game's code are detected, and the client then refuses to start.

## Building

`python build.py` creates `th15.apworld`.

## Credits

- [thprac](https://github.com/touhouworldcup/thprac) (MIT) for documenting many of the memory addresses
- [Nepley](https://github.com/Nepley) for the Touhou 6, 7, 8 and 10 worlds, which inspired the gameplay and the DeathLink options.
  No code was copied from them
- The [Archipelago](https://github.com/ArchipelagoMW/Archipelago) team

Touhou Project belongs to Team Shanghai Alice (ZUN). This is a fan project, not affiliated with or endorsed by them.
The code is under the [MIT License](LICENSE).
