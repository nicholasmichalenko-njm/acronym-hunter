"""4.309.0 offscreen (the page audit, fix 4; claude/stationkeeper-look-and-feel-direction.md): in a table, the column that
names the thing takes the room left over, and a number or a date takes what it needs. The table stays full when the window
changes size; a column a person drags keeps the width they gave it."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt")
from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QHeaderView, QTableWidget, QTableWidgetItem
import hangguard
from skqt import adaptive as AD, colpick as CP, design as D, nameroom as NR

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info, flush=True)


app = QApplication([]); D.apply(app)


def beat(n=4):
    for _ in range(n):
        app.processEvents(); app.sendPostedEvents(None, QEvent.DeferredDelete)


def table(cols, stretch, widths=(), size=(900, 300)):
    t = QTableWidget(3, cols); hh = t.horizontalHeader()
    for c in stretch:
        hh.setSectionResizeMode(c, QHeaderView.Stretch)
    for c, w in widths:
        t.setColumnWidth(c, w)
    t.resize(*size); t.show(); beat()
    AD.tune(t); beat()
    return t


def sizes(t):
    return [t.columnWidth(c) for c in range(t.columnCount())]


def full(t):
    return abs(sum(sizes(t)) - t.viewport().width()) <= 1


t = table(4, [0], [(1, 80), (2, 90), (3, 70)])
check("the name takes the room left, the last column only its own", sizes(t)[1:] == [80, 90, 70] and full(t), sizes(t))
t.resize(1300, 300); beat()
check("a wider window gives the name the rest", sizes(t)[1:] == [80, 90, 70] and full(t), sizes(t))
t.resize(300, 300); beat()
check("a narrow window keeps the name readable, and the table scrolls", t.columnWidth(0) == NR.ROOM_MIN, sizes(t))
t.resize(900, 300); beat()
t.setColumnWidth(2, 200); beat()
check("a column the page itself makes wider is given the room", t.columnWidth(2) == 200 and full(t), sizes(t))
t.setColumnHidden(1, True); beat()
check("a hidden column's room goes to the name", full(t) and t.columnWidth(3) == 70, sizes(t))

t = table(4, [0], [(1, 80), (2, 90), (3, 70)]); hh = t.horizontalHeader(); vp = hh.viewport()
x = hh.sectionViewportPosition(1)
QTest.mouseMove(vp, QPoint(x - 1, 8)); QTest.mousePress(vp, Qt.LeftButton, Qt.NoModifier, QPoint(x - 1, 8))
QTest.mouseMove(vp, QPoint(x - 100, 8)); QTest.mouseMove(vp, QPoint(x - 201, 8))
QTest.mouseRelease(vp, Qt.LeftButton, Qt.NoModifier, QPoint(x - 201, 8)); beat()
got = t.columnWidth(0)
check("the name's own edge can be dragged", abs(got - (x - 200)) <= 3, (x, got))
t.resize(1100, 300); beat()
check("a width set by hand is kept, and the last column fills the rest", t.columnWidth(0) == got and full(t), (got, sizes(t)))

t = table(4, [1, 2], [(0, 60), (3, 70)])
check("two columns of words share the room", full(t) and abs(t.columnWidth(1) - t.columnWidth(2)) <= 1 and t.columnWidth(3) == 70, sizes(t))
t = table(3, [2], [(0, 60), (1, 70)])
check("a table that names its last column is as it was", full(t) and sizes(t)[:2] == [60, 70], sizes(t))
t = table(3, [], [(0, 60), (1, 70)])
check("a table that names none: its last column fills the rest", full(t) and sizes(t)[:2] == [60, 70], sizes(t))

t = QTableWidget(0, 3); hh = t.horizontalHeader()
hh.setSectionResizeMode(0, QHeaderView.Stretch); hh.setSectionResizeMode(2, QHeaderView.ResizeToContents)
t.resize(900, 300); t.show(); beat(); AD.tune(t); beat()
before = t.columnWidth(2)
t.setRowCount(1); t.setItem(0, 2, QTableWidgetItem("Second Quarter 2027, Late")); beat()
check("a column that fits its words still does when they arrive later", t.columnWidth(2) > before + 20 and full(t), (before, sizes(t)))

t = QTableWidget(2, 5); t.setHorizontalHeaderLabels(["Term", "Type", "Count", "Found in", "Definition"])
t.resize(420, 300); t.show(); beat(); AD.tune(t)
CP.apply(t, [0, 1, 2], room=0); beat()
check("Decide's list: Term takes the room, not Count", (sum(t.columnWidth(c) for c in (0, 1, 2)) - t.viewport().width() in (-1, 0, 1))
      and t.columnWidth(0) > t.columnWidth(1) and t.columnWidth(0) > t.columnWidth(2), sizes(t))
CP.apply(t, [1, 2], room=0); beat()
check("with the name hidden, the last column shown takes it", t.columnWidth(1) + t.columnWidth(2) == t.viewport().width(), sizes(t))

t = QTableWidget(2, 3); t.resize(900, 300); t.show(); beat(); AD.tune(t)      # shown before its columns are known (Tasks)
NR.give(t, (0,)); beat()
check("a page that names the column after it is shown gets the same", full(t) and sizes(t)[1:] == [100, 100], sizes(t))
t.horizontalHeader().resizeSection(0, 300); t._sk_room.let_go(); NR.give(t, (0,)); beat()
check("filling the page again keeps the widths set by hand", t.columnWidth(0) == 300, sizes(t))

n = sum(checks)
print("OK" if n == len(checks) else "FAILED", f"{n}/{len(checks)}", flush=True)
hangguard.end(0 if n == len(checks) else 1)
