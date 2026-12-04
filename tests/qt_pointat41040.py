"""4.104.0 Note this, point at a control (N2 of claude/stationkeeper-note-this-direction.md), offscreen: a button made
with design.button knows the file and line it was made on; while the Note this box is open, a click on a control in the
main window does not press it: it goes on the note as what the note points at (what kind of control, its words as the
app wrote them, the name the code keeps it under, where it was made, the part of the page it sits in); the box stays
open with the keyboard in its line; a second click points at the other control instead; a tab clicked is not changed
and a row clicked is named as a row, never by its words; words that hold something of the effort are left out and the
name is kept; a click inside the box is the box's own; once the box is gone clicks press again; the note's file and
Walk notes carry the line; a note with no click has none.

4.111.0 (N4): the clicks that point are Alt+clicks and the hint says "Alt+click a control", rewritten at his answer
of 2026-12-04 (about 08:43 MT, "Rewrite them (Recommended)"); a plain click now presses (tests/qt_notekeys41110)."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import issuelog as IL
import walknotes as WN
import shiboken6
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox, QTabWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, notethis as NT
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); theme.apply(app)
import roleaccess as _RA
for _k in _RA.PREVIEW:
    _RA.set_preview(cfg, _k, True)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.go("home"); app.processEvents()
f = w.home_page.start; f.name.setText("Osprey Lancer"); f.saved.choose(tmp)
f.create(); app.processEvents()
NT.set_on(True)


class Panel(QWidget):
    """A part of a page, as the app's pages are made: its controls kept under names."""

    def __init__(self):
        super().__init__()
        v = QVBoxLayout(self)
        self.send_btn = theme.button("Send 3 packets...", "primary"); MADE_LINE[0] = sys._getframe().f_lineno
        self.effort_btn = theme.button("Open Osprey Lancer")
        self.rows = [theme.button("Earlier"), theme.button("Later")]
        self.tabs = QTabWidget(); self.tabs.addTab(QWidget(), "Authors"); self.tabs.addTab(QWidget(), "Question log (2)")
        self.table = QTableWidget(3, 2); self.table.setHorizontalHeaderLabels(["Author", "Next due"])
        for r in range(3):
            self.table.setItem(r, 0, QTableWidgetItem("Kestrel thermal row"))
        for x in (self.send_btn, self.effort_btn, *self.rows, self.tabs, self.table):
            v.addWidget(x)


MADE_LINE = [0]
w.go("record"); app.processEvents()
page = w.stack.currentWidget()
panel = Panel(); panel.setParent(page); panel.setGeometry(40, 60, 700, 560); panel.show(); panel.raise_(); app.processEvents()
pressed = []
panel.send_btn.clicked.connect(lambda: pressed.append("send"))
panel.rows[1].clicked.connect(lambda: pressed.append("later"))

made = str(panel.send_btn.property("sk_made") or "")
check("a button made with design.button knows the file and line it was made on",
      made.startswith("qt_pointat41040.py:") and made.split(":")[1].split()[0] == str(MADE_LINE[0]) and made.endswith("__init__"), made)

# ---- a click while the box is open points, and presses nothing
box = NT.open_box(w); app.processEvents()
check("the box says a control can be clicked", box is not None and "Alt+click a control" in box.hint.text(), box.hint.text() if box else "")
check("before any click the note points at nothing", box.point == {} and not box.pointed.isVisible())
box.line.setText("This button should say how many authors, not packets")
QTest.mouseClick(panel.send_btn, Qt.LeftButton, Qt.AltModifier); app.processEvents()
pt = dict(box.point)
check("the click did not press the button", pressed == [], pressed)
check("the box is still open, with the keyboard in its line and the line as typed", box.isVisible() and QApplication.focusWidget() is box.line
      and box.line.text().startswith("This button should say"))
check("the note points at the button: its kind, its words as the app wrote them (digits as #)",
      pt.get("kind") == "button" and pt.get("words") == "Send # packets...", pt)
check("... the name the code keeps it under", pt.get("name") == "Panel.send_btn", pt)
check("... where it was made", pt.get("made") == made, pt)
check("... and the part of the page it sits in", pt.get("inside") == "Panel", pt)
check("the box shows what it points at", box.pointed.isVisible() and "Send # packets..." in box.pointed.text() and "button" in box.pointed.text(),
      box.pointed.text())
check("the box is still inside the window", w.rect().contains(box.geometry()), box.geometry())

# ---- a second click points at the other control instead
QTest.mouseClick(panel.rows[1], Qt.LeftButton, Qt.AltModifier); app.processEvents()
check("a second click points at the other control, kept in a list under its place", box.point.get("name") == "Panel.rows[1]"
      and box.point.get("words") == "Later" and pressed == [], box.point)

# ---- a tab is not changed; a column heading; a row is a row
bar = panel.tabs.tabBar()
QTest.mouseClick(bar, Qt.LeftButton, Qt.AltModifier, pos=bar.tabRect(1).center()); app.processEvents()
check("a tab clicked is pointed at and not changed", panel.tabs.currentIndex() == 0 and box.point.get("kind") == "tab"
      and box.point.get("words") == "Question log (#)" and box.point.get("name") == "Panel.tabs", box.point)
hd = panel.table.horizontalHeader()
QTest.mouseClick(hd.viewport(), Qt.LeftButton, Qt.AltModifier, pos=QPoint(hd.sectionPosition(1) + 10, 5)); app.processEvents()
check("a column heading is pointed at by its words", box.point.get("kind") == "column heading" and box.point.get("words") == "Next due"
      and box.point.get("name") == "Panel.table", box.point)
vp = panel.table.viewport()
QTest.mouseClick(vp, Qt.LeftButton, Qt.AltModifier, pos=panel.table.visualItemRect(panel.table.item(1, 0)).center()); app.processEvents()
check("a row clicked is a row of its list: no words, nothing selected by the click", box.point.get("kind") == "row"
      and "words" not in box.point and box.point.get("name") == "Panel.table" and not panel.table.selectedItems()
      and "Kestrel" not in json.dumps(box.point), box.point)

# ---- words that hold something of the effort are left out
QTest.mouseClick(panel.effort_btn, Qt.LeftButton, Qt.AltModifier); app.processEvents()
check("words that hold the effort's name are left out; the name is kept", "words" not in box.point and box.point.get("words_left_out") is True
      and box.point.get("name") == "Panel.effort_btn" and "Osprey" not in json.dumps(box.point) and "Osprey" not in box.pointed.text(), box.point)

# ---- a click inside the box is the box's own
QTest.mouseClick(panel.send_btn, Qt.LeftButton, Qt.AltModifier); app.processEvents()
before = dict(box.point)
QTest.mouseClick(box.kind, Qt.LeftButton); app.processEvents()
box.kind.hidePopup(); app.processEvents()
QTest.mouseClick(box.line, Qt.LeftButton); app.processEvents()
check("a click inside the box does not change what the note points at", box.point == before, box.point)

# ---- kept: the note's file and Walk notes carry it
box.line.setFocus()
QTest.keyClick(box.line, Qt.Key_Return); app.processEvents()
items = WN.notes()
n1 = items[-1][1] if items else {}
check("Enter keeps the note with what it points at in its stamp", len(items) == 1 and not box.isVisible()
      and (n1.get("stamp") or {}).get("point") == before, n1.get("stamp"))
check("the note's format number is unchanged", n1.get("format") == WN.FORMAT == 1)
text, _paths, _held = WN.walk_text(IL.Guard(), app_version=A.APP_VERSION)
line = next((x for x in text.splitlines() if x.startswith("Points at: ")), "")
check("Walk notes has the line: the kind, the words, the name, where it was made, the part of the page",
      'the button "Send # packets..."' in line and "name Panel.send_btn" in line and "made in " + made.split()[0] in line
      and "in Panel" in line, line)

# ---- once the box is gone, clicks press again
QTest.mouseClick(panel.send_btn, Qt.LeftButton); app.processEvents()
check("with the box gone a click presses the button again", pressed == ["send"], pressed)
check("... and nothing is listening to the application's clicks", not box.pointer.on)
check("the page's own handle on each control still works", all(shiboken6.isValid(x) for x in
      (panel.send_btn, panel.effort_btn, panel.rows[1], panel.tabs, panel.table, bar, hd)))

# ---- a note with no click has no such line; Esc forgets a click
box = NT.open_box(w); app.processEvents()
check("the next note starts pointing at nothing", box.point == {} and not box.pointed.isVisible())
QTest.mouseClick(panel.rows[0], Qt.LeftButton, Qt.AltModifier); app.processEvents()
QTest.keyClick(box.line, Qt.Key_Escape); app.processEvents()
QTest.mouseClick(panel.rows[1], Qt.LeftButton); app.processEvents()
check("Esc leaves: nothing kept, and clicks press again", len(WN.notes()) == 1 and pressed == ["send", "later"], pressed)
box = NT.open_box(w); app.processEvents()
box.line.setText("A note about the whole page"); n2 = box.keep(); app.processEvents()
check("a note with no click has no point in its stamp", n2 and "point" not in n2["stamp"] and box.point == {})
check("... and no such line in Walk notes", "Points at" not in WN.note_text(n2))

# ---- a control of the app's own page: the menu and a real button
box = NT.open_box(w); app.processEvents()
real = next((b for b in page.findChildren(type(panel.send_btn)) if b.isVisibleTo(w) and b.isEnabled() and b.property("sk_made")
             and not panel.isAncestorOf(b) and b.visibleRegion().boundingRect().contains(b.rect().center())), None)
if real is not None:
    QTest.mouseClick(real, Qt.LeftButton, Qt.AltModifier); app.processEvents()
check("a button of the app's own page is named by where it was made, in the app's own files", real is not None
      and box.point.get("kind") == "button" and str(box.point.get("made", "")).split(":")[0].endswith(".py")
      and not str(box.point.get("made", "")).startswith("design.py") and box.point.get("page") is None, box.point)
box.leave(); app.processEvents()

n = sum(checks)
print(f"QT POINTAT 41040 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if n == len(checks) else 1)
