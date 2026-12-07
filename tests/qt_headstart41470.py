"""4.147.0 (QF3): Scan another file... on the Acronyms page reads with the files already read (D29), and a file with the
name of one read before asks first: a new version of it (read in its place) or another file (read with the others).
The page's own paths, run on the page inside the Acronym Finder with the window's question turned off, as on an effort's
page. Fictional content (the Kestrel set)."""
import os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


app = QApplication([]); theme.apply(app)
from skqt import acrextras as AX
from skqt.acrtool import AcronymToolWindow
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
tw = AcronymToolWindow(cfg); page = tw.page
page.finder_add = None
S = os.path.join(A.BASE_DIR, "test_samples")
tech, note = os.path.join(S, "Kestrel_Technical_Volume.docx"), os.path.join(S, "Kestrel_Design_Note.docx")
again = os.path.join(tmp, "new", "Kestrel_Technical_Volume.docx"); os.makedirs(os.path.dirname(again)); shutil.copy(tech, again)
page.session.last_scan = {"paths": [tech, note], "folder": None, "cache": {}}
scanned, asked = [], []
page.scan = lambda paths, folder=None: scanned.append(list(paths)) or "scanned"
AX.ask_version = lambda pg, pairs: asked.append(pairs) or None
QFileDialog.getOpenFileNames = staticmethod(lambda *a, **k: ([os.path.join(S, "Kestrel_Program_Manual.pdf")], ""))
page.pick_files()
check("Scan another file...: a new name is read with the files already read, nothing asked", not asked
      and scanned[-1] == [tech, note, os.path.join(S, "Kestrel_Program_Manual.pdf")], scanned[-1:])
QFileDialog.getOpenFileNames = staticmethod(lambda *a, **k: ([again], ""))
n = len(scanned)
page.pick_files()
check("a file with the name of one read before asks first; cancelled, nothing is read", len(asked) == 1 and asked[0] == [(again, tech)]
      and len(scanned) == n)
check("... a new version: read in its place", AX.read_more(page, [again], "version") == "scanned" and scanned[-1] == [again, note], scanned[-1])
check("... another file: read with the others", AX.read_more(page, [again], "same") == "scanned" and scanned[-1] == [tech, note, again], scanned[-1])
n = sum(checks)
print(f"HEAD START 4.147.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
__import__("hangguard").end(0 if n == len(checks) else 1)
