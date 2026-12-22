"""PB-B (4.295.0), the pages, offscreen: in a program Decide, Lists and First use are on one program document at a time,
picked in one Document list on the tab row; each document has its own list, export and first use; a meaning decided in
one is offered first on the card in the next, one click to accept. An effort still has one list. His card 2026-12-21
17:54 MT: "One list per document". Fictional (Kestrel, Heron)."""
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
import acrcarry as AC, docversions as DV, docxw, effort as E, office_pdf as OP, programdocs as PD
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import acrfilter as FI, decidecard as DC, design as D, docmanage as DM, programdocpick as PP, programsview as PV
from skqt.mainwin import MainWindow

hangguard.arm("QT PROGRAMDOCS 4.295.0", 600)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "", flush=True)


app = QApplication([]); D.apply(app)
w = MainWindow(app, A.CONFIG_DIR, A.APP_VERSION); w.resize(1500, 950); w.show()
said = []
_status = w.status
w.status = lambda m, *a, **k: (said.append(m), _status(m, *a, **k))[1]
ap, lp, fp = w.acronym_page, w.acrlist_page, w.draftacr_page


def pump(n=5):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


def settle(t=60):
    end = time.time() + t
    pump()
    while ap.worker is not None and time.time() < end:
        pump(2)
    pump()


def word(name, text, sub="in"):
    d = docxw.Doc(); d.heading("Overview", 1); d.rich([(text, None)])
    os.makedirs(os.path.join(tmp, sub), exist_ok=True)
    p = os.path.join(tmp, sub, name); d.save(p)
    return p


def add(home, *paths):
    AC.add_documents({"path": w.efforts.get(home)["path"]}, list(paths), what="reference")


def items():
    b = w.program_docs.box
    return [b.itemText(i) for i in range(b.count())]


def pick(name):
    b = w.program_docs.box
    b.setCurrentIndex(next(i for i in range(b.count()) if b.itemText(i).startswith(name))); b.activated.emit(b.currentIndex()); settle()


# ---- a program with no documents
PV.new_program(w, "Kestrel Fleet"); pump()
w.go("acronyms"); pump()
check("no document yet: the page says so, and the way in is Documents", ap.prog_empty.isVisibleTo(w) and not ap.empty.isVisibleTo(w)
      and not w.program_docs.isVisibleTo(w))
from skqt import acrextras as AX
check("... a term typed by hand has no list to go to, and is refused with the reason", AX.add_term(ap, term="KRI", definition="x", to=["list"]) == ""
      and "Documents" in said[-1], said[-1:])

# ---- two documents, two lists
add("Kestrel Fleet", word("Fleet Manual.docx", "The KRI records each pass. The KMX log is kept. The KRI is checked."))
add("Kestrel Fleet", word("Range Guide.docx", "The KRI is checked first. The KTO file is closed."))
w.go("overview"); pump(); w.go("acronyms"); pump()
check("one Document list on the tab row: every program document, no All documents", w.program_docs.isVisibleTo(w)
      and items() == ["Fleet Manual (not read yet)", "Range Guide (not read yet)"], items())
check("... nothing is read until he asks", not ap.session.results and ap.session.doc["name"] == "Fleet Manual")
PP.read(ap); settle()
check("the picked document is read, and only it", {"KRI", "KMX"} <= set(ap.session.results) and "KTO" not in ap.session.results, sorted(ap.session.results))
check("... the list says what is left in it", items()[0] == "Fleet Manual (2 to decide)" and items()[1].endswith("(not read yet)"), items())
ap.session.add(["KRI"], "Kestrel Range Instrument"); ap.fill(); pump()
first = ap.session.effort.path
pick("Range Guide")
check("picking another document shows it alone, read at once the first time", ap.session.doc["name"] == "Range Guide"
      and {"KRI", "KTO"} <= set(ap.session.results) and "KMX" not in ap.session.results, sorted(ap.session.results))
check("its list is its own", ap.session.effort.path != first and not ap.session.effort.rows and set(E.EffortList(first).load().rows) == {"KRI"})
means = DC.meanings(ap.session, "KRI")
check("the meaning decided in the first document is offered first, naming it", means and means[0]["definition"] == "Kestrel Range Instrument"
      and "Fleet Manual" in means[0]["src"] and not means[0]["decided"], means)
op = ap.onpage
w.go("acronyms"); pump()
from skqt import acrdecidetab as DT, acrdecide as AD
DT.go_term(ap, "KRI"); pump()
f = op.bar
check("the card opens with it picked: one click accepts it", f is not None and f.kind == "decide" and f.terms == ["KRI"]
      and DC.picked_text(f) == "Kestrel Range Instrument", f and DC.picked_text(f))
f.main.click(); pump()
check("... and it is on this document's list", ap.session.effort.rows.get("KRI", {}).get("Definition") == "Kestrel Range Instrument", ap.session.effort.rows)
m = FI.menu(ap)
check("Decide's Filter has no Document in a program: the one list is on the tab row", [a.text() for a in m.actions() if a.menu()] == ["Show"],
      [a.text() for a in m.actions()])

# ---- Lists and First use are on the same document
w.go("acrlist"); pump()
check("Lists is on the same document, its rows alone", w.program_docs.isVisibleTo(w) and w.program_docs.box.currentText().startswith("Range Guide")
      and "KRI" in lp.terms and "KMX" not in lp.slots, lp.slots)
check("... with no Volume row of its own", not lp.vol_row.isVisibleTo(w))
pick("Fleet Manual")
check("picking there changes Lists too", ap.session.doc["name"] == "Fleet Manual" and "KTO" not in lp.slots and "KMX" in lp.slots, lp.slots)
out = os.path.join(tmp, "out")
made = lp.export(out, "whole")
check("the export is the document's own list, under its name", made and all("Fleet_Manual" in os.path.basename(p) for p in made), made)
w.go("draftacr"); pump()
check("First use lists the picked document alone", fp.table.rowCount() == 1 and fp.table.item(0, 0).text() == "Fleet Manual",
      [fp.table.item(i, 0).text() for i in range(fp.table.rowCount())])
pick("Range Guide")
check("... and follows the pick", fp.table.rowCount() == 1 and fp.table.item(0, 0).text() == "Range Guide")
w.go("acronyms"); pump()
DT.read_again(ap); settle()
check("Scan again reads the picked document only", "KMX" not in ap.session.results and "KTO" in ap.session.results)

# ---- a new version, a file that is not Word, and a scan handed another document's file
time.sleep(1.1)
lib = DV.Library(w.ws.p("documents")).load()
add("Kestrel Fleet", word("Range Guide.docx", "The KRI is checked first. The KVB door is shut.", "v2"))
w.go("overview"); pump(); w.go("acronyms"); pump()
check("a new version of a document is the same document, with the same list", len(items()) == 2 and "KRI" in ap.session.effort.rows, items())
DT.read_again(ap); settle()
check("... and Scan again reads the new one", "KVB" in ap.session.results, sorted(ap.session.results))
import openpyxl
p = os.path.join(tmp, "Site Notes.xlsx")
wb = openpyxl.Workbook(); wb.active["A1"] = "The KSN is moved. The KRI stays."; wb.save(p)
add("Kestrel Fleet", p)
got = PD.of_path(PD.docs(w.ws), p)
ap.scan([got["path"]]); settle()
check("a file read from elsewhere goes to its own document's list", ap.session.doc["name"] == got["name"] and "KSN" in ap.session.results
      and "KTO" not in ap.session.results and w.program_docs.box.currentText().startswith(got["name"]), (ap.session.doc, sorted(ap.session.results)))
ap.scan([got["path"], next(d["path"] for d in PD.docs(w.ws) if d["name"] == "Fleet Manual")]); settle()
check("files of two documents: the open one's or the new one's alone, never both", not {"KSN", "KMX"} <= set(ap.session.results), sorted(ap.session.results))
pick(got["name"])
w.go("draftacr"); pump()
check("First use has nothing for a file that is not Word, and says why", not fp.card.isVisibleTo(w) and "Word" in fp.prog_empty.body_text
      and fp.prog_empty.isVisibleTo(w))
w.go("acronyms"); pump()
pick("Range Guide")
check("... the document left behind keeps what it had", "KVB" in ap.session.results and "KSN" not in ap.session.results)

# ---- deleted and put back
w.go("library"); pump()
lib = w.library_page.lib
n = len(PD.docs(w.ws))
d = next(x for x in lib.all if x["name"] == "Fleet Manual")
ap_before = E.EffortList(first).load().rows
eid = DM.delete(w.library_page, d, answer=True); pump()
w.go("acronyms"); pump()
check("a deleted document leaves the Document list", len(PD.docs(w.ws)) == n - 1 and not any(t.startswith("Fleet Manual") for t in items()), items())
DM.restore(w.library_page, eid); pump(); w.go("overview"); pump(); w.go("acronyms"); pump()
check("put back, it has its list as it was, and what was read", "Fleet Manual (1 to decide)" in items()
      and set(E.EffortList(first).load().rows) == set(ap_before), items())
pick("Fleet Manual")
check("... and its finds", {"KRI", "KMX"} <= set(ap.session.results), sorted(ap.session.results))
pick("Range Guide")

# ---- closed and opened again
w.save_now(); w.close_effort(); pump(); w.open_effort("Kestrel Fleet"); pump(); w.go("acronyms"); pump()
check("opened again, the program is on the document picked last", ap.session.doc["name"] == "Range Guide" and "KRI" in ap.session.effort.rows, ap.session.doc)

# ---- an effort is as it was
w.efforts_page.add_effort({"name": "Heron", "path": os.path.join(A.DATA_DIR, "Efforts", "Heron", "Heron_Effort_List.xlsx")}); pump()
w.go("acronyms"); pump()
check("an effort has no Document list on the tab row, and one list", not w.program_docs.isVisibleTo(w)
      and getattr(ap.session, "doc", None) is None and ap.session.effort.path == w.effort_path)
m = FI.menu(ap)
check("... and its Filter keeps Document", "Document" in [a.text() for a in m.actions() if a.menu()])
w.go("acrlist"); pump()
check("... and Lists its Volume row", not lp.vol_row.isHidden() or not lp.L.rows)

n = sum(checks)
print(f"QT PROGRAMDOCS 42950 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})", flush=True)
hangguard.end(0 if n == len(checks) else 1)
