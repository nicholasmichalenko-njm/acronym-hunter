"""4.169.1: the Acronym Finder's tab row can be seen, and it names the document. Nicholas, 2026-12-10 09:37 MT: "there
is no place that indicates the doc I am reviewing or any obvious place that allows me to save it to the effort and have
it appear in the docs". The cause: Not in an effort and Add to an effort (EF1, 4.168.2) sit on the tab row, and the
Finder hid that row until a Changes tab existed, so they had no height. The row now always shows, and at its far right
it reads Document: the file's name (Documents: the first and how many more), Not in an effort, Add to an effort.
Fictional content (the Kestrel set)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A
import effort as E
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


app = QApplication([]); theme.apply(app)
from skqt import efforttag as ET
from skqt.acrtool import AcronymToolWindow
SAMPLES = os.path.join(A.BASE_DIR, "test_samples")
tech = os.path.join(SAMPLES, "Kestrel_Technical_Volume.docx")
note = os.path.join(SAMPLES, "Kestrel_Design_Note.docx")


def wait(page):
    t0 = time.time()
    while page.worker is not None and time.time() - t0 < 300:
        app.processEvents(); time.sleep(0.05)
    for _ in range(20):
        app.processEvents(); time.sleep(0.02)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
d = os.path.join(tmp, "Kestrel"); os.makedirs(d)
L = E.EffortList(os.path.join(d, "Kestrel_Effort_List.xlsx"), "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=L.path)
tw = AcronymToolWindow(cfg); tw.resize(1440, 900); tw.show(); wait(tw.page)
tag = tw.effort_tag


def seen(w):
    return w.isVisibleTo(tw) and w.height() >= 16 and w.width() > 0


check("a new job: the tab row shows with one tab", tw.tabs.count() == 1 and tw.tabs.tabBar().isVisibleTo(tw))
check("... Not in an effort and Add to an effort can be seen on it", seen(tag) and seen(tag.said) and seen(tag.add)
      and tag.said.text() == ET.NONE and tag.add.text() == ET.ADD, (tag.geometry(), tag.add.geometry()))
check("... no document is named before a file is read", not tag.doc.isVisibleTo(tw) and ET.doc_line(tw) == "", tag.doc.text())
tw.add_files([tech]); wait(tw.page)
check("one file read: the row names it, with its ending", tag.doc.text() == "Document: Kestrel_Technical_Volume.docx" and seen(tag.doc),
      (tag.doc.text(), tag.doc.geometry()))
check("... and so do Job at the top and the window's title, as soon as the scan ends",
      tw.pick.currentText() == "Kestrel_Technical_Volume" and "Kestrel_Technical_Volume" in tw.windowTitle(), (tw.pick.currentText(), tw.windowTitle()))
check("... the row still shows and the effort control can still be seen", tw.tabs.tabBar().isVisibleTo(tw) and seen(tag.add), tag.geometry())
check("... the name stands left of Not in an effort, which stands left of Add to an effort",
      tag.doc.x() < tag.said.x() < tag.add.x(), (tag.doc.x(), tag.said.x(), tag.add.x()))
check("... the whole name is in the tip", "Kestrel_Technical_Volume.docx" in tag.doc.toolTip(), tag.doc.toolTip())
tw.add_files([note], "same"); wait(tw.page)
check("two files read: the first and how many more", tag.doc.text() == "Documents: Kestrel_Technical_Volume.docx and 1 more", tag.doc.text())
check("... the tip names each", "Kestrel_Design_Note.docx" in tag.doc.toolTip() and "Kestrel_Technical_Volume.docx" in tag.doc.toolTip(), tag.doc.toolTip())
check("the row fits the window", tag.x() + tag.width() <= tw.tabs.width() and tag.x() > tw.tabs.tabBar().tabRect(tw.tabs.count() - 1).right(), (tag.geometry(), tw.tabs.width()))
check("Add to an effort lists the efforts on this PC", "Kestrel" in tag.fill())
long = "Kestrel_" + "Very_Long_Name_" * 8 + "Volume.docx"
check("a very long name is cut in the middle, with its ending kept", len(ET.short(long)) <= ET.MAX and ET.short(long).endswith(".docx")
      and "..." in ET.short(long) and ET.short("a.docx") == "a.docx", ET.short(long))
tw.open_list(__import__("acrlists").create(tw.host.root, "Second job")); wait(tw.page)
check("another job that read nothing names no document", ET.doc_line(tw) == "" and not tag.doc.isVisibleTo(tw) and seen(tag.add), tag.doc.text())
tw.close()
print(f"QT FINDER ROW 41691 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
