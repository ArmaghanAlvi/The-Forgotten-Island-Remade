"""End-to-end smoke tests for the terminal UI (T8).

main.py runs in a pseudo-terminal (the standard-library pty module) sized 160x45,
with FI_SEED set and FI_TEST_FAST=1, so every wait is 0. The keystrokes come from
playing the same seed first on ScriptedUI with a simple route policy: every call
that waits for the player there (menu, choose, combat_choose, notice, rest,
hunt_result, wait_continue) becomes one key for the real game (a digit or Enter).

Before each key the test waits until the game is idle (no output for a moment;
idle screens send nothing) and the expected text is on its emulated screen.

Each run must exit with code 0, print no "Traceback" and leave the terminal restored.

T11: the keystrokes are regenerated from the new rules on every run (plan() plays the
seed on ScriptedUI first). FI_TEST_FAST=1 keeps TerminalUI's live clock off, so game
time only moves with the story, exactly as on ScriptedUI, and the run stays
deterministic. The seeds are chosen so the routes stay Sane (no sanity misses).
"""

from __future__ import annotations

import codecs
import fcntl
import os
import pty
import re
import select
import signal
import struct
import subprocess
import sys
import termios
import time
import unittest
from pathlib import Path

from game import flow, mechanics
from game.state import GameState
from ui.plain import ScriptedUI

GAME_DIR = Path(__file__).resolve().parent.parent
COLS, ROWS = 160, 45
QUIET = 0.15             # seconds without output that count as "waiting for input"
STEP_TIMEOUT = 30.0      # seconds to reach the next input
ENTER, EXIT_ALT = b"\x1b[?1049h", b"\x1b[?1049l"


# ---------------------------------------------------------------------------------------
# A tiny screen emulator: just what ui.term sends (CUP, CUF, ED, SGR, private modes)
# ---------------------------------------------------------------------------------------
class Screen:
    def __init__(self, cols: int, rows: int) -> None:
        self.cols, self.rows = cols, rows
        self.cells = [[" "] * cols for _ in range(rows)]
        self.x = self.y = 0
        self.italic_seen = False
        self._dec = codecs.getincrementaldecoder("utf-8")(errors="replace")
        self._pending = ""

    def feed(self, data: bytes) -> None:
        s = self._pending + self._dec.decode(data)
        self._pending = ""
        i, n = 0, len(s)
        while i < n:
            c = s[i]
            if c == "\x1b":
                m = re.compile(r"\x1b\[([?0-9;]*)([@-~])").match(s, i)
                if m is None:
                    if n - i < 32:          # sequence split across reads
                        self._pending = s[i:]
                        return
                    i += 1
                    continue
                self._csi(m.group(1), m.group(2))
                i = m.end()
                continue
            if c >= " ":
                if 0 <= self.y < self.rows and 0 <= self.x < self.cols:
                    self.cells[self.y][self.x] = c
                self.x += 1
            elif c == "\r":
                self.x = 0
            elif c == "\n":
                if self.y >= self.rows - 1:      # scroll (the print-based title screen)
                    del self.cells[0]
                    self.cells.append([" "] * self.cols)
                else:
                    self.y += 1
            i += 1

    def _csi(self, params: str, final: str) -> None:
        if params.startswith("?"):
            return
        nums = [int(p) if p else 0 for p in params.split(";")] if params else []
        if final == "H":
            row = nums[0] if nums else 1
            col = nums[1] if len(nums) > 1 else 1
            self.y, self.x = max(1, row) - 1, max(1, col) - 1
        elif final == "C":
            self.x += max(1, nums[0] if nums else 1)
        elif final == "J" and (nums[:1] == [2]):
            self.cells = [[" "] * self.cols for _ in range(self.rows)]
        elif final == "m":
            k = 0
            while k < len(nums):
                if nums[k] in (38, 48):         # 38;2;r;g;b: skip the color's numbers
                    k += 5
                    continue
                if nums[k] == 3:
                    self.italic_seen = True
                k += 1

    def text(self) -> str:
        return "\n".join("".join(r) for r in self.cells)


# ---------------------------------------------------------------------------------------
# Route policy (plays on ScriptedUI) and the keys it implies
# ---------------------------------------------------------------------------------------
class Route(ScriptedUI):
    """Answers by prompt. ending: "escape" | "new_beginnings". die_first: answer "Run"
    the first time the tribe is met (a death), then play the route."""

    def __init__(self, ending: str, die_first: bool = False) -> None:
        super().__init__(text_mode="auto")
        self.ending = ending
        self.die_first = die_first
        self.state = None

    def start(self, state) -> None:
        super().start(state)
        self.state = state

    # T11: the enemy's stacked focus, so the policy can block the boss's big hits
    enemy_focus = 0

    def combat_begin(self, *args):
        self.enemy_focus = 0
        return super().combat_begin(*args)

    def combat_event(self, who, kind, amount=0, hp=None, info=None):
        if who == "enemy" and kind == "focus_on":
            self.enemy_focus = amount
        elif who == "enemy" and kind == "focus_off":
            self.enemy_focus = 0
        return super().combat_event(who, kind, amount, hp, info)

    # what to aim for with resources
    def _wants(self):
        st = self.state
        if st.weapon == "Bone Spear":                     # escaped the tribe: build the raft
            crafts = [] if "Stone Ax" in st.inventory else ["Stone Ax"]
            need = {"sticks": 2, "stone": 2, "vines": 4}
        else:
            crafts = []
            if st.weapon_dmg < 2:
                crafts.append("Wooden Spear")
            if "Stone Knife" not in st.inventory:
                crafts.append("Stone Knife")
            need = {"sticks": 2 + 4 * ("Wooden Spear" in crafts) + ("Stone Knife" in crafts),
                    "stone": 2 + ("Stone Knife" in crafts), "vines": 4}
        return crafts, need

    def _craftable(self, crafts):
        for r in mechanics.RECIPES:
            if r.name in crafts and mechanics.craft_disabled_reason(self.state, r) is None:
                return r
        return None

    def _next_answer(self, kind, prompt, options, disabled):
        st = self.state
        if kind == "combat":
            if self.enemy_focus >= 10:
                return "Block"
            return "Heal" if st.hp <= 9 else "Attack"
        if kind == "hunt":
            return "hit"
        if kind == "menu":
            crafts, need = self._wants()
            if options == list(mechanics.ACTIONS):
                # T11: on the long new_beginnings route, eat before Starving
                if (self.ending == "new_beginnings" and st.hunger >= 13 and st.hp > 12
                        and "Hunt" not in disabled):
                    return "Hunt"
                lacking = any(st.materials[k] < v for k, v in need.items())
                return "Manage resources" if crafts or lacking else "Rest"
            if options == ["Hunt", "Fish"]:
                return next(o for o in options if o not in disabled)
            if options == ["Collect resources", "Craft"]:
                return "Craft" if self._craftable(crafts) and "Craft" not in disabled else "Collect resources"
            if options == ["Sticks", "Stone", "Vines"]:
                short = {k: need[k] - st.materials[k] for k in ("sticks", "stone", "vines")}
                return max(("sticks", "stone", "vines"), key=lambda k: short[k]).capitalize()
            if prompt == mechanics.CRAFT_KIND_PROMPT:      # Extended: the kind first
                r = self._craftable(crafts)
                return next((k for k in mechanics.CRAFT_KINDS if r in mechanics.recipes_of(k)),
                            mechanics.CRAFT_BACK)
            if prompt == "What do you want to craft?":
                r = self._craftable(crafts)
                return r.label if r else mechanics.CRAFT_BACK
            raise AssertionError(f"unexpected menu {prompt!r} {options}")
        # story choices
        if options == ["Beach", "Forest"]:
            return "Forest"
        if options == ["Left", "Right"]:
            return "Left"
        if options == ["Straight", "Right", "Left"]:
            return "Right"
        if options == ["Run", "Investigate"]:
            if self.die_first:
                self.die_first = False
                return "Run"
            return "Investigate"
        if options == ["Fight", "Talk"]:
            return "Fight" if self.ending == "escape" else "Talk"
        if options == ["Village", "Forest"]:
            return "Village"
        if options == ["Cave", "Forest"]:
            return "Cave"
        if options in (["Quit", "Continue"], ["Quit", "Play again"]):
            return "Quit"
        raise AssertionError(f"unexpected choice {prompt!r} {options}")


def plan(seed: int, ending: str, die_first: bool = False):
    """Play the route on ScriptedUI. Returns (state, steps); steps are (key, expected text)."""
    import random
    random.seed(seed)
    ui = Route(ending, die_first)
    state = flow.run(ui, GameState(text_mode="auto"))
    steps = []
    prev = None
    for name, args in ui.calls:
        if name in ("menu", "choose", "combat_choose", "hunt"):
            steps.append(["pick", name, args])     # its answer is the next "> option" line
        elif name in ("notice", "rest"):
            steps.append([b"\r", "OK"])
        elif name == "hunt_result":
            steps.append([b"\r", "Continue"])
        elif name == "wait_continue":
            if prev != "combat_end":                 # PlainUI.combat_end calls it itself
                steps.append([b"\r", args[0] if args else "Continue"])
        prev = name
    # fill in the picks from the "> choice" lines ScriptedUI printed, in order
    picks = [line[2:] for line in ui.output if line.startswith("> ")]
    k = 0
    out = []
    for step in steps:
        if step[0] == "pick":
            choice = picks[k]
            k += 1
            name, args = step[1], step[2]
            if name == "hunt":                       # FI_TEST_HUNT answers it: no key
                continue
            if name == "combat_choose":
                key = str(["attack", "block", "heal", "focus", "run"].index(choice.lower()) + 1)
                out.append((key.encode(), "Attack"))
            else:
                prompt, options = args[0], args[1]
                key = str(options.index(choice) + 1)
                expect = prompt if name == "menu" else options[0]
                out.append((key.encode(), expect[:30]))
        else:
            out.append((step[0], step[1]))
    assert k == len(picks), (k, len(picks))
    return state, out


# ---------------------------------------------------------------------------------------
# Driving main.py in a pty
# ---------------------------------------------------------------------------------------
class Game:
    def __init__(self, seed: int) -> None:
        self.master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))
        env = dict(os.environ, FI_SEED=str(seed), FI_TEST_FAST="1", FI_TEST_HUNT="hit",
                   TERM="xterm-256color", PYTHONDONTWRITEBYTECODE="1")
        env.pop("FI_UI", None)                       # the default must be the terminal UI
        self.proc = subprocess.Popen(
            [sys.executable, "-W", "ignore::SyntaxWarning", "main.py"],
            cwd=GAME_DIR, stdin=slave, stdout=slave, stderr=slave, env=env,
            start_new_session=True)
        os.close(slave)
        self.raw = bytearray()
        self.screen = Screen(COLS, ROWS)
        self.last_output = time.monotonic()
        self.eof = False

    def pump(self, timeout: float) -> None:
        r, _, _ = select.select([self.master], [], [], timeout)
        if not r:
            return
        try:
            data = os.read(self.master, 65536)
        except OSError:                                # EIO: the child closed the pty
            data = b""
        if not data:
            self.eof = True
            return
        self.raw += data
        self.screen.feed(data)
        self.last_output = time.monotonic()

    def wait_for(self, text: str, timeout: float = STEP_TIMEOUT) -> None:
        end = time.monotonic() + timeout
        while time.monotonic() < end and not self.eof:
            self.pump(0.05)
            idle = time.monotonic() - self.last_output >= QUIET
            if idle and text in self.screen.text():
                return
        raise AssertionError(f"never reached {text!r}; screen:\n{self.screen.text()}\n"
                             f"tail: {bytes(self.raw[-400:])!r}")

    def send(self, data: bytes) -> None:
        os.write(self.master, data)

    def finish(self, timeout: float = 30.0) -> int:
        end = time.monotonic() + timeout
        while not self.eof and time.monotonic() < end:
            self.pump(0.1)
        try:
            return self.proc.wait(timeout=max(1.0, end - time.monotonic()))
        finally:
            self.close()

    def tty_cooked(self) -> bool | None:
        """Is the pty back in cooked mode (echo, canonical)? None if it can't be read."""
        try:
            attrs = termios.tcgetattr(self.master)
        except (termios.error, OSError):
            return None
        return bool(attrs[3] & termios.ECHO) and bool(attrs[3] & termios.ICANON)

    def close(self) -> None:
        if self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait()
        try:
            os.close(self.master)
        except OSError:
            pass


def _start(test, seed: int) -> Game:
    game = Game(seed)
    test.addCleanup(game.close)
    game.wait_for("What mode do you want text display to be")
    game.send(b"auto\r")
    game.wait_for("Hit enter to start the game.")
    game.send(b"\r")
    return game


@unittest.skipUnless(hasattr(os, "openpty") and sys.platform != "win32", "needs a pty")
class TestSmoke(unittest.TestCase):
    maxDiff = None

    def play(self, seed: int, ending: str, die_first: bool = False) -> Game:
        state, steps = plan(seed, ending, die_first)
        self.assertIn(ending, state.endings, "the route policy no longer reaches the ending")
        game = _start(self, seed)
        cooked_before = None
        for key, expect in steps:
            game.wait_for(expect)
            if cooked_before is None:
                cooked_before = game.tty_cooked()    # raw mode while the TUI runs
            game.send(key)
        code = game.finish()
        out = bytes(game.raw)
        self.assertEqual(code, 0, out[-600:])
        self.assertNotIn(b"Traceback", out)
        self.check_restored(game, out, cooked_before)
        return game

    def check_restored(self, game: Game, out: bytes, cooked_while_running) -> None:
        self.assertIn(ENTER, out)                       # the terminal UI really ran
        self.assertGreater(out.rfind(EXIT_ALT), out.rfind(ENTER))
        tail = out[out.rfind(EXIT_ALT) - 40:]
        for seq in (b"\x1b[?1000l", b"\x1b[?1003l", b"\x1b[?1006l", b"\x1b[?25h", b"\x1b[0m"):
            self.assertIn(seq, tail)
        if cooked_while_running is not None:
            self.assertFalse(cooked_while_running)

    def test_escape_ending(self):
        game = self.play(2, "escape")
        self.assertIn(b"1/3 endings", game.raw)

    def test_new_beginnings_ending(self):
        game = self.play(5, "new_beginnings")      # T11b: a seed whose route beats the boss (Extended items: was 7)
        self.assertIn(b"1/3 endings", game.raw)

    def test_die_once(self):
        game = self.play(10, "escape", die_first=True)
        # The restart passage after the first death has "remember" in italics: the
        # escape codes become SGR italic, never visible "[3m" text.
        visible = re.sub(rb"\x1b\[[0-9;?]*[@-~]", b"", bytes(game.raw))
        self.assertIn(b"remember", visible)
        self.assertNotIn(b"[3m", visible)
        self.assertNotIn(b"[0m", visible)
        self.assertTrue(game.screen.italic_seen)

    def test_sigterm_and_sigalrm_exit_cleanly(self):
        for sig, want in ((signal.SIGTERM, 128 + signal.SIGTERM), (signal.SIGALRM, 0),
                          (signal.SIGHUP, 128 + signal.SIGHUP)):
            with self.subTest(sig=sig):
                game = _start(self, 2)
                game.wait_for("What do you want to do?")
                game.proc.send_signal(sig)
                code = game.finish()
                out = bytes(game.raw)
                self.assertEqual(code, want, out[-400:])
                self.assertNotIn(b"Traceback", out)
                self.check_restored(game, out, None)

    def test_resize_to_too_small_and_back(self):
        game = _start(self, 2)
        game.wait_for("What do you want to do?")
        for cols, rows, expect in ((100, 30, "Please make the window larger (need 120×34, now 100×30)"),
                                   (130, 36, "What do you want to do?"),
                                   (COLS, ROWS, "What do you want to do?")):
            game.screen = Screen(cols, rows)
            fcntl.ioctl(game.master, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
            game.proc.send_signal(signal.SIGWINCH)   # not our controlling tty: send it ourselves
            game.wait_for(expect)
            if expect.startswith("What"):
                self.assertNotIn("Please make the window larger", game.screen.text())
                self.assertIn("Status", game.screen.text())
        game.send(b"1")                                # the menu still works after all that
        game.wait_for("comfortable place to rest")
        game.proc.send_signal(signal.SIGALRM)
        self.assertEqual(game.finish(), 0)

    def test_exception_restores_terminal_before_traceback(self):
        code = ("import sys; sys.path.insert(0, '.')\n"
                "from game import flow, story\n"
                "from game.state import GameState\n"
                "from ui.tui import TerminalUI\n"
                "def boom(ui, state):\n"
                "    ui.story('about to fail', 0)\n"
                "    raise ValueError('boom')\n"
                "story.intro = boom\n"
                "flow.run(TerminalUI(), GameState())\n")
        master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))
        env = dict(os.environ, FI_TEST_FAST="1", PYTHONDONTWRITEBYTECODE="1")
        proc = subprocess.Popen([sys.executable, "-c", code], cwd=GAME_DIR, stdin=slave,
                                stdout=slave, stderr=slave, env=env, start_new_session=True)
        os.close(slave)
        out = bytearray()
        end = time.monotonic() + 20
        while time.monotonic() < end:
            r, _, _ = select.select([master], [], [], 0.1)
            if r:
                try:
                    data = os.read(master, 65536)
                except OSError:
                    data = b""
                if not data:
                    break
                out += data
        os.close(master)
        self.assertEqual(proc.wait(timeout=10), 1)
        out = bytes(out)
        self.assertIn(b"ValueError: boom", out)
        self.assertLess(out.rfind(EXIT_ALT), out.find(b"Traceback"))
        self.assertGreater(out.rfind(EXIT_ALT), out.rfind(ENTER))


if __name__ == "__main__":
    unittest.main()
