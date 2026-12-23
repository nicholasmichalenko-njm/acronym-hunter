"""4.325.0: every row of Where Things Stand has a true percentage. Shred's documents show their own pieces decided, Shred is
its documents together, and a line half done counts as half. One tick says a document is read, wherever it is given.
Fictional content."""
import os, sys, tempfile, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import docversions as DV, docxw, donefacts as DF, donelist as DL, effort as E, standboard as SB, toollists as TL, workrecord as WR, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def docx(name, text):
    d = docxw.Doc(); d.heading("1 Kestrel", 1); d.para(text); p = os.path.join(tmp, name); d.save(p); return p


eff = os.path.join(tmp, "Kestrel"); os.makedirs(eff)
path = os.path.join(eff, "Kestrel_Effort_List.xlsx")
E_ = E.EffortList(path, "Kestrel"); E_.pending = True; E_.save()
ws = W.Workspace(W.data_dir_for(path), "Kestrel")
lib, ids = DV.Library(ws.p("documents")), {}
for n in ("Section L", "Attachment J-1 SOW", "Section M"):
    d, _ = lib.add(docx(n + ".docx", f"The Offeror shall read {n}."), [{"x": f"The Offeror shall read {n}."}], role="matrix")
    ids[n] = d["id"]
lib.save(); TL.add(ws, "shred", [ids["Section L"], ids["Attachment J-1 SOW"]])


def matrix(**have):
    """{file: (decided, total)}"""
    return types.SimpleNamespace(outline=[], items=[{"id": f"{f}{i}", "file": f, "decision": "Drop" if i < d else "", "text": "x"} for f, (d, t) in have["files"].items() for i in range(t)])


def board(M):
    n = [sum(1 for it in M.items if it["decision"]), len(M.items)] if M else [0, 0]
    return SB.board(ws, path, M, reqs={"decided": n[0], "sentences": n[1]} if n[1] else None)


row = lambda b, key: SB.every(b)[key]
L_, J = f"shred|{ids['Section L']}", f"shred|{ids['Attachment J-1 SOW']}"

# his picture: 54 of 193 pieces decided, and both documents said Not started with an empty bar
M = matrix(files={"Section L.docx": (54, 93), "Attachment J-1 SOW.docx": (0, 100)})
b = board(M); s, l, j = row(b, "shred"), row(b, L_), row(b, J)
check("a document shows its own pieces and is in progress", l["state"] == DL.IN_PROGRESS and l["says"].startswith("54 of 93 pieces decided") and SB.percent(l) == 58, l)
check("... its button goes on with it", l["button"] == "Continue", l["button"])
check("one with nothing decided says so", j["state"] == DL.NOT_STARTED and j["says"].startswith("0 of 100 pieces decided") and SB.percent(j) == 0, j)
check("Shred is its pieces, not its checklist: 54 of 193 is 28 percent", SB.percent(s) == 28 and s["says"].startswith("54 of 193 pieces decided"), (SB.percent(s), s))
check("by document says the same", next(r for r in b["docs"] if r["key"] == L_)["says"] == l["says"] and SB.percent(next(r for r in b["docs"] if r["key"] == L_)) == 58)

# all decided, not ticked; then ticked
M = matrix(files={"Section L.docx": (93, 93), "Attachment J-1 SOW.docx": (0, 100)})
l = row(board(M), L_)
check("every piece decided and no tick: 99, never 100, and what is left", l["state"] == DL.IN_PROGRESS and SB.percent(l) == 99 and "Not read to the end" in l["says"], l)
rec = WR.Record(ws); part = lambda n: next(p for p in DF.facts("shred", ws, path)["read"]["parts"] if p["key"] == ids[n])
DL.tick(rec, "shred", "read", True, None, part("Section L")["basis"], "Dana", part=ids["Section L"])
b = board(M); l = row(b, L_)
check("ticked: complete, 100", l["state"] == DL.COMPLETE and SB.percent(l) == 100, l)
check("... and Shred counts it by its size", SB.percent(row(b, "shred")) == 48, SB.percent(row(b, "shred")))

# the check box on Shred is the same tick
M = matrix(files={"Section L.docx": (93, 93), "Attachment J-1 SOW.docx": (20, 100)})
ws.set("assign_reviewed", {"Attachment J-1 SOW.docx": "2026-12-22 10:00"})
j = row(board(M), J)
check("a document marked shredded on Shred before 4.325.0 is complete here", j["state"] == DL.COMPLETE and "Dec 22" in j["says"], j)
ws.set("assign_reviewed", {})
DF.shredded(WR.Record(ws), ws, "Attachment J-1 SOW.docx", True, "Dana")
check("marked shredded now: the tick is given, with the name", row(board(M), J)["state"] == DL.COMPLETE and "Dana" in row(board(M), J)["says"], row(board(M), J))
DF.shredded(WR.Record(ws), ws, "Attachment J-1 SOW.docx", False, "Dana")
check("... and taken off", row(board(M), J)["state"] == DL.IN_PROGRESS and SB.percent(row(board(M), J)) == 20, row(board(M), J))
check("a file on no list ticks nothing", DF.shredded(WR.Record(ws), ws, "Section M.docx", True, "Dana") is False)
DF.mark_shredded(ws, ids["Section L"], True)
check("the line's tick marks Shred's check box", "Section L.docx" in ws.get("assign_reviewed"))
DF.mark_shredded(ws, ids["Section L"], False)
check("... and takes it off", not ws.get("assign_reviewed"))

# one not read in yet, and no matrix open
b = board(matrix(files={"Section L.docx": (93, 93)}))
check("a document not extracted says so and holds Shred back", row(b, J)["says"].startswith("Not extracted yet") and SB.percent(row(b, "shred")) == 50, (row(b, J), SB.percent(row(b, "shred"))))
check("no matrix to read: no count is made up", row(SB.board(ws, path), J)["says"] == "Not read to the end yet")

# a new version keeps what was decided on the text that stayed; pieces waiting on the old file still count
lib.load(); f2 = docx("Section L Amendment 1.docx", "The Offeror shall read Section L again.")
lib.add(f2, [{"x": "The Offeror shall read Section L again."}], doc_id=ids["Section L"], role="matrix")
b = board(matrix(files={"Section L.docx": (10, 10), "Section L Amendment 1.docx": (30, 70), "Attachment J-1 SOW.docx": (0, 20)})); l = row(b, L_)
check("a new version: look again, with its pieces from both files", l["state"] == DL.LOOK_AGAIN and SB.percent(l) == 50 and "40 of 80 pieces decided" in l["says"], l)
check("the whole and its parts agree", SB.percent(row(b, "shred")) == 40, SB.percent(row(b, "shred")))

# the tool's line read again: the same numbers
was = {k: (r["state"], r["says"], SB.percent(r)) for k, r in SB.every(b).items()}
SB.put(b, DL.status("shred", DF.facts("shred", ws, path), WR.Record(ws), None, DL.left_out(ws)))
check("put changes nothing that did not change", {k: (r["state"], r["says"], SB.percent(r)) for k, r in SB.every(b).items()} == was)

# every other job: a line part done counts for its part
st = lambda job, facts: DL.status(job, facts, WR.Record(ws), None, {})
s = st("matrix", {"placed": {"left": 50, "total": 100}, "empty": {"left": 5, "total": 10}, "leads": {"left": 0, "total": 10}})
check("Matrix: half, half, all and none of four lines is half", abs(s["part"] - 0.5) < 1e-9 and SB.percent(SB.job_row(s)) == 50, s["part"])
s = st("acronyms", {"meaning": {"left": 0, "total": 10, "wait": 4}})
check("terms with their authors are not done yet", abs(s["part"] - 0.6 / 5) < 1e-9, s["part"])
s = st("submit", {"deliverables": {"left": 1, "total": 1000}, "check": {"left": 0}, "basis": {}})
check("a line with no total counts whole or not at all", 0.66 < s["part"] < 0.67, s["part"])
s = st("documents", {"typed": {"left": 3, "total": 3}})
check("nothing done is 0", s["state"] == DL.NOT_STARTED and SB.percent(SB.job_row(s)) == 0, s)
k = SB._acronym_kid({"id": "d", "shown": "Volume I", "file": "", "volume": "Volume I"}, {"scanned": (0, 1), "decided": (18, 60), "firstuse": (5, 10), "was": ""})
check("a draft's acronyms: scanned, 42 of 60, 5 of 10", SB.percent(k) == 73, SB.percent(k))
r = lambda part, state: SB.percent({"part": part, "state": state})
check("begun is never 0, not complete is never 100", (r(0.001, DL.IN_PROGRESS), r(1.0, DL.WAITING), r(0.2, DL.COMPLETE), r(0.4, DL.NOT_STARTED)) == (1, 99, 100, 0))
print(f"{sum(checks)}/{len(checks)}"); sys.exit(0 if all(checks) else 1)
