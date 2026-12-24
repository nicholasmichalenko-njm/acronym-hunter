"""4.338.0 (step AD-2 of claude/stationkeeper-documents-hub-direction.md; Nicholas 2026-12-23 20:02 MT: "I can't seem to
change a uploaded doc to either another effort or program after it's been uploaded"), offscreen: one Move To... window
for a folder of this effort, another effort, a program, a new one or the Acronym Finder, for several documents at once.
A document moved into a program lands in Program Documents with its finds and decisions in its own list; one moved to an
effort lands in the folder picked; between the two the type is asked. Fictional (Kestrel, Osprey, Heron)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A
A.CONFIG_DIR = os.path.join(A.DATA_DIR, "config"); os.makedirs(A.CONFIG_DIR, exist_ok=True)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.DB_FILE = os.path.join(tmp, "db.csv")
import acrchecks as AK, acrmore as AM, acrpages as AG, docfolders as F, docversions as DOCV, docxw, draftvols as DVL, effort as E
import effortlib as EL, office_pdf as OP, owntypes as OT, programdocs as PD, programs as PG, typemarks as T, workspace as W
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt.mainwin import MainWindow

hangguard.arm("QT MOVE DOC 4.338.0", 600)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "", flush=True)


app = QApplication([]); D.apply(app)
paths = {}
for name in ("Kestrel", "Osprey"):
    d = os.path.join(tmp, name); os.makedirs(d)
    L = E.EffortList(os.path.join(d, f"{name}_Effort_List.xlsx"), name); L.pending = True; L.save()
    E.Registry(os.path.join(A.CONFIG_DIR, "efforts.json")).put(name, path=L.path)
    paths[name] = L.path
w = MainWindow(app, A.CONFIG_DIR, A.APP_VERSION); w.resize(1500, 950); w.show()
PG.create(w.efforts, A.DATA_DIR, "Heron")
paths["Heron"] = w.efforts.get("Heron")["path"]


def pump(n=8):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


def word(p, *text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    d = docxw.Doc()
    for t in text:
        d.para(t)
    d.save(p)
    return p


def lib_of(name):
    lib = DOCV.Library(os.path.join(W.data_dir_for(paths[name]), "documents")).load()
    return EL.attach(lib, paths[name])


def docs(name):
    lib = lib_of(name)
    return {d["name"]: (T.names(lib, d), F.place_of(lib, d)) for d in lib.all}


def by_name(lib, name):
    return next((d for d in lib.all if d["name"] == name), None)


def items(box):
    return [box.itemText(i) for i in range(box.count()) if box.itemText(i)]


# ------------------------------------------------------------------ an effort with a customer document, a draft and a label
OT.add("effort", "Past Effort")
OT.add("effort", "Briefing")
w.open_effort("Kestrel"); pump()
root = F.root(w.library_page.lib) or os.path.dirname(paths["Kestrel"])
lib = EL.attach(DVL._library(w.ws), paths["Kestrel"])


def put(name, place, *text, **k):
    p = word(os.path.join(root, *place.split("/"), name + ".docx"), *text)
    d, _v = lib.add(p, [{"x": t} for t in text], doc_name=name, who="test", save=False, **k)
    return d["id"]


SOW = put("Kestrel SOW", "02_Customer Documents", "The KSOW and the KLIST. KNOT.", category="customer", role="matrix")
VOL = put("Kestrel Volume", "01_Proposal/Pink", "The KDRAFT link.", category="ours")
BRF = put("Kestrel Briefing", "Library", "Slides.", category="ours")
ONE = put("Kestrel One", "Library", "One.", category="ours")
TWO = put("Kestrel Two", "Library", "Two.", category="ours")
for i in (VOL,):
    lib.doc(i)["draft"], lib.doc(i)["volume"] = True, "Technical Volume"
lib.doc(BRF)["own_type"] = "Briefing"
lib.save()
w.go("acronyms"); pump()
s = w.acronym_page.session


def find(t, places, meaning=""):
    s.results[t] = {"category": "Acronym", "count": len(places), "locations": list(places), "definitions": [meaning] if meaning else [],
                    "selected_definition": meaning, "status": "", "in_db": False, "excluded": False}


find("KSOW", ["Kestrel SOW.docx (p. 2)"], "Kestrel Statement of Work")
find("KNOT", ["Kestrel SOW.docx (p. 4)"])
s.exclude(["KNOT"])
AM.add_manual(s, "KLIST", "Acronym", "Kestrel List Term", "Kestrel SOW.docx (p. 3)", ("results", "list"))
TV = "Technical Volume"
AM.add_manual(s, "KDRAFT", "Acronym", "Kestrel Draft Term", f"{DVL.FROM}: {TV}", ("results", "list"))
for x in (s.results["KDRAFT"], s.manual_items["KDRAFT"]):
    x["from_drafts"] = [TV]
AK.add(w.ws, TV, {"at": "2026-12-01T10:00:00", "file": "Kestrel Volume.docx", "terms": {"KDRAFT": {"text": 1}}, "figures": {},
                  "unread": [], "figure_info": {}}, doc=VOL, version=lib.doc(VOL)["versions"][0]["id"])
s.save_now(); w.acronym_page.fill(); pump()
w.go("library"); pump()
pg = w.library_page; pg.refresh(); pump()
from skqt import movedoc as MD

# ------------------------------------------------------------------ the window
dlg = MD.MoveTo(pg, [pg.lib.doc(SOW)])
check("the window is Move To", dlg.windowTitle() == "Move To", dlg.windowTitle())
check("it lists this effort, the others, the programs, a new effort or program, and the Acronym Finder", items(dlg.to)
      == ["Kestrel (this effort)", "Osprey", "Heron (program)", "New Effort...", "New Program...", "Acronym Finder"], items(dlg.to))
check("it starts on this effort and the folder the document is in", dlg.to.currentIndex() == 0
      and dlg.folder.currentData() == "02_Customer Documents" and not dlg.folder.isHidden(), dlg.folder.currentText())
check("... with nothing to move yet, so Move waits", not dlg.go.isEnabled())
check("... and no type is asked", dlg.type.isHidden())
dlg.folder.setCurrentIndex(dlg.folder.findData("Library"))
check("another folder can be moved to", dlg.go.isEnabled())
dlg.to.setCurrentIndex(dlg.to.findText("Osprey"))
check("another effort asks the folder, not the type", not dlg.folder.isHidden() and dlg.type.isHidden() and dlg.go.isEnabled())
check("... says what goes", "Kestrel SOW" in dlg.what.text() and "Osprey" in dlg.what.text() and "3 finds" in dlg.what.text(), dlg.what.text())
check("... and offers the term only it put on the list, ticked", not dlg.terms.isHidden() and dlg.terms.isChecked() and "KLIST" in dlg.terms.text())
dlg.to.setCurrentIndex(dlg.to.findText("Heron (program)"))
check("a program asks no folder: it says Program Documents", dlg.folder.isHidden() and not dlg.fixed.isHidden()
      and dlg.fixed.text() == "Program Documents", dlg.fixed.text())
check("... and asks the type from the program's own list", not dlg.type.isHidden()
      and items(dlg.type) == ["No Type"] + OT.names("program"), items(dlg.type))
check("... never guessed: it starts on No Type", dlg.type.currentText() == "No Type" and dlg.go.isEnabled())
dlg.to.setCurrentIndex(dlg.to.findText("New Effort..."))
check("New Effort... asks its name and where it is saved, and the folder", not dlg.name.isHidden() and not dlg.saved.isHidden()
      and not dlg.folder.isHidden() and not dlg.go.isEnabled())
dlg.to.setCurrentIndex(dlg.to.findText("New Program..."))
check("New Program... asks its name only", not dlg.name.isHidden() and dlg.saved.isHidden() and not dlg.go.isEnabled())
dlg.name.setText("Osprey")
check("... and a name in use is refused, with why", not dlg.go.isEnabled() and bool(dlg.reason.text()))
dlg.to.setCurrentIndex(dlg.to.findText("Acronym Finder"))
check("the Acronym Finder asks no folder, type or name", dlg.folder.isHidden() and dlg.type.isHidden() and dlg.name.isHidden() and dlg.go.isEnabled())
dlg = MD.MoveTo(pg, [pg.lib.doc(BRF)])
dlg.to.setCurrentIndex(dlg.to.findText("Heron (program)"))
check("a label the other side has too is kept", dlg.type.currentText() == "Briefing", dlg.type.currentText())
dlg = MD.MoveTo(pg, [pg.lib.doc(ONE), pg.lib.doc(TWO)])
dlg.to.setCurrentIndex(dlg.to.findText("Osprey"))
check("several documents: the window says how many", "2 documents" in dlg.what.text(), dlg.what.text())

# ------------------------------------------------------------------ inside this effort
check("a move inside the effort: both files go to the folder", MD.run(pg, [ONE, TWO], {"place": "Library/Older"}) == 2
      and docs("Kestrel")["Kestrel One"][1] == docs("Kestrel")["Kestrel Two"][1] == "Library/Older", docs("Kestrel"))

# ------------------------------------------------------------------ to another effort, in the folder picked
got = MD.run(pg, [ONE, TWO], {"into": "Osprey", "place": "03_References/Past"}); pump()
pg = w.library_page
check("two documents move to Osprey, in the folder picked", got == 2 and docs("Osprey").get("Kestrel One", ("", ""))[1]
      == docs("Osprey").get("Kestrel Two", ("", ""))[1] == "03_References/Past", (got, docs("Osprey")))
check("... and left Kestrel", not {"Kestrel One", "Kestrel Two"} & set(docs("Kestrel")) and w.effort_name == "Kestrel")

# ------------------------------------------------------------------ into a program
got = MD.run(pg, [SOW], {"into": "Heron", "type": "own:Specification", "terms": True}); pump()
pg = w.library_page
hd = docs("Heron")
check("into a program: it lands in Program Documents with the type picked", got == 1
      and hd.get("Kestrel SOW") == (["Specification"], PG.DOCS), hd)
hws = W.Workspace(W.data_dir_for(paths["Heron"]), "Heron")
hlib = lib_of("Heron")
hdoc = by_name(hlib, "Kestrel SOW")


def heron(doc):
    return PD.open_session(hws, (paths["Heron"], "Heron"), w.efforts, {}, doc["id"])


hs = heron(hdoc)
check("... its finds are in the document's own list, not the program's shared one", hs.results.get("KSOW", {}).get("locations")
      == ["Kestrel SOW.docx (p. 2)"] and not (hws.load_session() or {}).get("results"), (list(hs.results), list(hws.load_session() or {})))
check("... the meaning picked went too", hs.results.get("KSOW", {}).get("selected_definition") == "Kestrel Statement of Work")
check("... Not a term stays Not a term", AG.state_of(hs.results.get("KNOT", {})) == "not", hs.results.get("KNOT"))
check("... and the term it alone put on the list is on its list", hs.effort.rows.get("KLIST", {}).get("Definition") == "Kestrel List Term",
      list(hs.effort.rows))
s = w.acronym_page.session
check("... it all left Kestrel, whose Trash keeps it", "KSOW" not in s.results and "KLIST" not in s.effort.rows and "Kestrel SOW" not in docs("Kestrel"))
got = MD.run(pg, [VOL], {"into": "Heron", "type": "own:Engineering Report", "terms": True}); pump()
pg = w.library_page
hlib = lib_of("Heron")
hv = by_name(hlib, "Kestrel Volume")
hs = heron(hv)
check("a draft into a program is no draft there, and has the program's type", got == 1 and not hv.get("draft") and not hv.get("volume")
      and T.names(hlib, hv) == ["Engineering Report"], hv)
check("... its finds go by the document's name", hs.results.get("KDRAFT", {}).get("from_drafts") == ["Kestrel Volume"]
      and hs.results["KDRAFT"]["locations"] == [f"{DVL.FROM}: Kestrel Volume"] and "KDRAFT" in hs.effort.rows, hs.results.get("KDRAFT"))
check("... and so does its reading", [c.get("version") for c in AK.history(hws, "Kestrel Volume")] == [hv["versions"][0]["id"]],
      AK.history(hws, "Kestrel Volume"))

# ------------------------------------------------------------------ the program open: it is all there, and stays
w.open_effort("Heron"); pump()
w.go("library"); pump()
pg = w.library_page
for _ in range(2):
    w.watch_now()
    end = time.time() + 30
    pump()
    while (pg.running() or w.acronym_page.worker is not None) and time.time() < end:
        pump(2)
    pump()
check("the folder check changes nothing and adds nothing twice", {k: v[0] for k, v in docs("Heron").items()}
      == {"Kestrel SOW": ["Specification"], "Kestrel Volume": ["Engineering Report"]}, docs("Heron"))
dlg = MD.MoveTo(pg, [pg.lib.doc(hv["id"])])
check("from a program the list starts on this program", items(dlg.to) == ["Heron (this program)", "Kestrel", "Osprey", "New Effort...",
                                                                          "New Program...", "Acronym Finder"], items(dlg.to))
dlg.to.setCurrentIndex(dlg.to.findText("Osprey"))
check("to an effort the folder and one of the effort's types are asked", not dlg.folder.isHidden() and not dlg.type.isHidden()
      and items(dlg.type) == ["No Type"] + [n for _k, n in T.offered(lib_of("Osprey"))], items(dlg.type))

# ------------------------------------------------------------------ from a program to an effort
got = MD.run(pg, [hv["id"]], {"into": "Osprey", "place": "01_Proposal/Red", "type": "draft", "terms": True}); pump()
pg = w.library_page
olib = lib_of("Osprey")
ov = by_name(olib, "Kestrel Volume")
check("out of a program into an effort: the folder and the type picked", got == 1 and ov is not None and T.of(olib, ov) == ["draft"]
      and F.place_of(olib, ov) == "01_Proposal/Red", ov)
ores = (W.read_json(os.path.join(W.data_dir_for(paths["Osprey"]), "session.json"), {}) or {}).get("results") or {}
ows = W.Workspace(W.data_dir_for(paths["Osprey"]), "Osprey")
vol = __import__("acrdocpart").volume(ows, ov) if ov else ""
check("... its finds are from that effort's draft, and its reading too", bool(vol) and ores.get("KDRAFT", {}).get("from_drafts") == [vol]
      and len(AK.history(ows, vol)) == 1, (vol, ores.get("KDRAFT")))
OL = E.EffortList(paths["Osprey"], "Osprey").load()
check("... its list went with it", OL.rows.get("KDRAFT", {}).get("Definition") == "Kestrel Draft Term", list(OL.rows))
check("... and it left the program", "Kestrel Volume" not in docs("Heron") and w.effort_name == "Heron", docs("Heron"))
got = MD.run(pg, [hdoc["id"]], {"into": "Kestrel", "place": "02_Customer Documents", "type": "customer", "terms": True}); pump()
klib = lib_of("Kestrel")
kd = by_name(klib, "Kestrel SOW")
check("a program document becomes a Customer Doc of an effort", got == 1 and kd is not None and T.of(klib, kd) == ["customer"]
      and kd.get("category") == "customer" and kd.get("role") == "matrix", kd)
kres = (W.read_json(os.path.join(W.data_dir_for(paths["Kestrel"]), "session.json"), {}) or {}).get("results") or {}
check("... with its finds at their places", kres.get("KSOW", {}).get("locations") == ["Kestrel SOW.docx (p. 2)"], kres.get("KSOW"))

# ------------------------------------------------------------------ a new program, and two of one name
w.open_effort("Osprey"); pump()
w.go("library"); pump()
pg = w.library_page; pg.refresh(); pump()
one = by_name(pg.lib, "Kestrel One")["id"]
got = MD.run(pg, [one], {"program": "Merlin", "type": ""}); pump(20)
pg = w.library_page
paths["Merlin"] = (w.efforts.get("Merlin") or {}).get("path", "")
check("New Program...: the program is made and the document is in it", got == 1 and PG.is_program(w.efforts, "Merlin")
      and docs("Merlin") == {"Kestrel One": ([], PG.DOCS)}, paths["Merlin"] and docs("Merlin"))
check("... and the effort it began in is still open", w.effort_name == "Osprey" and "Kestrel One" not in docs("Osprey"))
again = os.path.join(F.root(pg.lib), "Library", "Kestrel One.docx")
word(again, "Another file of that name.")
lib = pg.lib
d2, _v = lib.add(again, [{"x": "other"}], doc_name="Kestrel One", who="test", category="ours")
pg.refresh(); pump()
got = MD.run(pg, [d2["id"]], {"into": "Merlin", "type": ""}); pump()
check("another document of a name the program has keeps apart from it", got == 1 and sorted(docs("Merlin"))
      == ["Kestrel One", "Kestrel One (2)"], docs("Merlin"))
pg = w.library_page
check("nothing selected: said, and nothing moves", (pg.table.clearSelection(), MD.run(pg))[1] == 0
      and "Select" in w.statusBar().currentMessage(), w.statusBar().currentMessage())

print(f"{'PASS' if all(checks) else 'FAIL'}: {sum(checks)} of {len(checks)} checks")
hangguard.end(0 if all(checks) else 1)
