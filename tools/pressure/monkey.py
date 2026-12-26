"""Random use of the real app: buttons pressed out of order, in the middle of a task, with files a person could pick.

    python tools/pressure/monkey.py --corpus FOLDER --out FOLDER --seeds 1-8 --steps 400 [--jobs 3]
    python tools/pressure/monkey.py --corpus FOLDER --out FOLDER --replay FOLDER/seed3/walk.json

Every action is written down before it is done, so a crash, an error or a freeze can be played back from its walk. The
same seed does not promise the same walk (the app's own timing moves the choices); the walk file does the repeating.
Findings are deduplicated by the last line of the error and where it was raised. Development only."""
import argparse
import concurrent.futures
import json
import os
import random
import shutil
import subprocess
import sys
import tarfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drive
import run as R

FILES = ("Section L Instructions to Offerors.docx", "Section M Evaluation Factors.pdf", "Attachment J-3 CDRL.xlsx",
         "A2614 Vol I Technical - Author draft.docx", "A2614 Vol II Management - Red team.docx", "Empty - zero bytes.docx",
         "Corrupt - truncated Word file.docx", "A2614_Fig_C2RS-ConOps_v1.png", "C2RS Kickoff meeting notes.docx",
         "Global Acronyms (seed).xlsx", "C2RS Industry Day Briefing.pptx", "Team Template.dotx")
WORDS = ("Test", "", "GN&C", "a very long line of words that goes on and on " * 8, "2027-01-15", "0", "-1", "\u0394V \u03bcm caf\u00e9", "<b>x</b>",
         "C:\\Temp\\x", "'; --")
KEYS = ("Escape", "Return", "Tab", "Delete", "Ctrl+Z", "Ctrl+F", "Ctrl+K", "Ctrl+A", "Down", "PageDown", "F1", "F5", "Space")
LEAVE = ("restart stationkeeper", "save a report")       # ends the walk without telling anything


def choose(ui, rnd):
    """The next action as plain data, from what is on the screen."""
    if ui.ask(ui._file_window) is not None:
        return ["cancel"] if rnd.random() < 0.2 else ["file", rnd.choice(FILES)]
    parts = [(k, t) for k, t, on in ui.screen() if on and drive.plain(t) and not any(x in drive.plain(t) for x in LEAVE)]
    if not parts:
        return ["key", "Escape"]
    if any(drive.plain(t) == "keep working" for _k, t in parts):
        return ["click", "button", "Keep working", False, False]
    x = rnd.random()
    if x < 0.08:
        return ["key", rnd.choice(KEYS)]
    if x < 0.16 and any(k == "field" for k, _t in parts):
        return ["type", rnd.choice([t for k, t in parts if k == "field"]), rnd.choice(WORDS)]
    if x < 0.22:
        return ["at", rnd.randint(250, 1450), rnd.randint(60, 900), rnd.random() < 0.3]
    kinds = sorted({k for k, _t in parts if k not in ("label", "status", "text")} or {"label"})
    k = rnd.choice(kinds + [z for z in kinds if z == "button"] * 2)
    if k == "chooser":                           # the item is picked here, so the walk file has it and a replay takes the same
        now = rnd.choice([t for z, t in parts if z == k])
        items = ui.ask(lambda: [w.itemText(i) for w in [ui._combo(now, None)] if w is not None for i in range(w.count())])
        return ["choose", now, rnd.choice(items)] if items else ["key", "Escape"]
    return ["click", k, rnd.choice([t for z, t in parts if z == k]), k == "row" and rnd.random() < 0.3, k == "row" and rnd.random() < 0.2]


def act(r, a):
    ui = r.ui
    if a[0] == "file":
        ui.pick_files(r.f(a[1]))
    elif a[0] == "cancel":
        ui.key("Escape")
    elif a[0] == "key":
        ui.key(a[1])
    elif a[0] == "type":
        ui.type(a[2], a[1])
    elif a[0] == "at":
        ui.click_at(a[1], a[2], right=a[3])
    elif a[0] == "choose":
        ui.choose(a[1], a[2])
    else:
        ui.click(a[2], kind=a[1], right=a[3], double=a[4], seconds=1)


def walk(r, steps, todo=None):
    from blocks import add_documents, new_effort
    ui, done = r.ui, []
    p = os.path.join(r.folder, "walk.json")
    new_effort(r, "Random")
    add_documents(r, [r.f("RFP/Section L Instructions to Offerors.docx"), r.f("RFP/Attachment J-1 Statement of Work.docx")], "Customer Doc")
    ui.shots_on = False
    for n in range(len(todo) if todo else steps):
        why = ""
        try:
            a = todo[n]["do"] if todo else choose(ui, r.rnd)
        except drive.StepFailed as e:
            a = ["key", "Escape"]
            why = str(e)
        e, z = len(ui.errors), len(ui.freezes)
        done.append({"do": a} | ({"why": why} if why else {}))
        R.write(p, done)
        try:
            act(r, a)
        except (drive.StepFailed, RuntimeError) as x:
            done[-1]["could_not"] = str(x)[:200]
        if len(ui.errors) > e or len(ui.freezes) > z:
            done[-1]["errors"] = [v["text"] for v in ui.errors[e:]]
            done[-1]["freezes"] = ui.freezes[z:]
            done[-1]["picture"] = ui.picture("found%d" % n)
        R.write(p, done)
        if ui.closed.is_set():
            return


def child(folder, corpus, seed, steps, replay):
    os.environ["SK_DATA_DIR"] = drive.make_data(os.path.join(folder, "Stationkeeper Data"))
    r = R.Run("monkey", 0, folder, corpus)
    r.rnd = random.Random(seed)

    def script(ui):
        r.ui = ui
        walk(r, steps, R.read(replay) if replay else None)
        R.write(os.path.join(folder, "end.json"), {"done": True})
    drive.start(script, os.path.join(folder, "session"))


def one(seed, a, out, corpus):
    folder = os.path.join(out, "replay" if a.replay else "seed%d" % seed)
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    with tarfile.open(os.path.join(out, "app.tar")) as t:
        t.extractall(os.path.join(folder, "app"), filter="data")
    shutil.copytree(corpus, os.path.join(folder, "Test Files"), ignore=shutil.ignore_patterns("Stress*"))
    cmd = [sys.executable, os.path.join(folder, "app", "tools", "pressure", "monkey.py"), "--session", folder, os.path.join(folder, "Test Files"),
           str(seed), str(a.steps), os.path.abspath(a.replay) if a.replay else ""]
    with open(os.path.join(folder, "log.txt"), "w", encoding="utf-8") as log:
        p = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, cwd=folder, start_new_session=True)
        try:
            code = p.wait(a.steps * 6 + 120)
        except subprocess.TimeoutExpired:
            R.end_all(p)
            code = "never finished"
    shutil.rmtree(os.path.join(folder, "app"), ignore_errors=True)
    shutil.rmtree(os.path.join(folder, "Test Files"), ignore_errors=True)
    return seed, code, R.read(os.path.join(folder, "walk.json"), []), os.path.isfile(os.path.join(folder, "end.json"))


def key_of(text):
    """The last line of an error and the last place in the app's own code: the same fault counts once."""
    L = [x.strip() for x in text.strip().splitlines()]
    at = [x for x in L if x.startswith("File ") and "pressure" not in x]
    return (L[-1][:160], at[-1].split("/app/")[-1] if at else "")


def main():
    if sys.argv[1:2] == ["--session"]:
        child(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), sys.argv[6])
        sys.stdout.flush()
        os._exit(0)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", default="1-3")
    ap.add_argument("--steps", type=int, default=200)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--replay", default="")
    a = ap.parse_args()
    out = R.own_folder(a.out, a.corpus)
    R.app_tar(out)
    lo, _x, hi = a.seeds.partition("-")
    seeds = [0] if a.replay else range(int(lo), int(hi or lo) + 1)
    found, t0 = {}, time.time()
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as ex:
        for seed, code, walked, whole in ex.map(lambda s: one(s, a, out, os.path.abspath(a.corpus)), seeds):
            for n, w in enumerate(walked):
                for e in w.get("errors", []):
                    found.setdefault(key_of(e), []).append("seed%d step %d %s" % (seed, n, w["do"]))
                for z in w.get("freezes", []):
                    found.setdefault(("no answer for over 5 seconds", str(w["do"])), []).append("seed%d step %d, %s s" % (seed, n, z["seconds"]))
            if code != 0:
                found.setdefault(("ended with %s" % code, str(walked[-1]["do"]) if walked else ""), []).append("seed%d step %d" % (seed, len(walked) - 1))
            print("seed %d: %d actions, ended %s%s" % (seed, len(walked), code, "" if whole or code else ", closed by an action"), flush=True)
    L = ["# Pressure test: random use", "", "%d faults, %d seconds" % (len(found), time.time() - t0), ""]
    for (what, where), at in sorted(found.items(), key=lambda x: -len(x[1])):
        L.append("- **%s** %s. Seen %d times: %s" % (what, where, len(at), "; ".join(at[:3])))
    with open(os.path.join(out, "random.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
