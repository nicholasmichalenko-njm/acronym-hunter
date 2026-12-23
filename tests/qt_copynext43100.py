"""4.310.0 offscreen (the page audit, fix 6): Copy Review opens on the first finding still open; Accept or Skip moves to
the next open one, past those already answered; when none is left it says so. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt")
tmp = tempfile.mkdtemp(); os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
import docxw, hangguard, unfiled as UF
from skqt import design as D, mainwin as MW

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info, flush=True)


app = QApplication([]); D.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
d = docxw.Doc(); d.heading("2.1 Kestrel Operations", 2)
d.para("The the operations team staffs the ground station around the clock with 4 controllers.")
d.para("The anomly process was reviewed by the board, and the tracking tool logs each fault.")
draft = os.path.join(tmp, "Kestrel Volume II.docx"); d.save(draft)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show()
w.work_on(UF.NAME); w.rail_go("techedit"); app.processEvents()
pg = w.techedit_page
pg.add_files([draft], run=True); app.processEvents()


def keys():
    return [pg.t.item(r, 0).data(0x0100) for r in range(pg.t.rowCount())]


def at():
    s = pg.selected()
    return keys().index(s[0]["key"]) if len(s) == 1 else None


n = pg.t.rowCount()
check("the draft has several findings", n >= 4, n)
check("Review opens on the first finding, with its words beside it and Accept ready",
      at() == 0 and pg.detail.toPlainText().strip() and pg.b_acc.isEnabled(), at())
pg.b_acc.click(); app.processEvents()
check("Accept goes on to the next one", at() == 1 and pg.status[keys()[0]] == "Accepted", at())
pg.t.selectRow(2); pg.b_skip.click(); app.processEvents()
check("Skip goes on too", at() == 3 and pg.status[keys()[2]] == "Skipped", at())
pg.t.selectRow(0); pg.b_skip.click(); app.processEvents()
check("one already answered is passed over on the way", at() == 1, at())
pg.t.selectRow(n - 1); pg.b_acc.click(); app.processEvents()
check("after the last row it goes back to the first open one", at() == 1, at())
pg.t.selectRow(3); pg.f_level.setCurrentText("Fix"); pg.f_level.setCurrentText("Fix and Check"); app.processEvents()
check("a filter shows its first open finding", at() is not None and not pg.status.get(pg.selected()[0]["key"]), at())
from PySide6.QtCore import QItemSelectionModel as M
for k in keys()[-2:]:
    pg.status.pop(k, None)
pg.fill(); left = [r for r in range(n) if not pg.status.get(keys()[r])]
pg.t.clearSelection()
for r in left[-2:]:
    pg.t.selectionModel().select(pg.t.model().index(r, 0), M.Select | M.Rows)
pg.fill(); app.processEvents()
check("with two picked, a refresh keeps the first of them still open", at() == left[-2], (at(), left))
for _ in range(n):
    if pg.selected():
        pg.b_skip.click(); app.processEvents()
check("with every finding answered, nothing is picked and the page says so", not pg.selected() and not pg.b_acc.isEnabled()
      and "Every finding shown is answered" in pg.detail.toPlainText(), pg.detail.toPlainText())
n = sum(checks)
print("OK" if n == len(checks) else "FAILED", f"{n}/{len(checks)}", flush=True)
hangguard.end(0 if n == len(checks) else 1)
