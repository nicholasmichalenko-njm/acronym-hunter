"""4.338.0 (step AD-2 of claude/stationkeeper-documents-hub-direction.md; Nicholas's card 2026-12-23 20:04 MT, "Short", and
20:19, no Send To), offscreen: a document's right-click holds exactly the agreed lines, for an effort and for a program;
Replace the File is a choice in Add New Version...; Details... holds an effort document's source, short name and kind,
release and date, tags and Draft Of. Fictional (Kestrel, Heron)."""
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
import docpackages as DP, docxw, draftof as DO, draftvols as DVL, effort as E, effortlib as EL, programs as PG
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, docstatus as DS
from skqt.mainwin import MainWindow

hangguard.arm("QT RIGHT CLICK 4.338.0", 600)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "", flush=True)


app = QApplication([]); D.apply(app)
d = os.path.join(tmp, "Kestrel"); os.makedirs(d)
L = E.EffortList(os.path.join(d, "Kestrel_Effort_List.xlsx"), "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(A.CONFIG_DIR, "efforts.json")).put("Kestrel", path=L.path)
w = MainWindow(app, A.CONFIG_DIR, A.APP_VERSION); w.resize(1500, 950); w.show()
PG.create(w.efforts, A.DATA_DIR, "Heron")


def pump(n=8):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


def word(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    x = docxw.Doc(); x.para(text); x.save(p)
    return p


def lines(m):
    return ["|" if a.isSeparator() else a.text() for a in m.actions()]


def opened(name, root):
    w.open_effort(name); pump()
    lib = EL.attach(DVL._library(w.ws), w.effort_path)

    def put(doc, file, text, **k):
        got, _v = lib.add(word(os.path.join(root, file), text), [{"x": text}], who="test", save=False, doc_name=doc, **k)
        return got["id"]
    return lib, put


def show():
    lib.save()
    w.go("library"); pump()
    w.library_page.refresh(); pump()
    return w.library_page


def menu(pg, *ids):
    pg.table.clearSelection()
    pg.select(ids[0]); pump()
    return DS.row_menu(pg, run=False)


EFFORT = ["Open", "Show in Folder", "|", "Type", "Rename...", "Move To...", "|", "Add New Version...", "Details...", "|", "Delete..."]
CUST = EFFORT[:4] + ["We Return It"] + EFFORT[4:]      # 4.377.0, his card 2026-12-30: "When adding, or later on Documents"
TWO = EFFORT[:8] + ["Compare with Last Version"] + EFFORT[8:]
lib, put = opened("Kestrel", d)
SOW = put("Kestrel SOW", "02_Customer Documents/Kestrel SOW.docx", "The SOW.", category="customer", role="matrix", dtype="SOW", initial="SOW",
          part_of="Solicitation", arrived_as="Draft RFP", arrived_on="2026-11-02")
AMD = put("Kestrel RFP", "02_Customer Documents/Kestrel RFP.docx", "The RFP.", category="customer", role="matrix", dtype="RFP", initial="RFP",
          part_of="Solicitation", arrived_as="Final RFP", arrived_on="2026-12-01")
VOL = put("Kestrel Volume", "01_Proposal/V1.docx", "Draft one.", category="ours")
put("Kestrel Volume", "01_Proposal/V2.docx", "Draft two.", category="ours", doc_id=VOL)
lib.doc(VOL)["draft"], lib.doc(VOL)["volume"] = True, "Technical Volume"
FORM = put("Kestrel Form", "02_Customer Documents/Form.docx", "A form.", category="customer", role="reference")
lib.doc(FORM)["returns"] = ["fill"]
pg = show()
check("an effort's customer document: exactly the agreed lines", lines(menu(pg, SOW)) == CUST, lines(menu(pg, SOW)))
check("... a draft with two versions: Compare with Last Version beside Add New Version...", lines(menu(pg, VOL)) == TWO, lines(menu(pg, VOL)))
check("... a form that goes back has the same lines", lines(menu(pg, FORM)) == EFFORT, lines(menu(pg, FORM)))
hub = [b.text() for b in pg.bar.findChildren(type(pg.b_move)) if b.isVisibleTo(pg) and b.text()]
check("the row's button opens the same window: Move To...", pg.b_move.text() == "Move To..." and "New Folder" in hub, hub)

# ------------------------------------------------------------------ Add New Version...
from skqt import docversionask as VA
dlg = VA.AddVersion(pg, pg.lib.doc(VOL))
check("Add New Version asks what the file is: the next version, or this version's file replaced", dlg.windowTitle() == "Add New Version"
      and [b.text() for b in dlg.choices()] == ["Add it as the next version", "Replace the file of " + pg.lib.doc(VOL)["versions"][-1]["label"]] and dlg.value() == "version",
      [b.text() for b in dlg.choices()])
new = word(os.path.join(tmp, "in", "V2 fixed.docx"), "Draft two, fixed.")
n0 = len(pg.lib.doc(VOL)["versions"])
VA.run(pg, pg.lib.doc(VOL), answer="replace", path=new); pump(20)
pg = w.library_page
v = pg.lib.doc(VOL)["versions"]
check("... Replace keeps the version and changes its file", len(v) == n0 and "fixed" in str(pg.lib.text(v[-1])), pg.lib.text(v[-1]))
p = pg.lib.path_of(v[-1])
word(p, "Edited where it sits.")
dlg = VA.AddVersion(pg, pg.lib.doc(VOL))
check("... a file edited where it sits: reading it again is offered too", [b.text() for b in dlg.choices()][-1]
      == "Read its file again (it was edited)", [b.text() for b in dlg.choices()])

# ------------------------------------------------------------------ Details...
from skqt import docdetails as DD
dlg = DD.Details(pg, pg.lib.doc(SOW))
check("Details of a customer document: Source, Short Name, Kind, Arrived As, Date, Tags", dlg.shown() == ["Source", "Short Name", "Kind",
      "Arrived As", "Date", "Tags"], dlg.shown())
check("... as they are", (dlg.source.currentText(), dlg.short.text(), dlg.kind.currentText(), dlg.arrived.currentText(), dlg.date.date().toString("yyyy-MM-dd"))
      == ("Customer", "SOW", "SOW", "Solicitation: Draft RFP", "2026-11-02"), (dlg.source.currentText(), dlg.short.text(), dlg.arrived.currentText()))
check("Details of a draft: Source, Draft Of, Tags", DD.Details(pg, pg.lib.doc(VOL)).shown() == ["Source", "Draft Of", "Tags"],
      DD.Details(pg, pg.lib.doc(VOL)).shown())
dlg.short.setText("RFP")
check("... a short name another document has is refused, with why, and nothing is saved", dlg.save() is False and "RFP" in dlg.problem.text()
      and pg.lib.doc(SOW)["initial"] == "SOW", dlg.problem.text())
dlg.short.setText("WS"); dlg.tags.setText("work, space")
dlg.arrived.setCurrentIndex(dlg.arrived.findText("Solicitation: Final RFP"))
check("Save keeps every change at once", dlg.save() is True)
pump(); pg = w.library_page
x = DVL._library(w.ws).doc(SOW)
check("... short name, tags and release", x["initial"] == "WS" and x["tags"] == ["work", "space"] and DP.first_release(x)
      == ("Solicitation", "Final RFP", "2026-12-01"), (x["initial"], x["tags"], DP.first_release(x)))
dlg = DD.Details(pg, pg.lib.doc(SOW))
dlg.date.setDate(dlg.date.date().addDays(3)); dlg.save(); pump()
x = DVL._library(w.ws).doc(SOW)
check("... and its date", DP.first_release(x)[2] == "2026-12-04", DP.first_release(x))
dlg = DD.Details(pg, pg.lib.doc(VOL))
dlg.draft.setCurrentIndex(dlg.draft.findData(DO.WHOLE)); dlg.save(); pump()
check("... a draft's volume, its work following", DVL._library(w.ws).doc(VOL)["volume"] == DO.WHOLE, DVL._library(w.ws).doc(VOL).get("volume"))
dlg = DD.Details(pg, pg.lib.doc(FORM))
dlg.source.setCurrentIndex(dlg.source.findText("Internal")); dlg.save(); pump()
check("... whose it is", DVL._library(w.ws).doc(FORM)["category"] == "ours")
was = open(DVL._library(w.ws)._file() if hasattr(DVL._library(w.ws), "_file") else os.path.join(w.ws.p("documents"), "documents.json"), "rb").read() \
    if os.path.isfile(os.path.join(w.ws.p("documents"), "documents.json")) else b""
check("Save with nothing changed changes nothing", DD.Details(w.library_page, w.library_page.lib.doc(SOW)).save() is True and
      (not was or open(os.path.join(w.ws.p("documents"), "documents.json"), "rb").read() == was))

# ------------------------------------------------------------------ a program
prog = w.efforts.get("Heron")
lib, put = opened("Heron", prog["customer_dir"])
ECN = put("Heron ECN", "Heron ECN.docx", "Change.", category="ours")
put("Heron ECN", "Heron ECN 2.docx", "Change two.", category="ours", doc_id=ECN)
TEST = put("Heron Test", "Heron Test.docx", "Test.", category="ours")
pg = show()
check("a program's document: the same without Details...", lines(menu(pg, TEST)) == [x for x in EFFORT if x != "Details..."], lines(menu(pg, TEST)))
check("... with two versions, Compare too", lines(menu(pg, ECN)) == [x for x in TWO if x != "Details..."], lines(menu(pg, ECN)))

print(f"{'PASS' if all(checks) else 'FAIL'}: {sum(checks)} of {len(checks)} checks")
hangguard.end(0 if all(checks) else 1)
