"""4.258.0 (AM1) offscreen: the left menu, app-wide (claude/stationkeeper-acronyms-direction.md, AM1 from his comments
C24, C25, C28 to C31 of 2026-12-16; his card of 2026-12-20 09:32 MT "keep Overview"; his words of 2026-12-20 14:10 MT,
"I want to release all releases before sign off"). Every entry has an icon of its own; the menu collapses to its icons
with each name on hover and opens again; its right edge drags it wider or narrower; an entry shows only its icon and its
name (no counts, no "next"); no stage label (Intake) under the effort's name; Overview keeps its name. The width and the
collapse are kept for the next start. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import effort as E
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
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
from skqt import modes as MO
MO.save(rail_width=None, rail_mini=False)            # this PC's menu as it starts, whatever an earlier run kept
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents(); w.refresh_steps(force=True) if hasattr(w, "refresh_steps") else None

names = {k: t for _g, items in MW.RAIL for k, t in items}
btns = w.step_btns
check("every menu entry has a button", set(names) <= set(btns), set(names) - set(btns))


def pic(b):
    im = b.icon().pixmap(18, 18).toImage()
    return bytes(im.constBits()) if not im.isNull() else b""


pics = {k: pic(btns[k]) for k in names}
check("every entry shows an icon", all(not btns[k].icon().isNull() and pics[k] and any(pics[k]) for k in names),
      [k for k in names if btns[k].icon().isNull()])
check("each entry's icon is its own", len(set(pics.values())) == len(pics),
      [k for k in names for j in names if k < j and pics[k] == pics[j]])
check("Overview keeps its name (his card: keep Overview)", btns["home"].text() == "Overview")
check("an entry shows only its name beside the icon: no count, no next",
      all(not b.badge.isVisibleTo(w) and b.badge.text() == "" for b in btns.values()),
      {k: b.badge.text() for k, b in btns.items() if b.badge.text()})
check("what is left on an entry moves to its tip", "next" in btns["assign"].toolTip().lower() or btns["assign"].state != "now",
      btns["assign"].toolTip())
w.rail_effort.set("Kestrel", "Intake", "#5B9BEB"); app.processEvents()
check("no stage label (Intake) under the effort's name", not w.rail_effort.stage.isVisibleTo(w))
check("the stage is still said in the effort's tip", "Intake" in w.rail_effort.toolTip())

from skqt import railsize as RS
wide = w.rail_col.width()
check("the menu opens at its usual width", wide == RS.WIDTH, wide)
check("a collapse button at the top of the menu", w.rail_fold is not None and w.rail_fold.isVisibleTo(w)
      and not w.rail_fold.icon().isNull() and w.rail_fold.toolTip() == "Show only icons")
QTest.mouseClick(w.rail_fold, Qt.LeftButton); app.processEvents()
check("collapsed: the menu is only as wide as its icons", w.rail_col.width() <= 64, w.rail_col.width())
check("collapsed: no names, every icon still there",
      all(b.text() == "" and not b.icon().isNull() for b in btns.values()))
check("collapsed: each name shows on hover", all(names[k] in btns[k].toolTip() for k in names),
      {k: btns[k].toolTip() for k in names if names[k] not in btns[k].toolTip()})
heads = [h for h in w.group_heads.values() if h is not None]
check("collapsed: no group heading, hint or version line", not any(h.isVisibleTo(w) for h in heads)
      and not w.rail_hint.isVisibleTo(w) and not w.rail_footer.sub.isVisibleTo(w))
check("collapsed: the button opens it again", w.rail_fold.toolTip() == "Show the menu names")
check("collapsed: an icon still opens its page", (btns["library"].click(), app.processEvents(),
                                                  w.stack.currentWidget() is w.pages.get("library"))[2])
check("the collapse is kept for the next start", A.load_settings().get("rail_mini") is True)
QTest.mouseClick(w.rail_fold, Qt.LeftButton); app.processEvents()
check("opened again: names back at the same width", w.rail_col.width() == wide and btns["home"].text() == "Overview"
      and btns["assign"].text() == "Shred" and A.load_settings().get("rail_mini") is False)
check("opened again: the tip carries no menu name twice", btns["home"].toolTip().count("Overview") <= 1, btns["home"].toolTip())

g = w.rail_grip
check("a drag handle on the menu's right edge", g is not None and g.isVisibleTo(w) and g.cursor().shape() == Qt.SizeHorCursor)


def drag(dx):
    QTest.mousePress(g, Qt.LeftButton, Qt.NoModifier, QPoint(2, 100))
    QTest.mouseMove(g, QPoint(2 + dx, 100))
    QTest.mouseRelease(g, Qt.LeftButton, Qt.NoModifier, QPoint(2 + dx, 100)); app.processEvents()


drag(60)
check("dragging the edge right widens the menu", w.rail_col.width() == wide + 60, w.rail_col.width())
check("the scroll area and the entries follow", w.rail_scroll.width() == w.rail_col.width() and w.rail_box.width() == w.rail_col.width() - 2)
check("the width is kept for the next start", A.load_settings().get("rail_width") == wide + 60, A.load_settings().get("rail_width"))
drag(-500)
check("narrower than the names fit: it stops at the least", w.rail_col.width() == RS.LEAST, w.rail_col.width())
drag(900)
check("wider than the most: it stops there", w.rail_col.width() == RS.MOST, w.rail_col.width())
drag(-(RS.MOST - 280))
QTest.mouseClick(w.rail_fold, Qt.LeftButton); app.processEvents()
check("collapsed: no drag handle", not g.isVisibleTo(w))
w.close(); app.processEvents()

w2 = MainWindow(app, cfg, A.APP_VERSION); w2.resize(1500, 950); w2.show(); app.processEvents()
check("next start: still collapsed", w2.rail_col.width() <= 64 and w2.step_btns["home"].text() == "")
QTest.mouseClick(w2.rail_fold, Qt.LeftButton); app.processEvents()
check("next start: opens at the width dragged to", w2.rail_col.width() == 280, w2.rail_col.width())
w2.close()
MO.save(rail_width=None, rail_mini=False)            # leave the menu as the other tests expect it

print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
