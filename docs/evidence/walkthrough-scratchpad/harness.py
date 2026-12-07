"""Loads main_copy.py (minus the auto-run lines) into a namespace with
time.sleep / os.system stubbed, scripted input() and scripted random.randint."""
import sys, time as _time, types, random as _random, builtins, traceback, warnings
warnings.filterwarnings("ignore")
HERE = __file__.rsplit("/", 1)[0]
SRC = open(HERE + "/main_copy.py").read().split("#Runs the Code")[0]

class Out(Exception): pass

def load(inputs, rand=None):
    ns = {"__name__": "game"}
    exec(compile(SRC, "main_copy.py", "exec"), ns)
    q = list(inputs)
    def fake_input(prompt=""):
        print(prompt, end="")
        if not q:
            raise Out("ran out of scripted input")
        v = q.pop(0)
        if isinstance(v, tuple):  # (text, delay) -> real wait, for reaction timer
            _time.sleep(v[1]); v = v[0]
        print("<<" + v + ">>")
        return v
    builtins.input = fake_input
    tmod = types.SimpleNamespace(sleep=lambda s: None, time=_time.time)
    ns["time"] = tmod
    ns["os"] = types.SimpleNamespace(system=lambda c: None)
    rq = list(rand or [])
    def randint(a, b):
        if rq:
            v = rq.pop(0)
            assert a <= v <= b, (a, b, v)
            return v
        return _random.randint(a, b)
    ns["random"] = types.SimpleNamespace(randint=randint)
    ns["textDisplay"] = "auto"
    return ns

def run(title, fn):
    print("\n" + "=" * 20, title, "=" * 20)
    try:
        fn()
    except Out as e:
        print("[harness] stopped:", e)
    except Exception:
        traceback.print_exc(file=sys.stdout)
