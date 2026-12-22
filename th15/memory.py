"""Access to th15.exe v1.00b. The exe has no ASLR, so addresses are absolute.

`Game` needs only an object with read(addr, size) and write(addr, bytes).
Most globals were first documented by thprac (MIT, github.com/touhouworldcup/thprac).
"""
import struct

BASE = 0x400000
TIMESTAMP = 1444028071

STAGE, CHAPTER, CHARACTER, DIFFICULTY = 0x4E73F0, 0x4E73F8, 0x4E7404, 0x4E7410
POWER, POWER_MAX, LIVES, BOMBS = 0x4E7440, 0x4E7444, 0x4E7450, 0x4E745C
FLAGS = 0x4E7794
DEATHS = 0x4E742C
P_GUI, P_PLAYER = 0x4E9A8C, 0x4E9BB8
PLAYER_STATE, PLAYER_SAFE_TIME = 0x16220, 0x16284
ALIVE, HIT = 1, 4
P_ENEMIES, P_GAME, P_SCORE = 0x4E9A80, 0x4E9A94, 0x4E9BC8

TABLE, PER_CHAR = 0xA320, 0xA4A0
BLOCK = (3 * 8 + 6 + 1) * 8
# The boss fight starts at chapter 43 (an engine constant); its spell cards use 60 and up,
# but every boss opens with a non-spell, so this range is enough and avoids midbosses.
BOSS_CHAPTER, BOSS_CHAPTER_END = 43, 60

# Counters per character and mode (Pointdevice, Legacy), one per difficulty
CLEARS, NO_CONTINUE_CLEARS, PER_MODE = 0x5168, 0x5184, 0x5188

# address: (original bytes, function making the patched bytes)
PATCHES = {
    # ignore the "hold a number key to pick lives" shortcut of Practice Start
    0x43C2C0: ("750c", lambda r: b"\x90\x90"),
    # Practice Start lives (originally 9)
    0x43C2C2: ("c70550744e0009000000", lambda r: b"\xc7\x05\x50\x74\x4e\x00" + struct.pack("<I", r[0])),
    # the same for a normal game and Extra (originally 2 lives, 400 power in Extra)
    0x43C2AD: ("c70550744e0002000000", lambda r: b"\xc7\x05\x50\x74\x4e\x00" + struct.pack("<I", r[0])),
    0x43C34C: ("8d0c8500000000", lambda r: b"\xb9" + struct.pack("<I", r[2]) + b"\x90\x90"),
    # bombs at the start of a run (originally 3)
    0x43E6EE: ("c7466c03000000", lambda r: b"\xc7\x46\x6c" + struct.pack("<I", r[1])),
    # bombs after losing a life, and the number passed to the HUD (originally 3)
    0x454D6F: ("c7055c744e0003000000", lambda r: b"\xc7\x05\x5c\x74\x4e\x00" + struct.pack("<I", r[1])),
    0x454D83: ("6a03", lambda r: b"\x6a" + bytes([r[1]])),
    # starting power: stage 1, then stages 2-6 (originally 100 and 400)
    0x43C320: ("a148744e00", lambda r: b"\xb8" + struct.pack("<I", r[2])),
    0x43C36B: ("8d048d00000000", lambda r: b"\xb8" + struct.pack("<I", r[2]) + b"\x90\x90"),
}


class Game:
    def __init__(self, proc):
        self.p = proc
        self.session = None  # (character, difficulty, stage) of the last counted run
        self.extra_seen = None  # Extra clear counters at the last look

    def i32(self, a):
        return struct.unpack("<i", self.p.read(a, 4))[0]

    def u32(self, a):
        return struct.unpack("<I", self.p.read(a, 4))[0]

    def put(self, a, v):
        self.p.write(a, struct.pack("<i", v))

    def is_supported(self):
        return self.u32(BASE + self.u32(BASE + 0x3C) + 8) == TIMESTAMP

    # --- starting resources -------------------------------------------------
    def patches_known(self):
        """True if every spot holds the original code or our own patch."""
        for a, (orig, make) in PATCHES.items():
            now, o = self.p.read(a, len(orig) // 2), bytes.fromhex(orig)
            if now == o:
                continue
            sample = make((0, 0, 0))
            # numbers differ between patches, so compare only the opcode
            if now[0] != sample[0]:
                return False
        return True

    def set_start(self, lives, bombs, power):
        for a, (_, make) in PATCHES.items():
            new = make((lives, bombs, power))
            if self.p.read(a, len(new)) != new:
                self.p.write(a, new)

    def restore_code(self):
        for a, (orig, _) in PATCHES.items():
            self.p.write(a, bytes.fromhex(orig))

    # --- practice table: +4 = cleared, +5 = unlocked ------------------------
    def score_ready(self):
        return self.u32(P_SCORE) != 0

    @staticmethod
    def _off(d, s):
        return (d * 8 + s) * 8 + 4

    def snapshot(self):
        """Original flags as 4 characters x 4 difficulties x 6 stages, two digits each."""
        base, out = self.u32(P_SCORE), []
        for c in range(4):
            b = self.p.read(base + TABLE + c * PER_CHAR, BLOCK)
            out.append("".join(f"{b[self._off(d, s)] & 1}{b[self._off(d, s) + 1] & 1}"
                               for d in range(4) for s in range(1, 7)))
        return out

    def restore_table(self, snap):
        base = self.u32(P_SCORE)
        if not base:
            return False
        for c in range(4):
            for i in range(24):
                a = base + TABLE + c * PER_CHAR + self._off(i // 6, i % 6 + 1)
                self.p.write(a, bytes(int(x) for x in snap[c][i * 2:i * 2 + 2]))
        return True

    def clear_flags(self):
        self.restore_table(["00" * 24] * 4)

    def sync_table(self, allowed):
        """Unlock exactly `allowed` {(c, d, s)}; return practice clears seen since last time."""
        base, cleared = self.u32(P_SCORE), []
        if not base:
            return cleared
        for c in range(4):
            start = base + TABLE + c * PER_CHAR
            b = self.p.read(start, BLOCK)
            for d in range(4):
                for s in range(1, 7):
                    o, want = self._off(d, s), (c, d, s) in allowed
                    if b[o]:
                        if want and self.session == (c, d, s):
                            cleared.append((c, s))
                        self.p.write(start + o, b"\0")
                    if bool(b[o + 1]) != want:
                        self.p.write(start + o + 1, bytes([want]))
        return cleared

    # --- Extra Stage: open for a character with any no-continue clear --------
    def _counter(self, first, c, mode, d):
        return self.u32(P_SCORE) + first + c * PER_CHAR + mode * PER_MODE + d * 4

    def extra_snapshot(self):
        return [[self.i32(self._counter(NO_CONTINUE_CLEARS, c, m, d))
                 for m in range(2) for d in range(4)] for c in range(4)]

    def restore_extra(self, snap):
        for c in range(4):
            for i, v in enumerate(snap[c]):
                self.put(self._counter(NO_CONTINUE_CLEARS, c, i // 4, i % 4), v)

    def sync_extra(self, characters):
        """Open Extra exactly for `characters`; return characters that have just cleared it."""
        for c in range(4):
            values = [self.i32(self._counter(NO_CONTINUE_CLEARS, c, i // 4, i % 4)) for i in range(8)]
            if any(values) != (c in characters):
                for i in range(8):
                    self.put(self._counter(NO_CONTINUE_CLEARS, c, i // 4, i % 4),
                             int(c in characters and i == 0))
        now = [sum(self.i32(self._counter(CLEARS, c, m, 4)) for m in range(2)) for c in range(4)]
        old, self.extra_seen = self.extra_seen or now, now
        return [c for c in characters if now[c] > old[c] and self.session == (c, 4, 7)]

    # --- running game -------------------------------------------------------
    def poll(self):
        """Current Practice or Extra run as (character, difficulty, stage), or None."""
        game, kind = self.u32(P_GAME), (self.u32(FLAGS) >> 4) & 3
        if not game or self.i32(game + 0xB4):
            return None  # menu or a replay
        run = (self.i32(CHARACTER), self.i32(DIFFICULTY), self.i32(STAGE))
        if kind != 1 and not (kind == 0 and run[1:] == (4, 7)):
            return None  # normal game
        self.session = run
        return run

    def playing(self):
        """Set by the engine once the stage is running; safe moment to give resources."""
        return bool(self.u32(FLAGS) & 4)

    def boss_fight(self):
        enemies = self.u32(P_ENEMIES)
        return bool(enemies) and any(self.p.read(enemies + 0x48, 16)) \
            and BOSS_CHAPTER <= self.i32(CHAPTER) < BOSS_CHAPTER_END

    def deaths(self):
        return self.i32(DEATHS)

    def kill(self):
        """Put the player in the engine's own "hit" state; it then takes the life itself.

        False if the player cannot be hit right now (respawning, invincible, dialogue)."""
        player, gui = self.u32(P_PLAYER), self.u32(P_GUI)
        if not player or not gui or self.u32(gui + 0x1B8) \
                or self.i32(player + PLAYER_STATE) != ALIVE \
                or self.i32(player + PLAYER_SAFE_TIME) > 0:
            return False
        self.put(player + PLAYER_STATE, HIT)
        return True

    def before_boss(self):
        return self.i32(CHAPTER) < BOSS_CHAPTER

    def give(self, what):
        if what == "life":
            self.put(LIVES, min(8, self.i32(LIVES) + 1))
        elif what == "bomb":
            self.put(BOMBS, min(8, self.i32(BOMBS) + 1))
        else:
            self.put(POWER, self.i32(POWER_MAX))
