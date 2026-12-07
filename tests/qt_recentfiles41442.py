"""4.144.2 offscreen (Nicholas 2026-12-07): Quick tools' Recent files. Empty, it reads "No files." on a line that cannot
be picked, and a double-click on it does nothing (it stopped Stationkeeper before: the line held no file). The line under
its name and the Your efforts list are gone. A file the Acronym Finder scans is listed there (a folder's files are not).
And quick work moved into an effort that already exists carries the Acronyms page's finds, not only the list.
Fictional (Kestrel, Osprey)."""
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
import pdfmini, quickhomes as QH, recentfiles as RF
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
from skqt import toolshome as TH

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def pump(n=3):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


def wait(cond, secs=120):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


tp = w.tools_page
w.go("tools"); pump(); tp.refresh(); pump()
rows = [tp.recent.item(i) for i in range(tp.recent.count())]
check("empty, Recent files reads No files.", [r.text() for r in rows] == ["No files."], [r.text() for r in rows])
check("... on a line that cannot be picked", rows and rows[0].flags() == Qt.NoItemFlags and not (rows[0].flags() & Qt.ItemIsSelectable))
asked = []
TH.UseDialog.exec = lambda self: asked.append(1) or 0
tp.recent.itemDoubleClicked.emit(rows[0]); pump()
check("a double-click on it does nothing, and asks nothing", tp.reopen(rows[0]) is None and not asked)
words = [x.text() for x in tp.findChildren(QLabel)]
check("the line under Recent files and Your efforts are gone", not any(t in words for t in ("Open one again with any tool.", "Your efforts",
      "Double-click to work on one.")) and not hasattr(tp, "eff"), [t for t in words if "effort" in t.lower()])

# ---- a file the Acronym Finder scans is listed
DOC = os.path.join(A.BASE_DIR, "test_samples", "Kestrel_Technical_Volume.docx")
tw = w.open_tool("acronyms"); pump()
tw.page.scan([DOC])
while tw.page.worker is not None and tw.page.worker.isRunning():
    app.processEvents()
pump()
got = RF.shown(cfg)
check("a file the Acronym Finder scans is in Recent files, with the tool's name", got and got[0]["path"] == DOC and got[0]["tool"] == "Acronym Finder", got[:1])
tp.refresh(); pump()
it = tp.recent.item(0)
check("... and Quick tools lists it, a row that opens it again", tp.recent.count() == 1 and it.data(Qt.UserRole) == DOC
      and "Acronym Finder" in it.text() and bool(it.flags() & Qt.ItemIsSelectable), it.text())
tp.reopen(it); pump()
check("... a double-click on it asks which tool", asked == [1])
check("a folder's files are not listed", not RF.finder_scan(tw.host, [DOC], folder=os.path.dirname(DOC)))
check("an effort's own scans are not listed", not RF.finder_scan(w, [DOC]))
tw.close(); pump()

# ---- quick work into an effort that exists carries the Acronyms page's finds
SOW = os.path.join(tmp, "Kestrel_SOW.pdf")
pdfmini.write(SOW, [["The Kestrel Ground Station (KGS) shall meet the Interface Control Document (ICD).",
                     "The KGS shall send telemetry (TLM) to the Mission Operations Center (MOC) each day."]], size=9)
S2 = os.path.join(tmp, "Osprey_SOW.pdf")
pdfmini.write(S2, [["The contractor shall test the Osprey antenna."]], size=9)
tp.files_in([S2], use="shred", choices={})
wait(lambda: w.effort_name and QH.is_quick(w.efforts, w.effort_name))
tp.move_quick(answer=("Osprey", tmp)); wait(lambda: w.effort_name == "Osprey")
w.close_effort(); pump()
tp.files_in([SOW], use="shred", choices={})
wait(lambda: w.effort_name and QH.is_quick(w.efforts, w.effort_name))
w.go("acronyms"); pump()
ap = w.acronym_page
ap.scan([SOW]); wait(lambda: ap.worker is None)
before = {t for t in ap.session.results if not str(t).startswith("[")}
check("the quick work's Acronyms page found terms", {"KGS", "ICD"} <= before, sorted(before))
w.save_now()
tp.move_quick(answer={"into": "Osprey"}); wait(lambda: w.effort_name == "Osprey")
w.go("acronyms"); pump()
after = {t for t in (w.acronym_page.session.results if w.acronym_page.session else {}) if not str(t).startswith("[")}
check("moved into Osprey, its Acronyms page has the finds, with no second scan", before <= after, (sorted(before), sorted(after)))
w.close()
print(f"QT RECENT FILES 41442 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
