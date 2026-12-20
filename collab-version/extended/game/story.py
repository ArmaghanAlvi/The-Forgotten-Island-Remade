"""Story events: intro, restart passages, the shared opening, branch 1 and branch 2.

Each story function returns an outcome for game.flow:
  "death"           the player died (death_count was already increased)
  "escape"          reached the Escape ending
  "new_beginnings"  reached the New Beginnings ending
When the day runs out (12:00 AM) or hunger reaches 20, game.state.TimeUp is raised
instead, from wherever it happens (T11); game.flow catches it.

Story time (T11): each former timeKeeping() call is story_time(state), +1 hour (+2 while
Starving), placed once the last story line of its sequence has finished. Story lines go
through tell(), which applies the sanity glitches (only story lines, never prompts,
choices, menus, combat messages or endings).
"""
from __future__ import annotations

import random

from game import mechanics, perks
from game.mechanics import (actions, glitch_line, knockout_time, pass_time, story_time,
                            torches)
from game.state import MINDFUL, TimeUp, _fresh_materials


CUT_VINES = 4      # Extended: cut in the bushes while hiding from the tribe (Event 5a)


def tell(ui, state):
    """ui.story, with the sanity glitch lines applied (game.mechanics.glitch_line)."""
    def story(text: str, delay: float) -> None:
        ui.story(glitch_line(state, text), delay)
    return story


def intro(ui, state) -> None:
    ui.clear_story()
    ui.set_scene("beach")
    s = tell(ui, state)
    s("You wake up laying on sand. You get up and look around, not recognising your surroundings.", 3)
    s("You seem to be on the beach of an island.", 3)
    s("There is a forest next to the beach, and on the other side is just ocean.", 3)
    s("You look out to sea and strain your eyes, hoping to see something. A boat or ship maybe.", 0)
    ui.dots(3)
    s("Nothing.", 3)
    s("You strain your memory, trying to remember how you got here.", 3)
    s("And then you realize that you can't remember anything at all.", 3)
    s("Not a single memory.", 4)
    s("You take inventory of what you have, and realize that you don't have anything with you other than what you are wearing.", 3)
    s("You have your clothes and an old brass, analog wristwatch.", 3)
    s("You check the time.", 3)
    s("It is 6:00 AM. A small box on the left side says the date. It reads 3/14/22", 5)


def _restart_random_1(s) -> None:
    s("You open your eyes and find yourself on the beach.", 2)
    s("The same one as always. You already knew that that would happen.", 3)
    s("The question is, how do you make it stop?", 3)


def _restart_random_2(s) -> None:
    s("You slowly crack your eyes open, squinting against the glare of the Sun.", 2)
    s("You expected this to happen.", 1.5)
    s("You are on the beach again.", 1.5)
    s("You check your watch, and the small box reads 3/14/22.", 3)
    s("Of course it does.", 3)


def restart_text(ui, state) -> None:
    """The passage at the start of a new day; which one depends on deaths and restarts."""
    s = tell(ui, state)
    if state.death_count == 1 and state.ending_count == 0:
        s("Your eyes fly open and you get up with a startled cry.", 2)
        if state.last_end == "starved":
            # Extended: the first death was by hunger
            s("You clutch your stomach, feeling a phantom pain.", 2)
            s("And yet the pangs have subsided.", 3)
            s("You should be dead. You \x1B[3mremember\x1B[0m dying.", 3)
        else:
            s("You rip off your shirt and feel for your wounds.", 2)
            s("They're gone. Vanished. Simply not there. It makes no sense.", 3)
            s("You should be dead. You \x1B[3mremember\x1B[0m dying.", 3)
            s("And yet there isn't even a scar.", 3)
        s("You check your watch to see what time it is.", 3.5)
        s("What you see in the small box that tells the date makes your heart stop.", 4)
        s("It reads 3/14/22.", 4)
    elif state.restarts == 1 and state.ending_count == 0:
        # Extended: the first midnight reset
        s("You stare blankly into the sky.", 2)
        s("...blue? Was it day time?", 2)
        s("You sit up slowly...is this the beach?", 2.5)
        s("You rub your eyes. You must be going crazy. Just moments ago you were\u2014", 3)
        s("You catch sight of the watch while lowering your hands.", 3)
        s("What you see in the small box that tells the date makes your heart stop.", 4)
        s("It reads 3/14/22.", 4)
    else:
        r_string = random.randint(1, 3)
        if r_string == 1:
            _restart_random_1(s)
        elif r_string == 2:
            _restart_random_2(s)
        elif state.day >= 4:
            s("You open your eyes, not surprised by what you see.", 2)
            s("Sand.", 2)
            s("You already know what your watch will read so you don't even bother checking.", 3)
        elif random.randint(1, 2) == 1:
            _restart_random_1(s)
        else:
            _restart_random_2(s)
    ui.dots(3)
    if state.raft_death:
        raft_memory(ui, state)


RAFT_MEMORY = (
    "You look out over the ocean.",
    "You had been close.",
    "So close.",
    "If only you could've chopped and bound some logs, built something to float.",
    "You might have been able to get off this forsaken island.",
)


def raft_memory(ui, state) -> None:
    """T9: after dying at the unfamiliar beach without a way to build the raft (Event 6a),
    the next restart passage is followed by this memory. Plays once per such death.
    (The restart passage's dots come right before it.)"""
    s = tell(ui, state)
    for line in RAFT_MEMORY:
        s(line, 3)
    ui.dots()
    state.raft_death = False


def start_story(ui, state) -> str:
    """Events 1-3, shared by every route. Ends by sending the player down branch 1 or 2."""
    s = tell(ui, state)

    # Event 1
    s("A pang of hunger hits your stomach, and You feel like you haven't eaten for days.", 3)
    s("You realize that if you want to survive, you need to start moving.", 3)
    s("You need to food and a way off of this island.", 3)
    s("Food is definitely a priority. However, you don't recognise any plants here.", 3)
    s("You need to hunt, but you don't have any hunting weapons.", 3)
    s("Looks like you'll have to make some.", 4)

    ui.log("You can make 3 actions.")
    actions(ui, state, 3)
    ui.log("You have used your 3 actions.")
    ui.wait_continue()

    story_time(state)

    # Event 2
    ui.clear_story()
    s("As time passes, you realize that simply surviving isn't enough.", 3)
    s("You need to figure out who you are, where you are, how you got here, and how to get back to civilization.", 3)
    s("You should probably start by exploring.", 3)

    while True:
        choice = ui.choose("Where do you want to go?", ["Beach", "Forest"])
        if choice == "Beach":
            s("You decide to stay on the beach for a little longer.", 2)
            extra = {WALK: walk_the_beach} if state.minutes >= WALK_FROM else None
            if actions(ui, state, extra=extra) != WALK:
                story_time(state)            # a walk takes its own hour instead
            s("You wonder if you should begin exploring.", 2)
        else:
            state.setting = "forest"
            break
    ui.set_scene("forest")
    s("You decide to explore the forest to see if you can find anything useful.", 3)
    s("As you walk between the trees, filtered sunlight occasionally breaking through the canopy and splashing onto your face, you hear the sounds of nature all around you.", 6)
    s("You hear small animals skittering through the undergrowth, and larger animals rustling through the forest.", 4)
    s("It would probably be best to stay away from those.", 3)
    s("You hear something crashing through the undergrowth.", 3)
    s("Too late. Looks like one of those larger animals found you.", 3)
    if mechanics.combat(ui, state) == "lose":
        return "death"
    story_time(state)

    # Event 3
    ui.clear_story()
    s("You look around and are met with unfamiliar surroundings.", 3)
    s("That fight had led you pretty far from the beach.", 3)
    s("You can't even see it from between the trees anymore.", 3)
    s("Nor can you feel the gentle breeze that blew from its direction.", 3)
    s("You've lost your sense of direction, and need to choose a path to follow.", 3)

    while True:
        choice = ui.choose("Which way do you want to go?", ["Left", "Right"])
        correct_choice = "left" if random.randint(1, 3) in (1, 2) else "right"
        if choice.lower() == correct_choice:
            break
        s("You turn to the " + choice.lower() + " and begin walking.", 3)
        if mechanics.combat(ui, state) == "lose":
            return "death"
        s("You are lost again and need to choose a direction to travel in.", 3)
    s("You turn to the " + choice.lower() + " and begin walking.", 3)
    s("You walk deeper and deeper into the forest, and have a feeling that you're not going towards the beach.", 3)

    s("After a while, you decide to take a break, but you want to do something useful", 3)
    actions(ui, state)
    ui.wait_continue()

    s("Afterwards, you continue to walk", 3)
    s("Eventually, you hear something rustling about 10 feet from your current location.", 3)
    s("You hear voices coming from that direction. Human voices.", 3)
    s("You crouch and look closer.", 3)

    choice = ui.choose("Do you want to run or investigate?", ["Run", "Investigate"])

    story_time(state)

    if choice == "Run":
        s("You turn around and flee. It's better that you don't get involved.", 3)
        s("However, your movement alerts the tribesmen, and thinking that you are an animal, they cast their spears and arrows in your direction.", 3)
        s("You are hit in three spots and you fall to the ground.", 3)
        s("You hear alarmed voices as the hunting party catches up to you, but your vision is already going black.", 3)
        state.death_count += 1
        return "death"

    s("You slowly creep towards the group of people. They are wearing tribal clothing and are carrying hunting equipment.", 3)
    choice = ui.choose("What do you want to do?", ["Fight", "Talk"])
    if choice == "Fight":
        return branch1(ui, state)
    return branch2(ui, state)


# ---------------------------------------------------------------------------------------
#                                       Branch 1
# ---------------------------------------------------------------------------------------
def branch1(ui, state) -> str:
    s = tell(ui, state)

    # Event 4a
    ui.clear_story()
    s("You get up and approach the group quickly and aggressively, hoping to steal some of their weapons and supplies", 3)
    s("However, you underestimated the group's size", 3)
    s("It is a hunting party of around 7-8 people", 3)
    s("You try attacking one now that you've already come this far, but someone hits you on the head with something blunt.", 3)
    s("You black out immediately.", 3)
    ui.dots(7)

    knockout_time(state)                 # +3 hours: you're carried, so never doubled
    state.setting = "village"
    ui.set_scene("tribe_camp")
    s("You wake up, tied to a wooden pole, your head pounding.", 3)
    s("You are in a small village, with people in tribal clothing bustling about, doing their daily chores. Some cast you curious glances.", 3)
    s("You look to the center of the camp. A group of tribesmen seem to be constructing a large fire.", 3)
    s("You feel around and you realize that the tribespeople took everything you had.", 3)

    if "Stone Knife" not in state.inventory:
        s("You struggle helplessly against your bonds trying to get out. If only you had a way to cut them.", 3)
        s("Eventually you feel the wooden pole being picked up.", 3)
        s("Realizing what was about to happen, you struggle and kick, but it's no use.", 3)
        s("The pole is hoisted up, and thrown into the fire, taking you along with it", 3)
        s("You let out screams of agony as you watch your skin began to burn and shrivel", 3)
        s("This is the end for you. Here is where you die.", 3)
        s("The pain overwhelms you and everything goes black", 3)
        state.death_count += 1
        return "death"

    state.inventory = ("Stone Knife",)
    state.materials = _fresh_materials()     # Extended: they took your materials too
    s("However, they seem to have missed the small stone knife you made", 3)
    s("You use your knife to cut yourself free, and you run towards the village entrance.", 3)
    s("On the way, you grab a leather tunic and a bone spear", 3)
    state.weapon = "Bone Spear"
    state.weapon_dmg = 6                 # Extended: as strong as a crafted Bone Spear
    state.armor_name = "Leather Tunic"
    state.armor = 1

    ui.set_scene("forest")
    s("You make it out of the village, but you hear shouts and footsteps thundering behind you.", 3)
    story_time(state)
    state.setting = "forest"

    # Event 5a
    ui.clear_story()
    s("As you run, you realize you need to lose the tribe, at least for a little while.", 3)
    choice = ui.choose("Which way do you want to go?", ["Straight", "Right", "Left"])
    if choice == "Straight":
        s("The tribespeople know this forest better than you.", 3)
        s("They chase you for a while, gaining on you slowly but surely.", 3)
        s("Eventually one of them gets within throwing distance of you.", 3)
        s("The tribesman draws back his hand and throws it straight at your back", 3)
        s("It burrows itself into your body and you see a tip protruding from the right side of your chest", 3)
        s("Seconds later another appears where your heart was supposed to be.", 3)
        s("You fall to the ground, blood gurgling from your lips", 3)
        s("You curse your idiocy as everything goes black", 3)
        state.death_count += 1
        return "death"
    elif choice == "Left":
        s("You turn left and run straight into a tree.", 3)
        s("So much for getting away.", 3)
        s("Your head is spinning as you get up, and you wobble a few steps, trying to continue running.", 3)
        s("However, the tribesmen had caught up to you while you had been dazed.", 3)
        s("One of them threw their spear at your heart while the other shot an arrow at your neck.", 3)
        s("You don't even know which one killed you first.", 3)
        state.death_count += 1
        return "death"

    s("You look back and see glimpses of the tribesmen through the trees.", 2.5)
    s("You realize that they will soon outrun you, so while they are still far enough away that they can't see you properly, you throw yourself to the right.", 4)
    s("You land in a patch of bushes, and a half a minute later, you hear footsteps thunder past you.", 2.5)
    s("You wait until you can no longer hear their footsteps", 2)
    s("While you wait, you use your knife to quietly cut some of the vines tangled in the bushes.", 3)
    state.materials["vines"] += CUT_VINES
    ui.notice("+" + str(CUT_VINES) + " vines")
    ui.close_menu()
    ui.dots(3)
    s("Once you can no longer hear your pursuer's footsteps, you keep running on your new path to the right.", 3)
    ui.set_scene("unknown_beach")
    s("You eventually end up on an unfamiliar beach", 3)
    story_time(state)
    state.setting = "beach"

    # Event 6a
    s("You have a little bit of time to make final preparations before you leave this island.", 3)
    actions(ui, state)

    if "Stone Ax" in state.inventory:
        s("You need to find a way to get off of this island.", 3)
        s("Suddenly, you have an idea.", 3)
        s("You take your stone ax and began chopping down some trees.", 3)
        if state.materials["vines"] >= 4:
            s("You take the vines you cut earlier and use them to bind the logs together, making a raft.", 3)
            ui.set_scene("ocean")
            s("Just as you begin to push off from the shore, the tribesmen catch up.", 3)
            s("One of them shouts something in a different language, and they rush to shore and begin shooting arrows at you.", 3)
            s("Thankfully, they miss, and soon, you are out of range.", 3)
            return "escape"
        s("Your heart falters when you realize that you don't have anything to bind your logs with.", 3)
        s("You look around wildly, trying to find some good vines, but then you hear a rustling in the trees.", 3)
        s("The tribe had tracked you and caught up.", 3)
        s("An arrow flies through the forest and fills your vision before everything goes black.", 3)
        state.death_count += 1
        state.raft_death = True          # failed the raft escape: remembered next restart
        return "death"

    s("Your heart beats rapidly as you realize that you need to build a raft to get off of this island", 3)
    s("After a few seconds, however, you realize that you don't have an ax.", 3)
    s("You mentally kick yourself for not being better prepared", 3)
    s("Then, you hear shouting coming through the trees.", 3)
    s("The tribesmen had tracked you.", 3)
    s("You try running, but a few seconds later, multiple spears and arrows pepper your back.", 3)
    s("You fall to the ground, struggling for breath as your life's blood seeps into the sand.", 3)
    s("You go still and everything goes black.", 3)
    state.death_count += 1
    state.raft_death = True              # failed the raft escape: remembered next restart
    return "death"


# ---------------------------------------------------------------------------------------
#                                       Branch 2
# ---------------------------------------------------------------------------------------
def branch2(ui, state) -> str:
    s = tell(ui, state)

    # Event 4b
    ui.clear_story()
    s("You approach cautiously, your hands in the air to show that you don't have anything with you.", 3)
    s("The moment you appear in the clearing the hunting party was resting in, 4 bows are aimed at your chest", 3)
    s("You speak slowly and carefully, saying that you mean no harm", 3)
    s("They seem to get the message, and lower their bows.", 3)

    state.setting = "village"
    s("They gather around you, and escort you all the way back to their village, bringing along the animals they hunted.", 3)
    ui.dots(3)

    ui.set_scene("village")
    s("You are taken straight to the village leader.", 3)
    s("He explains that he and a few of the elders had met an English-speaking man who had washed up on their island in the past.", 3)
    s("He allows you to become part of the tribe, and introduces you to the rest of the village.", 3)
    s("You are given a small hut to live in, which is fairly generous seeing that they had just met you.", 3)

    if state.day == 1:
        s("However, there is something not quite right about this island, and you want to explore to figure out what that thing is.", 3)
    else:
        s("However, there is still the issue of the time loop. All of this will be reset by the end of the day.", 3)

    story_time(state)

    # Event 5b
    choice = ui.choose("Where do you want to go? To the forest, or the village?", ["Village", "Forest"])
    if choice == "Village":
        s("You wander the village, looking for anything useful to help you.", 3)
        s("You realize that this is your home now, and that you should try to help", 3)
        s("As you prepare to leave to search for clues, an old man calls out to you, in English.", 3)
        s("He must be one of the elders that the leader had spoken of.", 3)
        s("The man says that he can tell that you are about to do something to help this island and its people greatly, and that he wants to aid you.", 3)
        s("He gives you a Magic Tunic (+5 armor, +5 heal) and a Magic Spear (+8 attack, +5 focus).", 3)
        state.weapon = "Magic Spear"
        state.weapon_dmg = 8
        state.armor_name = "Magic Tunic"
        state.armor = 5
        ui.dots(3)
        s("You thank the old man and leave the village.", 3)
        story_time(state)

    ui.set_scene("forest")
    s("You travel through the forest for a while, and you notice that it is getting a little misty.", 3)
    ui.set_scene("mysterious_forest")
    s("The trees begin looking old, black, and gnarled.", 3)
    state.setting = "mysterious forest"
    s("Suddenly, something comes crashing through the forest.", 3)
    if mechanics.combat(ui, state) == "lose":
        return "death"

    story_time(state)

    # Event 6b
    s("Your fight brought you deeper into the forest.", 3)
    s("You see a small cave entrance in a nearby rock face. There might be something useful in there.", 3)

    choice = ui.choose("Where do you want to explore?", ["Cave", "Forest"])
    if choice == "Forest":
        s("You decide to explore the forest a little more", 3)
        if mechanics.combat(ui, state) == "lose":
            return "death"
        story_time(state)                # the forest detour: +1 hour like the others

    ui.set_scene("cave")
    s("You look inside the cave, and find odd markings on the wall", 3)
    if torches(state):
        s("You hold up your torch, and the markings come into clear view.", 3)

    for i in range(0 if torches(state) else 3):     # Extended: a torch skips the map
        ui.wait_continue("Inspect more closely")
        s("It seems to be a map of how to get to a grove in the forest.", 3)
        s("You don't quite understand how this could help you.", 3)

    ui.wait_continue("Inspect more closely")
    s("Aha! You found something different. There is a depiction of an analog wristwatch on fire. The watch looks vaguely familiar...", 3)
    s("You look at the watch on your wrist. It is identical to the watch in the image on the wall.", 3)
    ui.set_scene("mysterious_forest")
    s("You know what you must do. You go outside and look over the trees", 3)
    s("You see a tall volcano in the center of the island, and make your way towards it.", 3)
    s("On the way, you decide to take a break, but you want to do something useful.", 3)

    actions(ui, state)

    ui.wait_continue()
    story_time(state)
    ui.clear_story()

    # Event 7b
    ui.set_scene("volcano")
    s("Afterwards, you continue towards/up the volcano.", 3)

    state.setting = "volcano"
    s("Eventually, you reach the top and when you are about 20 feet from the lip of the volcano, you begin to take off the watch.", 3)
    s("The moment you do so, you hear a loud roar boom through the forest, and a massive beast bounds out of the trees.", 3)
    s("You need to fight it so that you can get the watch into the volcano", 3)

    if mechanics.combat(ui, state) == "lose":
        return "death"

    s("Your body dripping with blood, both the beast's and your own, you drop to your knees, exhausted.", 3)
    s("You pick that wretched watch up from where you dropped it, and you hurl it into the volcano.", 3)
    s("The second the watch touches the bubbling lava, it explodes into a blinding flash of light.", 3)
    s("You let out a relieved sigh, and turn around to head back to the village.", 3)
    ui.dots(3)

    # Event 8b
    ui.set_scene("village")
    s("You arrive at the village, injured but alive.", 3)
    s("The village healers tend to your wounds.", 3)
    if state.day > 1:
        s("You wait for the end of the day, hoping that it worked.", 3)
        s("Hoping that the day doesn't restart.", 3)
        s("As you wait you fall asleep.", 3)
    else:
        s("Your eyelids slowly droop down over your eyes, and you fall asleep.", 3)

    ui.dots(3)

    s("You wake up in the healer's house, covered in bandages.", 3)
    if state.day > 1:
        s("You look at your hand and no longer see the watch.", 3)
        s("It worked! The day didn't restart!", 3)

    s("You lean back into the bed of furs and cloth, making yourself comfortable.", 3)
    s("You fall asleep immediately, content.", 3)

    ui.dots(5)
    return "new_beginnings"


# ---------------------------------------------------------------------------------------
#                       Extended: the beach secret (the Mindful perk)
# ---------------------------------------------------------------------------------------
# Stay on the beach all day. From 8 PM the beach's action menu has a fourth option, "Walk
# the beach": a story line and one hour, like a rest without the heal. A walk chosen at
# 11 PM or later plays the passage below instead (no time passes while it shows), lets the
# watch run to 11:59 PM, and ends the day with the midnight reset, which unlocks Mindful.
# Nothing in the game hints at any of it.
WALK = "Walk the beach"
WALK_FROM = 14 * 60              # 8:00 PM (minutes since 6:00 AM)
WALK_MINUTES = 60
SECRET_FROM = 17 * 60            # 11:00 PM
SECRET_LAST_MINUTE = 18 * 60 - 1  # 11:59 PM
DOT_MINUTES = 5                  # game minutes per "." line (ui.dots)...
DOT_SECONDS = 1.0                # ...each shown this long
WALK_TEXT = ("You decide to walk along the beach. The stars sparkle down from above you, "
             "and their reflections in the ocean sparkle back.")
SECRET_ENDS = (
    "What a peculiar shell. You pick it up, and blow, listening to the beautiful sound as\u2014",
    "You look over the water. A beautiful fish arcs through the air jumping up and splashing back down as you\u2014",
    "A colorful bird perches on a nearby tree. It sings a mournful tune, softly, while you\u2014",
)


def walk_the_beach(ui, state) -> None:
    """The "Walk the beach" action: the walk line in the story pane, the menu away for a
    rest's pause (ui.walk), then one hour (never doubled). At 11 PM or later, the secret."""
    if state.minutes >= SECRET_FROM:
        beach_secret(ui, state)
    ui.log(WALK_TEXT)
    ui.walk()
    pass_time(state, WALK_MINUTES)        # may reach midnight: an ordinary reset


def beach_secret(ui, state) -> None:
    """"It wouldn't be so bad to stay here forever." Ends the day (TimeUp("midnight"))
    with Mindful unlocked; game.flow announces it after the reset. The clock is frozen
    while the lines show; only the dots move the watch (with no hunger), to 11:59 PM."""
    paused = state.clock_paused
    state.clock_paused = True
    try:
        ui.close_menu()
        ui.clear_story()
        ui.story("The beach is quite beautiful at night.", 3)
        ui.story("It wouldn't be so bad to stay here forever.", 3)
        if state.death_count >= 1:
            ui.story("It was better than the blood and pain.", 3)
        if state.death_count >= 3:
            ui.story("After everything, don't you deserve some rest?", 3)
        count = -(-(SECRET_LAST_MINUTE - state.minutes) // DOT_MINUTES)   # rounded up
        if count > 0:
            ui.dots(count, DOT_SECONDS,
                    each=lambda i: state.set_clock(state.minutes + DOT_MINUTES))
        ui.story("...what is that?", 3)
        ui.story(random.choice(SECRET_ENDS), 4)
    finally:
        state.clock_paused = paused
    perks.unlock(state, MINDFUL)
    raise TimeUp("midnight")
