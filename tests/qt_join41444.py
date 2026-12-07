"""4.144.4 (D29): Scan another file... joins the files already read, as Add files... and Paste a picture do. Run on the
fictional Kestrel files in the Acronym Finder: the Design Note, then the Technical Volume by Scan another file..., gives
the same list (on the page and in Export the list) as both files scanned at once."""
import os, sys, tempfile, time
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
import acrlists as AL
from skqt.acrtool import AcronymToolWindow, list_rows
SAMPLES = os.path.join(A.BASE_DIR, "test_samples")
note = os.path.join(SAMPLES, "Kestrel_Design_Note.docx")
tech = os.path.join(SAMPLES, "Kestrel_Technical_Volume.docx")


def wait(page):
    t0 = time.time()
    while page.worker is not None and time.time() - t0 < 300:
        app.processEvents(); time.sleep(0.05)


def found(s):
    return {t for t, d in s.results.items() if not t.startswith("[") and not d.get("gone") and not d.get("file_error")}


# both at once, in a list of their own
cfg1 = os.path.join(tmp, "one"); os.makedirs(cfg1)
tw = AcronymToolWindow(cfg1); page = tw.page
page.scan([note, tech]); wait(page)
both = found(page.session)
both_rows = {t for t, _m in list_rows(page.session)}
check("both files at once: terms found", len(both) > 5, len(both))
tw.close()

# one, then the other by Scan another file...
cfg2 = os.path.join(tmp, "two"); os.makedirs(cfg2)
tw = AcronymToolWindow(cfg2); page = tw.page
page.scan([note]); wait(page)
first = found(page.session)
check("the Design Note alone: terms found", len(first) > 0)
QFileDialog.getOpenFileNames = staticmethod(lambda *a, **k: ([tech], ""))
page.pick_files(); wait(page)
s = page.session
check("Scan another file...: the Design Note is still among the files read", {os.path.basename(p) for p in s.last_scan["paths"]}
      == {os.path.basename(note), os.path.basename(tech)}, s.last_scan["paths"])
check("... no term of the Design Note dropped out of the window", first <= found(s), sorted(first - found(s)))
check("... the same terms as both files scanned at once", found(s) == both, (sorted(both ^ found(s))))
check("... Export the list holds the same terms", {t for t, _m in list_rows(s)} == both_rows, sorted(both_rows ^ {t for t, _m in list_rows(s)}))
n_paths = len(s.last_scan["paths"])
from skqt import acrextras as AX
AX.ask_version = lambda pg, pairs: "same"          # 4.147.0 (QF3): a file read before asks; here, another file
page.pick_files(); wait(page)
check("the same file again is read once, not twice", len(page.session.last_scan["paths"]) == n_paths)
check("joined(): the last scan's files, then the new ones, each once", AL.joined(s, [tech, note]) == s.last_scan["paths"]
      and AL.joined(None, [tech]) == [tech])
tw.close()

n = sum(checks)
print(f"JOIN 4.144.4 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
__import__("hangguard").end(0 if n == len(checks) else 1)
