"""PB-B (4.295.0), the core: in a program every document has its own acronym list, finds and decisions, kept inside the
program's app data; a meaning decided in one is offered first in the others; Not a term holds for the whole program; an
earlier shared list is kept and read. His card 2026-12-21 17:54 MT: "One list per document". Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
A.CONFIG_DIR = os.path.join(A.DATA_DIR, "config"); os.makedirs(A.CONFIG_DIR, exist_ok=True)
A.CHOICES_FILE = os.path.join(tmp, "choices.json"); A.DB_FILE = os.path.join(tmp, "db.csv")
import acrcarry as AC, acrsession as S, acrsuggest as AS, docversions as DV, docxw, effort as E, programs as PG, workspace as W
import programdocs as PD

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def word(name, text, sub=""):
    d = docxw.Doc(); d.heading("Overview", 1); d.rich([(text, None)])
    os.makedirs(os.path.join(tmp, "in", sub), exist_ok=True)
    p = os.path.join(tmp, "in", sub, name); d.save(p)
    return p


def find(loc, **kw):
    return dict({"category": "Acronym", "count": 1, "locations": [loc], "definitions": [], "status": "Needs Review", "change": ""}, **kw)


reg = E.Registry(os.path.join(A.CONFIG_DIR, "efforts.json"))
name = PG.create(reg, A.DATA_DIR, "Kestrel Fleet")
path = reg.get(name)["path"]
ws = W.Workspace(W.data_dir_for(path), name)
home = (path, name)
check("a program with no documents yet still opens, on nothing", PD.docs(ws) == []
      and PD.open_session(ws, home, reg, {}).doc is None)
AC.add_documents(reg.get(name), [word("Fleet Manual.docx", "The KRI records each pass.")], what="reference")
AC.add_documents(reg.get(name), [word("Range Guide.docx", "The KRI is checked. The KMX log is kept.")], what="reference")
docs = PD.docs(ws)
check("every program document is listed, by name", [d["name"] for d in docs] == ["Fleet Manual", "Range Guide"], docs)
man, guide = docs
a = PD.open_session(ws, home, reg, {}, man["id"])
check("a document's session is its own: its name, the program's root", a.effort.name == "Fleet Manual" and a.ws.root == ws.root
      and a.doc["id"] == man["id"] and os.path.commonpath([a.effort.path, ws.root]) == ws.root, a.effort.path)
check("... and it answers for the program where the program is asked", PD.home_of(a) == home)
a.results = {"KRI": find("Fleet Manual.docx (p1)"), "KMX": find("Fleet Manual.docx (p1)")}
a.add(["KRI"], "Kestrel Range Instrument"); a.set_status(["KMX"], "Not a term"); a.save()
b = PD.open_session(ws, home, reg, {}, guide["id"])
check("the other document's list starts empty", b.effort.rows == {} and b.results == {})
b.results = {"KRI": find("Range Guide.docx (p1)"), "KMX": find("Range Guide.docx (p1)")}
PD.sync(b)
sg = AS.suggestions(b.results["KRI"])
check("a meaning decided in one document is offered first in the other, naming it", sg and sg[0]["definition"] == "Kestrel Range Instrument"
      and sg[0]["source"] == "Program" and "Fleet Manual" in sg[0]["why"], sg)
check("... it is offered, not taken", "KRI" not in b.effort.rows)
check("Not a term holds in every document of the program (call a)", b.effort.rows.get("KMX", {}).get("Status") == "Not a term"
      and b.results["KMX"].get("excluded"), b.effort.rows.get("KMX"))
b.add(["KRI"], "Kestrel Range Index"); b.save()
a = PD.open_session(ws, home, reg, {}, man["id"])
check("two documents, two lists, each with its own meaning", a.effort.rows["KRI"]["Definition"] == "Kestrel Range Instrument"
      and E.EffortList(b.effort.path).load().rows["KRI"]["Definition"] == "Kestrel Range Index")
check("... the finds and places are kept apart too", a.results["KRI"]["locations"] == ["Fleet Manual.docx (p1)"], a.results.get("KRI"))
a.set_status(["KMX"], "In the list")
b = PD.open_session(ws, home, reg, {}, guide["id"])
check("Not a term taken back in the document that said it is taken back in the others", "KMX" not in b.effort.rows
      and not b.results["KMX"].get("excluded"), b.effort.rows.get("KMX"))
b.set_status(["KMX"], "Not a term")
a = PD.open_session(ws, home, reg, {}, man["id"])
check("a document's own decision wins over the program's", a.effort.rows["KMX"]["Status"] == "In the list")

# a third document: both meanings, the newest decided first (call b)
AC.add_documents(reg.get(name), [word("Site Plan.docx", "The KRI is moved.")], what="reference")
site = PD.docs(ws)[-1]
la = E.EffortList(a.effort.path, "Fleet Manual").load()
la.history = [["2026-01-02 08:00", "x", "KRI", "added"]]; la.pending = True; la.save()
c = PD.open_session(ws, home, reg, {}, site["id"])
c.results = {"KRI": find("Site Plan.docx (p1)")}; PD.sync(c); c.save()
sg = [x for x in AS.suggestions(c.results["KRI"]) if x["source"] == "Program"]
check("differing meanings are both offered, the newest decided first, each with its document", [x["definition"] for x in sg]
      == ["Kestrel Range Index", "Kestrel Range Instrument"] and "Range Guide" in sg[0]["why"] and "Fleet Manual" in sg[1]["why"], sg)

# first uses, picked meanings and flags are the document's; the rest is the program's
c.ws.set("picked_definitions", {"KRI": "x"}); c.ws.set("some_program_setting", 1)
a = PD.open_session(ws, home, reg, {}, man["id"])
check("what was picked for one document is not seen in another; a program setting is", a.ws.get("picked_definitions", {}) == {}
      and a.ws.get("some_program_setting") == 1 and "picked_definitions" not in ws.settings())
import acrflags as FL
FL.add(c.ws, "KRI", "Site Plan.docx (p1)", "Other", "check")
check("a flag is the document's own", FL.terms(c.ws) == {"KRI"} and not FL.terms(a.ws) and not FL.terms(ws), (FL.terms(c.ws), FL.terms(a.ws)))

# Export everything: every document's own list
a.save(); c.save()
out = os.path.join(tmp, "all"); os.makedirs(out)
made = sorted(os.path.basename(p) for p in PD.export_lists(c, out))
check("Export everything writes each document's own list", any(m.startswith("Fleet_Manual_Acronym_List") for m in made)
      and any(m.startswith("Range_Guide_Acronym_List") for m in made) and not any(m.startswith("Site_Plan") for m in made), made)

# renamed on Documents, and a new version: the list stays with its document
lib = DV.Library(ws.p("documents")).load()
d = next(x for x in lib.all if x["name"] == "Site Plan"); d["name"] = "Site Survey Plan"; lib.save()
c = PD.open_session(ws, home, reg, {}, site["id"])
check("a renamed document keeps its list and its finds", c.effort.name == "Site Survey Plan" and "KRI" in c.results, c.effort.name)

# every list of the program read together: the macros' word list and the counts
m = PD.merged(path, name)
check("the program's lists read as one where one is needed: every term, the newest meaning", set(m.rows) == {"KRI", "KMX"}
      and m.rows["KRI"]["Definition"] == "Kestrel Range Index", {t: r["Definition"] for t, r in m.rows.items()})
import effortdata as ED
keep, ignore = ED._acronyms(path)
check("... and the macros get the words of every document", [k["acronym"] for k in keep] == ["KRI"], (keep, ignore))
reg.put("Heron", path=os.path.join(tmp, "Heron", "Heron_Effort_List.xlsx"))
check("an effort is no program: its list is read as before", PD.merged(reg.get("Heron")["path"], "Heron").rows == {})

# a program made before 4.295.0: one shared list and one shared session
old = PG.create(reg, A.DATA_DIR, "Osprey Yard"); opath = reg.get(old)["path"]
ows = W.Workspace(W.data_dir_for(opath), old)
AC.add_documents(reg.get(old), [word("Yard Manual.docx", "The OYC runs.", "o"), ], what="reference")
AC.add_documents(reg.get(old), [word("Crane Guide.docx", "The OYC lifts. The CRB stops.", "o")], what="reference")
s = S.AcronymSession(ows, opath, reg, {})
s.results = {"OYC": find("Yard Manual.docx (p1)", count=2, locations=["Yard Manual.docx (p1)", "Crane Guide.docx (p1)"]),
             "OYCs": find("Crane Guide.docx (p1)"), "CRB": find("Crane Guide.docx (p1)"), "ZZT": find("Crane Guide.docx (p1)")}
s.add(["OYC"], "Osprey Yard Control"); s.set_status(["ZZT"], "Not a term"); s.set_plural("OYCs", "OYC")
L = s.effort; L.add_or_update("QQR", Definition="Quay Quick Release"); L.pending = True; s._save_effort_list(); s.save()
before = {t: dict(r) for t, r in E.EffortList(opath).load().rows.items()}
yard, crane = sorted(PD.docs(ows), key=lambda d: d["name"], reverse=True)
g = PD.open_session(ows, (opath, old), reg, {}, crane["id"])
check("an earlier program's document starts from its own finds, already decided", set(g.results) == {"OYC", "OYCs", "CRB", "ZZT"}
      and g.effort.rows["OYC"]["Definition"] == "Osprey Yard Control" and g.effort.rows["ZZT"]["Status"] == "Not a term"
      and "QQR" not in g.effort.rows and g.plurals == {"OYCs": "OYC"}, (sorted(g.results), sorted(g.effort.rows), g.plurals))
check("... with only its own places", g.results["OYC"]["locations"] == ["Crane Guide.docx (p1)"], g.results["OYC"]["locations"])
y = PD.open_session(ows, (opath, old), reg, {}, yard["id"])
check("... and the other document has its own", set(y.effort.rows) == {"OYC"} and set(y.results) == {"OYC"}, sorted(y.effort.rows))
check("the earlier list is not changed", {t: dict(r) for t, r in E.EffortList(opath).load().rows.items()} == before)
y.results["QQR"] = find("Yard Manual.docx (p2)"); PD.sync(y)
sg = AS.suggestions(y.results["QQR"])
check("... and its meanings are still offered (call c)", sg and sg[0]["definition"] == "Quay Quick Release" and "earlier" in sg[0]["why"], sg)
y.list_remove(["OYC"])
y = PD.open_session(ows, (opath, old), reg, {}, yard["id"])
check("a term taken out stays out: the earlier list is laid in once", "OYC" not in y.effort.rows)

# an Acronym Finder job into a program: each of its documents gets its own part
jobdir = os.path.join(tmp, "Finder", "lists", "Job"); os.makedirs(jobdir)
p1, p2 = word("Dock Notes.docx", "The DNA is set.", "f"), word("Quay Notes.docx", "The QNB is set. The DNA too.", "f")
jl = os.path.join(jobdir, "Job Acronym List.xlsx")
js = S.AcronymSession(W.Workspace(jobdir, "Job"), jl, reg, {})
js.results = {"DNA": find("Dock Notes.docx (p1)", count=2, locations=["Dock Notes.docx (p1)", "Quay Notes.docx (p1)"]),
              "QNB": find("Quay Notes.docx (p1)"), "XJK": find("Quay Notes.docx (p1)")}
js.last_scan = {"paths": [p1, p2], "folder": None}
js.add(["DNA"], "Dock Number Assigned"); js.set_status(["XJK"], "Not a term"); js.save(); js.flush()
got = AC.carry(reg, old, jobdir, jl, "Job", what="reference")
check("a Finder job goes into a program", got["ok"] and got["documents"]["documents"] == 2, got)
rows = PD.docs(ows)
dock, quay = (next(d for d in rows if d["name"] == n) for n in ("Dock Notes", "Quay Notes"))
q = PD.open_session(ows, (opath, old), reg, {}, quay["id"]); k = PD.open_session(ows, (opath, old), reg, {}, dock["id"])
check("... each document with its own finds and places", set(k.results) == {"DNA"} and set(q.results) == {"DNA", "QNB", "XJK"}
      and k.results["DNA"]["locations"] == ["Dock Notes.docx (p1)"] and q.results["DNA"]["count"] == 1, (k.results, sorted(q.results)))
check("... its own list, decided as it was", set(k.effort.rows) == {"DNA"} and q.effort.rows["DNA"]["Definition"] == "Dock Number Assigned"
      and q.effort.rows["XJK"]["Status"] == "Not a term", (k.effort.rows, sorted(q.effort.rows)))
check("... Not a term for the whole program", "XJK" in PD.nots(ows), PD.nots(ows))
check("... the program opens on one of them, and its earlier list is as it was", PD.pick(ows)["id"] in (dock["id"], quay["id"])
      and {t: dict(r) for t, r in E.EffortList(opath).load().rows.items()} == before)
check("moving it again adds nothing twice", AC.carry(reg, old, jobdir, jl, "Job", what="reference")["finds"]["added"] == 0
      and len(PD.docs(ows)) == len(rows))
os.remove(p1); os.remove(p2)
got = AC.carry(reg, old, jobdir, jl, "Job", what="reference")
check("a job whose files are gone has no document to go to, and says so", not got["ok"] and "document" in got["why"], got)

n = sum(checks)
print(f"TEST PROGRAMDOCS 42950 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
