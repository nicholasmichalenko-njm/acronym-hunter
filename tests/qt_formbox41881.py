"""4.188.1 offscreen: A form of... with a box, off by default (his card, 2026-12-15 04:07Z: "A tick box, off by default";
his words: "How can I make decisions on the variations so they dont appear in my decisions list and dont influence the
output of the cell containng the oroiginal"). Unticked, the variation is decided and tied to the term, out of the list and
out of the term's cell; ticked, lists show both in one cell as before. Invented terms, fictional file."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_THEME"] = "light"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
from docx import Document
from PySide6.QtWidgets import QApplication, QMessageBox, QRadioButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
import skqt.acrfast as _AF; _AF.AT_ONCE = True
from skqt.mainwin import MainWindow
from skqt import acrpart as APT, acrformof as FO
import acrskip as SK, alt_forms as AF
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
doc = os.path.join(tmp, "Kestrel_forms.docx")
d = Document()
for ln in ("The Kestrel Ground Station (KGS) and the KgS spares are funded in FY and again in FY27.",
           "Kestrel Works INC and Kestrel Works CORP share the KTV link. The KGS team owns the KTV plan."):
    d.add_paragraph(ln)
d.save(doc)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
ap.scan([doc])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 240:
    app.processEvents(); time.sleep(0.05)
s = ap.session
check("the scan found the terms", {"KGS", "KgS", "FY", "FY27", "INC", "CORP", "KTV"} <= set(s.results), sorted(s.results))

from PySide6.QtWidgets import QCheckBox, QDialog
import acrpages as AG
dlg = FO.dialog(ap, "KgS")
box = dlg.findChildren(QCheckBox)
check("A form of has one box, in these words, off by default", len(box) == 1 and box[0].text() == FO.SHOW
      and FO.SHOW == "Also show it in the list beside the term" and not box[0].isChecked(), [b.text() for b in box])
check("... the box says what each way does", bool(box and box[0].toolTip()))
QDialog.exec = lambda self: (self.other.setCurrentText("KGS"), self.r_same.setChecked(True), QDialog.Accepted)[-1]
check("left unticked: done", FO.ask(ap, "KgS") is True)
rows = E.EffortList(LIST).load().rows
row = rows.get("KGS") or {}
check("... KgS is not in KGS's cell (no Alt form)", "KgS" not in AF.parse_alts(row.get(AF.ALT_COL, "")), row)
check("... and has no row of its own in the list", "KgS" not in rows)
check("... it is decided: tied to KGS, not To decide", s.results["KgS"].get("form_of") == "KGS"
      and AG.state_of(s.results["KgS"]) != "decide", (s.results["KgS"].get("form_of"), AG.state_of(s.results["KgS"])))
QDialog.exec = lambda self: (self.other.setCurrentText("KGS"), self.r_same.setChecked(True), self.show_box.setChecked(True),
                             QDialog.Accepted)[-1]
s.clear_form("KgS")
check("ticked: done", FO.ask(ap, "KgS") is True)
row = E.EffortList(LIST).load().rows.get("KGS") or {}
check("... lists show KGS (KgS) in one cell, as before", AF.join_term("KGS", row.get(AF.ALT_COL, "")) == "KGS (KgS)", row)
n = sum(checks)
print(f"QT FORMBOX 41881 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
hangguard.end(0 if n == len(checks) else 1)
