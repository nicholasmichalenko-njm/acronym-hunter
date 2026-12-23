"""4.313.0 (UF-2, G11 of claude/stationkeeper-user-flows.md): a line counts only when there was something to do, and a row's
button opens what its line names. Fictional content."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import custqa as Q, docversions as DV, docxw, donefacts as DF, donelist as DL, effort as E, effortrec as R, reshred as RS
import standboard as SB, toollists as TL, workrecord as WR, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def docx(name, text):
    d = docxw.Doc(); d.heading("1 Kestrel", 1); d.para(text); p = os.path.join(tmp, name); d.save(p); return p


eff = os.path.join(tmp, "Kestrel"); os.makedirs(eff)
path = os.path.join(eff, "Kestrel_Effort_List.xlsx")
L = E.EffortList(path, "Kestrel"); L.pending = True; L.save()
ws = W.Workspace(W.data_dir_for(path), "Kestrel")
lib = DV.Library(ws.p("documents"))
a, _ = lib.add(docx("Section L.docx", "The Offeror shall describe its approach."), [{"x": "The Offeror shall describe its approach."}], role="matrix")
TL.add(ws, "shred", [a["id"]])


def job(j):
    return next(r for r in SB.board(ws, path)["jobs"] if r["key"] == j)


def st(j):
    return DL.status(j, DF.facts(j, ws, path), WR.Record(ws))


s = st("shred")
check("Shred with nothing marked, asked or read: nothing is done", s["done"] == 0 and s["of"] == 1 and s["state"] == DL.NOT_STARTED, s["says"])
check("... the lines that do not apply say why", [x["detail"] for x in s["lines"][:2]] == ["No amendment changed a marked piece", "No question asked"], s["lines"][:2])
s = st("documents")
check("no new version: its changes are not counted as done", not next(x for x in s["lines"] if x["line"] == "changes")["counts"], s["says"])

lib.add(docx("Section L amended.docx", "The Offeror shall describe its whole approach."), [{"x": "The Offeror shall describe its whole approach."}], doc_id=a["id"], role="matrix")
r = job("documents")
check("changes to review: the button opens them, not the list of files", "Changes in new versions" in r["says"] and r["go"]["page"] == "compare" and r["go"]["line"] == "changes", r)
rec = R.Record(ws.root); Q.add(rec, "Is the page limit per volume?"); rec.save()
q = RS.Queue(ws.root).load().add("p", "k", a["name"], "Amendment 1")
r = job("shred")
check("a passage to mark again: Shred, on that passage", r["go"]["page"] == "assign" and r["go"]["line"] == "resolved", r)
RS.Queue(ws.root).load().done(q["id"])
r = job("shred")
check("an open question: Customer Q&A", r["go"]["page"] == "custqa" and "question" in r["says"], r)
check("done once, a line that had something to do stays counted", next(x for x in st("shred")["lines"] if x["line"] == "resolved")["done"])
b = SB.board(ws, path)
SB.put(b, st("shred"))
check("read again in the tool, the row still goes there", next(r for r in b["jobs"] if r["key"] == "shred")["go"]["page"] == "custqa")
check("every page a line opens is one the menu has", all(p for p in SB.LINE_PAGE.values()) and set(SB.LINE_PAGE) <= {(j, x[0]) for j, _n, ls in DL.JOBS for x in ls})

print(f"NEXT LINE 43130 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
