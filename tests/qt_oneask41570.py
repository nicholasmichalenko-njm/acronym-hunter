"""4.157.0 (QT1, claude/stationkeeper-acronyms-direction.md, "Lists by type, his database, first use, and whether Quick
tools stays"): opening a file asks one question. With nothing open: which effort or program, the one open last first and
picked, then New effort... and New program..., a new one named from the file. With an effort or a program open
nothing is asked about where: the file goes to it. Fictional (Kestrel, Heron, Osprey)."""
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
import homes as HM, docxw, office_pdf as OP
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, programsview as PV, doorsview as DV
from skqt.mainwin import MainWindow
from PySide6.QtWidgets import QDialog
from skqt import adddocs as AD, librarypage as LP
AD.AddDialog.exec = lambda self: QDialog.Accepted     # 4.224.0: a file sent to Acronyms in an effort is filed in Documents first
LP.IntakeDialog.exec = lambda self: QDialog.Accepted

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


app = QApplication([]); D.apply(app)
w = MainWindow(app, A.CONFIG_DIR, A.APP_VERSION); w.resize(1500, 950); w.show()


def pump():
    for _ in range(5):
        app.processEvents(); time.sleep(0.01)


base = os.path.join(A.DATA_DIR, "Efforts")
w.efforts_page.add_effort({"name": "Kestrel", "path": os.path.join(base, "Kestrel", "Kestrel_Effort_List.xlsx")}); pump()
w.efforts_page.add_effort({"name": "Heron", "path": os.path.join(base, "Heron", "Heron_Effort_List.xlsx")}); pump()
PV.new_program(w, "Osprey Fleet"); pump()
w.open_effort("Heron"); pump()
d = docxw.Doc(); d.heading("Heron Draft", 1); d.rich([("The KRI is checked.", None)])
p = os.path.join(tmp, "Heron_Technical_Volume.docx"); d.save(p)
dlg = DV.DoorDialog(w, w, [p])
check("with an effort open nothing is asked about where: it goes to that effort", not dlg.where.isVisibleTo(dlg)
      and dlg.goes.isVisibleTo(dlg) and dlg.goes.text() == "It goes to Heron, open now."
      and dlg.where.picked() == ("home", "Heron") and dlg.ok_btn.isEnabled(), dlg.goes.text())
dlg.close()
w.close_effort(); pump()
check("closing it keeps it as the home open last", HM.last_open(w.efforts) == "Heron" and w.ws is None)
dlg = DV.DoorDialog(w, w, [p], "check")          # 4.313.0 (G14): Acronyms asks for no home with nothing open
labels = [dlg.where.combo.itemText(i) for i in range(dlg.where.combo.count())]
check("with nothing open: one question, the home open last first and picked", dlg.where.isVisibleTo(dlg)
      and not dlg.goes.isVisibleTo(dlg) and labels[0] == "Heron (last open)" and dlg.where.picked() == ("home", "Heron"), labels)
check("... then the other efforts, the programs, New effort... and New program...",
      labels[1:] == ["Kestrel", "Osprey Fleet (program)", "New effort...", "New program..."], labels)
dlg.where.combo.setCurrentIndex(labels.index("New effort..."))
check("a new effort is named from the file", dlg.where.name.text() == "Heron Technical Volume" and dlg.where.name.isVisibleTo(dlg))
dlg.where.combo.setCurrentIndex(labels.index("New program..."))
check("so is a new program document", dlg.where.name.text() == "Heron Technical Volume" and dlg.where.picked()[0] == HM.NEW_PROGRAM)
dlg.close()
got = DV.ask(w, [p], answer=("acronyms", ("home", "Heron"))); pump()
check("the answer opens that effort and the file goes there", got == "Heron" and w.effort_name == "Heron" and w.ws is not None)
w.close_effort(); pump()
w.efforts.put("Heron", archived=True)
check("an archived home is not offered first", HM.last_open(w.efforts) == ""
      and HM.choices(w.efforts, "", [p])[0]["label"] == "Kestrel")
n = sum(checks)
print(f"QT ONE ASK 41570 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
