"""4.144.0 (TP3 of claude/stationkeeper-acronyms-direction.md), offscreen: Acronyms > More > Finding rules... is one window
for what keeps a candidate from coming back: the Left out always list with its Part of a word marks (Take off brings a term
back to decide), Letters joined by a hyphen are one term, Meaning from context and Fixes for misread text. Head start's More
no longer lists those three on their own. Fictional content only."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.DATA_DIR = os.path.join(tmp, "Stationkeeper Data"); os.makedirs(A.DATA_DIR)
import effort as E, acrskip as SK, acrpage as P
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
from skqt import findrules as FR

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel"); w.go("acronyms"); app.processEvents()
ap = w.acronym_page
s = ap.session
check("the effort's acronym session", s is not None)
more = ap.bar.labels()
check("QF4 (4.148.0): Skipped and corrected terms... is the last entry of Show, and no rule is on the bar",
      ap.show_box.itemData(ap.show_box.count() - 1) == FR.SHOW == "Skipped and corrected terms..."
      and not any(x in more for x in ("Letters joined by a hyphen are one term", "Meaning from context", "Fixes for misread text...")), more)
ap.no_dialogs = True
ap.show_box.setCurrentIndex(ap.show_box.count() - 1); ap.show_box.activated.emit(ap.show_box.count() - 1); app.processEvents()
check("... picking it opens the window and Show goes back to what it showed", ap.show_box.currentIndex() != ap.show_box.count() - 1)
SK.add("KDR"); SK.add("ss", "addressed")
s.results["KDR"] = {"category": "Acronym", "count": 1, "locations": [], "definitions": [""], "status": "NEW CANDIDATE"}
SK.apply(s.results)
check("a Left out always term is out of To decide", s.results["KDR"].get("skipped_always"))
dlg = FR.window(ap, run=False)
got = [(dlg.table.item(i, 0).text(), dlg.table.item(i, 1).text()) for i in range(dlg.table.rowCount())]
check("the window lists each Left out always row and each Part of a word mark with its word", got == [("KDR (KDR.)", "(wherever it is)"), ("ss", "addressed")], got)   # 4.168.2 (LO2): an entry with its other writing
n = dlg.take_off([0])
check("Take off: the term comes back to decide, its row gone", n == 1 and not s.results["KDR"].get("skipped_always")
      and "KDR" not in SK.terms() and dlg.table.rowCount() == 1)
labels = [b.text() for b in dlg.findChildren(type(ap.b_again))]
check("the window is Skipped and corrected terms: Fixes for misread text... is there; no hyphen tick, no Meaning from context",
      dlg.windowTitle() == "Skipped and corrected terms" and "Fixes for misread text..." in labels and "Meaning from context" not in labels
      and not hasattr(dlg, "hyphen"), labels)
from skqt import acrextras as AX
s.results["C-BAND"] = {"category": "Acronym", "count": 1, "locations": [], "definitions": ["", ""], "status": "NEW CANDIDATE"}
s.results["KDQ"] = {"category": "Acronym", "count": 1, "locations": [], "definitions": ["Kestrel data queue", "Key data quality"], "status": "NEW CANDIDATE"}
was = P.hyphen_whole(s)
row = AX.hyphen_row(ap, "C-BAND")
btn = row.itemAt(1).widget()
check("the hyphen choice is on the card of a hyphenated find", btn.text() == ("Read them apart" if was else "Read as one term"), btn.text())
btn.click(); app.processEvents()
check("... and it sets the rule for the effort", P.hyphen_whole(s) == (not was))
check("... not on the card of a term with no hyphen", AX.hyphen_row(ap, "KDQ") is None)
texts = [r.itemAt(1).widget().text() for r in AX.card_extras(ap, "KDQ") if hasattr(r, "itemAt") and r.count() > 1 and r.itemAt(1).widget()]
check("Meaning from context is on the card of a term with several meanings", "Meaning from context" in texts, texts)
# TR3 (4.164.0): what is saved to teach the reader, and Teach the reader... only where the trainer is installed
import efftrain as ET, branding as BR, effortrec as RR, trainerlink as TL, secure, sensitivity as SN
BR.set_identity(RR.Record(s.ws.root), sensitivity="CUI"); w.apply_marking()
ET.add(s, "misread", "KSTR", "KSTL", ["Kestrel.pdf (p.1)"])
dlg = FR.window(ap, run=False)
check("the line counts the corrections saved in the efforts allowed to give them", "Saved to teach the reader: 1 corrections from 1 effort(s)"
      in dlg.teach_text, dlg.teach_text)
started = []
check("where the trainer is installed (here, from the source), Teach the reader... opens it on Samples, every effort learned",
      dlg.teach_cmd and "Teach the reader..." in [b.text() for b in dlg.findChildren(type(ap.b_again))]
      and FR.teach(dlg, start=started.append) and started == [dlg.teach_cmd], dlg.teach_cmd)
real = TL.command
TL.command = lambda base: None
dlg = FR.window(ap, run=False)
check("where it is not installed, no button, and the line says where the corrections go", dlg.teach_cmd is None
      and "Teach the reader..." not in [b.text() for b in dlg.findChildren(type(ap.b_again))]
      and "Send to the trainer..." in dlg.teach_text, dlg.teach_text)
TL.command = real
# LR3 (4.166.0): the readings marked Not text in pictures on this PC, each with Take off
import notext as NT
A.OCR_IGNORE_FILE = os.path.join(tmp, "ocr_ignore_lr3.csv")
NT.add("II")
dlg = FR.window(ap, run=False)
check("Skipped and corrected terms lists the readings marked Not text in pictures", dlg.not_text.rowCount() == 1
      and dlg.not_text.item(0, 0).text() == "II")
check("... and Take off brings one back", dlg.take_off_not_text([0]) == 1 and dlg.not_text.rowCount() == 0 and not NT.rows())
w.close()
n = sum(checks)
print(f"QT FINDRULES 41440 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
