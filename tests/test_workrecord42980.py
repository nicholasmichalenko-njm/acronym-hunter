"""4.298.0 (BD-A): the effort's one record of work, by job, document and draft (work_record.json): Copy Review's answers and
counts, a by-eye tick with who and when, an earlier draft's record kept; a file that cannot be read is never written over;
each Copy Review rule on one line of what complete means. Fictional content."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "data")
import app_gui as A  # noqa: F401
import docversions as DVS, formats as F, techedit as T, workrecord as WR, worklines as WL, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def file(name, text):
    p = os.path.join(tmp, name)
    with open(p, "w") as f:
        f.write(text)
    return p


ws = W.Workspace(os.path.join(tmp, "Kestrel - app data"), "Kestrel")
p2, p3 = file("Kestrel Volume II draft 2.docx", "two"), file("Kestrel Volume II draft 3.docx", "three")
a2, a3 = WR.where(ws, p2), WR.where(ws, p3)
check("not on Documents: drafts with one name are one document, each its own draft", a2["doc"] == a3["doc"] and a2["draft"] != a3["draft"]
      and a2["label"] == "Kestrel Volume II draft 2.docx", (a2, a3))
check("another volume is another document", WR.where(ws, file("Kestrel Volume I draft 2.docx", "x"))["doc"] != a2["doc"])


def ans(n, st="Skipped"):
    return {"rule": "doubled", "sig": f"s{n}", "near": "", "n": 1, "of": 1, "st": st}


r = WR.Record(ws)
r.answer(a2, [ans(1), ans(2, "Accepted")], who="Dana")
got = WR.Record(ws).answers(a2)
check("answers are saved at once, with who, when and the draft", [(x["st"], x["by"], x["draft"]) for x in got]
      == [("Skipped", "Dana", a2["draft"]), ("Accepted", "Dana", a2["draft"])] and all(x["at"] for x in got), got)
check("the next draft has them too", len(WR.Record(ws).answers(a3)) == 2)
r.answer(a3, [ans(1, "Accepted")])
got = WR.Record(ws).answers(a3)
check("a new answer to the same place replaces the old one", sorted(x["sig"] + x["st"] for x in got) == ["s1Accepted", "s2Accepted"], got)
r.made(a2, [ans(2)])
check("an accepted one written to an edited copy says so", [bool(x.get("made")) for x in WR.Record(ws).answers(a2) if x["sig"] == "s2"] == [True])

r.note("techedit", a2, {"spelling": {"left": 0, "accepted": 0}, "left": {"left": 2, "accepted": 1}}, seen={"s1": 1}, level="full")
r.note("techedit", a3, {"spelling": {"left": 4, "accepted": 0}}, seen={"s1": 1, "s9": 2}, level="full")
r = WR.Record(ws)
check("a line is done when nothing is left on it", r.job("techedit", a2)["lines"]["spelling"]["done"] is True
      and r.job("techedit", a2)["lines"]["left"]["done"] is False)
check("the earlier draft's record stays as it was", r.job("techedit", a3)["lines"]["spelling"]["left"] == 4
      and r.job("techedit", a2)["lines"]["spelling"]["left"] == 0)
e = r.earlier("techedit", a3)
check("the draft worked on before this one", e and e["draft"] == a2["draft"] and e["label"] == a2["label"] and r.earlier("techedit", a2) is None, e)
r.note("techedit", a3, {"left": {"left": 1, "accepted": 0}})
check("noting one line leaves the others", set(WR.Record(ws).job("techedit", a3)["lines"]) == {"spelling", "left"}
      and WR.Record(ws).job("techedit", a3)["seen"] == {"s1": 1, "s9": 2})
r.tick("techedit", a3, "reads", True, who="Dana")
ln = WR.Record(ws).job("techedit", a3)["lines"]["reads"]
check("a by-eye tick has a name and a time", ln["done"] and ln["by"] == "Dana" and ln["at"], ln)
r.tick("techedit", a3, "reads", False, who="Lee")
check("... and can be taken off", WR.Record(ws).job("techedit", a3)["lines"]["reads"]["done"] is False)

before = os.stat(ws.p(WR.FILE)).st_mtime_ns
r = WR.Record(ws)
with r.once():
    r.answer(a3, [ans(5)]); r.note("formatting", a3, {"xrefs": {"left": 0}})
    mid = os.stat(ws.p(WR.FILE)).st_mtime_ns
check("several changes, one save", mid == before and r.saved and WR.Record(ws).job("formatting", a3)["lines"]["xrefs"]["done"]
      and len(WR.Record(ws).answers(a3)) == 3)

lib = DVS.Library(ws.p("documents")).load()
d, v = lib.add(p2, [{"text": "a"}], doc_name="Technical Volume", category="ours", draft=True)
_d, v3 = lib.add(p3, [{"text": "b"}], doc_id=d["id"], draft=True)
b2, b3 = WR.where(ws, p2), WR.where(ws, p3)
check("on Documents: the document and its version, by their labels there", b2["doc"] == b3["doc"] == d["id"] and b2["draft"] == v["id"]
      and b2["label"] == v["label"] and b2["name"] == "Technical Volume", b2)
r = WR.Record(ws)
check("work done before the file was put on Documents comes with it", len(r.answers(b2)) == 3
      and (r.job("techedit", b2) or {}).get("lines", {}).get("spelling", {}).get("left") == 0
      and r.earlier("techedit", b3)["draft"] == b2["draft"], (r.answers(b2), r.job("techedit", b2)))
r.answer(b2, [ans(7)])
check("... for good", len(WR.Record(ws).answers(b3)) == 4 and len(WR.Record(ws).data["docs"]) == 1, WR.Record(ws).data["docs"].keys())

check("the format is on the list", json.load(open(ws.p(WR.FILE)))["format"] == WR.FORMAT == F.number("work record"))
with open(ws.p(WR.FILE), "w") as f:
    f.write('{"format": 1, "docs": {')
r = WR.Record(ws)
check("a damaged record: starts again, the damaged file kept beside it", r.answers(b2) == [] and r.answer(b2, [ans(1)]) is True
      and len(WR.Record(ws).answers(b2)) == 1 and any(n.startswith("work_record.damaged") for n in os.listdir(ws.root)), os.listdir(ws.root))
newer = {"format": WR.FORMAT + 1, "docs": {}, "jobs": {}, "more": 1}
json.dump(newer, open(ws.p(WR.FILE), "w"))
r = WR.Record(ws)
check("a newer version's record is never written over", r.answer(b2, [ans(1)]) is False and json.load(open(ws.p(WR.FILE))) == newer)
os.remove(ws.p(WR.FILE)); os.makedirs(ws.p(WR.FILE))            # held or unreadable: open() refuses
r = WR.Record(ws, wait=0)
check("a record that cannot be read now is not written over, and the answer still holds in this window",
      r.answer(b2, [ans(1)]) is False and len(r.answers(b2)) == 1 and os.path.isdir(ws.p(WR.FILE)))
m = WR.Record(None)
check("with no effort open nothing is written", m.answer(WR.where(None, p2), [ans(1)]) is False and len(m.answers(WR.where(None, p2))) == 1)

on = [rid for _j, _k, _t, rids in WL.CHECKED for rid in rids]
check("every Copy Review rule is on exactly one line", sorted(on) == sorted(T.RULE), set(on) ^ set(T.RULE))
fs = [{"key": "a", "rule": "doubled", "level": "Fix", "sig": "a"}, {"key": "b", "rule": "doubled", "level": "Fix", "sig": "b"},
      {"key": "c", "rule": "placeholders", "level": "Fix", "sig": "c"}, {"key": "d", "rule": "xref_ok", "level": "OK", "sig": "d"}]
n = WL.counts(fs, {"b": "Accepted"}, "full", before={"placeholders": 2})
check("counts by job and line: to decide, accepted, skipped", n["techedit"]["spelling"] == {"left": 1, "accepted": 1, "skipped": 0}
      and n["techedit"]["behind"] == {"left": 1, "accepted": 0, "skipped": 2} and n["formatting"]["xrefs"]["left"] == 0, n)
n = WL.counts(fs, {}, "last")
check("Last look counts only the lines it reads in full", {j: list(x) for j, x in n.items()} == {"techedit": ["behind"], "formatting": ["xrefs"]}, n)

print(f"WORK RECORD {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
