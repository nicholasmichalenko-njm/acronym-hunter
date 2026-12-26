"""4.353.2: two saves of an effort's settings at the same moment. The app writes the effort's file for the macros on its
own thread, and that saves settings too; a page saving at that moment used the same temporary file, so one save failed
with an error on the screen, or one of the two settings was lost without a word.

Run from the project folder: python tests/test_twosaves43532.py"""
import os
import sys
import tempfile
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import workspace as W                                                 # noqa: E402

bad = []
N, WHO = 60, ("page", "macros", "add")


def check(what, ok, more=""):
    print("PASS" if ok else "FAIL", what, "" if ok else more)
    if not ok:
        bad.append(what)


def together(fn):
    errors, gate = [], threading.Barrier(len(WHO))

    def run(who):
        gate.wait()
        for i in range(N):
            try:
                fn(who, i)
            except Exception as e:
                errors.append(f"{type(e).__name__}")
    ts = [threading.Thread(target=run, args=(w,)) for w in WHO]
    [t.start() for t in ts]
    [t.join(60) for t in ts]
    check("no save is still waiting on another", not any(t.is_alive() for t in ts))
    return errors


with tempfile.TemporaryDirectory() as d:
    # each thread has its own Workspace on the same folder, as the app's background work can
    wss = {w: W.Workspace(d) for w in WHO}
    errors = together(lambda who, i: wss[who].set(f"{who}{i}", i))
    check("settings saved from three threads at once: none fails", not errors, sorted(set(errors)))
    got = wss["page"].settings()
    lost = [f"{w}{i}" for w in WHO for i in range(N) if got.get(f"{w}{i}") != i]
    check("... and every one of them is kept", not lost, f"{len(lost)} of {N * len(WHO)} lost")

    p = os.path.join(d, "sub", "one.json")
    errors = together(lambda who, i: W.write_json(p, {"who": who, "text": who * 4000}))
    check("one file written from three threads at once: none fails", not errors, sorted(set(errors)))
    one = W.read_json(p)
    check("... and it is one whole save, not two mixed", one and one["text"] == one["who"] * 4000)
    check("no temporary file is left behind", not [f for _r, _d, fs in os.walk(d) for f in fs if f.endswith(".tmp")])

print("TWO SAVES 43532", "FAIL" if bad else "PASS", f"({6 + 1 - len(bad)}/7)")
sys.exit(1 if bad else 0)
