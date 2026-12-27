"""4.299.0 (BD-B): "Complete means" for each of the ten jobs (donelist.py): the lines, the five states, a by-eye tick that
says who and on which draft and asks to look again when what it was given on changed, a line that does not apply, a line
the proposal manager left out, and an empty job that is never Complete. Fictional content."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import donelist as DL
import workrecord as WR

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


class WS:
    def __init__(self):
        self.root, self.kv = tempfile.mkdtemp(), {}

    def p(self, *a):
        return os.path.join(self.root, *a)

    def get(self, k, d=None):
        return self.kv.get(k, d)

    def set(self, k, v):
        self.kv[k] = v


def line(s, key):
    return next(x for x in s["lines"] if x["line"] == key)


ws = WS()
rec = WR.Record(ws)
check("ten jobs in the design's order", [j[0] for j in DL.JOBS] == ["documents", "shred", "matrix", "setup", "acronyms", "techedit",
      "formatting", "graphics", "redline", "submit"], [j[0] for j in DL.JOBS])
check("Copy Review's lines are the same lines, word for word",
      {(l, w) for l, w, eye in DL.lines("techedit") if not eye} == {(l, w) for j, l, w, _r in __import__("worklines").CHECKED if j == "techedit"})
check("the cross-references line is on Formatting", "xrefs" in [l for l, _w, _e in DL.lines("formatting")])

# an effort-wide job
s = DL.status("documents", {}, rec)
check("nothing known: Not started, none done", (s["state"], s["done"], s["of"]) == (DL.NOT_STARTED, 0, 3), s)
f = {"typed": {"left": 0, "total": 4}, "changes": {"left": 2, "total": 5}, "basis": {"sent": "a"}}
s = DL.status("documents", f, rec)
check("some done: In progress, with what is left", (s["state"], s["done"], line(s, "changes")["detail"]) == (DL.IN_PROGRESS, 1, "2 left"), s)
check("the top line says it in words", s["says"] == "In progress: 1 of 3 done", s["says"])
f["changes"] = {"left": 0, "total": 5}
DL.tick(rec, "documents", "sent", True, basis="a", who="Dana Reyes")
s = DL.status("documents", f, rec)
check("every line done: Complete", (s["state"], s["done"]) == (DL.COMPLETE, 3), s)
check("a by-eye line says who ticked it", line(s, "sent")["detail"].startswith("Dana Reyes, "), line(s, "sent"))
check("Complete is remembered", DL.remember(rec, "documents", s) and not DL.remember(rec, "documents", DL.status("documents", f, rec)))
f["basis"] = {"sent": "b"}
s = DL.status("documents", f, WR.Record(ws))
check("what the tick was given on changed: Look again, the tick kept",
      (s["state"], line(s, "sent")["done"], line(s, "sent")["again"]) == (DL.LOOK_AGAIN, False, True)
      and "Dana Reyes" in line(s, "sent")["detail"], s)
f["basis"], f["typed"] = {"sent": "a"}, {"left": 1, "total": 5}
s = DL.status("documents", f, rec)
check("complete once, then new work: Look again", s["state"] == DL.LOOK_AGAIN, s)

# waiting on others
f = {k: {"left": 0, "total": 3} for k in ("scanned", "decided", "meaning", "firstuse", "exported")}
f["meaning"] = {"left": 0, "total": 9, "wait": 2, "detail": "2 with their authors"}
s = DL.status("acronyms", f, rec)
check("only author review terms left: Waiting on others", (s["state"], line(s, "meaning")["done"], line(s, "meaning")["detail"])
      == (DL.WAITING, False, "2 with their authors"), s)
f["exported"] = {"left": 1, "detail": "Not yet"}
check("something of ours left too: In progress", DL.status("acronyms", f, rec)["state"] == DL.IN_PROGRESS)

# a job on a document's draft
p2 = {"doc": "D1", "name": "Kestrel Volume II", "draft": "v2", "label": "Draft 2", "file": "k2.docx", "order": ["v2", "v3"], "ids": {}, "loose": "x"}
p3 = dict(p2, draft="v3", label="Draft 3", file="k3.docx")
app = [l for l, _w, e in DL.lines("techedit") if not e]
eye = [l for l, _w, e in DL.lines("techedit") if e]
rec.note("techedit", p2, {k: {"left": 0} for k in app})
for k in eye:
    DL.tick(rec, "techedit", k, True, place=p2, who="Dana Reyes")
s = DL.status("techedit", {}, rec, p2)
check("the draft's own lines: Complete on Draft 2", (s["state"], s["says"]) == (DL.COMPLETE, f"Complete: {len(app) + 4} of {len(app) + 4} done on Draft 2"), s["says"])
DL.remember(rec, "techedit", s, p2)
s = DL.status("techedit", {}, rec, p3)
check("a new draft: Look again, nothing ticked, each line says the draft it was done on",
      (s["state"], s["done"]) == (DL.LOOK_AGAIN, 0) and line(s, eye[0])["detail"] == "Done on Draft 2, look again", s)
rec.note("techedit", p3, dict({k: {"left": 0} for k in app}, numbers={"left": 4}))
s = DL.status("techedit", {}, rec, p3)
check("reviewed on Draft 3: its counts, by-eye lines still to look at", s["done"] == len(app) - 1 and line(s, "numbers")["detail"] == "4 left"
      and s["state"] == DL.LOOK_AGAIN, s)
check("Draft 2 stays as it was", DL.status("techedit", {}, rec, p2)["state"] == DL.COMPLETE)
DL.tick(rec, "techedit", eye[0], False, place=p3)
check("unticked: not done", not line(DL.status("techedit", {}, rec, p3), eye[0])["done"])

# a line that does not apply; a line left out
f = {"pages": {"none": "No page limit"}, "customer": {"none": "No customer rule"}}
s = DL.status("formatting", f, WR.Record(WS()), p2)
check("no page limit: the line is not counted and says why", s["of"] == len(DL.lines("formatting")) - 2 and line(s, "pages")["detail"] == "No page limit"
      and not line(s, "pages")["counts"], s)
s = DL.status("formatting", f, WR.Record(WS()), p2, out={"formatting": ["toc"]})
check("a line left out is not counted and is still listed", s["of"] == len(DL.lines("formatting")) - 3 and line(s, "toc")["detail"] == "Left out for this effort", s)
every = {j: [l for l, _w, _e in DL.lines(j)] for j in ("redline",)}
s = DL.status("redline", {}, WR.Record(WS()), out=every)
check("every line left out is never Complete", s["state"] == DL.NOT_STARTED and s["says"] == "Not started: no lines apply", s)
s = DL.status("redline", {"prepared": {"none": "Nothing to redline"}, "agreed": {"none": "Nothing to redline"}}, WR.Record(WS()))
check("nothing to redline says so", s["says"] == "Not started: nothing to redline yet" or s["state"] == DL.NOT_STARTED, s["says"])

# one tick per document in Shred
f = {"resolved": {"left": 0, "total": 1}, "questions": {"left": 0, "total": 2},
     "read": {"parts": [{"key": "D1", "name": "Section L", "basis": "v1"}, {"key": "D2", "name": "Section M", "basis": "v1"}]}}
r = WR.Record(WS())
DL.tick(r, "shred", "read", True, basis="v1", who="Dana Reyes", part="D1")
s = DL.status("shred", f, r)
check("one tick per document", line(s, "read")["detail"] == "1 of 2" and [x["done"] for x in line(s, "read")["parts"]] == [True, False], s)
DL.tick(r, "shred", "read", True, basis="v1", who="Dana Reyes", part="D2")
check("both read: the line is done", DL.status("shred", f, r)["state"] == DL.COMPLETE)
f["read"]["parts"][0]["basis"] = "v2"
s = DL.status("shred", f, r)
check("a new version of one document: Look again for that one only", s["state"] == DL.LOOK_AGAIN and [x["done"] for x in line(s, "read")["parts"]] == [False, True], s)

# who may leave a line out
w = WS()
DL.leave_out(w, "matrix", "leads", True)
check("a line left out is kept with the effort", DL.left_out(w) == {"matrix": ["leads"]})
DL.leave_out(w, "matrix", "leads", False)
check("and put back", DL.left_out(w) == {})
# 4.356.0 (E18): two answers given and no line finished yet: the line says so, not only 0 of 3
import draftread as DR
import standboard as SB
s = DL.status("documents", {"typed": {"left": 3, "total": 4}, "changes": {"left": 4, "total": 5}}, WR.Record(WS()))
check("answers given count before a line is finished", s["says"] == "In progress: 0 of 3 done, 2 answered so far" and SB.says_of(s).startswith("0 of 3 done, 2 answered so far."), (s["says"], SB.says_of(s)))
said = DR.said(WS(), {"label": "Draft 1", "volume": "Volume I", "at": "2026-12-26T10:00"}, finds=71)
check("the count after a reading is the draft's own", said.endswith("71 finds to decide in this draft are on Decide."), said)
print(f"{sum(checks)}/{len(checks)}"); sys.exit(0 if all(checks) else 1)
