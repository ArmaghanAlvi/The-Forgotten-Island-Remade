from harness import load, run

def t_branch1_crash():
    ns = load([])
    ns["inventory"] = ("Wristwatch", "Stone Knife")
    ns["story"].branch1()
run("T branch1 storyLine crash", t_branch1_crash)

def t_boss_run():
    # setting volcano; rRun=2 -> run succeeds
    ns = load(["run", ""], rand=[2])
    ns["setting"] = "volcano"
    r = ns["mechanics"].combat()
    print("[harness] combat returned:", r)
run("T run from final boss", t_boss_run)

def t_enemy_heals_on_attack():
    # goblin (r=6), rRun=1; player attack, enemy focus (4), player attack again
    ns = load(["attack", "", "attack", ""], rand=[6, 1, 4])
    ns["setting"] = "mysterious forest"
    ns["mechanics"].combat()
run("T unarmed attack heals armored enemy", t_enemy_heals_on_attack)

def t_focus_sticks():
    # fox r=1, rRun=2; focus; fox attacks (1); attack kills (4+2=6>=5); drop roll
    ns = load(["focus", "", "attack", ""], rand=[1, 2, 1, 2])
    ns["setting"] = "forest"; ns["weapon"] = "Stone Spear"; ns["weaponDMG"] = 4
    ns["mechanics"].combat()
    print("[harness] weaponDMG after fight:", ns["weaponDMG"])
run("T focus on killing blow is permanent", t_focus_sticks)

def t_tunic_heal():
    # fox, enemy always attacks (blocked by armor 5)
    ns = load(["heal", "", "heal", "", "heal", ""], rand=[1, 2, 1, 1, 1])
    ns["setting"] = "forest"; ns["invArmor"] = "Magic Tunic"; ns["armor"] = 5; ns["hp"] = 1
    ns["mechanics"].combat()
run("T Magic Tunic heal grows", t_tunic_heal)

def t_insanity_quit():
    ns = load(["quit"])
    ns["insanityLevel"] = 16
    ns["story"].startStory = lambda: print("\n[harness] story.startStory() CALLED -> a new day starts")
    ns["mechanics"].dayRestart()
run("T insanity ending quit still restarts", t_insanity_quit)

def t_bow_gate():
    ns = load(["collect", "sticks", "vines", "craft", "collect", "stone", "sticks"])
    ns["mechanics"].manageResources()
run("T can't craft bow with 2 sticks + 2 vines", t_bow_gate)

def t_dagger_no_stone():
    ns = load(["craft", "stone dagger", "collect", "sticks", "sticks"])
    ns["sticks"] = 4; ns["materials"] = ("sticks",)
    ns["mechanics"].manageResources()
    print("[harness] stone =", ns["stone"], " weapon =", ns["weapon"])
run("T stone dagger without stone", t_dagger_no_stone)

def t_material_display():
    ns = load(["collect", "stone", "vines", "collect", "vines", "vines"])
    ns["mechanics"].manageResources()
    print("[harness] actual sticks/stone/vines:", ns["sticks"], ns["stone"], ns["vines"])
    ns["general"].invStatus()
run("T materials list shows wrong counts", t_material_display)

def t_fish_with_bow_only():
    # fish, animal fish(0), delay 1, react after 0.4s, fish amount 3
    ns = load(["fish", ("", 0.4)], rand=[0, 1, 3])
    ns["inventory"] = ("Wristwatch", "Bow"); ns["hunger"] = 18
    ns["mechanics"].hunt()
    print("[harness] hunger now", ns["hunger"], "| hungerStatus var:", ns["hungerStatus"])
run("T fish with only a bow + stale hunger status", t_fish_with_bow_only)

def t_beach_forever():
    ns = load([""] + ["beach"] * 12 + ["forest"])
    ns["general"].action = staticmethod(lambda: None)
    def fake_combat():
        print("\n[harness] reached forest fight; hour =", ns["hour"], "hunger =", ns["hunger"], "tHour =", ns["tHour"])
        return False
    ns["mechanics"].combat = fake_combat
    ns["story"].startStory()
run("T hour 24 / hunger 20 never restart the day", t_beach_forever)

def t_branch2():
    ns = load(["village", "forest", "", "", "", ""], rand=[])
    ns["day"] = 2
    ns["mechanics"].combat = lambda: (print("[harness] combat") or True)
    ns["general"].action = lambda: None
    ns["endings"].newBeginningsEnding = lambda: print("[harness] newBeginningsEnding reached")
    ns["story"].branch2()
run("T cave/forest prompt ignored + day<1 text", t_branch2)
