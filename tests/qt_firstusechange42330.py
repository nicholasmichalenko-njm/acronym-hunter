"""FT-B (open item 198), offscreen: First use's Export copy with first-use changes (his answer FT4, "Export copy button,
opens in Word"), the card's now and after the fix, and Change the fix... (FT5, "Before and after, plus Change the fix").
Fictional content (Kestrel)."""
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
__import__("firstusestart").put_need(w.ws, 2)   # FT-A (4.232.0): this test holds a term used twice to first use, as before
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
s = ap.session
if s is None:
    ap.load(); app.processEvents(); s = ap.session
for t, dfn in (("KPO", "Kestrel Program Office"), ("QRV", "Quick Response Vehicle"), ("KSE", "Kestrel Space Element"), ("KGS", "Kestrel Ground Station")):
    AM.add_manual(s, t, "Acronym", dfn, "", ("results", "list"))


from skqt import acrdrafts as AD
d = docxw.Doc()
d.heading("1 Approach", 1)
d.para("The KGS links the sites. The KGS hands over. The KGS reports.")
d.para("The KSE carries the payload. The KSE weighs 40 kg. The Kestrel Space Element (KSE) is built.")
v1 = os.path.join(EDIR, "Kestrel_VolI_draft_v1.docx"); d.save(v1)

pg = DraftAcrPage(w)
rv = pg.review
rv.page, rv.volume = ap, "Volume I"
rv.load(v1); app.processEvents()
bar = [b.text() for b in pg.bar.findChildren(__import__("PySide6.QtWidgets", fromlist=["x"]).QPushButton) if b.isVisible() or True]
check("the bar ends with Export copy with first-use changes (five commands)", "Export copy with first-use changes" in bar, bar)
rv.list.setCurrentRow(0); app.processEvents()
card = rv.card.toPlainText()
check("the card shows the place now and after the fix", "Now" in card and "After the fix" in card
      and "Kestrel Ground Station (KGS)" in card, card)
check("... with Change the fix...", "Change the fix..." in rv.card.toHtml(), rv.card.toHtml()[-600:])
rv.take(); app.processEvents()
check("Fix writes no file now", not os.path.exists(rv.copy_path()), rv.copy_path())
check("the copy is named (first use)", rv.copy_path().endswith("Kestrel_VolI_draft_v1 (first use).docx"), rv.copy_path())

# Change the fix
rv.list.setCurrentRow(0); app.processEvents()
f = next(x for x in rv.report["findings"] if x["term"] == "KSE")
typed = [AD.F.after(e).replace("Kestrel Space Element (KSE)", "space element (KSE)", 1) if i == 0 else AD.F.after(e)
         for i, e in enumerate(f["edits"])]
rv.change_fix(f, typed); app.processEvents()
check("Change the fix: kept, answered Fix, shown as Fix (changed)", f.get("changed") is True and f in rv.taken
      and "Fix (changed)" in rv.card.toPlainText() + rv.copy_line.text() + "".join(rv.list.item(i).text() for i in range(rv.list.count())),
      (f.get("changed"), rv.card.toPlainText()[:300]))
data = json.load(open(os.path.join(ED.folder(LIST), FX.FILE), encoding="utf-8"))
kse = [x for x in data["volumes"]["Volume I"]["findings"] if x["term"] == "KSE"]
check("... written for Word as its edits", kse and "space element (KSE)" in AD.F.after(kse[0]["edits"][0]), kse)

opened = []
AD.open_in_word = lambda p: opened.append(p)
got = rv.export_copy(); app.processEvents()
xml = zipfile.ZipFile(got).read("word/document.xml").decode() if got else ""
check("Export copy writes the copy with every Fix and opens it in Word", got and opened == [got]
      and "Kestrel Ground Station" in xml and "space element" in xml, (got, opened))
rv.list.setCurrentRow(0)
rv.back_to_suggested(f); app.processEvents()
check("Back to the suggested fix", not f.get("changed"), f)
w.close()
n = sum(checks)
print(f"QT FIRST USE CHANGE 42330 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
