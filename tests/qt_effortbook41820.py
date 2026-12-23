"""4.182.0 (ER2) offscreen: Open in Excel beside the Add button on the Tasks page, the Meetings page and the
Overview's bar; a task typed in the effort's workbook shows on the open Tasks page after the tick; meeting notes being
typed are saved before the workbook is read. Fictional data only."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.DATA_DIR = os.path.join(tmp, "data")
import openpyxl
import effort as E, effortbook as EB, effortrec as R, meetings as MT
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.warning = staticmethod(lambda *a, **k: None)
from skqt import design as theme, effortbookview as BV
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
opened = []
import skqt.teamlibview as TLV
TLV._open = lambda p: (opened.append(p), p)[1]
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel"); app.processEvents()
BOOK = EB.book_path(LIST, "Kestrel")
BV.tick(w); app.processEvents()
check("the effort's workbook is written with the Tasks, Meetings, Topics and Notes tabs",
      {"Tasks", "Meetings", "Topics", "Notes"} <= set(openpyxl.load_workbook(BOOK).sheetnames))


def edit(fn, by="Ana Ruiz"):
    wb = openpyxl.load_workbook(BOOK); fn(wb); wb.properties.lastModifiedBy = by; wb.save(BOOK); wb.close()


# Tasks
w.go("tasks"); app.processEvents()
tp = w.tasks_page
check("the Tasks page has Add a task... and Open in Excel beside it", tp.bar.labels()[:2] == ["Add a task...", "Open in Excel"], tp.bar.labels())
check("... which opens the effort's workbook and names the Tasks tab", os.path.normcase(tp.open_excel() or "") == os.path.normcase(BOOK)
      and "Tasks tab" in w.statusBar().currentMessage(), w.statusBar().currentMessage())
edit(lambda wb: wb["Tasks"].append([None, "Order the binders"]))
said = BV.tick(w); app.processEvents()
check("a task typed in the workbook is in the effort after the tick", any(t["title"] == "Order the binders" for t in R.Record(w.ws.root).data["tasks"]))
check("... the status line says so", any("tasks: 1 added" in s for s in said), said)
texts = [tp.table.item(r, c).text() for r in range(tp.table.rowCount()) for c in range(tp.table.columnCount()) if tp.table.item(r, c)]
check("... and the open Tasks page shows it", any("Order the binders" in t for t in texts), texts)

# Meetings
w.go("meetings"); app.processEvents()
mp = w.meetings_page
check("the Meetings page has Open in Excel beside + Meeting", mp.excel_btn.text() == "Open in Excel" and mp.blank.isVisibleTo(w)
      and [b.text() for b in mp.blank.findChildren(QPushButton)] == ["+ Meeting", "Open in Excel"])
n0 = len(opened); mp.excel_btn.click(); app.processEvents()
check("... which opens the workbook and names the Meetings tab", len(opened) == n0 + 1 and "Meetings tab" in w.statusBar().currentMessage())
mid = mp.new_meeting("Kickoff", "2026-11-02"); app.processEvents()
BV.tick(w); app.processEvents()
mp.notes.setFocus(); mp.notes.setPlainText("Agenda"); mp.notes.document().setModified(True)
edit(lambda wb: wb["Tasks"].append([None, "Book the room"]))
BV.tick(w); app.processEvents()
check("meeting notes being typed are saved before the workbook is read, and stay on the page",
      MT.get(R.Record(w.ws.root), mid)["notes"] == "Agenda" and mp.notes.toPlainText() == "Agenda", MT.get(R.Record(w.ws.root), mid)["notes"])
edit(lambda wb: wb["Topics"].append([None, "Kickoff", "Pick the template", "Action"]))
BV.tick(w); app.processEvents()
check("a topic typed in the workbook shows under its meeting on the page",
      [mp.topics.item(r, 0).text() for r in range(mp.topics.rowCount())] == ["Pick the template"])

# Overview
w.go("home"); app.processEvents()
hp = w.home_page
check("the Overview's bar has Open in Excel", "Open in Excel" in hp.bar.labels(), hp.bar.labels())
w.close()
print(f"QT EFFORTBOOK 41820 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
