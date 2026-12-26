"""The pressure test's scripted scenarios, run on the real app.

    python tools/pressure/run.py --corpus FOLDER --out FOLDER [--only S01,W3] [--jobs 3] [--again]
    python tools/pressure/run.py --list

Each scenario gets its own folder: its own copy of the app's code, its own made-up data folder and a fresh copy of the
test files, so no scenario can spoil another and a rerun starts clean. A scenario is one or more sessions; each session
is its own process, so a forced close is a real one. A session writes what it did after every step, so a crash still
leaves its steps, and a session that ends on its own is reported as a crash.

It needs the app's requirements, and python-docx, Pillow, openpyxl and pypdf for the test papers (pypdf is not in the app).

FOLDER/results.json has every check: pass, differs, could not (the step cannot be done from the screen), crash, error,
freeze. FOLDER/results.md is the same to read. --out must be new or a folder this script made. Development only."""
import argparse
import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
import tarfile
import threading
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import drive

ALL = {}                       # id -> {"id","title","about","sessions":[fn], "limit": seconds, "slow": bool}
OURS = "made-by-pressure-run.txt"


def scenario(sid, title, limit=600, order=1, slow=False):
    """@scenario("S38", "...") on each session of it, in order."""
    def deco(fn):
        s = ALL.setdefault(sid, {"id": sid, "title": title, "sessions": [], "limit": limit, "slow": slow})
        s["sessions"].append(fn)
        s["limit"] = max(limit, s["limit"])
        return fn
    return deco


class Run:
    """What a script holds: the app (r.ui), the test files (r.f) and the list of checks."""

    def __init__(self, sid, n, folder, corpus):
        self.sid, self.n, self.folder, self.corpus = sid, n, folder, corpus
        self.ui, self.now = None, ""
        self.path = os.path.join(folder, "checks%d.json" % n)
        self.checks = []
        self.kept = {}
        p = os.path.join(folder, "kept.json")
        if os.path.isfile(p):
            with open(p, encoding="utf-8") as f:
                self.kept = json.load(f)

    def f(self, *names):
        """The one test file (or folder) whose path under the test files ends with these words."""
        out = []
        for name in names:
            want = name.replace("\\", "/").lower()
            hits = []
            for d, subs, fs in os.walk(self.corpus):
                hits += [os.path.join(d, x) for x in fs + subs if os.path.join(d, x).replace("\\", "/").lower().endswith(want)]
            if len(hits) != 1:
                raise RuntimeError("%d test files end with %s" % (len(hits), name))
            out.append(hits[0])
        return out[0] if len(out) == 1 else out

    def key(self, sheet, **where):
        """The rows of one answer key sheet as {column: value}, those whose columns hold the values given."""
        import openpyxl
        wb = openpyxl.load_workbook(self.f("Stationkeeper Test Plan and Answer Keys.xlsx"), read_only=True)
        it = wb[sheet].iter_rows(values_only=True)
        head = [str(c or "") for c in next(it)]
        rows = [dict(zip(head, r)) for r in it if any(c is not None for c in r)]
        wb.close()
        return [r for r in rows if all(str(r.get(k.replace("_", " "))) == v for k, v in where.items())]

    def made(self, ending, newest=True):
        """A file the app wrote in this scenario's folder, the newest whose name ends so."""
        hits = [os.path.join(d, x) for d, _s, fs in os.walk(self.folder) for x in fs if x.lower().endswith(ending.lower())
                and not d.startswith((os.path.join(self.folder, "app"), self.corpus))]
        return sorted(hits, key=os.path.getmtime)[-1] if hits else None

    def folder_files(self, name):
        base = self.f(name)
        return sorted(os.path.join(base, x) for x in os.listdir(base) if os.path.isfile(os.path.join(base, x)))

    def keep(self, **kw):
        """Values the next session of this scenario needs."""
        self.kept.update(kw)
        with open(os.path.join(self.folder, "kept.json"), "w", encoding="utf-8") as f:
            json.dump(self.kept, f)

    def _add(self, what, state, found="", want="", key=""):
        self.checks.append({"session": self.n, "step": self.now, "check": what, "state": state, "found": str(found)[:3500],
                            "want": str(want)[:2000], "key": key, "at": self.ui.n if self.ui else 0,
                            "picture": next((x.get("picture") for x in reversed(self.ui.log) if x.get("picture")), "") if self.ui else ""})
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.checks, f, indent=1)

    def check(self, what, ok, found="", want="", key=""):
        self._add(what, "pass" if ok else "differs", found, want, key)
        return bool(ok)

    def same(self, what, found, want, key=""):
        return self.check(what, found == want, found, want, key)

    def shows(self, words, what=None, wait=15, key=""):
        try:
            self.ui.wait_for(words, wait)
            return self.check(what or "Shows: " + words, True, words, words, key)
        except drive.StepFailed:
            return self.check(what or "Shows: " + words, False, self.read(), words, key)

    def note(self, what, found=""):
        """Something for the report that has no right answer: a time, a count, a wording."""
        self._add(what, "note", found)

    def read(self):
        """What the page says, without the menu at the left."""
        got = [" ".join(t.split())[:170] for _k, t, _on in self.ui.screen()]
        if "Working on" in got and "Add a Note" in got[got.index("Working on"):]:
            a = got.index("Working on")
            del got[a:got.index("Add a Note", a) + 1]
        return " | ".join(got)[:3500]

    def step(self, what, must=False):
        return _Step(self, what, must)


class _Step:
    """One numbered step of a scenario. What cannot be done is written down and the next step goes on, unless must."""

    def __init__(self, run, what, must):
        self.run, self.what, self.must = run, what, must

    def __enter__(self):
        self.run.now, self.t, self.c = self.what, time.time(), self.run.ui.n
        print(time.strftime("%H:%M:%S"), self.what, flush=True)
        return self

    def __exit__(self, t, e, tb):
        r = self.run
        if e is None:
            if not r.ui.closed.is_set() and r.ui.errors and r.ui.has("Keep working", kind="button"):
                _back_out(r.ui)
            r._add("Done", "pass", "%.1f s, %d actions" % (time.time() - self.t, r.ui.n - self.c))
            return False
        if isinstance(e, drive.Stopped):
            return False
        if isinstance(e, drive.StepFailed):
            r._add("Could not be done from the screen", "could not", "%s. On the screen: %s" % (e, r.read()))
            if not self.must:
                _back_out(r.ui)
                return True
        return False


def _back_out(ui):
    """Leave any pop-up the failed step left open, so the next step starts from the main window."""
    for _ in range(4):
        try:
            if not ui.ask(lambda: ui.app.activeModalWidget() is not None or ui.app.activePopupWidget() is not None):
                return
            if ui.has("Keep working", kind="button"):
                ui.click("Keep working", kind="button")      # the app's own "Something went wrong" (counted as an error)
            else:
                ui.key("Escape")
        except (drive.StepFailed, drive.Stopped):
            return


def load():
    import importlib
    for x in sorted(os.listdir(os.path.join(HERE, "scripts"))):
        if x.endswith(".py") and x[0] != "_":
            importlib.import_module("scripts." + x[:-3])
    return ALL


# ---------------------------------------------------------------------- one session, in its own process
def child(sid, n, folder, corpus):
    os.environ["SK_DATA_DIR"] = drive.make_data(os.path.join(folder, "Stationkeeper Data"))
    r = Run(sid, n, folder, corpus)
    fn = load()[sid]["sessions"][n]
    end = {}

    def script(ui):
        r.ui = ui
        try:
            fn(r)
            end["done"] = True
        except drive.StepFailed as e:
            end["stopped"] = str(e)
        except drive.Stopped:                    # it closed: asked to, by the script's last step, or by itself
            last = ui.log[-1] if ui.log else {}
            end.update({"done": True} if last.get("do") == "close" else
                       {"stopped": "Stationkeeper closed by itself after: %s %s" % (last.get("do", ""), last.get("on", ""))})
        except Exception:                        # noqa: BLE001  the script's own fault
            end["script"] = traceback.format_exc()
        write(os.path.join(folder, "end%d.json" % n), end)
    drive.start(script, os.path.join(folder, "session%d" % n))
    write(os.path.join(folder, "end%d.json" % n), end)


def write(p, v):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(v, f, indent=1)


def read(p, d=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


# ---------------------------------------------------------------------- the runner
def own_folder(out, corpus):
    """The results folder, made if new. Never a folder with anything this script did not make."""
    out = os.path.abspath(out)
    if any(x in out.lower() or x in os.path.abspath(corpus).lower() for x in drive.FORBIDDEN):
        raise SystemExit("PRESSURE_TEST_REFUSED: not a folder for the test")
    if (os.path.realpath(corpus) + os.sep).startswith(os.path.realpath(out) + os.sep):
        raise SystemExit("PRESSURE_TEST_REFUSED: the test files are inside --out, which is cleared")
    if os.path.isdir(out) and os.listdir(out) and not os.path.isfile(os.path.join(out, OURS)):
        raise SystemExit("PRESSURE_TEST_REFUSED: --out has files this script did not make")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, OURS), "w", encoding="utf-8") as f:
        f.write("Results of tools/pressure\n")
    return out


def app_tar(out):
    """The app's files as git knows them, without the tests: each scenario unpacks its own."""
    p = os.path.join(out, "app.tar")
    names = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    with tarfile.open(p, "w") as t:
        for n in names:
            if not n.startswith("tests/") and os.path.isfile(os.path.join(ROOT, n)):
                t.add(os.path.join(ROOT, n), n)
        for d, _s, fs in os.walk(HERE):          # scripts not committed yet
            for x in fs:
                if x.endswith(".py") and os.path.relpath(os.path.join(d, x), ROOT).replace("\\", "/") not in names:
                    t.add(os.path.join(d, x), os.path.relpath(os.path.join(d, x), ROOT))
    return p


RUNNING = set()                                  # what this run has started and not yet seen end
STOP = threading.Event()                         # Ctrl+C was pressed: no further session starts
STARTING = threading.Lock()                      # a session is started and noted in one go, or Ctrl+C could miss it


def end_all(p):
    """End the program started here and what it started itself (a page maker still at work), nothing else."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)
    else:
        import signal
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    try:
        p.wait(30)
    except subprocess.TimeoutExpired:            # Windows would not end the tree: the program itself, then go on without it
        p.kill()


def one(s, out, corpus):
    folder = os.path.join(out, s["id"])
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    with tarfile.open(os.path.join(out, "app.tar")) as t:
        t.extractall(os.path.join(folder, "app"), filter="data")
    files = os.path.join(folder, "Test Files")
    shutil.copytree(corpus, files)
    t0, sessions = time.time(), []
    for n in range(len(s["sessions"])):
        a = [sys.executable, os.path.join(folder, "app", "tools", "pressure", "run.py"), "--session", s["id"], str(n), folder, files]
        with open(os.path.join(folder, "log%d.txt" % n), "w", encoding="utf-8") as log:
            with STARTING:
                if STOP.is_set():
                    break
                p = subprocess.Popen(a, stdout=log, stderr=subprocess.STDOUT, cwd=folder, start_new_session=True)
                RUNNING.add(p)
            try:
                code = p.wait(s["limit"])
            except subprocess.TimeoutExpired:
                end_all(p)
                code = "over %d s" % s["limit"]
            finally:
                RUNNING.discard(p)
        end = read(os.path.join(folder, "end%d.json" % n), {})
        ses = read(os.path.join(folder, "session%d" % n, "session.json"), {})
        sessions.append({"code": code, "end": end, "killed": ses.get("killed", False), "errors": ses.get("errors", []),
                         "freezes": ses.get("freezes", []), "opened": ses.get("opened", []), "standins": ses.get("standins", []),
                         "actions": sum(1 for x in ses.get("steps", []) if x.get("counts")),
                         "slowest": sorted(({"do": "%s %s" % (x["do"], x["on"]), "seconds": x.get("seconds", 0)}
                                            for x in ses.get("steps", [])), key=lambda x: -x["seconds"])[:5],
                         "crash": code != 0 and not ses.get("killed") and not isinstance(code, str), "late": isinstance(code, str)})
    checks = [c for n in range(len(s["sessions"])) for c in read(os.path.join(folder, "checks%d.json" % n), [])]
    shutil.rmtree(os.path.join(folder, "app"), ignore_errors=True)
    v = {"id": s["id"], "title": s["title"], "seconds": round(time.time() - t0), "sessions": sessions, "checks": checks}
    write(os.path.join(folder, "result.json"), v)
    return v


def verdict(v):
    c = [x["state"] for x in v["checks"]]
    ses = v["sessions"]
    if any(x["crash"] for x in ses):
        return "crash"
    if any(x["end"].get("script") for x in ses):
        return "script fault"
    if any(x["late"] for x in ses):
        return "never finished"
    if any(x["errors"] for x in ses):
        return "error"
    if any(x["end"].get("stopped") or not x["end"] and not x["killed"] for x in ses):
        return "stopped"
    return next((k for k in ("could not", "differs") if k in c), "freeze" if any(f["step"] for x in ses for f in x["freezes"]) else "pass")


def report(out, vs):
    write(os.path.join(out, "results.json"), vs)
    L = ["# Pressure test: scripted scenarios", "", "| Scenario | Result | Checks passed | Actions | Seconds |", "|---|---|---|---|---|"]
    for v in vs:
        c = [x for x in v["checks"] if x["state"] != "note"]
        L.append("| %s %s | %s | %d of %d | %d | %d |" % (v["id"], v["title"], verdict(v), sum(x["state"] == "pass" for x in c),
                                                          len(c), sum(x["actions"] for x in v["sessions"]), v["seconds"]))
    for v in vs:
        L += ["", "## %s %s: %s" % (v["id"], v["title"], verdict(v))]
        for n, x in enumerate(v["sessions"]):
            L += ["- **Session %d ended with %s**" % (n, x["code"])] if x["crash"] or x["late"] else []
            L += ["- **Error in the app:** " + e["text"].strip().splitlines()[-1] for e in x["errors"]]
            L += ["- **No answer for %s seconds**" % e["seconds"] for e in x["freezes"] if e["step"]]
            L += ["- Opening took %s seconds with no answer" % e["seconds"] for e in x["freezes"] if not e["step"]]
            L += ["- Stopped: " + x["end"]["stopped"]] if x["end"].get("stopped") else []
            L += ["- Script fault: " + x["end"]["script"].strip().splitlines()[-1]] if x["end"].get("script") else []
        for x in v["checks"]:
            if x["state"] == "note":
                L.append("- %s: %s: %s" % (x["step"], x["check"], x["found"]))
            elif x["state"] != "pass":
                L.append("- **%s** %s: %s. Found: %s%s (session%d/%s)" % (
                    x["state"], x["step"], x["check"], x["found"][:400], ". Expected: " + x["want"][:300] if x["want"] else "",
                    x["session"], x["picture"]))
    with open(os.path.join(out, "results.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


def main():
    if sys.argv[1:2] == ["--session"]:
        child(sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5])
        sys.stdout.flush()
        os._exit(0)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpus")
    ap.add_argument("--out")
    ap.add_argument("--only", default="")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--again", action="store_true", help="only the scenarios that did not pass last time")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    S = load()
    if a.list:
        for s in S.values():
            print("%-5s %s (%d session%s)" % (s["id"], s["title"], len(s["sessions"]), "s" if len(s["sessions"]) > 1 else ""))
        return 0
    if not a.corpus or not a.out:
        ap.error("--corpus and --out are needed")
    out = own_folder(a.out, a.corpus)
    old = {v["id"]: v for v in read(os.path.join(out, "results.json"), [])}
    ids = [x.strip() for x in a.only.split(",") if x.strip()] or list(S)
    if a.again:
        ids = [i for i in ids if i not in old or verdict(old[i]) != "pass"]
    bad = [i for i in ids if i not in S]
    if bad:
        raise SystemExit("no such scenario: " + ", ".join(bad))
    app_tar(out)
    failed = []
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as ex:
        try:
            jobs = {ex.submit(one, S[i], out, os.path.abspath(a.corpus)): i for i in ids}
            for j in concurrent.futures.as_completed(jobs):
                try:
                    v = j.result()
                except Exception:                    # noqa: BLE001  one that cannot start does not stop the rest
                    print("%-5s could not be started\n%s" % (jobs[j], traceback.format_exc()), flush=True)
                    failed.append(jobs[j])
                    continue
                old[v["id"]] = v
                print("%-5s %-14s %4d s  %s" % (v["id"], verdict(v), v["seconds"], v["title"]), flush=True)
                report(out, [old[i] for i in S if i in old])
        except KeyboardInterrupt:                # Ctrl+C: end what was started, and start nothing more
            with STARTING:
                STOP.set()
            ex.shutdown(wait=False, cancel_futures=True)
            for p in list(RUNNING):
                end_all(p)
            raise
    print("results: " + os.path.join(out, "results.md") + (". Not run: " + ", ".join(failed) if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.modules["run"] = sys.modules["__main__"]     # the scripts import this module by name
    code = main()
    sys.stdout.flush()
    sys.exit(code)
