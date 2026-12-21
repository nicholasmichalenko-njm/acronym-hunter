"""UO-A (open item 177), offscreen: Acronyms > First use shows Used once (his words, 2026-12-16 10:46 MT: "I want to be
able to identify which items are used only once and decide if it's spelled out in that spot or not"; his answer UO2,
"Ask each place, no default"). A used-once finding's two answers are Write it out here and Keep the acronym, on the bar
and on its right-click, in place of Fix and Leave as it is; Fix all of this kind is off for it (no bulk write out).
Write it out here goes into the copy as a tracked change; Keep the acronym spells a bare one out there. Both are kept
for the volume and written for Word as Fix and Leave as it is. Fictional content (Kestrel)."""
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
for t, dfn in (("KPO", "Kestrel Program Office"), ("QRV", "Quick Response Vehicle"), ("KSE", "Kestrel Space Element")):
    AM.add_manual(s, t, "Acronym", dfn, "", ("results", "list"))

d = docxw.Doc()
d.para("The KPO signs each plan.")
d.para("The Quick Response Vehicle (QRV) is on call.")
d.para("The KSE carries the payload. The Kestrel Space Element (KSE) weighs 40 kg.")
v1 = os.path.join(EDIR, "Kestrel_VolI_draft_v1.docx"); d.save(v1)
raw = open(v1, "rb").read()

pg = DraftAcrPage(w)
rv = pg.review
rv.page, rv.volume = ap, "Volume I"
rv.load(v1); app.processEvents()
kinds = [(f["term"], f["kind"]) for f in rv.rows]
# 4.250.0 (AM5): grouped by kind (Used once last), each group in reading order
check("the findings by group: KSE used before it is spelled out, then KPO and QRV used once, in reading order",
      kinds == [("KSE", "before"), ("KPO", "once"), ("QRV", "once")], kinds)


def at(term):
    return rv.select(next(i for i, f in enumerate(rv.rows) if f["term"] == term))


items = [rv.list.item(i).text() for i in range(rv.list.count())]
check("First use lists a Used once group with its count (4.250.0: a heading row in the list)", "Used once (2)" in items, items)
check("... and holds only them", [f["term"] for f in rv.rows if rv.group(f) == "Used once"] == ["KPO", "QRV"], [f["term"] for f in rv.rows])
at("KPO"); app.processEvents()
check("on a used-once finding the bar says Write it out here and Keep the acronym", pg.b_fix.text() == "Write it out here"
      and pg.b_leave.text() == "Keep the acronym", (pg.b_fix.text(), pg.b_leave.text()))
check("... Fix all of this kind is off (no bulk write out)", not pg.b_all.isEnabled())
check("... its right-click says the same", [t for t, _f in rv.row_actions()][:2] == ["Write it out here", "Keep the acronym"],
      [t for t, _f in rv.row_actions()])
card = rv.card.toPlainText()
check("... its card shows the sentence and both changes", "Used once" in card and "signs each plan" in card
      and "Kestrel Program Office" in card and "Kestrel Program Office (KPO)" in card, card)
at("KSE"); app.processEvents()
check("on any other finding the bar says Accept and Deny (4.250.0), Accept all on", pg.b_fix.text() == "Accept"
      and pg.b_leave.text() == "Deny" and pg.b_all.isEnabled(), (pg.b_fix.text(), pg.b_leave.text()))
check("Accept all of this kind on a used-once finding does nothing", (at("KPO"), rv.take_all())[1] == 0)

at("KPO"); rv.take(); app.processEvents()          # KPO: Write it out here
at("QRV"); rv.leave(); app.processEvents()         # QRV: Keep the acronym
rv.export_copy()                                                  # 4.233.0 (FT4)
xml = zipfile.ZipFile(rv.copy_path()).read("word/document.xml").decode()
dels = "".join(re.findall(r"<w:delText[^>]*>([^<]*)</w:delText>", xml))
check("Write it out here: KPO becomes Kestrel Program Office in the copy, tracked; the draft is not changed",
      dels == "KPO" and ">Kestrel Program Office</w:t>" in xml and open(v1, "rb").read() == raw, dels)
data = json.load(open(os.path.join(ED.folder(LIST), FX.FILE), encoding="utf-8"))
got = {x["term"]: x["answer"] for x in data["volumes"]["Volume I"]["findings"]}
check("both answers are kept and written for Word (Fix and Leave as it is)", got.get("KPO") == "fix" and got.get("QRV") == "leave", got)

# Keep the acronym on a bare one spells it out in the copy
d = docxw.Doc()
d.para("The KPO signs each plan.")
v2 = os.path.join(EDIR, "Kestrel_VolII_draft_v1.docx"); d.save(v2)
rv.volume = "Volume II"; rv.load(v2); app.processEvents()
rv.select(0); rv.leave(); app.processEvents()
rv.export_copy()                                                  # 4.233.0 (FT4)
xml = zipfile.ZipFile(rv.copy_path()).read("word/document.xml").decode()
check("Keep the acronym on a bare one: Kestrel Program Office ( ) inserted around KPO in the copy",
      "Kestrel Program Office (" in xml and "<w:delText" not in xml, xml[-800:])
w.close()
n = sum(checks)
print(f"QT USED ONCE 42070 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
