"""4.205.0 (WS1 and WS2, open item 175): the window fits the screen and remembers itself, pop-ups never bigger than the
screen, and Size of everything at the next start, in Stationkeeper and Graphics Review. His words 2026-12-16 10:46 MT:
"The app window doesn't scale well or allow for easy resizing. I need to be able to do this and or change the ui
scaling of the app as well"; card 10:51 MT, "Size of everything, at restart". The offscreen screen is not a real one,
so a pretend screen room is set (winfit.ROOM): 1280 x 680 is a 1920 x 1080 screen at Windows 150% less the taskbar."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ.pop("QT_SCALE_FACTOR", None)
tmp = tempfile.mkdtemp()
os.environ["SK_REVIEW_HOME"] = os.path.join(tmp, "review")
import app_gui as A  # noqa: E402
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import formats as F  # noqa: E402
from PySide6.QtCore import QRect, Qt  # noqa: E402
from PySide6.QtWidgets import QApplication, QDialog  # noqa: E402
from skqt import design as D  # noqa: E402
from skqt import winfit as W  # noqa: E402

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


# ---- WS2: the size, read before Qt starts
check("the sizes are 90, 100, 110, 125 and 150", W.SIZES == (90, 100, 110, 125, 150))
check("anything else is 100", [W.clean_size(x) for x in (None, "abc", 80, 200, "125", 125)] == [100, 100, 100, 100, 125, 125])
W.apply_size(125)
check("125% sets Qt's whole-app factor to 1.25", os.environ.get("QT_SCALE_FACTOR") == "1.25" and W.running_size() == 125)
W.apply_size(None)
check("100% writes a factor of 1, so a restarted app never keeps the old one", os.environ.get("QT_SCALE_FACTOR") == "1"
      and W.running_size() == 100)
check("Restart now starts the installed program alone", (lambda: (setattr(sys, "frozen", True), W.restart_argv(),
                                                               delattr(sys, "frozen"))[1])() == [sys.executable])
check("... or Python and the script it was started from", W.restart_argv()[0] == sys.executable and len(W.restart_argv()) == 2)

app = QApplication([]); D.apply(app)
W.install(app)

# ---- WS1: no screen to fit (the tests' offscreen screen): the old size, nothing moved
from PySide6.QtWidgets import QMainWindow  # noqa: E402
m = QMainWindow()
check("no real screen: the window keeps its default size", W.place(m, None, (1600, 1000)) == "fixed"
      and (m.width(), m.height()) == (1600, 1000))

W.ROOM = QRect(0, 0, 1280, 680)
r, mx = W.first_rect(W.ROOM, 1600, 1000)
check("first start on a small screen: fits the room with a margin, and opens maximized",
      W.ROOM.contains(r) and r.width() == 1280 - 2 * W.MARGIN and r.height() == 680 - 2 * W.MARGIN and mx, (r, mx))
r, mx = W.first_rect(QRect(0, 0, 2560, 1400), 1600, 1000)
check("first start on a big screen: the default size, centred, not maximized",
      (r.width(), r.height(), r.x(), r.y(), mx) == (1600, 1000, 480, 200, False), (r, mx))

m = QMainWindow(); m.setMinimumSize(1400, 900)
check("first start: placed to fit", W.place(m, None, (1600, 1000)) == "fit")
check("... inside the room, its least size lowered to fit", m.width() <= 1280 and m.height() <= 680 and m.minimumWidth() <= 1280
      and bool(m.windowState() & Qt.WindowMaximized), (m.size(), m.minimumSize()))

saved = {"x": 100, "y": 50, "w": 900, "h": 600, "max": False}
m = QMainWindow()
check("then: the size and place it was closed at", W.place(m, saved) == "saved" and (m.x(), m.y(), m.width(), m.height())
      == (100, 50, 900, 600) and not m.isMaximized(), m.geometry())
m.show(); app.processEvents()
got = W.capture(m)
check("closing keeps its size and place", (got["w"], got["h"], got["max"]) == (900, 600, False), got)
m.showMaximized(); app.processEvents()
check("... and that it was maximized", W.capture(m)["max"] is True)
m.close()

m = QMainWindow(); W.place(m, dict(saved, max=True))
check("maximized when it was closed maximized", bool(m.windowState() & Qt.WindowMaximized))

m = QMainWindow(); W.place(m, {"x": 2400, "y": 300, "w": 900, "h": 600, "max": False})
check("a place on a monitor no longer there: moved onto the screen", W.ROOM.contains(m.geometry()), m.geometry())
m = QMainWindow(); W.place(m, {"x": -200, "y": 100, "w": 1600, "h": 1000, "max": False})
check("a place bigger than the screen (a smaller screen now): shrunk and moved inside", W.ROOM.contains(m.geometry())
      and (m.width(), m.height()) == (1280, 680), m.geometry())
W.ROOM = None
rs = [QRect(0, 0, 1280, 680), QRect(1280, 0, 1920, 1040)]
r = W.saved_place({"x": 1500, "y": 100, "w": 1600, "h": 900}, rs)
check("two screens: kept on the second screen it was on", rs[1].contains(r) and r.x() == 1500, r)
check("a saved place that is not a place is ignored", W.saved_place({"x": "a"}, rs) is None and W.saved_place(None, rs) is None
      and W.saved_place({"x": 1, "y": 1, "w": 10, "h": 10}, rs) is None)
W.ROOM = QRect(0, 0, 1280, 680)

# ---- WS1: pop-ups never bigger than the screen, never partly off it
d = QDialog(); d.resize(1440, 900); d.show(); app.processEvents()
d.activateWindow(); app.processEvents()
if not d.property("skFitted"):                       # no focus on this platform: what the focus would do
    W._Guard(app).focus(None) if QApplication.activeWindow() is d else W.fit_popup(d)
check("a pop-up opened at 1440 x 900 fits the room", W.ROOM.contains(d.frameGeometry()), d.frameGeometry())
d.close()
d = QDialog(); d.setFixedSize(1500, 1000); d.show(); app.processEvents(); W.fit_popup(d)
check("a window whose size cannot change keeps its size only when it fits", W.ROOM.contains(d.frameGeometry())
      and d.width() <= 1280 and d.height() <= 680, d.geometry())
d.close()
d = QDialog(); d.setFixedSize(500, 300); d.show(); d.move(1100, 600); app.processEvents(); W.fit_popup(d)
check("a small pop-up partly off the screen is moved on, its size kept", W.ROOM.contains(d.frameGeometry())
      and (d.width(), d.height()) == (500, 300), d.geometry())
d.close()
d = QDialog(); d.resize(400, 300); d.show(); d.move(100, 100); app.processEvents(); W.fit_popup(d)
d.move(1200, 600); app.processEvents()
check("fitted once: a pop-up the person moves is left where they put it", not W.fit_popup(d) and d.x() == 1200)
d.close()

# ---- Stationkeeper: Settings > Appearance > Size, and the window kept on close
from skqt.mainwin import MainWindow  # noqa: E402
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
w = MainWindow(app, cfg, A.APP_VERSION)
check("the main window opened as before when nothing is kept", W.place(w, A.load_settings().get("window")) == "fit")
w.show(); app.processEvents()
w.go("settings"); app.processEvents()
sp = w.settings_page
check("Settings > Appearance has one Size line: 90% to 150%, 100% to start",
      [sp.size.itemText(i) for i in range(sp.size.count())] == ["90%", "100%", "110%", "125%", "150%"]
      and sp.size.currentData() == 100 and not sp.size_restart.isVisibleTo(sp.look_card))
check("... saying what it does", "on top of the Windows display scale" in sp.size_note.text(), sp.size_note.text())
sp.size.setCurrentIndex(sp.size.findData(125)); app.processEvents()
check("125% picked: kept on this PC", A.load_settings().get("ui_size") == 125)
check("... applies at the next start, with Restart now", sp.size_restart.isVisibleTo(sp.look_card)
      and "125% when it starts again" in sp.size_note.text(), sp.size_note.text())
sp.size.setCurrentIndex(sp.size.findData(100)); app.processEvents()
check("back to the size it runs at: no restart offered", not sp.size_restart.isVisibleTo(sp.look_card))
sp.size.setCurrentIndex(sp.size.findData(110)); app.processEvents()
w.move(40, 30); w.resize(1000, 600); app.processEvents()
from skqt import appearance as AP  # noqa: E402
check("Restart now closes the window as closing does, then the app starts again", AP.restart(sp) and W.RESTART["asked"]
      and not w.isVisible() and W.RESTART["argv"] == W.restart_argv())
kept = A.load_settings().get("window") or {}
check("closing kept the window's size and place", (kept.get("w"), kept.get("h"), kept.get("max")) == (1000, 600, False), kept)
check("never started again under the tests", W.start_again() is None)
W.RESTART.update(asked=False, argv=None)
w2 = MainWindow(app, cfg, A.APP_VERSION)
check("the next start opens it as it was closed", W.place(w2, A.load_settings().get("window")) == "saved"
      and (w2.width(), w2.height()) == (1000, 600))
w2.close()

# ---- Graphics Review: View > Size and its own small file
import grstore  # noqa: E402
from skqt import grdialogs as GD  # noqa: E402
from skqt import grsize  # noqa: E402
from skqt.grwin import ReviewWindow  # noqa: E402
store = grstore.Store(); store.set_me("Pat Reviewer")
rw = ReviewWindow(store, "4.205.0")
check("Graphics Review: placed to fit the screen", W.place(rw, W.review_read(store.home)["window"], (1440, 900)) == "fit"
      and W.ROOM.contains(rw.geometry()))
rw.show(); app.processEvents()
view = next(a.menu() for a in rw.menuBar().actions() if a.text() == "View")
size_menu = next((a.menu() for a in view.actions() if a.text() == "Size"), None)
check("View has Size with the same five choices, 100% ticked",
      size_menu is not None and [a.text() for a in size_menu.actions()] == ["90%", "100%", "110%", "125%", "150%"]
      and rw.size_actions[100].isChecked())
asked = []
GD.ask = lambda parent, title, text, buttons, danger=None: (asked.append((text, buttons)), "Later")[1]
rw.size_actions[150].trigger(); app.processEvents()
check("150% picked: kept in its own file, applies at the next start", W.review_read(store.home)["size"] == 150
      and asked and "150% when it starts again" in asked[0][0] and asked[0][1] == ["Restart now", "Later"], asked)
check("... its settings file keeps its format", json.load(open(os.path.join(store.home, "settings.json")))["format"]
      == F.number("review settings") == grstore.SETTINGS_FORMAT)
check("the window file has its number in formats.py", json.load(open(W.review_path(store.home)))["format"]
      == F.number("review window") == W.REVIEW_FORMAT)
GD.ask = lambda *a, **k: "Restart now"
rw.move(60, 40); rw.resize(1100, 640); app.processEvents()
check("Restart now: the review closes and starts again", grsize.choose(rw, 90) == "restart" and W.RESTART["asked"]
      and not rw.isVisible())
W.RESTART.update(asked=False, argv=None)
got = W.review_read(store.home)
check("closing kept Graphics Review's window", (got["window"] or {}).get("w") == 1100 and got["size"] == 90, got)
open(W.review_path(store.home), "w").write("not json")
check("an unreadable window file: 100% and the first start's fit", W.review_read(store.home) == {"format": 1, "size": 100,
                                                                                            "window": None})

n = sum(checks)
print(f"QT WINFIT42050 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
