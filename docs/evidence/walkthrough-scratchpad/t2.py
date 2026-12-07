from harness import load, run
def mk(inputs):
    def f():
        ns = load(inputs)
        ns["day"] = 2
        ns["mechanics"].combat = lambda: (print("[harness] combat setting=" + ns["setting"]) or True)
        ns["general"].action = lambda: None
        ns["endings"].newBeginningsEnding = lambda: print("[harness] newBeginningsEnding reached")
        ns["story"].branch2()
    return f
run("5b=forest, 6b=cave typed", mk(["forest", "cave", "", "", "", "", ""]))
