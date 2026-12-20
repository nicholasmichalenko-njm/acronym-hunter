"""UO-B (4.211.1, open item 177), offscreen. Was the UO-A test's start: : Acronyms > First use shows Used once (his words, 2026-12-16 10:46 MT: "I want to be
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
import writtenout as WO
from skqt import effortlistextras as LX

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
for t, dfn in (("KPO", "Kestrel Program Office"), ("QRV", "Quick Response Vehicle"), ("KSE", "Kestrel Space Element")):
    AM.add_manual(s, t, "Acronym", dfn, "", ("results", "list"))


d = docxw.Doc()
d.para("The KPO signs each plan.")
d.para("The KSE carries the payload. The Kestrel Space Element (KSE) weighs 40 kg.")
v1 = os.path.join(EDIR, "Kestrel_VolII_draft_v1.docx"); d.save(v1)
L = s.effort
L.rows["KPO"]["Used in volumes"] = "Volume II"

pg = DraftAcrPage(w)
rv = pg.review
rv.page, rv.volume = ap, "Volume II"
rv.load(v1); app.processEvents()
rv.select(next(i for i, f in enumerate(rv.rows) if f["term"] == "KPO")); app.processEvents()   # 4.250.0 (AM5): grouped by kind
check("KPO is Used once", rv.current()["term"] == "KPO" and rv.current()["kind"] == "once", rv.current())
rv.take(); app.processEvents()                                     # Write it out here
check("Write it out here: KPO is Written out on the effort list", L.rows["KPO"]["Status"] == E.WRITTEN
      and L.rows["KPO"]["Used in volumes"] == "Written out in Volume II", L.rows["KPO"])
__import__("skqt.acrfast", fromlist=["x"]).flush(ap); app.processEvents()
L2 = E.EffortList(LIST, "Kestrel").load()
check("... and saved", (L2.rows.get("KPO") or {}).get("Status") == E.WRITTEN, L2.rows.get("KPO"))
check("... on the Acronyms page too: not on Decide, still looked for in the drafts",
      s.results["KPO"].get("effort") == E.WRITTEN and "KPO" in {t for t, _d in __import__("skqt.acrlayout", fromlist=["x"]).list_entries(s)})
rows = LX.rows_for(L, ["Term", "Definition"], [E.IN])
check("the export, as it opens (In the list ticked), leaves KPO out", "KPO" not in [r[0] for r in rows] and "KSE" in [r[0] for r in rows], rows)
check("... and its volumes list has no 'Written out in'", not any(v.startswith("Written out") for v in LX._volumes(L)), LX._volumes(L))
rv.undo(); app.processEvents()
check("Undo the last fix: KPO is In the list again, used in Volume II", L.rows["KPO"]["Status"] == E.IN
      and L.rows["KPO"]["Used in volumes"] == "Volume II", L.rows["KPO"])
rv.select(next(i for i, f in enumerate(rv.rows) if f["term"] == "KPO")); rv.take(); app.processEvents()
rv.load(v1); app.processEvents()
check("the next reading of the same draft does not ask again", "KPO" not in [f["term"] for f in rv.rows], [f["term"] for f in rv.rows])

# the next draft uses KPO again: In the list for that volume again
d = docxw.Doc()
d.para("The KPO signs each plan. The KPO meets weekly.")
v2 = os.path.join(EDIR, "Kestrel_VolII_draft_v2.docx"); d.save(v2)
rep = __import__("acrfix").check(v2, [("KPO", "Kestrel Program Office")], acronyms={"KPO"})
pg.rows = [{"volume": "Volume II", "file": v2, "report": rep, "said": ""}]
pg.took(pg.rows); app.processEvents()
check("the acronym used again in Volume II: KPO is In the list, used in Volume II", L.rows["KPO"]["Status"] == E.IN
      and L.rows["KPO"]["Used in volumes"] == "Volume II", L.rows["KPO"])
__import__("skqt.acrfast", fromlist=["x"]).flush(ap); app.processEvents()
L3 = E.EffortList(LIST, "Kestrel").load()
check("... and saved, and the Acronyms page has it In the list again", (L3.rows.get("KPO") or {}).get("Status") == E.IN
      and s.results["KPO"].get("effort") == E.IN, (L3.rows.get("KPO"), s.results["KPO"].get("effort")))

# Write it out here answered in Word's First Use window (first_use_word.json) marks the list when First use reads it
d = docxw.Doc()
d.para("The QRV docks at the pad.")
v3 = os.path.join(EDIR, "Kestrel_VolI_draft_v1.docx"); d.save(v3)
rv.volume = "Volume I"
L.rows["QRV"]["Used in volumes"] = "Volume I"
rv.load(v3); app.processEvents()
q = [f for f in rv.rows if f["term"] == "QRV"]
ep = getattr(rv.host, "effort_path", "")
check("QRV is Used once in Volume I, not answered; the effort folder is known", len(q) == 1 and q[0]["kind"] == "once" and ep, (q, ep))
wp = FX.word_path(ep); os.makedirs(os.path.dirname(wp), exist_ok=True)
json.dump({"format": 1, "volumes": {"Volume I": {"answers": {FX.key(q[0]): {"answer": "fixed", "at": "2099-01-01 00:00:00"}}}}},
          open(wp, "w", encoding="utf-8"))
rv.load(v3); app.processEvents()
check("Written out in Word: QRV is Written out on the effort list", L.rows["QRV"]["Status"] == E.WRITTEN
      and L.rows["QRV"]["Used in volumes"] == "Written out in Volume I", L.rows["QRV"])
L.rows["QRV"]["Status"], L.rows["QRV"]["Used in volumes"] = E.IN, "Volume I"
rv.load(v3); app.processEvents()
check("... read again with no new answer from Word: the list is left as it is", L.rows["QRV"]["Status"] == E.IN, L.rows["QRV"])

# Put back in the list from List's row
WO.mark(L, "KPO", "Volume II")
w.go("acrlist"); app.processEvents()
lp = w.acrlist_page
lp.set_status(E.IN, ["KPO"]); app.processEvents()
check("Put back in the list: In the list, the mark gone", L.rows["KPO"]["Status"] == E.IN and L.rows["KPO"]["Used in volumes"] == "Volume II", L.rows["KPO"])
check("List's Show has Written out", lp.f_status.findText(E.WRITTEN) >= 0)
w.close()
n = sum(checks)
print(f"QT WRITTEN OUT 42111 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
