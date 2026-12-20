"""PlainUI: the print/input version of GameUI, for an ordinary terminal.

ScriptedUI(PlainUI) is for tests: it answers from a list, never sleeps and records
everything it would print and every GameUI call.
"""
from __future__ import annotations

import os
import sys
import time

from game import mechanics
from game.mechanics import fmt
from game.state import auto_wait
from game.ui_api import GameUI

try:
    import termios
    import tty
except ImportError:      # not on a POSIX system: fall back to input()
    termios = None
    tty = None

COMBAT_OPTIONS = ["Attack", "Block", "Heal", "Focus", "Run"]


def resolve_choice(raw: str, options: list[str]) -> str | None:
    """Match a typed answer to an option: its number, or its text (case and spaces ignored)."""
    raw = raw.strip().lower()
    if raw.isdigit() and 1 <= int(raw) <= len(options):
        return options[int(raw) - 1]
    for option in options:
        if raw == option.lower():
            return option
    # also accept the first word of a long option, e.g. "wooden spear" for "Wooden Spear: 4 sticks"
    for option in options:
        head = option.split(":")[0].split(" (")[0].strip().lower()
        if raw == head:
            return option
    return None


class PlainUI(GameUI):
    def __init__(self, stdin=None, stdout=None):
        self.inp = stdin if stdin is not None else sys.stdin
        self.out = stdout if stdout is not None else sys.stdout
        self.state = None
        self._overlay_open = False

    # ---- low-level helpers (ScriptedUI overrides these) -------------------------------
    def _print(self, text: str = "") -> None:
        print(text, file=self.out, flush=True)

    def _sleep(self, seconds: float) -> None:
        if seconds > 0 and os.environ.get("FI_TEST_FAST", "") in ("", "0"):
            time.sleep(seconds)

    def _is_tty(self) -> bool:
        try:
            return termios is not None and self.inp.isatty()
        except (AttributeError, ValueError):
            return False

    def _readline(self, prompt: str = "") -> str:
        if prompt:
            self.out.write(prompt)
            self.out.flush()
        line = self.inp.readline()
        if line == "":
            raise EOFError
        return line.rstrip("\n")

    def _wait_key(self) -> None:
        """Wait for Enter (or Space) without echoing a newline when stdin is a TTY."""
        if not self._is_tty():
            self._readline()
            return
        fd = self.inp.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setcbreak(fd)          # no echo, no line buffering; Ctrl-C still works
            while True:
                ch = os.read(fd, 1)
                if ch == b"":
                    raise EOFError
                if ch in (b"\r", b"\n", b" "):
                    return
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)

    def _discard_input(self) -> None:
        if self._is_tty():
            termios.tcflush(self.inp.fileno(), termios.TCIFLUSH)

    def _ask(self, options: list[str], disabled: dict[str, str]) -> str:
        """Read numbered/typed answers until a usable option comes back."""
        while True:
            choice = resolve_choice(self._readline("> "), options)
            if choice is None:
                self._print("Invalid input")
            elif choice in disabled:
                self._print(disabled[choice])
            else:
                return choice

    def _print_options(self, options: list[str], disabled: dict[str, str]) -> None:
        for i, option in enumerate(options, 1):
            reason = disabled.get(option)
            self._print(f"  {i}. {option}" + (f"  ({reason})" if reason else ""))

    def _print_status(self) -> None:
        """The plain version of the right half: status box and inventory."""
        if self.state is None:
            return
        snap = self.state.snapshot()
        materials = ", ".join(f"{name.replace('_', ' ')} {count}"
                              for name, count in snap["materials"].items() if count) or "none"
        cap = f" [{snap['cap_reason']}]" if snap["cap_reason"] else ""
        self._print("-" * 60)
        self._print(f"Health: {snap['health_word']} (HP {fmt(snap['hp'])}/{snap['hp_cap']}){cap}   "
                    f"Hunger: {snap['hunger_word']} ({snap['hunger']})   "
                    f"Sanity: {snap['sanity_word']} ({snap['sanity']})")
        self._print(f"Attack: {fmt(snap['attack'])}   Armor: {snap['armor']}   "
                    f"Watch: {snap['watch']}   Day {snap['day']}")
        self._print(f"Weapon: {snap['weapon']}   Armor: {snap['armor_name']}   "
                    f"Items: {', '.join(snap['items']) or 'none'}")
        self._print(f"Materials: {materials}")
        if snap.get("perks"):                 # Extended: no Perks line until the first perk
            self._print(f"Perks: {', '.join(snap['perks'])}")
        self._print("-" * 60)

    # ---- lifecycle ---------------------------------------------------------------------
    def start(self, state) -> None:
        self.state = state

    def stop(self) -> None:
        self._overlay_open = False

    # ---- story pane --------------------------------------------------------------------
    def _manual(self) -> bool:
        return self.state is not None and self.state.text_mode == "manual"

    def story(self, text: str, delay: float) -> None:
        self._print(text)
        self._print()                    # one empty line after each story line (T9)
        if self._manual():
            self._wait_key()
        else:
            self._sleep(auto_wait(text, delay))

    def timed_line(self, text: str, seconds: float) -> None:
        self._print(text)
        self._sleep(seconds)

    def log(self, text: str) -> None:
        self._print(text)

    def banner(self, block: str) -> None:
        self._print(block)

    def clear_story(self) -> None:
        if getattr(self.out, "isatty", lambda: False)():
            self.out.write("\033[H\033[2J")
            self.out.flush()

    def dots(self, count: int = 3, seconds: float = 1.0, each=None) -> None:
        old = None
        if self._is_tty():               # no echo while the dots run, so typed keys leave no trace
            fd = self.inp.fileno()
            old = termios.tcgetattr(fd)
            tty.setcbreak(fd)
        try:
            for i in range(count):
                if each is not None:
                    each(i)
                self._print(".")
                self._sleep(seconds)         # the original speed: never scaled by AUTO_SPEED
            self._discard_input()
        finally:
            if old is not None:
                termios.tcsetattr(self.inp.fileno(), termios.TCSADRAIN, old)

    def wait_continue(self, label: str = "Continue") -> None:
        if label == "Continue":
            self._readline("Hit enter to continue")
        else:
            self._readline(label + " (ENTER)")

    # ---- right half --------------------------------------------------------------------
    def set_scene(self, scene: str) -> None:
        pass

    def choose(self, prompt: str, options: list[str], disabled: dict[str, str] | None = None) -> str:
        disabled = disabled or {}
        self._print(prompt)
        self._print_options(options, disabled)
        return self._ask(options, disabled)

    def menu(self, title: str, options: list[str], disabled: dict[str, str] | None = None,
             message: str | None = None) -> str:
        disabled = disabled or {}
        if not self._overlay_open:
            self._overlay_open = True
            self._print()
            self._print_status()
        if message:
            self._print(message)
        self._print(title)
        self._print_options(options, disabled)
        return self._ask(options, disabled)

    def notice(self, text: str, button: str = "OK") -> None:
        self._print(text)

    def close_menu(self, fade: bool = True) -> None:
        if self._overlay_open:
            self._print()
        self._overlay_open = False

    def rest(self, healed: float) -> None:
        self._sleep(2)
        self._print(mechanics.rest_message(healed))

    def hunt(self, kind: str, animal: str, delay: float, window: tuple[float, float],
             sanity_miss: bool = False) -> str:
        intro = mechanics.hunt_intro(kind, animal)
        self._print(intro[0])
        self._print(intro[1])
        self._sleep(1)
        self._print(intro[2])
        # Keys pressed during the wait are kept on purpose: an early Enter means "too early".
        self._sleep(delay)
        start = time.monotonic()
        self._readline("Hit enter to shoot!\n")
        reaction = time.monotonic() - start
        if reaction < window[0]:
            return "early"
        if reaction > window[1]:
            return "late"
        return "missed" if sanity_miss else "hit"

    def hunt_result(self, text: str) -> None:
        self._print(text)

    def combat_begin(self, enemy: str, enemy_hp: float, enemy_max: float,
                     player_hp: float, player_max: float, enemy_info: dict | None = None) -> None:
        self.clear_story()
        if enemy_info:
            self._print(f"{enemy.capitalize()} ({enemy_info['temperament']}): "
                        f"HP {fmt(enemy_hp)}/{fmt(enemy_max)}   Attack {fmt(enemy_info['attack'])}   "
                        f"Armor {fmt(enemy_info['armor'])}   Heal {fmt(enemy_info['heal'])}")
        if self.state is not None:
            st = mechanics.combat_stats(self.state)
            tag = f"   [{st['penalty']}]" if st.get("penalty") else ""
            self._print(f"You: HP {fmt(player_hp)}/{fmt(player_max)}   Attack {fmt(st['attack'])}   "
                        f"Block {fmt(st['block'])}   Heal {fmt(st['heal'])}   "
                        f"Focus +{fmt(st['focus'])}   Armor {fmt(st['armor'])}{tag}")

    def combat_choose(self, can_run: bool, can_block: bool = True) -> str:
        disabled = {} if can_run else {"Run": "You can't run from this fight"}
        if not can_block:
            disabled["Block"] = "Reckless: you never block"
        self._print("What do you want to do?")
        self._print_options(COMBAT_OPTIONS, disabled)
        return self._ask(COMBAT_OPTIONS, disabled).lower()

    def combat_event(self, who: str, kind: str, amount: float = 0, hp: float | None = None,
                     info: str | None = None) -> None:
        # The game logs every event already ("You...missed?" too); only the boss's change of
        # temperament has no line of its own.
        if kind == "temperament" and info:
            self._print(f"(The enemy turns {info}.)")

    def combat_end(self, result: str, message: str = "") -> None:
        if message:
            self._print(message)
        self.wait_continue()
        if result != "lose":
            self.clear_story()

    def death(self) -> None:
        self._overlay_open = False        # the day may end in the middle of a menu (T11)
        self.clear_story()
        self._sleep(3)

    def day_reset(self, end_time: str, start_time: str, date_text: str | None) -> None:
        self._overlay_open = False
        self._print("*the world cracks*")
        self._print(f"{end_time} ... {start_time}")
        if date_text is not None:
            self._print(date_text)
        self._sleep(3)

    def ending_mode(self, on: bool) -> None:
        pass


# ---------------------------------------------------------------------------------------
#                                    ScriptedUI
# ---------------------------------------------------------------------------------------
class OutOfAnswers(Exception):
    """ScriptedUI was asked a question after its answers ran out."""


class ScriptedUI(PlainUI):
    """PlainUI for tests. Answers come from `answers`, in order, for every choose, menu,
    combat_choose and hunt call ("hit" | "early" | "late" for hunt; a "hit" becomes
    "missed" when the game passes sanity_miss=True). No live clock runs. Each answer is an
    option's text (case-insensitive) or its number. Nothing sleeps or reads stdin.

      output: every line PlainUI would print
      calls:  (method name, args) for every GameUI call
    """

    def __init__(self, answers=(), text_mode: str | None = None):
        super().__init__(stdin=None, stdout=None)
        self.answers = list(answers)
        self.text_mode = text_mode
        self.output: list[str] = []
        self.calls: list[tuple] = []

    # recording
    def _call(self, name: str, *args) -> None:
        self.calls.append((name, args))

    def calls_named(self, name: str) -> list[tuple]:
        return [args for n, args in self.calls if n == name]

    # low-level overrides
    def _print(self, text: str = "") -> None:
        self.output.extend(str(text).split("\n"))

    def _sleep(self, seconds: float) -> None:
        pass

    def _is_tty(self) -> bool:
        return False

    def _readline(self, prompt: str = "") -> str:
        return ""        # only used by "press Enter" waits; questions go through _next_answer

    def _wait_key(self) -> None:
        pass

    def _discard_input(self) -> None:
        pass

    def clear_story(self) -> None:
        pass

    def _next_answer(self, kind: str, prompt: str, options: list[str], disabled: dict[str, str]) -> str:
        """Override in a test subclass to answer from a policy instead of a list."""
        if not self.answers:
            raise OutOfAnswers(f"no answer left for {kind} {prompt!r} {options}")
        return self.answers.pop(0)

    def _pick(self, kind: str, prompt: str, options: list[str], disabled: dict[str, str] | None) -> str:
        disabled = disabled or {}
        raw = self._next_answer(kind, prompt, options, disabled)
        choice = resolve_choice(str(raw), options)
        if choice is None:
            raise AssertionError(f"answer {raw!r} is not one of {options} for {prompt!r}")
        if choice in disabled:
            raise AssertionError(f"answer {raw!r} is disabled for {prompt!r}: {disabled[choice]}")
        self._print(f"> {choice}")
        return choice

    def start(self, state) -> None:
        if self.text_mode is not None:
            state.text_mode = self.text_mode
        super().start(state)

    def choose(self, prompt, options, disabled=None):
        self._print(prompt)
        return self._pick("choose", prompt, options, disabled)

    def menu(self, title, options, disabled=None, message=None):
        if not self._overlay_open:
            self._overlay_open = True
            self._print_status()
        if message:
            self._print(message)
        self._print(title)
        return self._pick("menu", title, options, disabled)

    def combat_choose(self, can_run, can_block=True):
        options = COMBAT_OPTIONS if can_run else COMBAT_OPTIONS[:4]
        disabled = None if can_block else {"Block": "Reckless: you never block"}
        return self._pick("combat", "What do you want to do?", options, disabled).lower()

    def hunt(self, kind, animal, delay, window, sanity_miss=False):
        for line in mechanics.hunt_intro(kind, animal):
            self._print(line)
        result = self._pick("hunt", f"{kind} {animal}", ["hit", "early", "late"], None)
        return "missed" if result == "hit" and sanity_miss else result


def _recording(name):
    method = getattr(ScriptedUI, name)

    def wrapper(self, *args, **kwargs):
        self._call(name, *args, *kwargs.values())
        return method(self, *args, **kwargs)

    wrapper.__name__ = name
    wrapper.__doc__ = method.__doc__
    return wrapper


for _name in sorted(GameUI.__abstractmethods__ | {"day_reset", "walk"}):
    setattr(ScriptedUI, _name, _recording(_name))
del _name
