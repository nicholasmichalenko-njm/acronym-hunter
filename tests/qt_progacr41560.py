"""4.156.0 (P1 of the acronyms direction's last steps, claude/stationkeeper-acronyms-direction.md, "Lists by type, his
database, first use, and whether Quick tools stays"): a program shows Acronyms in the menu with its tabs, and Our drafts
reads the program's documents (every Word file on its Documents, each one's newest version), since a program has no
volumes and no drafts' folder. An effort is as before. Fictional (Kestrel, Heron)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
A.CONFIG_DIR = os.path.join(A.DATA_DIR, "config"); os.makedirs(A.CONFIG_DIR, exist_ok=True)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.DB_FILE = os.path.join(tmp, "db.csv")
import programs as PG, draftvols as DV, acrcarry as AC, docxw, office_pdf as OP
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, programsview as PV
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


app = QApplication([]); D.apply(app)
w = MainWindow(app, A.CONFIG_DIR, A.APP_VERSION); w.resize(1500, 950); w.show()


def pump():
    for _ in range(5):
        app.processEvents(); time.sleep(0.01)


base = os.path.join(A.DATA_DIR, "Efforts")
w.efforts_page.add_effort({"name": "Heron", "path": os.path.join(base, "Heron", "Heron_Effort_List.xlsx")}); pump()
check("an effort's workspace is not a program's", not PG.holds(w.ws) and w.effort_name == "Heron")
check("an effort's Our drafts is as before: one Drafts folder with no response structure",
      [r["volume"] for r in DV.drafts(w.ws, None)] == [DV.LOOSE])
check("acronyms is no longer an entry a program leaves out", "acronyms" not in PG.OUT and "drafts" in PG.OUT)
got = PV.new_program(w, "Kestrel Fleet"); pump()
check("a program opens", got == "Kestrel Fleet" and PV.is_open(w) and PG.holds(w.ws))
vis = {k for k, b in w.step_btns.items() if not b.isHidden()}
check("its menu shows Acronyms, and still not Drafts or the steps", "acronyms" in vis and "drafts" not in vis
      and "assign" not in vis, vis)
w.go("draftacr"); pump()
pg = w.draftacr_page if hasattr(w, "draftacr_page") else w.stack.currentWidget()
check("Our drafts opens with the page tabs", w.page_tabs_box.isVisibleTo(w) and not PV.hidden_page(w, "draftacr"))
check("its card speaks of program documents", pg.card.title.text() == "Each program document against the list"
      and "program's Documents" in pg.card.subtitle.text(), pg.card.title.text())
rows = DV.drafts(w.ws, None)
check("with no documents: one row that says to add them", [r["volume"] for r in rows] == [DV.PROGRAM]
      and DV._why_not(rows[0]) == "No program document yet: Add documents on Documents", rows)
pg.check(); pump()
check("Check the drafts says there is nothing yet, in a program's words",
      pg.said.text() == "No program documents to check yet. Add them on Documents.", pg.said.text())
d = docxw.Doc(); d.heading("Fleet Overview", 1)
d.rich([("The KRI records each pass. Each Kestrel Range Instrument (KRI) is checked before the survey.", None)])
p = os.path.join(tmp, "Kestrel Fleet Manual.docx"); d.save(p)
AC.add_documents({"path": w.efforts.get("Kestrel Fleet")["path"]}, [p], what="reference")
rows = DV.drafts(w.ws, None)
check("a program document is read whatever it was filed as", [r["volume"] for r in rows] == ["Kestrel Fleet Manual"]
      and rows[0]["file"] and os.path.isfile(rows[0]["file"]), rows)
pg.rows = []
res = pg.check(); pump()
check("Check the drafts reads it against the program's list", res and res[0]["report"] is not None and not res[0]["said"],
      res and res[0].get("said"))
check("... and it is a row on the page", pg.table.rowCount() >= 1 and pg.table.item(0, 0).text() == "Kestrel Fleet Manual")
# WF3 (4.167.2): the next rev of the same document is one line of checks, so Changes compares the revs
import acrchecks as AK
d = docxw.Doc(); d.heading("Fleet Overview", 1)
d.rich([("Each Kestrel Range Instrument (KRI) is checked. The KMX log is kept.", None)])
r2 = os.path.join(tmp, "rev2"); os.makedirs(r2); p2 = os.path.join(r2, "Kestrel Fleet Manual.docx"); d.save(p2)
AC.add_documents({"path": w.efforts.get("Kestrel Fleet")["path"]}, [p2], what="reference")
rows = DV.drafts(w.ws, None)
check("WF3: a new rev of the document keeps the document's name", [r["volume"] for r in rows] == ["Kestrel Fleet Manual"]
      and os.path.basename(rows[0]["file"]) != "Kestrel Fleet Manual.docx", rows)
pg.rows = []; pg.check(); pump()
got = {(c["kind"], c["term"]) for c in AK.compare(w.ws)}
check("WF3: ... so its checks are one line, and the revs compare", len(AK.history(w.ws, "Kestrel Fleet Manual")) == 2
      and (AK.NEW, "KMX") in got, (AK.volumes(w.ws), sorted(got)))
w.efforts_page.open("Heron"); pump()
w.go("draftacr"); pump()
check("back in an effort the card speaks of volumes again", pg.card.title.text() == "Each volume against the list")
n = sum(checks)
print(f"QT PROGACR 41560 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
