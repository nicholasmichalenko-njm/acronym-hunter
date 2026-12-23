"""4.250.0 (AM5, open items 184 and 206; his card of 2026-12-20 09:24 MT, "Accept / Deny, Undo, Missing group"), offscreen:
Acronyms > First use answers Accept or Deny (his C41: "I need to be able to Accept or Deny, not Fix or Leave as it is,
for each item. I also nee to be able to undo in the event that I make a mistake."); Undo takes back the last Accept,
Deny or Accept all; the findings are grouped by kind with Missing first use first (C43); the states To decide,
Accepted, Denied; no Flag for the author (C42) and no Count first use from here (C40) on a finding. Now and After,
Change the fix and the Word copy stay (4.232.0). Fictional content (Kestrel)."""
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
import effort as E, office_pdf as OP, acrmore as AM, docxw, firstusefix as FX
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
for t, dfn in (("KPO", "Kestrel Program Office"), ("QRV", "Quick Response Vehicle"), ("KSE", "Kestrel Space Element"),
               ("KGS", "Kestrel Ground Station")):
    AM.add_manual(s, t, "Acronym", dfn, "", ("results", "list"))

d = docxw.Doc()
d.heading("1 Approach", 1)
d.para("The KPO leads. The QRV moves first. The KSE flies.")
d.para("The KPO reviews. The Quick Response Vehicle (QRV) carries the crew. The QRV docks.")
d.para("The Kestrel Space Element (KSE) holds the payload. The KPO signs. The KSE turns.")
d.para("The Kestrel Ground Station (KGS) links. The KGS hands over. The KGS reports. The Kestrel Ground Station (KGS) logs.")
v1 = os.path.join(EDIR, "Kestrel_VolI_draft_v1.docx"); d.save(v1)

pg = DraftAcrPage(w)
rv = pg.review
rv.page, rv.volume = ap, "Volume I"
rv.load(v1); app.processEvents()


def by(term, kind=None):
    return next(i for i, f in enumerate(rv.rows) if f["term"] == term and (kind is None or f["kind"] == kind))


bar = pg.bar.labels()
check("the bar: Accept (main), Deny, Accept all of this kind, Next first use, Export copy",
      pg.b_fix.text() == "Accept" and pg.b_leave.text() == "Deny" and "Accept all of this kind" in bar
      and "Fix" not in bar and "Leave as it is" not in bar, bar)
check("the states: To decide, Accepted, Denied, On Purpose (4.315.0) (no To fix)", sorted(rv.count_btns) == ["Accepted", "Denied", "On Purpose", "To decide"],
      sorted(rv.count_btns))
heads = rv.group_heads()
check("grouped by kind, Missing first use first", heads[:3] == ["Missing first use", "Used before it is spelled out",
                                                                 "Spelled out again"], heads)
check("KPO, never spelled out, is Missing first use; QRV is Used before it is spelled out",
      rv.group(rv.rows[by("KPO")]) == "Missing first use" and rv.group(rv.rows[by("QRV")]) == "Used before it is spelled out",
      [(f["term"], rv.group(f)) for f in rv.rows])
items = [rv.list.item(i).text() for i in range(rv.list.count())]
check("each group has a heading row in the list", any(t.startswith("Missing first use") for t in items)
      and len(items) == len(rv.rows) + len(heads), items)
rv.select(by("KPO")); app.processEvents()
check("select picks the finding, not a heading", rv.current() is rv.rows[by("KPO")], rv.current())
check("its card says Missing first use", "Missing first use" in rv.card.toPlainText(), rv.card.toPlainText()[:200])
acts = [t for t, _f in rv.row_actions()]
check("a finding's right-click: Accept, Deny, Change the fix...; no Flag for the author, no Count first use from here",
      acts[:2] == ["Accept", "Deny"] and "Change the fix..." in acts and not any("Flag" in a for a in acts)
      and "Count first use from here" not in acts, acts)

kpo = rv.current()
rv.take(); app.processEvents()
check("Accept keeps the answer (fix, as Word reads it)", FX.answers(rv._ws(), "Volume I").get(FX.key(kpo)) == FX.FIX)
check("... the states count it: Accepted 1", rv.count_btns["Accepted"].text() == "Accepted 1", rv.count_btns["Accepted"].text())
rv.select(by("QRV")); qrv = rv.current()
rv.leave(); app.processEvents()
check("Deny keeps leave", FX.answers(rv._ws(), "Volume I").get(FX.key(qrv)) == FX.LEAVE)
check("the Answered line offers Undo", "Undo the last decision" in rv.copy_line.text(), rv.copy_line.text())
rv.undo(); app.processEvents()
check("Undo takes back the Deny: QRV to decide again, KPO still accepted",
      FX.key(qrv) not in FX.answers(rv._ws(), "Volume I") and FX.answers(rv._ws(), "Volume I").get(FX.key(kpo)) == FX.FIX
      and any(f is qrv for f in rv.rows), FX.answers(rv._ws(), "Volume I"))
rv.undo(); app.processEvents()
check("Undo again takes back the Accept", FX.answers(rv._ws(), "Volume I") == {}, FX.answers(rv._ws(), "Volume I"))

rv.select(by("KGS", "again"))
n = rv.take_all(); app.processEvents()
check("Accept all of this kind answers every Spelled out again", n >= 1 and all(
    FX.answers(rv._ws(), "Volume I").get(FX.key(f)) == FX.FIX for f in rv.report["findings"] if f["kind"] == "again"))
rv.undo(); app.processEvents()
check("one Undo takes back the whole Accept all", not any(
    FX.answers(rv._ws(), "Volume I").get(FX.key(f)) for f in rv.report["findings"] if f["kind"] == "again"),
    FX.answers(rv._ws(), "Volume I"))

rv.select(by("KPO")); kpo = rv.current(); rv.take(); app.processEvents()
rv.set_filter("Accepted"); app.processEvents()
check("Accepted shows the accepted finding", [f["term"] for f in rv.rows] == ["KPO"], [f["term"] for f in rv.rows])
rv.select(0); rv.leave(); app.processEvents()
check("Deny on an accepted one moves it to Denied, not both", FX.answers(rv._ws(), "Volume I").get(FX.key(kpo)) == FX.LEAVE
      and kpo not in rv.taken and kpo in rv.left, (len(rv.taken), len(rv.left)))
rv.undo(); app.processEvents()
check("Undo puts it back to Accepted", FX.answers(rv._ws(), "Volume I").get(FX.key(kpo)) == FX.FIX and kpo in rv.taken
      and kpo not in rv.left)
kgs = next(f for f in rv.report["findings"] if f["term"] == "KGS" and f["kind"] == "again"); rv.fixed.append(kgs); rv._keep(kgs, FX.FIXED)   # as if fixed in Word
rv.fill(); app.processEvents()
rv.select(next(i for i, f in enumerate(rv.rows) if f is kgs))
rv.take_all(); app.processEvents()
check("Accept all never turns a finding fixed in Word back into Accept",
      FX.answers(rv._ws(), "Volume I").get(FX.key(kgs)) == FX.FIXED and kgs in rv.fixed and kgs not in rv.taken)
rv.undo(); app.processEvents()
rv.set_filter("To decide"); app.processEvents()
rv.list.setCurrentRow(0)
f = rv.next_one()
check("Next first use never stops on a heading", f is not None and rv.list.currentItem().data(256) is not None, f)
w.close()
n = sum(checks)
print(f"QT AM5 FIRST USE 42500 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
