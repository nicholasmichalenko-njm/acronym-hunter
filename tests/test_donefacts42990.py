"""4.299.0 (BD-B): what each App line of "Complete means" holds now, from an effort's own files (donefacts.py): documents,
Shred, the matrix, the setup, acronyms, Graphics Review, Redlining and Submit; and what a by-eye tick is given on.
Fictional content."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import docversions as DV, docxw, donefacts as DF, donelist as DL, effort as E, effortrec as R, toollists as TL
import workrecord as WR, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def docx(name, text):
    d = docxw.Doc(); d.heading("1 Kestrel", 1); d.para(text); p = os.path.join(tmp, name); d.save(p); return p


eff = os.path.join(tmp, "Kestrel"); os.makedirs(eff)
path = os.path.join(eff, "Kestrel_Effort_List.xlsx")
L = E.EffortList(path, "Kestrel"); L.pending = True; L.save()
ws = W.Workspace(W.data_dir_for(path), "Kestrel")


def facts(job, M=None):
    return DF.facts(job, ws, path, M)


for j in ("documents", "shred", "matrix", "setup", "acronyms", "graphics", "redline", "submit"):
    s = DL.status(j, facts(j), WR.Record(ws))
    check(f"an empty effort: {j} is Not started", s["state"] == DL.NOT_STARTED, s)
check("looking makes nothing", not os.path.exists(ws.p("graphics_review")) and not os.path.exists(ws.p(WR.FILE)))

# Documents
lib = DV.Library(ws.p("documents"))
a, v1 = lib.add(docx("Section L.docx", "The Offeror shall describe its approach."), [{"x": "The Offeror shall describe its approach."}], role="matrix")
b, _ = lib.add(docx("Notes.docx", "Kestrel notes."), [{"x": "Kestrel notes."}], role_confirmed=False)
f = facts("documents")
check("a file with its type only suggested is left", (f["typed"]["left"], f["typed"]["total"]) == (1, 2), f)
was = f["basis"]["sent"]
lib.add(docx("Section L amended.docx", "The Offeror shall describe its whole approach."), [{"x": "The Offeror shall describe its whole approach."}], doc_id=a["id"], role="matrix")
f = facts("documents")
check("a new version's changes are left to review", f["changes"]["left"] == 1, f)
check("a new file changes what 'everything' was ticked on", f["basis"]["sent"] != was)

# Shred
TL.add(ws, "shred", [a["id"]])
f = facts("shred")
check("the documents on Shred's list, each on its newest version", [(p["key"], p["name"]) for p in f["read"]["parts"]] == [(a["id"], a["name"])], f)
import custqa as Q, reshred as RS
rec = R.Record(ws.root); Q.add(rec, "Is the page limit per volume?"); rec.save()
RS.Queue(ws.root).load().add("p", "k", a["name"], "Amendment 1")
f = facts("shred")
check("an open question and a passage to mark again are left", (f["questions"]["left"], f["resolved"]["left"]) == (1, 1), f)

# Matrix and setup
import compliance as C, setupdoc as SD


class FakeM:
    pass


M = FakeM(); M.name = "Kestrel"; M.setup = {}; M.history = []; M.path = ""; M.pending = False
M.outline = C.parse_outline("1 Technical\n1.1 Approach\n1.2 Staffing\n")
labs = SD.labels(M)
item = lambda i, d, m: {"id": i, "decision": d, "map": m, "text": f"The Offeror shall {i}.", "doc": "Section L"}
M.items = [item("L1", "Keep", labs[1]), item("L2", "Keep", ""), item("L3", "Drop", "")]
f = facts("matrix", M)
check("placed, empty sections (a parent of a filled one is not empty) and leads", (f["placed"]["left"], f["placed"]["total"], f["empty"]["left"], f["leads"]["left"])
      == (1, 2, 1, 3), f)
was = f["basis"]["sense"]
M.items[1]["map"] = labs[2]
check("placing a requirement changes what 'make sense' was ticked on", facts("matrix", M)["basis"]["sense"] != was)
f = facts("setup", M)
check("no setup yet", f["made"]["left"] == 1 and f["fresh"]["left"] == 1, f)
S = SD.setup_of(M); S["exports"] = [dict(SD.snapshot(M), time="2026-12-01 09:00")]; M.history.append(["2026-12-01 09:00", "x", "(setup)", "setup made: 1 file(s)"])
f = facts("setup", M)
check("the setup made on this outline", f["made"]["left"] == 0 and f["fresh"]["left"] == 0, f)
M.outline = C.parse_outline("1 Technical\n1.1 Approach\n1.2 Staffing\n1.3 Schedule\n")
f = facts("setup", M)
check("a section added since: make it again", f["made"]["left"] == 0 and f["fresh"]["left"] == 1, f)

# Acronyms
d1 = docx("Kestrel Volume I.docx", "The Kestrel Telemetry Vehicle (KTV) flies.")
vol, _ = lib.add(d1, [{"x": "The KTV flies."}], role="reference", category="ours", draft=True)
vol["draft"], vol["volume"] = True, "Technical Volume"; lib.save()
import draftvols as DVL, acrchecks as AK, firstusefix as FX, acrreview as AR
row = next(r for r in DVL.drafts(ws, None) if r["file"])
f = facts("acronyms")
check("a draft nobody scanned", f["scanned"]["left"] == 1 and "firstuse" not in f, f)
AK.add(ws, row["volume"], AK.snapshot({"use": {"KTV": 1}}, row["file"]), doc=vol["id"], version=vol["versions"][-1]["id"])
one = {"term": "KTV", "definition": "Kestrel Telemetry Vehicle", "kind": "again", "para": 1, "edits": []}
FX.write_shared(path, ws, row["volume"], row["file"], [one])
f = facts("acronyms")
check("scanned; first use has one to answer", f["scanned"]["left"] == 0 and (f["firstuse"]["left"], f["firstuse"]["total"]) == (1, 1), f)
L = E.EffortList(path, "Kestrel").load()
L.add_or_update("KTV", Definition="Kestrel Telemetry Vehicle"); L.add_or_update("KSF", Definition=""); L.pending = True; L.save()
f = facts("acronyms")
check("a term with no meaning is left", (f["meaning"]["left"], f["meaning"]["total"]) == (1, 2), f)
AR.mark(ws, "KSF")
f = facts("acronyms")
check("marked for its author: with others, not left", (f["meaning"]["left"], f["meaning"]["wait"]) == (0, 1), f)
check("the list was never exported", f["exported"]["left"] == 1)
DF.exported(WR.Record(ws), ws, path)
check("exported", facts("acronyms")["exported"]["left"] == 0)
L = E.EffortList(path, "Kestrel").load(); L.rows["KSF"]["Definition"] = "Kestrel Science Facility"; L.pending = True; L.save()
import programdocs as PDX
_was, PDX.merged = PDX.merged, None                       # a list already open is used as it is, its workbook not read again
got = DF.facts("acronyms", ws, path, None, L)
PDX.merged = _was
check("the open list counts the same as its file", got.get("meaning") == facts("acronyms")["meaning"] and got.get("exported") == facts("acronyms")["exported"], got)
check("a meaning changed since: export again", facts("acronyms")["exported"]["left"] == 1)
lib.add(docx("Kestrel Volume I rev 2.docx", "The KTV flies twice."), [{"x": "The KTV flies twice."}], doc_id=vol["id"], role="reference", category="ours", draft=True)
f = facts("acronyms")
check("a new draft: scan again, and first use again", f["scanned"]["left"] == 1 and f["firstuse"]["left"] >= 1, f)

# Graphics Review
import grmodel as G, grstore as GS
os.makedirs(ws.p("graphics_review"), exist_ok=True)
st = GS.Store(ws.p("graphics_review")); eid = st.current()
state = st.load(eid); G.add_person(state, "Dana", "Designer")
pic = G.add_picture(state, "Orbit", "a.png", 10, 10, "Dana")
G.add_mark(state, pic, 1, "box", [1, 1, 5, 5], "Dana", note="Move this"); st.save(eid, state)
f = facts("graphics")
check("an open thread and a graphic nobody approved", (f["threads"]["left"], f["approved"]["left"], f["approved"]["total"]) == (1, 1, 1), f)
G.decide(state, pic, 1, "Dana", G.APPROVED_AS_IS); st.save(eid, state)
check("approved", facts("graphics")["approved"]["left"] == 0)
G.add_version(state, pic, "Orbit", "b.png", 10, 10, "Dana"); st.save(eid, state)       # 4.323.0 (GV-1)
f = facts("graphics")
check("a new version keeps the last one's open thread left to do", (f["threads"]["left"], f["approved"]["left"]) == (1, 1), f)
import grjoin as J
J.answer(state, pic, G.version(state, pic, 1)["marks"][0]["id"], "Dana", True); st.save(eid, state)
check("... until it is checked as fixed", facts("graphics")["threads"]["left"] == 0)

# Redlining
f = facts("redline")
check("nothing to redline: no line counts", all(f[k].get("none") for k in ("prepared", "agreed")), f)
TL.add(ws, "redline", [a["id"]])
f = facts("redline")
check("a document to prepare", f["prepared"]["left"] == 1 and not f.get("agreed", {}).get("none"), f)

# Submit
f = facts("submit")
check("the check has not run", f["check"]["left"] == 1 and f["check"]["detail"] == "Not run yet", f)
import finalcheck as FC, deliverables as DEL
ok = {"volume": "Kestrel", "docx": d1, "pdf": "", "lines": [], "counts": {FC.FAIL: 2}}
ws.set("final_last", FC.stamp([ok])); check("two fails", facts("submit")["check"]["detail"] == "2 fails", facts("submit"))
ws.set("final_last", FC.stamp([dict(ok, counts={FC.FAIL: 0})])); check("no fails", facts("submit")["check"]["left"] == 0)
os.utime(d1, (1, 1)); check("a file changed since: run it again", facts("submit")["check"]["left"] == 1)
rec = R.Record(ws.root); DEL.add(rec, "Volume I", kind="Volume")
check("a deliverable not in", facts("submit")["deliverables"]["left"] == 1, facts("submit"))
with open(ws.p("documents", "index.json"), "w") as fh:
    fh.write("not json")
check("a file that cannot be read is not known, never done", all((x or {}).get("left") != 0 for k, x in facts("documents").items() if k != "basis"), facts("documents"))
print(f"{sum(checks)}/{len(checks)}"); sys.exit(0 if all(checks) else 1)
