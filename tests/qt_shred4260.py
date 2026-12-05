"""4.26.0 offscreen: Shred (answers 17, 18, 27, 29, 30; the recording of 2026-11-12). This document is shredded is a
checkbox; More holds two things; the bar at the selection; Add missed text from a dragged box; Make it checked... for a
piece typed Rule or Date; counts say not shredded; the compliance bar is Shred's; Next: Matrix & Outline is gone; Sort mode
and the Structure view are off the screen. Fictional (an Osprey Section L)."""
# 4.112.0 (SM1): checks rewritten at Nicholas's word of 2026-12-04, on a card, "Rewrite them (Recommended)": his marks
# removed "This document is shredded" (10:22), every More (09:44) and the compliance bar's place above the page (only
# the drop-down, Quick note and the count line stay); the one menu replaces the bar at the selection and the pane.
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import compliance as C
import effort as E, workspace as W, pdfmini
import shredtypes as ST
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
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
from PySide6.QtCore import QPoint, QPointF, QRect
from PySide6.QtWidgets import QMenu
import shredwords as SW, subreq as SR, docversions as DV
from skqt import shredband as BD, shredselbar as SBR, shredprogress as PRG, makechecked as MK, shredfocus as SF
w.go("assign"); app.processEvents()
pg = w.assign_page
M = w.review.M
by = lambda s: next(it for it in M.items if s in it["text"])          # noqa: E731
vis = lambda x: x.isVisibleTo(w) and x.isVisible()                     # noqa: E731

from skqt import shredmenu as SM
# ---- the document row (answer 17; 4.112.0: his mark of 10:22 removed the checkbox, 09:44 every More)
check("4.112.0: no This document is shredded, no More", not vis(pg.shred_check) and not any(vis(b) for b in pg.findChildren(QPushButton) if b.text().startswith("More")))
check("the Pan tool is off; Space and the middle button still move the page", not pg.view.pan_tool)
check("Shred has no bar under the page: Next: Matrix & Outline is gone (answer 18)", not w.next_bar.isVisibleTo(w))
w.go("matrix"); app.processEvents()
check("... 4.29.1: nor has any other step", not w.next_bar.isVisibleTo(w))
w.go("assign"); app.processEvents()

# ---- counts say "not shredded" (answer 29); 4.112.0: above the page only the count line of marks
check("the words: 28 not shredded; all shredded", SW.left(28) == "28 not shredded" and SW.left(0) == "all shredded")
check("4.112.0: above the page, the count line in place of the compliance bar", vis(pg.mark_count) and not vis(pg.progress_row)
      and pg.mark_count.text().startswith("Marked in this document"), pg.mark_count.text())
w.go("home"); app.processEvents()
check("... and the Overview no longer shows the Compliance review card", "compliance" not in w.home_page.shown and not w.dash_page.comp.isVisibleTo(w))
w.go("assign"); app.processEvents()

# ---- the selection: the one menu beside the page (4.112.0 in place of the bar at the selection)
it = by("Integrated Master Schedule")
pg.select(it["id"]); app.processEvents()
SM.refresh(pg); app.processEvents()
from PySide6.QtWidgets import QLabel
check("select a piece: the menu beside the page names it and offers the marks", vis(pg.menu_scroll)
      and any(it["id"] in x.text() for x in pg.sel_bar.findChildren(QLabel)) and "requirement" in pg.sel_bar.options)
check("... beside the page, never over it", pg.menu_scroll.geometry().left() >= pg.view.geometry().right())
SM.pick(pg, "requirement"); app.processEvents()
it = by("Integrated Master Schedule")
check("Work Requirement in the menu marks the piece", "requirement" in __import__("compmark").kinds_of(it), it.get("marks"))
check("... one piece selected: Combine is off", not pg.sel_bar.options["combine"].isEnabled())
a, b = by("Text shall be no smaller"), by("monthly status report")
pg.select(a["id"]); pg.view.boxes[b["id"]].setSelected(True); app.processEvents(); SM.refresh(pg); app.processEvents()
check("two pieces selected: Combine is on", pg.sel_bar.options["combine"].isEnabled() and len(pg.selected()) == 2)
pg.view.scene().clearSelection(); app.processEvents(); SM.refresh(pg); app.processEvents()
check("nothing selected: the menu stays", vis(pg.menu_scroll))

# ---- Add missed text from a dragged box (answer 17)
v = pg.view
r = QRect(20, 20, 200, 60)
v.rubberBandChanged.emit(r, v.mapToScene(r.topLeft()), v.mapToScene(r.bottomRight()))
v.rubberBandChanged.emit(QRect(), QPointF(), QPointF())
check("drag a box: it stays on the page", v._band is not None and v._band_item is not None)


class Ev:
    def __init__(self, p):
        self._p = p

    def pos(self):
        return self._p

    def globalPos(self):
        return self._p


m = BD.menu(pg, Ev(QPoint(60, 40)), show=False)
check("right-click inside the box: Add missed text", m is not None and [x.text() for x in m.actions()] == [BD.ADD])
check("right-click outside it: the piece's own menu, as before", BD.menu(pg, Ev(QPoint(600, 600)), show=False) is None)
n0 = len(M.items)
got = BD.add(pg, text="The Offeror shall also describe its staffing plan.")
check("Add missed text reads the box into a piece and the box goes", got is not None and len(w.review.M.items) == n0 + 1 and v._band is None
      and any("staffing plan" in x["text"] for x in w.review.M.items), got)
v.rubberBandChanged.emit(QRect(5, 5, 2, 2), v.mapToScene(QPoint(5, 5)), v.mapToScene(QPoint(7, 7)))
v.rubberBandChanged.emit(QRect(), QPointF(), QPointF())
check("a click that moved two pixels is no box", v._band is None)

# ---- Make it checked... (answer 27): 4.112.0 Formatting Requirement opens the rule window; the rule is made the same way
M = w.review.M
t = by("Text shall be no smaller")
k = MK.make_rule(pg, t, answer=("Format", "Font", "12-point Times New Roman, 1-inch margins"))
man = MK.register(pg).state["manual"]
check("a rule that is checked, with the piece as its source", k and len(man) == 1 and man[0]["source"]["sid"] == t["id"]
      and man[0]["kind"] == "Format" and "Text shall be no smaller" in man[0]["source"]["text"], man)
g = MK.guess("Volume I shall not exceed 25 pages.")
check("the dialog is filled from the words (a page limit read as one)", g[0] == "Page limit" and "25" in g[2], g)
check("... and words the reader has no rule for go in as Format, whole", MK.guess("Use blue ink.") == ("Format", "", "Use blue ink."))

# ---- Sort mode and the Structure view (answer 30)
check("Sort mode is off on Shred and its key does nothing", not pg.sort_on and not vis(pg.sort_btn))
w.go("sort"); app.processEvents()
sp = w.pages["sort"]
check("Themes: Sort and Overview; the Structure view is gone", [sp.view.itemText(i) for i in range(sp.view.count())] == ["Sort", "Overview"])

# ---- Rules & Dates with nothing in it; the menu's words
w.go("requirements"); app.processEvents()
rp = w.requirements_page
check("Submission Checklist with rules in it shows its groups and its bar", not rp.empty.isVisible() and rp.cbar.isVisibleTo(w))
w.close()
print(f"QT SHRED 4260 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
