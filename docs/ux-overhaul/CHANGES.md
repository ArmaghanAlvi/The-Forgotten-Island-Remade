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

## Step 4: game and text

- The title screen is centered in the window. "THE" now sits beside "FORGOTTEN", with "ISLAND" below (in a narrow window the three words stack as before). The art moves as whole blocks, so the letters stay lined up, and each line of text is centered on its own.
- The title text is updated: "You wake up" (was "You are wake up"), "Keep an eye on the status box to see the state of your health.", "Hover over any option to see what it does." (there's no "help" to type anymore), and a new line: "In Manual mode, press Enter, Space or click to continue."
- The mode question now reads "What mode do you want text display to be: Manual, or Auto". Typing either word works as before.
- Auto mode gives each line time to be read: at least 0.9 s plus a little for every character, or the original pause if that is longer, but never more than 8 s.
- Running out of time at midnight is no longer shown as a death. The world cracks and the clock runs back from 12:00 AM to 6:00 AM, then the date appears. The first time it happens in a playthrough the date isn't shown, because the story reveals it next.
- If you reach the unfamiliar beach but can't build the raft (no stone ax, or too few vines), the next day starts with a short memory of how close you came. It plays once each time that happens.
- Endings still hide the picture from their first line to the end.
- Every ending's art is followed by some empty space before the text that comes next.
- The New Beginnings ending art shows correctly: one row had a missing backslash and had swallowed the row below it since 2022.
- The game now works out your real combat numbers and gear, so the combat buttons can describe them, for example "Attack - deal damage [8]" (the screen side shows them).
- Healing in a fight now says how much HP you actually got back (it used to show the leftover amount when you were nearly full).
- You can't craft Shell Armor when the armor you wear is better ("You already have better armor"), the same rule weapons follow.
- Spelling mistakes in the story, endings and game messages are fixed, without changing any wording.
- The plain text version (`FI_UI=plain`) leaves an empty line after each story line, like the new story pane does.

## Step 4: screen

- Every story line is followed by one empty line, so the story is easier to read. The "..." pauses stay together, with the empty line after the group, and the ending art is drawn exactly as written.
- In auto mode, each line now stays long enough to read it: longer lines wait longer, and the dramatic pauses the story asks for are kept.
- Endings are centered: the ending art as one block, so its letters keep lining up, and the text line by line, at most 100 columns wide.
- Switching into and out of an ending fades the whole screen to black and back, and the game fades in from black after the title screen instead of appearing all at once.
- Running out of time at the end of the day has its own sequence: the picture cracks, the watch runs back hour by hour in large numbers from 12:00 AM to 6:00 AM, slowly at first and then faster, then the date shows (except the first time, so the story can still reveal it), before the day restarts on the beach. The story stays on screen throughout.
- Hovering a combat button now shows the actual number, for example "Attack - deal damage [8]". While you are focused, Attack includes the extra damage.
- During a fight the status box shows your combat stats instead of going dark: your weapon, armor and shield, and Attack, Block, Heal, Focus and Armor, which update when you focus. After the fight the normal status comes back and flashes what changed.

## Step 5: mechanics

- The watch now shows minutes, and the day runs on a clock from 6:00 AM to midnight. Every story time skip is one hour, being knocked out by the tribe is three, running from a fight is half an hour and resting is one. In the terminal version the clock also ticks while you're deciding (in menus, choices, hunting and fights): one game minute per real second.
- When the clock reaches 12:00 AM, the day resets at once, even in the middle of a fight or a menu.
- Hunger grows by one for every two hours that pass, and running from a fight also makes you hungrier. The levels are now Full, Satiated (was "Moderately Hungry"), Hungry and Starving, and every day starts Hungry. Reaching hunger 20 at any moment means starving to death.
- Hunger limits your health: while Hungry your HP can't go above 17, while Starving not above 14, and Starving also costs 1 attack and 1 combat heal. Starving also makes story time skips and running take twice as long. Eating raises the limit again but doesn't heal you.
- Insanity is now Sanity, counting down from 20: Sane, Fraying, Unstable, Fractured. Each death costs 4 and each midnight reset costs 3. At 0 the Insanity ending plays. Resting restores 1 sanity and heals you up to your current limit.
- As your sanity slips, your attacks and shots sometimes miss ("You...missed?"), and when you're Unstable or worse, some story lines come out garbled.
- Every enemy you fight now has a temperament (Aggressive, Defensive, Serene, Strong Willed or Erratic) that shapes what it tends to do. Cougars can now heal, and wolves hit harder and can focus.
- Enemies that repeat the same move get stronger at it: an Aggressive enemy's attacks, a Defensive enemy's blocks and a Serene enemy's heals grow by half again with each repeat, up to three times, then drop back to normal. Doing something else resets the run. Only Strong Willed and Erratic enemies can build up focus over several turns.
- The Guardian Beast changes its behavior as it gets hurt: patient and focusing at first (70% health and up), then defensive (40–69%), then healing (20–39%), and finally all-out aggressive below 20%. Healing can push it back to an earlier phase. It can focus up to three times, and each repeated attack, block or heal is a little stronger than the last, but no single hit is ever stronger than 24. Blocking at full health with the Magic Tunic is always enough to survive it.
- The plain text version (`FI_UI=plain`) shows your HP limit, hunger and sanity in the status lines, and each enemy's temperament and numbers at the start of a fight.

## Step 5: screen

- The watch runs while you are in control: one game minute for every real second you spend in a menu, a story choice, a notice, the hunting or fishing game, or a fight. It stops while story text plays, during fades and rests, and while the window is too small. The status box shows the minutes as they pass.
- When the clock reaches midnight, or hunger reaches its limit, whatever you are doing ends at once, even a menu or a fight. The screen is cleared of open boxes before the day ends.
- The status box shows your health against the full 20, then how much hunger is taking away and why, in red: "HP 17/20 -3 [Hungry]" or "HP 12/20 -6 [Starving]". With nothing taken away it is just "HP 17/20". Your side of the fight's stats box shows the same.
- In a fight your HP bar always stands for the full 20. The part hunger takes away is dark grey at its right end.
- The Guardian Beast's HP bar takes the color of its stance: orange when Strong Willed, blue when Defensive, red when Aggressive, green when Serene. Its side of the stats box shows "Temperament:" with the stance in the same color, and both change whenever the stance does, including when a heal takes it back to an earlier one. Other enemies' bars still turn red at a fifth of their health.
- Insanity is now Sanity, shown as a word and a number.
- During a fight the stats box is split in two. Your side is as before, with a red [Starving] tag when hunger weakens you. The other side shows the enemy: its name and temperament, then HP, Attack, Armor, Heal, its built-up Focus, and Block while it is blocking. It updates during the fight, including when the final boss changes its stance.
- When an enemy builds a streak, its next attack, heal or block gets stronger. The enemy side of the stats box shows the higher number with a small ▲ in the same color, and the ▲ goes away when the streak ends.
- A missed attack still lunges across, but only a dim "miss" appears by the target: no flash and no damage.
- At low sanity a well-timed shot while hunting or fishing can still miss. The animal's letter blinks and vanishes and the box says "You...missed?".
- At low sanity, dark grey and black blotches sometimes spread over the picture, the status box and any open box, then fade again. At Unstable this happens about every 75 seconds, with one to three small blotches for four seconds. At Fractured it happens about every 40 seconds, with three to five larger blotches for seven seconds. They never cover more than a fifth (Unstable) or three fifths (Fractured) of the right half, and never appear during fades, deaths or the midnight sequence.
- Story lines garbled by low sanity are drawn safely: long runs of symbols wrap at the edge of the story pane, and no stray formatting codes show.

## Fixes after step 5

- The red "-3" or "-6" in the Health row now flashes like the other numbers. When a meal raises your HP limit (for example from Starving to Hungry), it flashes green before turning red again, and when hunger lowers the limit it flashes red. The [Hungry] / [Starving] tag stays red. Before this fix the number was always red, so eating looked like it flashed red.
- Food fills you up more: a rabbit takes 2 off your hunger, a duck 3, a deer 4 and a boar 5. A fish still takes off 1 to 3. A turtle takes off 3 and still gives 2 to 4 shell shards.
