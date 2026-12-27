"""4.356.0 (open item D58: 2), offscreen: Select a Document ticks a document by a click anywhere on its line, as well as on its
small box and by Space. Fictional content."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["AH_TEST"] = "1"; os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_DATA_DIR"] = os.path.join(tempfile.mkdtemp(), "Stationkeeper Data")
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QStyle, QStyleOptionViewItem, QWidget
import docchoice as DC
from skqt import docpicker as DP

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


app = QApplication([])
rows = [DC.Row(str(i), f"Kestrel Volume {i}", f"/k/v{i}.docx", "", "", (), True) for i in (1, 2)]
page = QWidget()
w = DP.Window(page, [("Ours", rows)], go="Read"); w.show(); app.processEvents()
ls = w.list
it = {r.id: next(i for i in w._items() if i.data(DP.ROW) is not None and i.data(DP.ROW).id == r.id) for r in rows}
names = lambda: [r.id for r in w.picked()]


def click(item, where="name"):
    box = ls.visualItemRect(item)
    if where == "box":
        opt = QStyleOptionViewItem(); ls.itemDelegate().initStyleOption(opt, ls.indexFromItem(item)); opt.rect = box; opt.widget = ls
        at = ls.style().subElementRect(QStyle.SE_ItemViewItemCheckIndicator, opt, ls).center()
    else:
        at = QPoint(box.left() + 90, box.center().y())
    QTest.mouseClick(ls.viewport(), Qt.LeftButton, Qt.NoModifier, at); app.processEvents()


click(it["1"]); check("a click on the name ticks it", names() == ["1"], names())
check("the button to go on is on", w.go.isEnabled())
click(it["2"], "box"); check("a click on the small box ticks once", names() == ["1", "2"], names())
click(it["1"]); check("a second click on the name takes the tick off", names() == ["2"], names())
click(it["2"], "box"); check("and on the box", names() == [], names())
ls.setCurrentItem(it["1"]); ls.setFocus(); QTest.keyClick(ls, Qt.Key_Space); app.processEvents()
check("Space ticks the line it is on", names() == ["1"], names())
one = DP.Window(page, [("Ours", rows)], many=False, go="Open"); one.show(); app.processEvents()
QTest.mouseClick(one.list.viewport(), Qt.LeftButton, Qt.NoModifier, one.list.visualItemRect(one.list.item(1)).center()); app.processEvents()
check("one document: a click picks the line, as before", [r.id for r in one.picked()] == ["1"] and one.list.item(1).data(Qt.CheckStateRole) is None)

print(f"QT TICK NAME 43560 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
__import__("hangguard").end(0 if all(checks) else 1)
