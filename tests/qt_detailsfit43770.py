"""4.377.0 offscreen: the boxes in a row's Details on Add Documents never overlap and are never cut. With We Return It there
are up to six; at Size 150% on a laptop's screen they came on top of each other (found on the PC, 2026-12-31). A box with no
room goes on a second line and the row is taller. Fictional (Heron)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import docfolders as F, docintake as DI, docxw, effortfolders as EF
from PySide6.QtWidgets import QApplication, QComboBox, QMessageBox, QStyle, QStyleOptionComboBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import adddocs as AD
from skqt import design as D
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
LIST = os.path.join(tmp, "Efforts", "Heron", "Heron_Effort_List.xlsx")
w.settings_page.new_effort({"name": "Heron", "path": LIST, "first_use": "volume"}); app.processEvents()
w.go("library"); app.processEvents()
pg = w.library_page; pg.refresh(); app.processEvents()
CUST = F.rel(pg.lib, EF.folder(LIST, "customer", make=False))
IN = os.path.join(tmp, "inbox"); os.makedirs(IN)
paths = []
for n in ("Heron Amendment 0001 Past Performance Form.docx", "Heron Volume Template.docx"):
    d = docxw.Doc(); d.para("The offeror shall enter the name of the contract below. " + n); d.save(os.path.join(IN, n)); paths.append(os.path.join(IN, n))
KEYS = ("stage", "num", "ret", "deliv", "vol", "what", "says")


def window(width):
    dlg = AD.AddDialog(pg, DI.plan(pg.lib, list(paths), DI.read), pg.lib, pg.effort_rec(), CUST, ("Volume I Technical", "Volume II Cost"), True)
    dlg.resize(width, 560); dlg.show(); app.processEvents()
    for r in range(2):
        dlg.rows[r]["typ"].pick("customer")
    app.processEvents()
    return dlg


def room(b):
    """The width a box's words have."""
    o = QStyleOptionComboBox(); b.initStyleOption(o)
    return b.style().subControlRect(QStyle.CC_ComboBox, o, QStyle.SC_ComboBoxEditField, b).width()


def wrong(dlg, r):
    """What is wrong with a row's Details: boxes over each other, out of the cell, or with their words cut."""
    w_ = dlg.rows[r]
    on = [(k, w_[k]) for k in KEYS if k in w_ and not w_[k].isHidden()]
    cell = w_["what"].parentWidget().rect()
    out = [f"{a} is over {b}" for i, (a, x) in enumerate(on) for b, y in on[i + 1:] if x.geometry().intersects(y.geometry())]
    out += [f"{k} is out of the cell {x.geometry()} {cell}" for k, x in on if not cell.contains(x.geometry())]
    out += [f"{k} is cut: {x.currentText()!r}" for k, x in on if isinstance(x, QComboBox) and k in ("stage", "ret")
            and x.fontMetrics().horizontalAdvance(x.currentText()) > room(x)]
    out += [f"{k} is narrower than it needs" for k, x in on if k == "num" and x.width() < x.sizeHint().width()]
    return out


# 1440 x 900 is the screen the fault was seen on, at 100%; 1152 is that screen at Size 125%, and 960 at 150%
for wide in (1400, 1152, 960):
    dlg = window(wide)
    dlg.rows[0]["stage"].set_to("Amendment"); app.processEvents()
    for how in ("", "fill", "draft", "redline", "submit"):
        dlg.rows[0]["ret"].pick(how); app.processEvents()
        check(f"{wide} wide, We Return It on {how or 'No'}: every box is whole, and none is over another", not wrong(dlg, 0), wrong(dlg, 0))
    dlg.rows[0]["ret"].pick("fill"); app.processEvents()
    tall, plain = dlg.table.rowHeight(dlg.at[0]), dlg.table.verticalHeader().defaultSectionSize()
    if wide == 960:
        check("a row with no room for its boxes has a second line", tall > plain, (tall, plain))
        check("its Type, Folder and Remove stay one line tall", all(dlg.table.cellWidget(dlg.at[0], c).height() <= plain for c in (1, 2, 4)))
        dlg.rows[0]["typ"].pick("reference"); app.processEvents()
        check("asked less, the row is one line again", dlg.table.rowHeight(dlg.at[0]) == plain, dlg.table.rowHeight(dlg.at[0]))
        dlg.rows[0]["typ"].pick("customer"); dlg.rows[0]["ret"].pick("fill"); app.processEvents()
        dlg.resize(1900, 560); app.processEvents()
        check("a wider window puts them on one line", dlg.table.rowHeight(dlg.at[0]) == plain and not wrong(dlg, 0), (dlg.table.rowHeight(dlg.at[0]), wrong(dlg, 0)))
        for px in (29, 30, 31):                                  # Windows' fonts make the boxes 29 high, one more than here
            for b in [dlg.rows[0][k] for k in KEYS if k in dlg.rows[0]]:
                b.setMinimumHeight(px)
            dlg.fit(); app.processEvents()
            check(f"boxes {px} high on one line: the row is no taller than any other", dlg.table.rowHeight(dlg.at[0]) == plain and not wrong(dlg, 0),
                  (dlg.table.rowHeight(dlg.at[0]), wrong(dlg, 0)))
        dlg.resize(960, 560); app.processEvents()
        check("and a narrower one on two again", dlg.table.rowHeight(dlg.at[0]) > plain and not wrong(dlg, 0), wrong(dlg, 0))
        if os.environ.get("SHOT"):
            dlg.grab().save(os.environ["SHOT"])
    dlg.close()

# a window made narrower, one px at a time, with every answer (26 stepped over the widths that were cut; 4.383.0): whole boxes at every width it can have
dlg = window(1500); dlg.rows[0]["stage"].set_to("Amendment")
for how in ("fill", "draft"):
    dlg.rows[0]["ret"].pick(how); bad = []
    for wide in range(1500, 700, -1):
        dlg.resize(wide, 560); app.processEvents()
        bad += [(wide, x) for x in wrong(dlg, 0) + wrong(dlg, 1)]
        need = dlg.rows[0]["ask"].heightForWidth(dlg.rows[0]["ask"].geometry().width())
        if dlg.table.rowHeight(dlg.at[0]) <= need:
            bad.append((wide, "the row is too short"))
    check(f"made narrower with {how}: every box is whole all the way", not bad, bad[:4])
low = [dlg.table.columnWidth(c) for c in range(5)]
dlg.resize(1500, 560); app.processEvents()
check("the other columns give up room only while it is short", dlg.table.columnWidth(0) == 250 and dlg.table.columnWidth(2) == 210 and low[0] < 250, low)
dlg.table.setColumnWidth(0, 300); dlg.resize(1480, 560); app.processEvents()
check("a column the person dragged stays as it is", dlg.table.columnWidth(0) == 300, dlg.table.columnWidth(0))
dlg.close()
# 4.378.0 (D114): a window that changes size in one jump, as Windows' maximize and snap do: the columns fill it exactly
for jumps in ((800, 1900, 960, 1500), (1500, 800, 1875), (1152, 1875, 800)):
    for high in (560, 220):                                  # 220: with the bar that scrolls down
        dlg = window(jumps[0]); dlg.rows[0]["stage"].set_to("Amendment"); dlg.rows[0]["ret"].pick("draft"); bad = []
        for wide in jumps[1:]:
            dlg.resize(wide, high)
            for _ in range(4):
                app.processEvents()
            t, cols = dlg.table, sum(dlg.table.columnWidth(c) for c in range(5))
            if cols != t.viewport().width() or t.horizontalScrollBar().maximum() or wrong(dlg, 0) + wrong(dlg, 1):
                bad.append((wide, cols, t.viewport().width(), wrong(dlg, 0)))
        check(f"jumping {jumps} at {high} high: no empty strip, nothing out of view, every box whole", not bad, bad)
        dlg.close()
# as it opens, before anything is touched: no row has an empty line (seen with Add New Version)
from skqt import docstatus as DS
pg.add([paths[1]], choices={}); import time
t0 = time.time()
while time.time() - t0 < 30 and (pg.running() or not pg.lib.all):
    app.processEvents(); time.sleep(0.02)
for wide in (1440, 1280, 1152, 960):
    plan = DI.plan(pg.lib, [paths[0]], DI.read)
    plan[0].update(choice="version", doc=pg.lib.all[0]["id"]); plan[0]["cands"].insert(0, (pg.lib.all[0], 1.0, "asked for"))
    dlg = AD.AddDialog(pg, plan, pg.lib, pg.effort_rec(), CUST, ("Volume I Technical",), True)
    dlg.resize(wide, 560); dlg.show(); app.processEvents(); app.processEvents()
    got = dlg.table.rowHeight(dlg.at[0]); dlg.fit()
    check(f"{wide} wide, as it opens: the row is as tall as its boxes need", got == dlg.table.rowHeight(dlg.at[0]) and not wrong(dlg, 0), (got, dlg.table.rowHeight(dlg.at[0]), wrong(dlg, 0)))
    dlg.close()

print(("DETAILS FIT PASS" if all(checks) else "DETAILS FIT FAIL"), f"({sum(checks)}/{len(checks)})", flush=True)
from hangguard import end
end(0 if all(checks) else 1)
