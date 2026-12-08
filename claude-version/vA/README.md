# The Forgotten Island

A terminal text adventure about surviving on an island where the same day
keeps repeating. Python 3, standard library only.

```
python3 main.py
```

## How to play

- Type the option you want. Short forms work too (`att` for attack, `m` for
  manage resources).
- `help` or `?` explains the choices at most prompts.
- `status`, `inventory`, and `journal` work at any prompt during the day and
  don't use anything up.
- `quit` leaves the game from any prompt.
- Text can appear on its own (`auto`), on its own but quicker (`fast`), or one
  line at a time when you press enter (`manual`).

Each day you can gather materials, craft tools and weapons, hunt or fish, and
explore. When you die, starve, or the sun rises again, the day starts over.
Your **journal** keeps what you learned. Scenes you have already lived through
replay faster (dimmed).

There are four endings. One of them is hidden.

## Saving

If the home folder is writable, the game saves your unlocked endings and the
loop in progress to `~/.forgotten_island_endings.json`. You can pick the loop
back up from the title screen. If the home folder can't be written to, the game
still works, it just doesn't remember anything between sessions.

Set `NO_COLOR=1` to turn off colors.
