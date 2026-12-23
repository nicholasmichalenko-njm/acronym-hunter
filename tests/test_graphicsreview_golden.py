"""GR1: every Graphics Review effort file and Review Pack ever saved still opens with nothing lost.
tests/golden/graphicsreview/<format>/ holds one effort's folder (review.json and its pictures), a Review Pack of it and
review_expect.json (made by tools/make_review_golden.py, fictional Kestrel pictures). Each set is copied before it is
opened, the folder as an effort of a fresh Graphics Review folder and the pack opened into another; never changed.
GR1's first files (.skreview, format 1, tests/golden/skreview/1) are opened as a new effort too."""
import json, os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import grjoin as J
import grmodel as M
import grstore

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


GOLD = os.path.join(HERE, "golden", "graphicsreview")
sets = sorted(d for d in os.listdir(GOLD) if os.path.isfile(os.path.join(GOLD, d, "review_expect.json")))
check("there is a golden set for each format from 2 to this one", [str(n) for n in range(2, M.FORMAT + 1)] == sets, sets)
tmp = tempfile.mkdtemp()


def holds(st, ex, label):
    pics = st["pics"]
    check(label + ": its pictures in order", [p["name"] for p in pics] == ex["pictures"])
    check(label + ": the versions", [[v["n"] for v in p["versions"]] for p in pics] == ex["versions"])
    check(label + ": the marks", [[len(v["marks"]) for v in p["versions"]] for p in pics] == ex["marks"])
    check(label + ": every kind of mark", sorted({m["kind"] for p in pics for v in p["versions"] for m in v["marks"]})
          == ex["kinds"])
    check(label + ": each person's decisions", [[v["decisions"] for v in p["versions"]] for p in pics]
          == ex["decisions"])
    check(label + ": the threads", sorted(c["text"] for p in pics for v in p["versions"] for m in v["marks"]
                                          for c in m["comments"]) == ex["comments"])
    check(label + ": the resolved threads", sum(1 for p in pics for v in p["versions"] for m in v["marks"]
                                                if M.is_resolved(m)) == ex["resolved"])
    if "answers" in ex:                           # format 4
        check(label + ": what was checked on a later version", sorted([a["by"], a["fixed"]] for p in pics for v in p["versions"]
                                                                     for m in v["marks"] for a in m.get("answers", [])) == ex["answers"]
              and [J.open_in(p) for p in pics] == ex["open"] and [J.printed(p) for p in pics] == ex["printed"])
    check(label + ": every version has its id, the same each time it is read", all(v["id"] for p in pics for v in p["versions"]))
    check(label + ": a Replace text mark's words", any(m.get("text") == ex["replace_text"] for p in pics
                                                       for v in p["versions"] for m in v["marks"]))
    check(label + ": the people and roles", {p["name"]: p["role"] for p in st["people"]} == ex["people"])


for s in sets:
    ex = json.load(open(os.path.join(GOLD, s, "review_expect.json"), encoding="utf-8"))
    home = os.path.join(tmp, "a" + s)
    store = grstore.Store(home)
    eid = store.current()
    store.rename_effort(eid, ex["effort"])
    shutil.rmtree(store.folder(eid))
    shutil.copytree(os.path.join(GOLD, s, "effort"), store.folder(eid))
    st = store.load(eid)
    holds(st, ex, "format %s folder" % s)
    check("format %s folder: every picture it names is there" % s, all(
        os.path.isfile(store.picture_path(eid, f)) for f in M.files_used(st)))
    pack = next(f for f in os.listdir(os.path.join(GOLD, s)) if f.endswith(grstore.PACK_EXT))
    work = os.path.join(tmp, s + grstore.PACK_EXT)
    shutil.copy(os.path.join(GOLD, s, pack), work)
    other = grstore.Store(os.path.join(tmp, "b" + s))
    peid, _counts = other.import_pack(work)
    pst = other.load(peid)
    check("format %s pack: it opens as the same effort" % s, pst["effort"]["name"] == ex["effort"])
    holds(pst, ex, "format %s pack" % s)
    check("format %s pack: its pictures came with it" % s, all(
        os.path.isfile(other.picture_path(peid, f)) for f in M.files_used(pst)))

old_dir = os.path.join(HERE, "golden", "skreview", "1")
old = next(f for f in os.listdir(old_dir) if f.endswith(".skreview"))
work = os.path.join(tmp, old)
shutil.copy(os.path.join(old_dir, old), work)
ex1 = json.load(open(os.path.join(old_dir, "review_expect.json"), encoding="utf-8"))
store = grstore.Store(os.path.join(tmp, "old"))
eid = store.import_skreview(work)
st = store.load(eid)
check("GR1's first file opens as an effort: its pictures", [p["name"] for p in st["pics"]] == ex1["pictures"],
      [p["name"] for p in st["pics"]])
check("GR1's first file: each version's marks", [[len(v["marks"]) for v in p["versions"]] for p in st["pics"]]
      == ex1["marks"])
notes = [c["text"] for p in st["pics"] for v in p["versions"] for m in v["marks"] for c in m["comments"]]
check("GR1's first file: each note is the first comment of its mark's thread", all(n in notes for n in ex1["notes"]),
      notes)
shutil.rmtree(tmp, ignore_errors=True)

n = sum(checks)
print(f"GRAPHICS REVIEW GOLDEN {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
