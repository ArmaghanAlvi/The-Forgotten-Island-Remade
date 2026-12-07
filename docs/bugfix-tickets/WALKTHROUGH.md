# The Forgotten Island: Walkthrough of `main.py`

All line numbers refer to the unmodified `main.py` (1818 lines).

## 1. Overall structure

The game is one file. It uses module-level global variables for all state and groups its functions into classes that serve only as namespaces (no instances are created).

| Part | Lines | Role |
|---|---|---|
| Globals | 11–48 | Player stats (`hp`, `hunger`, `insanityLevel`, `weaponDMG`, `armor`, `day`, `deathCount`, `restarts`), time (`hour`, `tHour`, `setting`), ending flags, inventory and materials |
| `titleScreen()` | 55–103 | ASCII title, how-to-play text, asks for **Auto** or **Manual** text display, then calls `story.intro()` |
| `class control` | 111–161 | Helpers: `clear()` (114), `safeInput()` (117; a re-prompting input that only accepts listed answers), `timeKeeping()` (130; advances the clock), `storyLine()` (156; prints a line, then sleeps in auto mode or waits for ENTER in manual mode) |
| `class general` | 167–282 | `playerStatus()` (168), `invStatus()` (216), `action()` (233), the "between events" action menu |
| `class mechanics` | 288–1080 | `hunt()` (292), `manageResources()` (411), `combat()` (575), `dayRestart()` (940) |
| `class story` | 1089–1534 | `intro()` (1091), `startStory()` (1111), `branch1()` (1233, fight the tribe), `branch2()` (1373, talk to the tribe) |
| `class endings` | 1541–1807 | `insanityEnding()` (1542), `escapeEnding()` (1658), `newBeginningsEnding()` (1735) |
| Main loop | 1810–1817 | Calls `titleScreen()`. When it returns (because a story function `return`ed after a death), the loop calls `mechanics.dayRestart()` for each new death |

### How control flows

```
titleScreen → story.intro → story.startStory ─┬─ fight → story.branch1 → endings.escapeEnding
                                              └─ talk  → story.branch2 → endings.newBeginningsEnding
```

- **Death** means a story function increments `deathCount` (or `combat()` does at 882) and `return`s. Every return passes up the call chain to the main loop at 1814. The loop sees `deathCount > deathCountOld` and calls `dayRestart()`, which resets the day and calls `story.startStory()` again (1080). So each new day runs inside a fresh call from the main loop.
- **Endings** offer "continue" (re-enter the loop through `mechanics.dayRestart()`, called recursively from inside the ending) or "quit" (return). After all 3 endings they offer "play again" (calls `titleScreen()` again) or "quit".

## 2. Mechanics

### 2.1 The action menu (`general.action`, 233–282)
Offered between story events: **check status**, **rest**, **hunt**, **manage resources**, or **help**. Each choice except help uses up the action.
- *Check status* (240) calls `playerStatus()`, which converts the numbers into labels: Health from `hp` (178–185), Hunger (188–195), Insanity (198–205). It also shows HP/20, attack damage, armor and the watch time `tHour`.
- *Rest* (245) heals 10 HP, or tops up to 20 if HP is already 11 or more (250–256).
- *Hunt* (260) needs a spear weapon or a Bow (262), then calls `mechanics.hunt()`.
- *Manage resources* (269) calls `mechanics.manageResources()`.

The opening event gives 3 actions (1126–1131). Later events give 1 each (1149, 1198, 1336, 1482).

### 2.2 Resources and crafting (`manageResources`, 411–569)
Shows the inventory (`invStatus`, 216), then allows **2 actions**, each one either *collect* or *craft*:
- **Collect** (437–463): choose 2 material picks, each giving +2 of sticks, stone or vines. The material's name is appended to the `materials` tuple the first time you pick it, and `materialsNum` is rebuilt at 462.
- **Craft** (464–553): the menu only opens if `(sticks>0 and stone>0) or turtleShell>0 or sticks>=4` (469).

| Item | Cost | Effect | Lines |
|---|---|---|---|
| Stone Dagger | 1 stick + 1 stone | weapon, 1 dmg | 473–485 |
| Wooden Spear | 4 sticks | weapon, 2 dmg, lets you fish | 486–497 |
| Stone Spear | 3 sticks + 3 stone | weapon, 4 dmg, lets you fish | 498–510 |
| Stone Knife | 1 stick + 1 stone | tool; **key item for branch 1** (cuts your bonds) | 511–517 |
| Stone Ax | 2 sticks + 2 stone | tool; **key item for the Escape ending** (raft) | 518–524 |
| Bow | 2 sticks + 2 vines | lets you hunt land animals | 525–531 |
| Shell Armor | 8 turtleshell shards | armor 1 | 532–543 |

Items that only come from the story or from enemy drops: Bone Spear (3 dmg) and Leather Tunic (armor 1) at 1276–1279, Magic Spear (8 dmg, +5 focus) and Magic Tunic (armor 5, +5 heal) at 1429–1432, Steel Sword (6 dmg) and Shield (+3 block) from goblins, Chain Mail (armor 2) from armored zombies, Heavy Armor (armor 4) from armored beasts (744–776).

### 2.3 Hunting and fishing (`hunt`, 292–406)
- Choose *hunt* (needs a Bow, 306) to get a random deer, rabbit, duck or boar, or *fish* (meant to need a spear, 317) to get a fish or turtle.
- After a random 1–10 s wait (327, 346), the game says "Hit enter to shoot!". Pressing ENTER between 0.3 and 0.5 s later is a hit (330–331, 363–375). Too slow or too fast and the animal gets away. A `threading.Timer` prints "You missed!" at 0.5 s (334).
- A hit lowers `hunger`: deer −3, rabbit −1, duck −2, boar −4, fish −1..3, turtle −2 plus 2–4 turtleshell shards (376–398). Hunger is clamped at 0 (401).

### 2.4 Time and hunger (`timeKeeping`, 130–154)
Each call adds 2 hours to `hour` and 1 to `hunger`, then rebuilds the watch string `tHour` (hour 0 = 6:00 AM). It returns early when `hour == 24` or `hunger == 20` (137, 141). The main loop at 1814 also checks `hunger == 20 or hour == 24`, and `dayRestart` has a separate story passage for `restarts == 1` (1013). Together these show that a full day passing, or reaching hunger 20, was meant to restart the loop (see ticket T5).

### 2.5 Combat (`combat`, 575–934)
- **Enemy selection** (602–699) depends on `setting`: *forest* gives fox, wolf, cougar or bear; *mysterious forest* gives goblin, zombie, beast, armored zombie or armored beast; *volcano* gives the final boss "Gaurdian Beast" (100 HP). The *tribe encounter* tribesman is defined but no story code ever sets that setting.
- **Player turn** (716–843): 
  - *attack* deals `weaponDMG` (+ any focus) minus the enemy's `eBlock + eArmor`.
  - *heal* +2 HP (more with the Magic Tunic).
  - *block* +2 (+3 with a Shield), applied against the next enemy attack.
  - *focus* +2 attack for the next attack (+5 with the Magic Spear).
  - *run* succeeds unless the enemy is in `cantRun` (706) or the one per-fight roll `rRun` came up 1 (707).
- **Enemy turn** (856–925): random attack, heal, block or focus. An action the enemy can't use is re-rolled (`cantHeal`, `cantBlock`; the fox can't focus).
- **Results:**
  - Win returns `True` (780), with a 50% chance of loot from goblins and armored enemies.
  - Loss increments `deathCount` and returns `False` (879–884).
  - A successful run returns `None`, which the story treats like a win.
  - Unarmed damage is 0.5 (599–600).

### 2.6 Health and other stats
- `hp` (max 20) carries between fights within a day. It is restored only by *rest* or the combat *heal*.
- `hunger` rises with time and falls by hunting. Apart from the restart trigger described in 2.4, it has no effect on play.
- `insanityLevel` only changes in `dayRestart` (+4 per restart, 972) and is reset to 0 when you choose "continue" at an ending.
- `armor` reduces each enemy hit (865).

### 2.7 Day restarts and insanity (`dayRestart`, 940–1080)
On each restart, `dayRestart`:
- sets `day = 1 + deathCount + restarts` (967);
- resets HP, hunger, time, weapon, armor, inventory and materials (967–992);
- adds **+4 insanity** (972);
- triggers the **Insanity ending** if `insanityLevel >= 20` (995–996), which means on the 5th restart;
- prints a wake-up passage (999–1078): a special one after your first death, a special one for the first non-death restart, otherwise one chosen at random;
- calls `story.startStory()` again.

All knowledge carries over. Only the player's memory of the solution persists between days, which is the point of the time loop.

## 3. Story events and paths (`story`, 1089–1534)

### Prologue and shared route (`intro` 1091, `startStory` 1111)
1. **Event 1** (1119–1136): wake on the beach and get **3 actions** (this is where you gather and craft).
2. **Event 2** (1141–1165): choose *beach* or *forest*. *Beach* gives one more action and +2 h, and can be repeated. *Forest* starts a forest fight; losing it is death.
3. **Event 3** (1170–1208): choose *left* or *right* repeatedly. The "correct" side is re-rolled each time (2/3 left, 1/3 right), and each wrong pick is another forest fight. Then 1 action, then you hear voices: **run** means you are speared and die (1210–1216); **investigate** leads to the choice **fight** (go to branch 1) or **talk** (go to branch 2).

### Branch 1: fight the tribe (1233–1368)
- **4a**: you are knocked out and wake tied to a pole (+6 h). The tribe takes everything except the Stone Knife (1272).
  - Without a **Stone Knife**: burned alive (1285–1294).
  - With one: you cut free, grab a Bone Spear and Leather Tunic, and flee (1271–1283).
  - *(Currently this whole branch crashes at 1269; see T1.)*
- **5a**: *straight* means speared (death). *left* means you run into a tree and are killed (death). *right* means you hide and reach an unfamiliar beach.
- **6a**: you get 1 action. You need a **Stone Ax** in your inventory (you can craft it now) **and** **vines ≥ 4**. Vines are not taken at the capture, so you can gather them before.
  - With both: you build a raft and reach the **Escape ending**.
  - Ax but too few vines: death.
  - No ax: death.

### Branch 2: talk to the tribe (1373–1534)
- **4b**: you are welcomed into the village.
- **5b**: choose *village* or *forest*. *Village*: an elder gives you the **Magic Spear and Magic Tunic** (1422–1437). *Forest*: no gear.
- The **mysterious forest** fight comes next (1441–1447).
- **6b**: choose *cave* or *forest*. *Forest* is meant to give one extra fight first; currently the answer you type is ignored (see T4). In the cave you inspect the wall 4 times and find a mural of the burning watch.
- 1 action, then **7b**: a volcano boss fight against the Gaurdian Beast. Win (or currently, run away; see T3), throw the watch into the lava, and get the **New Beginnings ending** (8b, 1509–1534).

## 4. Endings (`endings`, 1541–1807)
There are 3 endings. Each is counted once through its flag (31–35); `volcanoDeathEnding` is declared but never used.

| Ending | How to reach it | Lines |
|---|---|---|
| **Insanity** | Survive to the 5th day restart (deaths count) so that `insanityLevel` reaches 20 | 1542–1656, triggered at 995 |
| **Escape** | Branch 1: Stone Knife before the capture, go *right* at 5a, then a Stone Ax and 4+ vines at 6a | 1658–1733, called at 1368 |
| **New Beginnings** | Branch 2: survive the mysterious-forest fight and beat the volcano boss | 1735–1807, called at 1534 |

While you have fewer than 3 endings, each ending offers *continue* (insanity reset to 0, then `dayRestart`) or *quit*. Once you have all 3, it offers *play again* or *quit*.

## 5. Main player strategies
- **Fastest win (New Beginnings):** in Event 1, collect sticks and stone and craft a spear. Talk to the tribe, take the *village* gear, and the Magic Spear (8 dmg) makes the mysterious forest and the boss winnable.
- **Escape:** in Event 1, collect sticks, stone and vines (twice), and craft a **Stone Knife**. Collect more vines in later actions so you have ≥ 4. Fight the tribe, go *right*, and at 6a collect sticks and stone and craft a **Stone Ax**.
- **Insanity:** die (or later restart) repeatedly. The 5th restart triggers it.
- **Common deaths:** losing any fight, *run* at the voices, a missing knife, ax or vines in branch 1, and *straight*/*left* at 5a.
