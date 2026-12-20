"""FT-A (open item 198), offscreen: Acronyms > First use with the body-use number (his answer FT3, "Effort setting,
default 3, per volume"), Spelled out differently (FT1) and Not counted with Show (FT2). Fictional content (Kestrel)."""
import json, os, re, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E, office_pdf as OP, acrmore as AM, docxw, firstusefix as FX, effortdata as ED
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
from skqt.draftacrpage import DraftAcrPage

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
s = ap.session
if s is None:
    ap.load(); app.processEvents(); s = ap.session
for t, dfn in (("KPO", "Kestrel Program Office"), ("QRV", "Quick Response Vehicle"), ("KSE", "Kestrel Space Element"), ("KGS", "Kestrel Ground Station")):
    AM.add_manual(s, t, "Acronym", dfn, "", ("results", "list"))


import firstusestart as FS
d = docxw.Doc()
d.para("Kestrel Proposal")
d.heading("1 Approach", 1)
d.para("The KSE carries the payload. The Kestrel Space Element (KSE) weighs 40 kg.")
d.para("The Kestrel Ground Site (KGS) links. The KGS hands over. The KGS reports.")
d.heading("1.1 Detail", 2)
v1 = os.path.join(EDIR, "Kestrel_VolI_draft_v1.docx"); d.save(v1)

pg = DraftAcrPage(w)
rv = pg.review
rv.page, rv.volume = ap, "Volume I"
rv.load(v1); app.processEvents()
kinds = sorted((f["term"], f["kind"]) for f in rv.rows)
check("KSE used 2 times, number 3: two Below the first-use number findings; KGS Spelled out differently",
      kinds == [("KGS", "differs"), ("KSE", "few"), ("KSE", "few")], kinds)
check("the Counted from line says the number with a link to change it",
      "Needs first use at 3 uses in the body text" in rv.counted.text() and "Change the number..." in rv.counted.text(), rv.counted.text())
nc = rv.not_counted.text()
check("Not counted names the cover and the headings, each with Show", "Cover and title pages" in nc and "1 heading" in nc
      and "Show" in nc, nc)
check("Show lists the cover's paragraphs", rv.part_lines("Cover and title pages") == ["Kestrel Proposal"],
      rv.part_lines("Cover and title pages"))
rv.list.setCurrentRow(next(i for i, f in enumerate(rv.rows) if f["kind"] == "few")); app.processEvents()
check("a Below the first-use number finding: Write it out here and Keep the acronym, no Fix all",
      pg.b_fix.text() == "Write it out here" and pg.b_leave.text() == "Keep the acronym" and rv.take_all() == 0,
      (pg.b_fix.text(), pg.b_leave.text()))
card = rv.card.toPlainText()
check("... its card says how many uses and the number", "used 2 times in the body text" in card and "3" in card, card)
rv.list.setCurrentRow(next(i for i, f in enumerate(rv.rows) if f["kind"] == "differs")); app.processEvents()
card = rv.card.toPlainText()
check("a Spelled out differently finding names both meanings", "Kestrel Ground Site" in card and "Kestrel Ground Station" in card, card)
check("... Fix all of this kind does nothing on it", rv.take_all() == 0)

rv.set_need(2, volume_only=True); app.processEvents()
check("the number 2 for this volume: KSE is held to first use again",
      sorted(f["kind"] for f in rv.rows if f["term"] == "KSE") == ["before"], [(f["term"], f["kind"]) for f in rv.rows])
check("... kept for the volume, the effort's number unchanged", FS.need(rv._ws(), "Volume I") == 2 and FS.need(rv._ws(), "Volume II") == 3
      and "(this volume)" in rv.counted.text(), rv.counted.text())
rv.set_need(None, volume_only=True); app.processEvents()
check("back to the effort's number", FS.need(rv._ws(), "Volume I") == 3, FS.need(rv._ws(), "Volume I"))
w.close()
n = sum(checks)
print(f"QT FIRST TIGHT 42320 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
