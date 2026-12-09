# What changed and why

The collab version now opens in a split-screen terminal UI instead of scrolling print-and-input text. The story is the same, word for word.

- The screen is split in two: the story on the left, a coloured picture of where you are on the right.
- A status box under the picture always shows health, hunger, insanity, attack, armor, the watch time and the day, so "Status" is no longer an action.
- Stats flash green when they get better and red when they get worse, so you notice what just changed.
- The Inventory button (or the "i" key) opens your weapon, armor, items and materials at any time, even mid-story.
- Choices are buttons you can click, pick with the arrow keys and Enter, or pick by number, instead of typing words.
- Options you can't choose yet are greyed out, and hovering one says why (for example "You need a spear or a bow").
- Manage resources and crafting happen in the same box, which stays open between steps instead of reprinting the menu.
- Resting fades the picture to black and back, then tells you how much you healed.
- Hunting and fishing are a small reaction game: wait for the animal's letter to appear, then press Enter, Space or click.
- Fights happen in an animated box, with HP bars, hit and heal flashes and floating numbers, plus buttons for Attack, Block, Heal, Focus and Run.
- Hovering a combat button explains what it does (the old "help" text), so typing "help" is no longer needed.
- The status box goes dark during a fight and flashes everything that changed once it ends.
- Every death, and running out of time at the end of the day, fades the picture to black before the day restarts.
- Endings hide the picture so the ending art gets the whole screen.
- Auto mode runs at 0.62× the old delays, so the story moves a little faster. The "..." pauses keep their original speed.
- Manual mode advances with Enter, Space or a click, with no "(ENTER)" prompts or blank lines.
- Keys pressed during the "..." pauses are ignored, so you can't skip past "Nothing." by accident.
- The word "remember" in "You remember dying" is drawn in italics, as the 2022 version's terminal showed it.
- The screen redraws when the window is resized, and pauses with a message if the window is smaller than 120×34.
- The title screen, the story text and the game rules are unchanged, and the old text interface is still available with `FI_UI=plain`.
