"""4.254.0 (XR4): Copy Review's Cross-references compared with the earlier version of the same draft on Documents,
offscreen, on Unfiled with fictional Kestrel Drafts 2 and 3. The kind Cross-references shows New since Draft N, Still
there, Fixed since Draft N (folded, read only) and OK (folded), each with a count; a line names the draft compared; a
heading folds and opens; skipped on the earlier draft stays skipped; a fixed row is read only; other kinds and a file not
on Documents show the list as before; the screen keeps its count of controls."""
import hashlib, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication, QMessageBox, QInputDialog
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


app = QApplication([]); theme.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
import unfiled as UF
import xrefreview as XR
from tests import xreffix as F

import docversions as DVS
import xrefchanges as XC
p2, p3 = os.path.join(tmp, "Kestrel Volume II draft 2.docx"), os.path.join(tmp, "Kestrel Volume II draft 3.docx")
F.make(p2, earlier=True); F.make(p3)

from skqt import mainwin as MW
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show(); app.processEvents()
w.work_on(UF.NAME); w.rail_go("techedit"); app.processEvents()
pg = w.techedit_page
check("the page has an effort to read Documents from", w.ws is not None)
lib = DVS.Library(w.ws.p("documents")).load()
dd, _v = lib.add(p2, [{"text": "a"}], doc_name="Technical Volume", category="ours", draft=True, when="2026-12-18T09:00")
lib.add(p3, [{"text": "b"}], doc_id=dd["id"], draft=True)
lab = dd["versions"][0]["label"]
# skip Draft 2's typed Section 2.1 first (as a person did when Draft 2 was reviewed)
old = XR.findings(p2)
s = pg.sheet(); s["skips"] = [next(f for f in old if f["hit"] == "Section 2.1")["key"]]; pg.save_sheet(s)

found = pg.add_files([p3], run=True)
check("Review read the earlier draft", pg.cmp is not None and pg.was and DVS.same_path(pg.was["path"], p2), pg.was)
pg.f_group.setCurrentText(XR.GROUP); app.processEvents()


def rows():
    return [pg.t.item(r, 0).text() if pg.t.columnSpan(r, 0) > 1 else (pg.t.item(r, 1).text(), pg.t.item(r, 2).text())
            for r in range(pg.t.rowCount())]


got = rows()
heads = [x for x in got if isinstance(x, str)]
check("four groups with counts", heads == [f"New since {lab} (3)", "Still there (4)", f"Fixed since {lab} (2)", "OK (2)"], heads)
new = got[1:got.index(heads[1])]
check("New since: the problems this draft has that the earlier did not", new == [(a, b[:60]) for a, b in F.GROUPS["new"]], new)
still = got[got.index(heads[1]) + 1:got.index(heads[2])]
check("Still there: open, the problems in both", still == [(a, b) for a, b in F.GROUPS["still"]], still)
check("Fixed since and OK start folded", got.index(heads[3]) == got.index(heads[2]) + 1 and got[-1] == heads[3], got[-3:])
check("the line names the draft compared and the counts", f"Compared with {lab} of Technical Volume, filed Dec 18" in pg.sum.text()
      and f"3 new, 4 still there, 2 fixed since {lab}" in pg.sum.text(), pg.sum.text())
r_sec = next(r for r in range(pg.t.rowCount()) if pg.t.columnSpan(r, 0) == 1 and pg.t.item(r, 2).text() == "Section 2.1")
check("skipped on the earlier draft stays skipped", pg.t.item(r_sec, 5).text() == "Skipped", pg.t.item(r_sec, 5).text())
r_fx = next(r for r in range(pg.t.rowCount()) if pg.t.item(r, 0).text() == heads[2])
pg.fold(r_fx); app.processEvents()
got = rows()
fixed = got[got.index(heads[2]) + 1:got.index(heads[3])]
check("a click on Fixed since opens it", fixed == [("Out of date", "Figure 1-2"), ("Broken", "Table 3-3")], fixed)
r1 = got.index(heads[2]) + 1
check("... each says fixed or taken out", [pg.t.item(r1, 5).text(), pg.t.item(r1 + 1, 5).text()] == ["Fixed", "Taken out"])
pg.t.clearSelection(); pg.t.selectRow(r1 + 1); app.processEvents()
check("a fixed row is read only: shown, nothing to accept", "Taken out since" in pg.detail.toPlainText()
      and not pg.b_acc.isEnabled() and not pg.b_skip.isEnabled() and not pg.b_sheet.isEnabled() and pg.selected() == [],
      pg.detail.toPlainText())
r_new = next(r for r in range(pg.t.rowCount()) if pg.t.columnSpan(r, 0) == 1 and pg.t.item(r, 1).text() == "Mismatch")
pg.t.clearSelection(); pg.t.selectRow(r_new); app.processEvents()
check("a new row acts as before", pg.selected() and pg.b_acc.isEnabled())
pg.mark("Skipped"); app.processEvents()
check("... Skip here on it", any(isinstance(x, tuple) and x[0] == "Mismatch" for x in rows())
      and pg.status.get(pg.cmp["groups"][XC.NEW][0]["key"]) == "Skipped")
pg.fold(next(r for r in range(pg.t.rowCount()) if pg.t.item(r, 0).text() == heads[0])); app.processEvents()
check("a click on New since folds it", rows()[1] == heads[1], rows()[:2])
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
def click(head):
    r = next(r for r in range(pg.t.rowCount()) if pg.t.item(r, 0).text() == head)
    QTest.mouseClick(pg.t.viewport(), Qt.LeftButton, Qt.NoModifier, pg.t.visualItemRect(pg.t.item(r, 0)).center()); app.processEvents()
click(heads[0]); pg.t.setFixedHeight(120); app.processEvents()
r1 = next(r for r in range(pg.t.rowCount()) if pg.t.item(r, 0).text() == heads[1])
pg.t.scrollToItem(pg.t.item(r1, 0), pg.t.ScrollHint.PositionAtTop); app.processEvents()
low = pg.t.verticalScrollBar().value()
click(heads[1])
r1 = next(r for r in range(pg.t.rowCount()) if pg.t.item(r, 0).text() == heads[1])
check("folding a lower group leaves the list where it is (4.310.0)", low > 0 and pg.t.visualItemRect(pg.t.item(r1, 0)).intersects(pg.t.viewport().rect()),
      (low, pg.t.verticalScrollBar().value(), r1))
click(heads[1]); at = [i.row() for i in pg.t.selectionModel().selectedRows()]
check("opening it picks its first finding, not the list's first", at == [r1 + 1], (at, r1))
pg.t.setMinimumHeight(0); pg.t.setMaximumHeight(16777215); click(heads[0])
pg.f_group.setCurrentText("Every kind"); app.processEvents()
check("other kinds: the list as before, no groups", all(pg.t.columnSpan(r, 0) == 1 for r in range(pg.t.rowCount()))
      and "Compared with" not in pg.sum.text())
other = os.path.join(tmp, "Loose copy.docx"); F.make(other)
pg.add_files([other], run=True); pg.f_group.setCurrentText(XR.GROUP); app.processEvents()
check("a file not on Documents: no groups", pg.cmp is None and all(pg.t.columnSpan(r, 0) == 1 for r in range(pg.t.rowCount())))
w.close(); app.processEvents()
print(f"QT XREF CHANGES {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
