"""GR1: every Stationkeeper Review file ever saved still opens with nothing lost. tests/golden/skreview/<format>/ holds a
.skreview saved by that format (fictional Kestrel pictures) and review_expect.json, what it must hold: its pictures and
their sizes, each version's result, each version's marks and notes, the ticks. Copied before it is opened; never changed.
Add a set when formats.py's "review file" number goes up."""
import json, os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import skreviewfile as RF

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


GOLD = os.path.join(HERE, "golden", "skreview")
sets = sorted(d for d in os.listdir(GOLD) if os.path.isfile(os.path.join(GOLD, d, "review_expect.json")))
check("there is a golden review file for each format up to this one", [str(n) for n in range(1, RF.FORMAT + 1)] == sets, sets)
tmp = tempfile.mkdtemp()
for s in sets:
    ex = json.load(open(os.path.join(GOLD, s, "review_expect.json"), encoding="utf-8"))
    src = next(f for f in os.listdir(os.path.join(GOLD, s)) if f.endswith(".skreview"))
    work = os.path.join(tmp, s + ".skreview"); shutil.copy(os.path.join(GOLD, s, src), work)
    r = RF.load(work)
    check(f"format {s}: it opens, its pictures in order", [p["name"] for p in r.pictures] == ex["pictures"] and not r.newer)
    check(f"format {s}: each version's result", [[r.result(p["id"], v["n"]) for v in p["versions"]] for p in r.pictures] == ex["results"])
    check(f"format {s}: each version's marks", [[len(v["marks"]) for v in p["versions"]] for p in r.pictures] == ex["marks"])
    notes = [m["note"] for p in r.pictures for v in p["versions"] for m in v["marks"] if m["note"]]
    check(f"format {s}: the notes", all(n in notes for n in ex["notes"]), notes)
    ticks = [t["state"] for p in r.pictures for v in p["versions"] for t in v["ticks"].values()]
    check(f"format {s}: the ticks", {k: ticks.count(k) for k in ex["ticks"]} == ex["ticks"], ticks)
    check(f"format {s}: the pictures and their sizes", [RF.picture_size(r.picture_bytes(p["id"], 1)) for p in r.pictures] == ex["sizes"])
    again = os.path.join(tmp, s + "_again.skreview"); r.save(again)
    r2 = RF.load(again)
    check(f"format {s}: saved by this version, it opens the same", json.dumps(r2.data, sort_keys=True) == json.dumps(r.data, sort_keys=True)
          and r2.files == {k: v for k, v in r.files.items()})

n = sum(checks)
print(f"REVIEW GOLDEN {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
