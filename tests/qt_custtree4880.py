"""4.88.0 (S5): the Customer Doc Structure tree on the screen. In the three Shred passes a Customer Doc Structure button
on the row above the page opens the tree beside the page (closed each time Shred opens); each heading shows how many
pieces under it were captured from, and a click goes to it; rename, Level, Merge with the heading above and Take it off
are one Undo step each and say how many references changed. Fictional (Kestrel).
4.112.0 (SM1): checks rewritten at Nicholas's word of 2026-12-04, on a card, "Rewrite them (Recommended)". The tree is gone
from Shred by his marks of that morning (09:46 MT: "Remove. I like the idea but i think it is repetitive."; 10:32 MT:
"... Not necessary."). What stays: a heading marked in the menu gives the pieces under it its reference."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import compliance as C, effort as E, workspace as W
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
PDFS = [os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", n) for n in ("Section_L_print.pdf", "SOW.pdf")]
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
w.read_page.read(PDFS, os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
t0 = time.time()
while not (w.review is not None and w.stack.currentWidget() is w.assign_page) and time.time() - t0 < 120:
    app.processEvents(); time.sleep(0.02)
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
import compmark as CM, custstruct as CS
from skqt import custtree as CT
pg = w.assign_page
SHOT = os.environ.get("SK_SHOT_DIR")


def status():
    return w.statusBar().currentMessage()


def rows_tree():
    out = []

    def walk(item, depth):
        out.append((item.text(0), item.text(1), depth))
        for i in range(item.childCount()):
            walk(item.child(i), depth + 1)
    for i in range(pg.cds_tree.topLevelItemCount()):
        walk(pg.cds_tree.topLevelItem(i), 0)
    return out


def item_of(label):
    from PySide6.QtWidgets import QTreeWidgetItemIterator
    itr = QTreeWidgetItemIterator(pg.cds_tree)
    while itr.value():
        if itr.value().text(0) == label:
            return itr.value()
        itr += 1
    return None


SM = __import__("skqt.shredmenu", fromlist=["x"])
import custstruct as CSZ
w.go("comppass"); app.processEvents()
check("Shred has no Customer Doc Structure button and no tree beside the page", SM.active(pg) and not pg.cds_btn.isVisibleTo(pg)
      and not pg.cds_panel.isVisibleTo(pg))
rs = [it for it in pg.R.rows_of(pg.file) if it.get("type") != "Heading"]
h, under = rs[3], rs[4]
h["text"] = "L.7 Past Performance"
pg.select(h["id"]); app.processEvents()
SM.pick(pg, "heading"); app.processEvents(); app.processEvents()
f = pg.sel_bar
QTest.keyClick(f.head_edit, Qt.Key_Return); app.processEvents()
check("a heading marked in the menu gives the piece under it its reference", CSZ.ref_of(pg.R.M, under) == "L.7", CSZ.ref_of(pg.R.M, under))
w.go("structpass"); app.processEvents()
check("... and Outline's From the customer's document is as it was", pg.focus == "struct")
print(f"{sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
