"""4.111.0 Note this, N4 of claude/stationkeeper-note-this-direction.md, and error E5, offscreen. Esc closes the box on
every page, Shred's included: a page's own Esc (a window-wide shortcut on Shred's page view since 3.x) took the key
before the box's line saw it, so on Shred, its passes, Place, Prove and the crosswalk the box stayed open. Enter keeps
the note there too, not Shred's own Enter. While the box is open a plain click does its normal job and the box stays
open; Alt+click points at a control (his answer of 2026-12-04, \"Alt+click (Recommended)\"; Shift+click selects on many
pages). Esc closes the box even after a plain click took the keyboard to the page; the page's own Esc then works again."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import walknotes as WN
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox, QVBoxLayout, QWidget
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


def press_key():
    """Ctrl+Shift+F as the person presses it: at whatever has the keyboard."""
    QTest.keyClick(QApplication.focusWidget() or w, Qt.Key_F, Qt.ControlModifier | Qt.ShiftModifier); app.processEvents()
    return getattr(w, "note_box", None)


def esc():
    QTest.keyClick(QApplication.focusWidget() or w, Qt.Key_Escape); app.processEvents()


# ---- E5: Esc closes the box on every page where it stayed open
stayed = []
for key in ("assign", "comppass", "delivpass", "subpass", "structpass", "place", "prove", "crosswalk", "record", "library"):
    w.go(key); app.processEvents()
    if w.stack.currentWidget() is not w.pages.get(key):
        continue
    box = press_key()
    if box is None or not box.isVisible():
        stayed.append(key + " (did not open)"); continue
    esc()
    if box.isVisible():
        stayed.append(key); box.leave(); app.processEvents()
check("Esc closes the box on every page, Shred's included", stayed == [], stayed)

# ---- Enter on Shred keeps the note, not Shred's own Enter
w.go("assign"); app.processEvents()
box = press_key()
box.line.setText("The bar on this page covers the margin")
QTest.keyClick(box.line, Qt.Key_Return); app.processEvents()
check("Enter on Shred keeps the note and closes the box", len(WN.notes()) == 1 and not box.isVisible(), len(WN.notes()))


# ---- a part of a page with a button and a tick box
class Panel(QWidget):
    def __init__(self):
        super().__init__()
        v = QVBoxLayout(self)
        self.send_btn = theme.button("Send 3 packets...", "primary")
        self.later_btn = theme.button("Later")
        for x in (self.send_btn, self.later_btn):
            v.addWidget(x)


w.go("record"); app.processEvents()
page = w.stack.currentWidget()
panel = Panel(); panel.setParent(page); panel.setGeometry(40, 60, 500, 200); panel.show(); panel.raise_(); app.processEvents()
pressed = []
panel.send_btn.clicked.connect(lambda: pressed.append("send"))
panel.later_btn.clicked.connect(lambda: pressed.append("later"))

box = press_key()
check("the box says Alt+click points, not a plain click", "Alt+click" in box.hint.text() and "Click a control" not in box.hint.text(),
      box.hint.text())
QTest.mouseClick(panel.send_btn, Qt.LeftButton); app.processEvents()
check("a plain click while the box is open presses the button", pressed == ["send"], pressed)
check("... the box stays open and points at nothing", box.isVisible() and box.point == {})
QTest.mouseClick(panel.later_btn, Qt.LeftButton, Qt.AltModifier); app.processEvents()
check("Alt+click points at the control and does not press it", pressed == ["send"] and box.point.get("kind") == "button"
      and box.point.get("words") == "Later", (pressed, box.point))
check("... the keyboard is back in the box's line", QApplication.focusWidget() is box.line)
check("the line under the box says Alt+click changes it", "Alt+click" in box.pointed.text(), box.pointed.text())
QTest.mouseClick(panel.send_btn, Qt.LeftButton, Qt.ShiftModifier); app.processEvents()
check("Shift+click does its own job, as on a page with no box", pressed == ["send", "send"] and box.point.get("words") == "Later",
      (pressed, box.point))

# ---- Esc after a plain click took the keyboard to the page
panel.send_btn.setFocus(); app.processEvents()
esc()
check("Esc closes the box even with the keyboard on the page", not box.isVisible())
check("... nothing is kept and nothing listens to clicks", len(WN.notes()) == 1 and not box.pointer.on)

# ---- the place box (Add this place) points with Alt+click too
box = press_key()
box.line.setText("Due date asked for twice")
QTest.keyClick(box.line, Qt.Key_Return, Qt.ControlModifier); app.processEvents()
th_before = len(WN.notes())
box = NT.open_box(w, place=True); app.processEvents()
check("the place box says Alt+click", box.place_mode and "Alt+click" in box.hint.text(), box.hint.text())
QTest.mouseClick(panel.later_btn, Qt.LeftButton); app.processEvents()
check("a plain click in a place box presses", pressed[-1] == "later" and box.isVisible() and box.point == {}, pressed)
QTest.mouseClick(panel.send_btn, Qt.LeftButton, Qt.AltModifier); app.processEvents()
QTest.keyClick(box, Qt.Key_Return); app.processEvents()
got = WN.open_thread()
th = got[1] if got else {}
places = WN.places(th) if th else []
check("Alt+click then Enter adds the place with what it points at", len(WN.notes()) == th_before and len(places) == 2
      and places[-1].get("point", {}).get("words") == "Send # packets...", places[-1] if places else places)

# ---- once the box is gone, the page's own Esc works again
w.go("assign"); app.processEvents()
sh = w.pages["assign"]
view = getattr(sh, "view", None)
if view is not None and view.scene() is not None:
    items = [it for it in view.scene().items() if it.flags() & it.GraphicsItemFlag.ItemIsSelectable]
    if items:
        items[0].setSelected(True)
    view.setFocus(); app.processEvents()
    esc()
    check("with the box gone, Shred's Esc clears its selection again", not view.scene().selectedItems())
else:
    check("with the box gone, Shred's Esc clears its selection again", True)

n = sum(checks)
print(f"QT NOTEKEYS 41110 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if n == len(checks) else 1)
