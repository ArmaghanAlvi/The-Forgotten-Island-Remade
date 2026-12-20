"""GameUI: the only way game code talks to the screen (UI_CONTRACT.md section 3).

Game code in game/* never calls print, input, time.sleep or os.system. It calls these
methods instead. PlainUI (ui/plain.py) and TerminalUI (ui/tui.py) implement them.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from game.state import GameState


class GameUI(ABC):
    """T11: while the player is in control (menus, story choices, notices, the hunt and
    combat), TerminalUI runs the live clock, state.advance_minutes(1) per 0.5 real seconds,
    and raises game.state.TimeUp(reason) out of the call when it returns a reason."""

    # ---- lifecycle -------------------------------------------------------------------
    @abstractmethod
    def start(self, state: "GameState") -> None:
        """Keep the state reference; read state.snapshot() whenever the screen needs it."""

    @abstractmethod
    def stop(self) -> None:
        """Restore the terminal."""

    # ---- story pane (left half) ------------------------------------------------------
    @abstractmethod
    def story(self, text: str, delay: float) -> None:
        """One story line. Auto: wait game.state.auto_wait(text, delay). Manual: wait for
        Enter/Space/click. No "(ENTER)" text. One empty line follows each story line (Step 4)."""

    @abstractmethod
    def timed_line(self, text: str, seconds: float) -> None:
        """Print, then wait exactly `seconds`, in both modes (Insanity ending)."""

    @abstractmethod
    def log(self, text: str) -> None:
        """Print at once, no wait (combat messages and other short notes)."""

    @abstractmethod
    def banner(self, block: str) -> None:
        """Multi-line ASCII banner, printed at once."""

    @abstractmethod
    def clear_story(self) -> None:
        """Clear the story pane."""

    @abstractmethod
    def dots(self, count: int = 3, seconds: float = 1.0, each=None) -> None:
        """`count` "." lines; each waits `seconds` (the original speed, in both modes, not
        scaled by AUTO_SPEED); keys pressed meanwhile are discarded. Extended: each(i), if
        given, is called just before the i-th dot (the beach secret moves the watch)."""

    @abstractmethod
    def wait_continue(self, label: str = "Continue") -> None:
        """Wait for Enter/Space/click on a small button with this label."""

    # ---- right half ------------------------------------------------------------------
    @abstractmethod
    def set_scene(self, scene: str) -> None:
        """Show art.scenes.SCENES[scene]."""

    @abstractmethod
    def choose(self, prompt: str, options: list[str],
               disabled: dict[str, str] | None = None) -> str:
        """Story choice. The prompt goes to the story pane, the options are buttons in the
        overlay; the overlay closes after. Returns one of `options`."""

    @abstractmethod
    def menu(self, title: str, options: list[str], disabled: dict[str, str] | None = None,
             message: str | None = None) -> str:
        """Overlay menu that stays open. `disabled` maps option -> reason (shown on hover).
        Returns one of `options` that is not disabled."""

    @abstractmethod
    def notice(self, text: str, button: str = "OK") -> None:
        """Message in the overlay with one button."""

    @abstractmethod
    def close_menu(self, fade: bool = True) -> None:
        """Fade the overlay out so only the art shows."""

    @abstractmethod
    def rest(self, healed: float) -> None:
        """Right half fades to black, ~2 s, fades back, notice with the heal message
        (game.mechanics.rest_message(healed))."""

    @abstractmethod
    def hunt(self, kind: str, animal: str, delay: float, window: tuple[float, float],
             sanity_miss: bool = False) -> str:
        """kind: "hunt" | "fish". The animal appears after `delay` seconds; the player must
        react between window[0] and window[1] seconds after it appears.
        Returns "hit" | "early" | "late" | "missed". sanity_miss (T11, rolled by the game):
        if the timing would be a hit, play the miss animation and return "missed"."""

    @abstractmethod
    def hunt_result(self, text: str) -> None:
        """Result text in the hunt box, then Continue."""

    @abstractmethod
    def combat_begin(self, enemy: str, enemy_hp: float, enemy_max: float,
                     player_hp: float, player_max: float,
                     enemy_info: dict | None = None) -> None:
        """Start a fight. Also freezes the status box (shows the Combat stats panel).
        player_max is the player's current HP cap (T11). enemy_info (T11):
        {"temperament": str, "attack": float, "armor": float, "heal": float,
        "block": float, "boss": bool}. T11c: "block" is what a Block action gives before
        any streak buff (2); "boss" is True for the Guardian Beast, whose "temperament" is
        its current phase."""

    @abstractmethod
    def combat_choose(self, can_run: bool, can_block: bool = True) -> str:
        """Returns "attack" | "block" | "heal" | "focus" | "run". can_block (Extended) is
        False with the Reckless perk: Block is shown disabled. The game passes it only
        when it is False."""

    @abstractmethod
    def combat_event(self, who: str, kind: str, amount: float = 0,
                     hp: float | None = None, info: str | None = None) -> None:
        """who: "player" | "enemy" (for damage/heal/blocked/miss: the one hit, healed or
        missed; for block/focus: the one blocking or focusing).
        kind: "damage" | "heal" | "blocked" | "block_on" | "block_off" | "focus_on" |
        "focus_off" | "miss" | "temperament" (T11) | "streak" (T11b). hp: new HP after the event.
        For who="enemy", focus_on's amount is the enemy's total stacked focus.
        "temperament": who="enemy", info= the new temperament (the boss's phase, either
        direction; right after the damage or heal event that changed it).
        "streak" (T11b): who="enemy", info= "attack" | "block" | "heal", amount= the value the
        enemy's next action of that type would have (focus not included), sent when it changes.
        Returns after the animation (~0.5 s)."""

    @abstractmethod
    def combat_end(self, result: str, message: str = "") -> None:
        """result: "win" | "fled" | "lose". win/fled: clear the box, show the message, then
        fade the box out. lose: no message (the game calls death() next). Always unfreezes
        the status box, which then flashes the changes."""

    @abstractmethod
    def death(self) -> None:
        """Right half fades to black, holds, then returns. Used for every death (starvation
        included). The midnight restart uses day_reset() instead."""

    def day_reset(self, end_time: str, start_time: str, date_text: str | None) -> None:
        """The midnight (12:00 AM) restart (T9). The game always calls it as
        day_reset("12:00 AM", "6:00 AM", date), where date is "3/14/22", or None on the first
        loop of a playthrough (the restart passage that follows reveals the date).
        TerminalUI: the world cracks, the clock runs back hour by hour from end_time to
        start_time, then the date appears if given. This default just calls death()."""
        self.death()

    def walk(self) -> None:
        """Extended: "Walk the beach" (the game has already logged the walk line). The
        menu goes away for as long as a rest's black pause, then the next menu() brings
        it back; the art and the status box stay. This default does nothing."""

    @abstractmethod
    def ending_mode(self, on: bool) -> None:
        """on: right half disappears, story pane goes full width."""
