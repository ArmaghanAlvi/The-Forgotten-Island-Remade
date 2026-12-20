"""Top-level game loop: day -> story -> outcome -> restart/ending. No recursion.

Rules (the 2022 dayRestart + module-level while loop, with T11's clock and sanity):
  - a story death adds 1 to death_count (the story or combat code does that);
  - the day also ends at 12:00 AM (minute 1080) or at hunger 20, at any moment: TimeUp is
    raised from wherever it happens (story time, running, rest, or TerminalUI's live clock
    during a menu, a fight or the hunt) and caught here. Starvation counts as a death,
    midnight as a restart;
  - every death calls ui.death(); the midnight restart calls ui.day_reset() (T9);
  - sanity starts at 20: every death costs 4, the midnight reset 3. At 0 or below the
    Insanity ending plays instead of the new day;
  - an ending is counted once; "continue" sets sanity back to 20, then takes the cost of
    the restart that follows: for the Insanity ending, the cost of the death or reset that
    led to it; after Escape or New Beginnings, a death's cost (4, as the old +4 insanity
    every new day). It counts no death or restart;
  - no time passes during an ending (state.clock_paused);
  - after all 3 endings the choice is "play again", which starts from a clean GameState
    but keeps the endings already unlocked.
"""
from __future__ import annotations

from game import endings, perks, story
from game.state import (DEATH_SANITY_COST, LOOP_DATE, RESET_SANITY_COST, SANITY_MAX,
                        GameState, TimeUp)

ENDING_OUTCOMES = ("escape", "new_beginnings")
DAY_END = "12:00 AM"       # day_reset() runs the clock back from here...
DAY_START = "6:00 AM"      # ...to here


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
    cost = DEATH_SANITY_COST         # sanity cost of the last restart (for "continue")
    while True:
        try:
            if new_game:
                new_game = False
                story.intro(ui, state)
                outcome = story.start_story(ui, state)
            else:
                outcome = _new_day(ui, state)
        except TimeUp as up:
            outcome = up.reason      # "midnight" | "starved"

        if outcome == "insanity":
            perks.clear(state)       # Extended: the Insanity ending takes every perk
        else:
            # Extended: the life just ended (a death, the reset or an ending)
            perks.on_life_end(state)

        if outcome in ENDING_OUTCOMES or outcome == "insanity":
            perks.tell_story(ui, state)    # before the ending takes the screen
            state.clock_paused = True
            try:
                decision = endings.run_ending(ui, state, outcome)
            finally:
                state.clock_paused = False
            if decision == "quit":
                return
            ui.ending_mode(False)
            ui.clear_story()
            if decision == "play_again":
                state.reset_for_new_game()
                new_game = True
                cost = DEATH_SANITY_COST
            else:
                # "continue": back to 20, then the cost of the restart that follows
                if outcome != "insanity":
                    cost = DEATH_SANITY_COST
                state.sanity = SANITY_MAX - cost
            continue

        state.last_end = outcome           # Extended: the restart passage reads it
        if outcome == "midnight":
            # 12:00 AM: the day resets. No date on the first loop of a playthrough (no
            # earlier death or restart): the restart passage that follows reveals it.
            first_loop = state.death_count == 0 and state.restarts == 0
            state.restarts += 1
            cost = RESET_SANITY_COST
            state.sanity -= cost
            ui.day_reset(DAY_END, DAY_START, None if first_loop else LOOP_DATE)
        else:
            if outcome == "starved":
                _starved_text(ui, state)    # Extended
                state.death_count += 1      # starvation is a death
            # "death": death_count was already increased where the player died
            cost = DEATH_SANITY_COST
            state.sanity -= cost
            ui.death()
        perks.tell_story(ui, state)        # Extended: unlocks, once the death or reset has played
        ui.clear_story()


def _new_day(ui, state: GameState) -> str:
    """dayRestart(): reset the day, then the Insanity ending or the restart passage + story."""
    state.new_day()
    ui.set_scene("beach")
    if state.sanity <= 0:
        state.raft_death = False         # an ending replaces the restart passage
        return "insanity"
    story.restart_text(ui, state)
    return story.start_story(ui, state)


STARVED_LINES = (
    "The pain in your stomach becomes unbearable.",
    "You collapse, vision fading.",
    "You neglected to feed yourself, and now you pay the price.",
)


def _starved_text(ui, state: GameState) -> None:
    """Extended: story lines for death by hunger (20, or 22 with Improved metabolism),
    before the death fade. No time passes while they show."""
    paused = state.clock_paused
    state.clock_paused = True
    try:
        ui.close_menu(fade=False)           # the day may end with a menu open
        for line in STARVED_LINES:
            ui.story(line, 3)
    finally:
        state.clock_paused = paused
