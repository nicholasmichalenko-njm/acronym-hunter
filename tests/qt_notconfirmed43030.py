"""4.303.0 (SF-1), offscreen: a piece that only sets formatting is suggested as Formatting Requirement, and taking it files
the customer's rule; what the app only read shows as Read, Not Confirmed on Rules and the Submission Checklist, and holds
nothing until it is confirmed there. Fictional (Kestrel)."""
import json, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import effort as E, workspace as W
from PySide6.QtWidgets import QApplication, QMessageBox, QAbstractButton, QLabel
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
import skqt.mainwin as MW
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n1.2 Risk")
PDFS = [os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", n) for n in ("Section_L_print.pdf", "SOW.pdf")]
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
w.read_page.read(PDFS, os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
t0 = time.time()
while not (w.review is not None and w.stack.currentWidget() is w.assign_page) and time.time() - t0 < 120:
    app.processEvents(); time.sleep(0.02)
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
import compmark as CM, custinfo as CI, custqa as Q, authorq as AQ, delivmark as DM, delivnext as DN, effortrec as RR
import custfocus as F, keydatemark as KM
from skqt import shredmenu as SM
pg = w.assign_page


def settle():
    for _ in range(10):
        app.processEvents(); time.sleep(0.03)


def rows():
    return [it for it in pg.R.rows_of(pg.file) if it.get("type") != "Heading"]


def item(iid):
    return pg.R.item(iid)


def bar():
    SM.refresh(pg); settle()
    return pg.sel_bar


w.go("assign"); settle()
import formatread as FT, ruleguard as RG, rulelimits as RL, ruleset as RS, subreq as SR, suggestrules as SG
from skqt.custdocs import Ctx
from skqt.rulecells import SUB


def reg():
    return {(r["kind"], r["subject"], r["manual"]): r for r in Ctx(w).reg.rows()}


fmt = [it for it in rows() if FT.only(it["text"])]
check("Section L has pieces that only set formatting", len(fmt) >= 3, [it["text"][:60] for it in rows()])
check("none is suggested as a response instruction", all(SG.suggest(pg.R.M, it)["cat"] == "fmt" for it in fmt))
import docversions as DV
DV.Library(w.ws.p("documents")).add(PDFS[0], DV.snapshot("Section_L_print.pdf", A.typed_chunks(PDFS[0])), doc_name="Section L", who="tester")
got = reg()
check("the app read them, and nobody confirmed them: they hold nothing", not got[("Format", "Margins", False)]["holds"]
      and not RL.customer_limits(SR.holding(got.values())) and RL.refresh_effort(w.ws) in (True, False)
      and RL.limit_of(w.ws, "margin_top") is None and RL.limit_read(w.ws, "margin_top") is not None)

# ------------------------------------------------------------------ Shred's menu
it = next(x for x in fmt if "margins" in x["text"])
pg.sg = dict(pg.sg or {}); pg.sg[it["id"]] = dict(SG.suggest(pg.R.M, it), state="shown")
pg.select(it["id"]); settle(); f = bar()
check("the menu suggests Formatting Requirement, with what it sets", f.suggested is not None and "Formatting Requirement" in f.suggested.text()
      and "1-inch margins" in f.suggested.text() and "Response Instruction" not in f.suggested.text(), f.suggested and f.suggested.text())
f.take.click(); settle()
got = reg()
check("taken: the customer's rule is filed, with the piece as its source", ("Format", "Margins", True) in got
      and got[("Format", "Margins", True)]["sentence"][:30] == " ".join(it["text"].split())[:30] and got[("Format", "Margins", True)]["holds"], list(got))
check("... and it counts as a limit", RL.refresh_effort(w.ws) in (True, False) and RL.limit_of(w.ws, "margin_top"))
check("... the piece is not made a response instruction", not CM.kinds_of(item(it["id"])))
pg.select(it["id"]); settle(); f = bar()
check("... and it is not suggested again", f.suggested is None or "Formatting" not in f.suggested.text())

# ------------------------------------------------------------------ Rules
w.go("rules"); app.processEvents()
v = w.rules_page.view; v.set_scope("effort"); app.processEvents()
v.show_tab("Look"); r = v.select("L-body_size"); app.processEvents()
cell = v.t.item(v.row_of("L-body_size"), 1)
check("Rules: the font size the app read says Read, Not Confirmed and breaks nothing", r.get("read_said") and not r.get("breaks")
      and SR.NOT_CONFIRMED in (cell.data(SUB) or ""), (r.get("read_said"), cell.data(SUB)))
check("... with one button to confirm it", v.b_fit.isVisibleTo(v) and v.b_fit.text() == "Confirm What Was Read" and "holds nothing" in v.p_limit.text())
v.fit(); app.processEvents()
r = v.select("L-body_size")
check("... confirmed: it is the customer's limit now", reg()[("Format", "Font", False)]["holds"] and not r.get("read_said") and r.get("limit") == 12, r.get("limit"))

# ------------------------------------------------------------------ Submission Checklist
w.go("requirements"); app.processEvents()
rp = w.requirements_page
rp.refresh("Page limit | Resumes") ; app.processEvents()
r = rp.rows.get("Page limit | Resumes")
check("Submission Checklist: a limit the app read says so", r is not None and rp.state(r)[0] == "Read, Not Confirmed", list(rp.rows))
rp.act("confirm", "Page limit | Resumes"); app.processEvents()
check("... confirmed there", rp.state(rp.rows["Page limit | Resumes"])[0] == "Confirmed")

print(f"QT READ NOT CONFIRMED {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
__import__("hangguard").end(0 if all(checks) else 1)
