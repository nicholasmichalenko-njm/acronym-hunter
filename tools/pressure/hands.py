"""One step at a time, for the workflow and look review: whoever decides the next step looks at the picture first.

    python hands.py start RUN_FOLDER            starts Stationkeeper (leave it running in the background)
    python hands.py do RUN_FOLDER "click('Documents')" "choose('No Type', 'Draft')"
    python hands.py do RUN_FOLDER "words()"     what can be read on the screen now
    python hands.py do RUN_FOLDER "close_window()"

Each step prints what happened, the picture's name and any error or freeze it caused. The steps are the methods of
drive.Ui; session.json keeps the count of clicks and the seconds each took. Development only; nothing here ships."""
import ast
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drive

STEPS = ("click", "click_at", "drag", "choose", "type", "key", "pick_files", "drop", "wheel", "wait_for", "close_window",
         "kill", "picture", "has", "settle")


def parse(line):
    """("click", ["Documents"], {}) from "click('Documents')": one named step with plain values, and F('name') for a test
    file. Nothing else is run, whatever is in the folder."""
    def value(x):
        if isinstance(x, ast.Call) and isinstance(x.func, ast.Name) and x.func.id == "F" and len(x.args) == 1 and not x.keywords:
            return files(ast.literal_eval(x.args[0]))
        if isinstance(x, (ast.List, ast.Tuple)):
            return [value(y) for y in x.elts]
        return ast.literal_eval(x)
    c = ast.parse(line.strip(), mode="eval").body
    if not isinstance(c, ast.Call) or not isinstance(c.func, ast.Name) or c.func.id not in STEPS + ("words",) or any(k.arg is None for k in c.keywords):
        raise ValueError("not a step: " + line.strip()[:80])
    return c.func.id, [value(x) for x in c.args], {k.arg: value(k.value) for k in c.keywords}


def serve(run, out):
    box = os.path.join(run, "ask")
    os.makedirs(box, exist_ok=True)

    def words(find=None):
        return "\n".join("%-8s %s%s" % (k, " ".join(t.split())[:160], "" if on else "   (off)") for k, t, on in LIVE["ui"].screen()
                         if find is None or drive.plain(find) in drive.plain(t))

    def script(ui):
        LIVE["ui"] = ui
        names = {n: getattr(ui, n) for n in STEPS} | {"words": words}
        while True:
            todo = sorted(f for f in os.listdir(box) if f.endswith(".ask"))
            if not todo:
                if ui.closed.is_set():
                    return "closed"
                time.sleep(0.1)
                continue
            p = os.path.join(box, todo[0])
            with open(p, encoding="utf-8") as f:
                line = f.read()
            os.remove(p)
            e, z = len(ui.errors), len(ui.freezes)
            try:
                name, a, kw = parse(line)
                v = names[name](*a, **kw)
                said = "ok" if v is None else str(v)
            except drive.StepFailed as x:
                said = "COULD NOT: " + str(x)
            except drive.Stopped:
                said = "closed"
            except Exception as x:               # noqa: BLE001
                said = "BAD STEP: %s: %s" % (type(x).__name__, x)
            said += "".join("\nERROR IN THE APP: " + x["text"] for x in ui.errors[e:])
            said += "".join("\nNO ANSWER FOR %s SECONDS" % x["seconds"] for x in ui.freezes[z:])
            if ui.log and ui.log[-1].get("picture"):
                said += "\npicture " + ui.log[-1]["picture"]
            ui.save()
            with open(p[:-4] + ".tmp", "w", encoding="utf-8") as f:
                f.write(said)
            os.replace(p[:-4] + ".tmp", p[:-4] + ".said")
            if ui.closed.is_set():
                return "closed"
    drive.start(script, out)


LIVE = {}


def files(name):
    """The one test file whose path ends with, or holds, these words."""
    base = os.environ.get("SK_CORPUS", "")
    hits = [os.path.join(d, f) for d, _s, fs in os.walk(base) for f in fs if name.lower() in os.path.join(d, f).lower()]
    if len(hits) != 1:
        raise drive.StepFailed("%d test files match: %s" % (len(hits), name))
    return hits[0]


def do(run, line, wait=90):
    p = os.path.join(run, "ask", "%d" % time.time_ns())
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        f.write(line)
    os.replace(p + ".tmp", p + ".ask")
    end = time.time() + wait
    while time.time() < end:
        if os.path.isfile(p + ".said"):
            with open(p + ".said", encoding="utf-8") as f:
                said = f.read()
            os.remove(p + ".said")
            return said
        time.sleep(0.05)
    return "NO ANSWER"


def main(a):
    if len(a) < 2 or a[0] not in ("start", "do"):
        print(__doc__)
        return 2
    run = os.path.abspath(a[1])
    if a[0] == "do":
        for line in a[2:]:
            print("> " + line + "\n" + do(run, line))
        return 0
    os.environ["SK_DATA_DIR"] = drive.make_data(os.path.join(run, "Stationkeeper Data"))
    n = len([d for d in os.listdir(run) if d.startswith("session")]) + 1
    serve(run, os.path.join(run, "session%d" % n))
    return 0


if __name__ == "__main__":
    code = main(sys.argv[1:])
    sys.stdout.flush()
    os._exit(code)
