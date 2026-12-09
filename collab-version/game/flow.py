"""Top-level game loop: day -> story -> outcome -> restart/ending. No recursion.

Rules carried over from the 2022 version (dayRestart + the module-level while loop):
  - a story death adds 1 to death_count (the story or combat code does that);
  - the day also ends at hour 24 or hunger 20. Hunger 20 counts as a death (starvation),
    otherwise it counts as a restart. Starvation wins if both happen at once;
  - every new day adds 4 insanity; at 20 (the 5th restart) the Insanity ending plays
    instead of the new day;
  - an ending is counted once; "continue" sets insanity to 0, then starts a new day
    (which adds 4 again) without counting a death or a restart;
  - after all 3 endings the choice is "play again", which starts from a clean GameState
    but keeps the endings already unlocked.
"""
from __future__ import annotations

from game import endings, story
from game.state import GameState

ENDING_OUTCOMES = ("escape", "new_beginnings")


def run(ui, state: GameState | None = None) -> GameState:
    """Play until the player quits. Returns the final state (useful for tests)."""
    if state is None:
        state = GameState()
    ui.start(state)
    try:
        _play(ui, state)
    finally:
        ui.stop()
    return state


def _play(ui, state: GameState) -> None:
    new_game = True
    while True:
        if new_game:
            new_game = False
            story.intro(ui, state)
            outcome = story.start_story(ui, state)
        else:
            outcome = _new_day(ui, state)

        if outcome in ENDING_OUTCOMES or outcome == "insanity":
            decision = endings.run_ending(ui, state, outcome)
            if decision == "quit":
                return
            ui.ending_mode(False)
            ui.clear_story()
            if decision == "play_again":
                state.reset_for_new_game()
                new_game = True
            # "continue": the next pass starts a new day, counting nothing
            continue

        if outcome == "time":
            if state.hunger >= 20:
                state.death_count += 1      # starvation is a death
            else:
                state.restarts += 1         # hour 24
        # "death": death_count was already increased where the player died
        ui.death()
        ui.clear_story()


def _new_day(ui, state: GameState) -> str:
    """dayRestart(): reset the day, then the Insanity ending or the restart passage + story."""
    state.new_day()
    ui.set_scene("beach")
    if state.insanity >= 20:
        return "insanity"
    story.restart_text(ui, state)
    return story.start_story(ui, state)
