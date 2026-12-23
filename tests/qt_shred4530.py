"""4.53.0 offscreen: Shred's keys and bar (UX decisions 11, 12 and 61). Enter takes the suggestion and goes to the next
piece not shredded; with no suggestion it does nothing; a chip or a type letter sets a type and stays; N goes to the next;
Undo after Enter puts the type back and selects that piece again. The bar at the selection opens in the right margin,
level with the first selected piece, the suggested type first, in one column, and never over the page. Fictional (an
Osprey Section L)."""
# 4.112.0 (SM1): checks rewritten at Nicholas's word of 2026-12-04, on a card, "Rewrite them (Recommended)": the bar
# at the selection and its margin gave way to the one menu beside the page; the page is shown at its own size with the
# menu against it (section 4 of the direction page); letter keys mark nothing. Enter still takes the suggestion and goes on.
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, workspace as W, pdfmini
import shredtypes as ST
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Osprey"); os.makedirs(EDIR)
LINES = ["L.2 PROPOSAL SUBMISSION",
         "Proposals shall be submitted electronically no later than 2:00 p.m. Eastern Time on December 15, 2026.",
         "The Offeror shall describe its Integrated Master Schedule (IMS) approach.",
         "Text shall be no smaller than 12-point Times New Roman with 1-inch margins.",
         "The contractor shall deliver a monthly status report.",
         "The Government will evaluate the realism of the schedule.",
         "The Government intends to award a single contract."]
PDF = os.path.join(tmp, "Section_L.pdf"); pdfmini.write(PDF, [LINES], size=9)
LIST = os.path.join(EDIR, "Osprey_Effort_List.xlsx")
L = E.EffortList(LIST, "Osprey"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Osprey", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Osprey").set("outline_text", "Volume I Technical\n1.1 Technical Approach")
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def wait(cond, secs=60):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


w.open_effort("Osprey")
OUT = os.path.join(EDIR, "Osprey_Compliance_Matrix.xlsx")
w.read_page.read([PDF], OUT)
check("extracted", wait(lambda: w.review is not None and not w.read_page.running()))
from skqt import shredselbar as SBR, shredfocus as SF, typechips as TC
w.go("assign"); app.processEvents()
pg = w.assign_page
M = w.review.M
by = lambda s: next(it for it in M.items if s in it["text"])          # noqa: E731
ids = lambda: [it["id"] for it in pg.selected()]                      # noqa: E731
shredded = lambda it: bool(ST._keys(it.get(ST.FIELD)) or it.get("decision"))   # noqa: E731
v = pg.view

from skqt import shredmenu as SM, comppass as CP
import compmark as CM
from PySide6.QtWidgets import QLabel, QPushButton
# ---- the margin: 4.112.0, none; the menu sits against the page
check("4.112.0: no margin in the view; the menu beside it", v.viewportMargins().right() == 0 and pg.menu_scroll.isVisibleTo(w)
      and pg.menu_scroll.geometry().left() >= v.geometry().right())
check("... the view no wider than the page at its own size; a narrower window shrinks the page first", v.maximumWidth() < 100000
      and v.zoom <= SM.OWN + 0.01, (v.zoom, v.maximumWidth()))
check("no drag grip and no remembered place", not hasattr(SBR, "Grip") and not hasattr(SBR, "move_to")
      and not hasattr(pg, "sel_bar_pos"))

# ---- the selection, at the top of the menu
ims = by("Integrated Master Schedule")
pg.select(ims["id"]); app.processEvents(); SM.refresh(pg); app.processEvents()
labels = [x.text() for x in pg.sel_bar.findChildren(QLabel)]
check("the menu names the piece and labels the suggestion as one", any(ims["id"] in t for t in labels)
      and any(t.startswith("Suggested:") for t in labels), labels)
take = [b for b in pg.sel_bar.findChildren(QPushButton) if b.text() == "Take the suggestion"]
check("... with Take the suggestion", len(take) == 1 and take[0].isVisibleTo(w))
check("SBR's bar does not open in the menu", SBR.refresh(pg) is not None and pg.sel_bar.parentWidget() is not v)
a, b = by("Text shall be no smaller"), by("monthly status report")
pg.select(a["id"]); v.boxes[b["id"]].setSelected(True); app.processEvents(); SM.refresh(pg); app.processEvents()
check("two pieces: Combine is on", pg.sel_bar.options["combine"].isEnabled() and len(pg.selected()) == 2)

# ---- Enter
pg.select(ims["id"]); app.processEvents()
SF.enter(pg); app.processEvents()
ims = by("Integrated Master Schedule")
check("Enter takes the suggestion", CM.kinds_of(ims) and ims.get("lm") == "L", (CM.kinds_of(ims), ims.get("lm")))
check("... and selects the next piece the pass has not dealt with", len(ids()) == 1 and ids() != [ims["id"]], ids())
pg.do_undo(); app.processEvents()
ims = by("Integrated Master Schedule")
check("Undo takes the mark off", not CM.kinds_of(ims), CM.kinds_of(ims))

# ---- no suggestion: Enter does nothing
from skqt import typechips as TC
nos = next(it for it in CM.open_rows(M, pg.file) if not TC.suggested(pg, it))     # 4.312.0 (G6): a due date is suggested as a Key Date
pg.select(nos["id"]); app.processEvents()
before = [(it["id"], it.get("decision"), it.get(ST.FIELD), it.get("marks")) for it in M.items]
msgs = []
old = w.status
w.status = lambda m, *a, **k: (msgs.append(m), old(m, *a, **k))[1]
SF.enter(pg); app.processEvents()
w.status = old
check("Enter with no suggestion changes nothing and stays", ids() == [nos["id"]]
      and before == [(it["id"], it.get("decision"), it.get(ST.FIELD), it.get("marks")) for it in w.review.M.items])
check("... and says to pick a mark in the menu, naming no key", "Nothing suggested for this piece: pick a mark in the menu." in msgs, msgs)

# ---- a mark picked stays; a letter does nothing
SM.pick(pg, "requirement"); app.processEvents()
check("a mark picked in the menu stays on the piece", "requirement" in CM.kinds_of(by(nos["text"][:30])) and ids() == [nos["id"]])
c = by("Text shall be no smaller")
pg.select(c["id"]); app.processEvents()
QTest.keyClick(v, Qt.Key_U); app.processEvents()
check("a letter key marks nothing (4.112.0)", not ST.has(by("Text shall be no smaller"), "rule") and not CM.kinds_of(by("Text shall be no smaller")) and ids() == [c["id"]])

# ---- Place
w.go("place"); app.processEvents()
check("Place has no menu and no margin", v.viewportMargins().right() == 0 and not pg.menu_scroll.isVisibleTo(w))
w.go("assign"); app.processEvents()
check("... and Shred shows the menu again", pg.menu_scroll.isVisibleTo(w))
w.close()
print(f"QT SHRED 4530 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
