"""4.145.0 (QF1; Nicholas 2026-12-07 07:22 MT, "I also just don't want a 'More' menu"): the Acronym Finder's two rows.
The title row names the job by its first file; what goes in on the left (Add files..., Paste a picture, Scan again,
Customer's lists...), what comes out on the right (Check first use..., Save to an effort..., Export the list...
main). No More menu; Rename..., New list..., Start a new list, Clear no longer found, Scan the library..., Why is a term
missing? and Open in its own window are gone from the window. Fictional content (the Kestrel set)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


app = QApplication([]); theme.apply(app)
import acrlists as AL
from skqt.acrtool import AcronymToolWindow
from skqt.commandbar import MAX
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
tw = AcronymToolWindow(cfg); tw.show(); app.processEvents()
page = tw.page
check("what goes in, on the left", tw.inbar.labels() == ["Add files...", "Paste a picture", "Scan again", "Customer's lists..."],
      tw.inbar.labels())
check("what comes out, on the right; Export the list... is the main button", tw.outbar.labels() == ["Check first use...",
      "Export the list..."] and tw.effort_tag.add.text() == "Add to an effort or program" and tw.outbar.main is tw.b_export, tw.outbar.labels())
check(f"each bar holds at most {MAX}, and neither has More", len(tw.inbar.visible_commands()) <= MAX and len(tw.outbar.visible_commands()) <= MAX
      and not tw.inbar.b_more.isVisible() and not tw.outbar.b_more.isVisible())
check("the page's own bar (Add a term, Scan again, More) is not shown in the window", not page.bar.isVisible())
shown = {b.text() for b in tw.findChildren(QPushButton) if b.isVisible()}
gone = {"More", "Rename...", "New list...", "Start a new list", "Clear no longer found", "Scan the library...",
        "Why is a term missing?", "Open in its own window", "Move to an effort...", "Scan another file..."}
check("none of the old commands shows", not (shown & gone), sorted(shown & gone))
check("the title row: Job, a new job before any file", tw.pick.currentText() == "New job" and "New job" in tw.windowTitle())
note = os.path.join(A.BASE_DIR, "test_samples", "Kestrel_Design_Note.docx")
page.scan([note])
t0 = time.time()
while page.worker is not None and time.time() - t0 < 300:
    app.processEvents(); time.sleep(0.05)
tw.fill_lists()
check("... named by the first file it read", tw.pick.currentText() == "Kestrel_Design_Note" and AL.job_label(tw.host.root, AL.FIRST)
      == "Kestrel_Design_Note" and "Kestrel_Design_Note" in tw.windowTitle(), tw.pick.currentText())
check("Skipped and corrected terms... is the last entry of Show (QF4 4.148.0: was the Finding rules... link)",
      page.show_box.itemText(page.show_box.count() - 1) == "Show: Skipped and corrected terms...")
said = []
tw.host.status = lambda m: said.append(m)
tw.b_again.click()
t0 = time.time()
while page.worker is not None and time.time() - t0 < 300:
    app.processEvents(); time.sleep(0.05)
check("Scan again on the left reads the job's files again", page.session.last_scan["paths"] == [note])
from skqt import acrtoeffort as TE
check("Save to an effort's window is titled so", TE.TITLE == "Save to an effort or program" and TE.SAVE == "Save to an effort or program...")
tw.close()
n = sum(checks)
print(f"FINDER 4.145.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
__import__("hangguard").end(0 if n == len(checks) else 1)
