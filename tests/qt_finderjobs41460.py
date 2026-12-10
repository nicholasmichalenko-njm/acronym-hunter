"""4.146.0 (QF2): the Acronym Finder's one question and its Changes tab. A job that read a file asks what the next one is:
another file for this job, a new version of one of its files (compared with it), or the start of a separate job. A new
version shows a Changes tab beside the list (New, Gone, ...) with Take off the list on a Gone row; the tab comes back
when the job is opened again. Fictional content (the Kestrel set; a second version made here with one term changed)."""
import os, shutil, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


app = QApplication([]); theme.apply(app)
import docx
import acrlists as AL
import acrversions as AV
from skqt import finderjobs as FJ
from skqt.acrtool import AcronymToolWindow
SAMPLES = os.path.join(A.BASE_DIR, "test_samples")
tech = os.path.join(SAMPLES, "Kestrel_Technical_Volume.docx")
note = os.path.join(SAMPLES, "Kestrel_Design_Note.docx")
v2 = os.path.join(tmp, "Kestrel_Technical_Volume_v2.docx")         # SRR gone, ZQXR new
d = docx.Document(tech)
for p in d.paragraphs:
    for r in p.runs:
        if "SRR" in r.text:
            r.text = r.text.replace("System Requirements Review (SRR)", "Zenith Quarterly Experiment Review (ZQXR)").replace("SRR", "ZQXR")
d.save(v2)


def wait(page):
    t0 = time.time()
    while page.worker is not None and time.time() - t0 < 300:
        app.processEvents(); time.sleep(0.05)
    for _ in range(20):                              # the comparison runs after scan_done, on the window's thread
        app.processEvents(); time.sleep(0.02)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
tw = AcronymToolWindow(cfg); tw.show(); app.processEvents()
page = tw.page
asked = []
real = FJ.Question.exec
FJ.Question.exec = lambda self: (asked.append(self), 0)[1]          # a question shown is counted, then cancelled
tw.add_files([tech]); wait(page)
check("the first file of a job asks nothing", not asked and page.session.last_scan["paths"] == [tech])
check("no Changes tab before a new version; the row shows all the same (4.169.1: it holds Add to an effort)", tw.changes_tab is None and tw.tabs.count() == 1 and tw.tabs.tabBar().isVisible())
tw.add_files([note])
check("a second file asks what it is; cancelled, nothing is read", len(asked) == 1 and page.worker is None
      and page.session.last_scan["paths"] == [tech])
q = FJ.Question(tw, [note], [tech])
check("... another file for this job is picked first", q.answer() == "same")
q2 = FJ.Question(tw, [os.path.join(tmp, "x", "Kestrel_Technical_Volume.docx")], [tech])
check("... a file with the name of one already read: a new version of it, picked first", q2.answer() == ("version", tech), q2.answer())
tw.add_files([note], "same"); wait(page)
check("another file for this job: read with the others", [os.path.basename(p) for p in page.session.last_scan["paths"]]
      == ["Kestrel_Technical_Volume.docx", "Kestrel_Design_Note.docx"])
first = tw.host.name
gone_before = "SRR" in page.session.results
tw.add_files([v2], ("version", tech)); wait(page)
s = page.session
check("a new version: read in the old one's place", [os.path.basename(p) for p in s.last_scan["paths"]]
      == ["Kestrel_Technical_Volume_v2.docx", "Kestrel_Design_Note.docx"], s.last_scan["paths"])
rec = AV.load(tw.host.ws.root)
kinds = {(c["kind"], c["term"]) for c in (rec or {}).get("changes", [])}
check("... compared with it: ZQXR New, SRR Gone", gone_before and ("New", "ZQXR") in kinds and ("Gone", "SRR") in kinds, sorted(kinds)[:12])
check("... the Changes tab appears beside the list", tw.changes_tab is not None and tw.tabs.count() == 2 and tw.tabs.tabBar().isVisible()
      and tw.tabs.tabText(1).startswith("Changes ("))
t = tw.changes_tab.table
row = next(r for r in range(t.rowCount()) if t.item(r, 1).text() == "SRR")
btn = t.cellWidget(row, 3)
check("... a Gone row has Take off the list", btn is not None and btn.text() == "Take off the list")
if s.effort is not None:
    s.add(["SRR"]) if "SRR" in s.results else None
btn.click(); app.processEvents()
check("Take off the list: off the job's list, and the row says so", "SRR" not in s.results and (s.effort is None or "SRR" not in s.effort.rows)
      and tw.changes_tab.table.item(row, 3).text() == "Taken off")
newrow = next(r for r in range(t.rowCount()) if tw.changes_tab.table.item(r, 1).text() == "ZQXR")
tw.changes_tab.open_row(newrow)
check("a double-click on a row opens the term in the list", tw.tabs.currentIndex() == 0)
tw.close()
tw = AcronymToolWindow(cfg); page = tw.page; app.processEvents()
check("the job opened again: its Changes tab comes back", tw.changes_tab is not None and "SRR" in (tw.changes_tab.rec.get("taken_off") or []))
tw.add_files([os.path.join(SAMPLES, "Kestrel_Program_Manual.pdf")], "separate"); wait(page)
check("the start of a separate job: a job of its own, named by that file, and no Changes tab there", tw.host.name != first
      and tw.pick.currentText() == "Kestrel_Program_Manual" and page.session.last_scan["paths"][0].endswith("Kestrel_Program_Manual.pdf")
      and tw.changes_tab is None and tw.pick.findData(first) >= 0)
tw.open_list(first)
check("... the first job is untouched", tw.pick.currentText() == "Kestrel_Technical_Volume_v2" and tw.changes_tab is not None,
      tw.pick.currentText())
FJ.Question.exec = real
tw.close()
n = sum(checks)
print(f"FINDER JOBS 4.146.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
__import__("hangguard").end(0 if n == len(checks) else 1)
