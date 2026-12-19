"""4.241.0 (LF2, the look and feel direction, his card L3 2026-12-18 20:15 MT "Small, on everything you can click"): the
menu marker slides to the item picked; a "+ " button's plus turns a quarter on hover while its words still read "+ ...";
a card or number that opens something lifts on hover (a number shows its arrow); buttons press in; rows answer the
pointer; tooltips wait half a second. All of it is off with Windows' animation effects off (SK_MOTION=0 here)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtCore import QEvent, QPointF
from PySide6.QtGui import QEnterEvent
from PySide6.QtWidgets import QAbstractButton, QApplication, QStyle
from skqt import design as D, motion as MO

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def wait(app, s=0.45):
    end = time.monotonic() + s
    while time.monotonic() < end:
        app.processEvents(); time.sleep(0.01)


def enter(w):
    QApplication.sendEvent(w, QEnterEvent(QPointF(5, 5), QPointF(5, 5), QPointF(5, 5)))


def leave(w):
    QApplication.sendEvent(w, QEvent(QEvent.Leave))


os.environ["SK_MOTION"] = "0"
check("Windows' animation effects off: no motion, every change at once", not MO.enabled() and MO.ms(MO.SLOW) == 0)
os.environ["SK_MOTION"] = "1"
check("animation effects on: 83 to 250 ms", MO.enabled() and (MO.FAST, MO.MID, MO.SLOW) == (83, 167, 250) and MO.ms(MO.SLOW) == 250)

app = QApplication([])
os.environ["SK_THEME"] = "dark"
D.apply(app)
check("tooltips wait half a second", app.style().styleHint(QStyle.SH_ToolTip_WakeUpDelay) == 500)

b = D.button("+ Volume", None, lambda: None)
b.show(); app.processEvents()
check("a + button: its words still read + Volume; the plus is drawn as an icon", b.text() == "+ Volume"
      and QAbstractButton.text(b) == "Volume" and not b.icon().isNull() and b.accessibleName() == "+ Volume")
turn = b.findChild(MO.PlusTurn)
enter(b); wait(app)
check("... on hover the plus turns a quarter", turn is not None and abs(turn.t - 1.0) < 0.01, getattr(turn, "t", None))
leave(b); wait(app)
check("... and turns back when the pointer leaves", abs(turn.t) < 0.01, turn.t)
b.setText("+ Volume (2)")
check("... a new text keeps one plus", b.text() == "+ Volume (2)" and QAbstractButton.text(b) == "Volume (2)")
plain = D.button("Open", "primary")
check("a button without a plus is left as it is", plain.text() == "Open" and plain.icon().isNull())

hits = []
tile = D.Tile("12", "Requirements", "req", on_click=lambda: hits.append(1)); tile.resize(200, 90); tile.show(); app.processEvents()
enter(tile); wait(app)
check("a number that opens something lifts and shows its arrow", tile.graphicsEffect() is not None
      and tile.caption.text().endswith("\u2192"), tile.caption.text())
leave(tile); wait(app)
check("... and settles when the pointer leaves (no effect left to draw)", tile.graphicsEffect() is None
      and tile.caption.text() == "Requirements", tile.caption.text())
quiet = D.Tile("3", "Notes"); quiet.show(); app.processEvents(); enter(quiet); wait(app)
check("a number that opens nothing does not lift", quiet.graphicsEffect() is None and quiet.caption.text() == "Notes")

s = D.qss(D.DARK)
check("buttons press in (the words move down a step)", "QPushButton:pressed {" in s and "padding: 6px 12px 4px 12px" in s)
check("rows answer the pointer", "QTreeView::item:hover:!selected" in s and "QTableView::item:hover:!selected" in s)
rail = s.split("QPushButton#rail:checked {")[1].split("}")[0]
check("the menu's picked item has no fixed edge of its own (the marker slides there)", "border-left" not in rail, rail)

from skqt.mainwin import MainWindow
w = MainWindow(app, os.path.join(tmp, "config"), A.APP_VERSION); w.resize(1400, 900); w.show(); app.processEvents()
m = w.rail_marker
w.rail_go("home"); wait(app)
check("the marker sits on the item picked", m.isVisible() and m.geometry() == m.target(w.step_btns["home"]),
      (m.geometry(), m.target(w.step_btns["home"])))
w.rail_go("settings"); app.processEvents()
moving = m.anim.state() == m.anim.State.Running
wait(app)
check("... and slides to the next one picked", moving and m.geometry() == m.target(w.step_btns["settings"]),
      (moving, m.geometry(), m.target(w.step_btns["settings"])))
os.environ["SK_MOTION"] = "0"
w.rail_go("home"); app.processEvents()
check("... at once with motion off", m.anim.state() != m.anim.State.Running and m.geometry() == m.target(w.step_btns["home"]))
os.environ["SK_MOTION"] = "1"
from skqt.navrail import ClickFrame
cf = ClickFrame("stepCard"); cf.resize(160, 100); cf.show(); app.processEvents(); enter(cf); wait(app)
check("a card that opens something lifts on hover", cf.graphicsEffect() is not None)
leave(cf); wait(app)
check("... and settles", cf.graphicsEffect() is None)
w.close()
n = sum(checks)
print(f"QT MOTION4241 PASS ({n}/{len(checks)})" if n == len(checks) else f"QT MOTION4241 FAIL ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
