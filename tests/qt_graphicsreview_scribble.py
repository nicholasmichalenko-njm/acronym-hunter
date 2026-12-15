"""Graphics Review's Scribble (pen) tool, offscreen: a freehand line drawn with the mouse keeps every point it passed,
shows as a smooth line in the drawer's color with its number, gets its own thread, moves by a press on the line, is
deleted by its trash can and comes back with Ctrl+Z; a short dab draws nothing; another reviewer cannot move it; it
travels in a Review Pack and shows on the other PC as drawn. Kestrel pictures are made here (fictional)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
tmp = tempfile.mkdtemp()
os.environ["SK_REVIEW_HOME"] = os.path.join(tmp, "home")
import graphicsreview_main as G  # noqa: E402  (the network guard first, as the program does)
import grmodel as M  # noqa: E402
import grstore  # noqa: E402
from PySide6.QtCore import QEvent, QPointF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QImage, QMouseEvent, QPainter  # noqa: E402
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox  # noqa: E402
from skqt import grdialogs as D  # noqa: E402
from skqt import grwin  # noqa: E402
from skqt.grcanvas import SCRIBBLE_MAX, TOOL_NAMES, TOOLS, thinned  # noqa: E402

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


app = QApplication([])
G.dark(app)
QMessageBox.information = staticmethod(lambda *a, **k: None)
D.ask = lambda *a, **k: True
D.tell = lambda *a, **k: None


def picture(name):
    img = QImage(800, 500, QImage.Format_RGB32); img.fill(QColor("#F8FAFC"))
    p = QPainter(img); p.fillRect(40, 40, 720, 80, QColor("#2563EB")); p.end()
    path = os.path.join(tmp, name); img.save(path)
    return path


def mouse(view, kind, pt, button, buttons):
    vp = view.viewport()
    local = QPointF(view.mapFromScene(QPointF(*pt)))
    QApplication.sendEvent(vp, QMouseEvent(kind, local, QPointF(vp.mapToGlobal(local.toPoint())), button, buttons,
                                           Qt.NoModifier))


def stroke(view, pts):
    mouse(view, QEvent.MouseButtonPress, pts[0], Qt.LeftButton, Qt.LeftButton)
    for p in pts[1:]:
        mouse(view, QEvent.MouseMove, p, Qt.NoButton, Qt.LeftButton)
    mouse(view, QEvent.MouseButtonRelease, pts[-1], Qt.LeftButton, Qt.NoButton)
    app.processEvents()


def marks(w):
    return w.version()["marks"]


check("Scribble is a tool, after Replace text", TOOLS[-1] == "scribble" and TOOL_NAMES["scribble"] == "Scribble")
long = [v for i in range(10001) for v in (i, i % 7)]
short = thinned(long)
check("a very long Scribble is thinned to the most a mark keeps, its ends kept", len(short) // 2 <= SCRIBBLE_MAX
      == M.SCRIBBLE_MAX and short[:2] == [0, 0] and short[-2:] == long[-2:] and thinned(long[:40]) == long[:40])
store = grstore.Store()
store.set_me("Avery Kestrel")
w = grwin.ReviewWindow(store, "9.9.9"); w.resize(1440, 900); w.show(); app.processEvents()
w.upload([picture("Kestrel_Figure_1_Flight_Path.png")])
w.pick_picture(w.st["pics"][0]["id"])
check("the Scribble button is in the tool bar", "scribble" in w.tool_btns and w.tool_btns["scribble"].isEnabled()
      and w.tool_btns["scribble"].accessibleName() == "Scribble")
w.set_tool("scribble")
wave = [(200 + i * 10, 250 + (20 if i % 2 else -20)) for i in range(20)]
stroke(w.canvas, wave)
sc = [m for m in marks(w) if m["kind"] == "scribble"]
check("a freehand drag draws one Scribble", len(sc) == 1, marks(w))
g = sc[0]["geom"] if sc else []
check("it keeps the points it passed, start to end", len(g) >= 20 and g[:2] == [200, 230] and g[-2:] == [390, 270], g)
check("it has a number and its own thread", sc and sc[0]["no"] == 1 and len(w.comments.cards) == 1)
it = w.canvas.items[sc[0]["id"]]
check("it is drawn as one smooth line through its points", it.path().elementCount() >= 10
      and it.rect().contains(QPointF(300, 250)))
check("a press on the line finds it; a press off the line does not",
      it.shape().contains(QPointF(200, 230)) and not it.shape().contains(QPointF(300, 400)))
stroke(w.canvas, [(500, 400), (501, 401)])
check("a short dab draws nothing", len(marks(w)) == 1)
w.set_tool("box")                                   # moving works by a press on the line with any tool on
stroke(w.canvas, [(200, 230), (210, 230), (230, 240)])
moved = M.mark(w.st, w.pid, w.n, sc[0]["id"])["geom"]
check("a press on the line moves the whole Scribble", moved[:2] == [230, 240] and moved[-2:] == [420, 280]
      and len(marks(w)) == 1, moved)
w.set_tool("select")
it = w.canvas.items[sc[0]["id"]]
it.hover = True
t = it.trash_rect().center()
mouse(w.canvas, QEvent.MouseButtonPress, (t.x(), t.y()), Qt.LeftButton, Qt.LeftButton)
mouse(w.canvas, QEvent.MouseButtonRelease, (t.x(), t.y()), Qt.LeftButton, Qt.NoButton)
app.processEvents()
check("the trash can deletes your Scribble", not marks(w))
w.undo()
check("Ctrl+Z brings it back, points and all", marks(w) and marks(w)[0]["geom"] == moved)
card = next(iter(w.comments.cards.values()), None) if isinstance(w.comments.cards, dict) else (w.comments.cards or [None])[0]
check("its thread says Scribble", card is not None and any("Scribble" in lb.text() for lb in card.findChildren(QLabel)))
packs = [store.export_pack(w.eid, "Avery Kestrel", os.path.join(tmp, "a.skrpack"))]
other = grstore.Store(os.path.join(tmp, "pc2")); other.set_me("Jordan Pike")
w2 = grwin.ReviewWindow(other); w2.show(); app.processEvents()
eid = w2.open_pack(packs[0])
w2.pick_picture(w2.st["pics"][0]["id"])
got = [m for m in M.newest(w2.st["pics"][0])["marks"] if m["kind"] == "scribble"]
check("the Scribble travels in a Review Pack as drawn", got and got[0]["geom"] == moved)
item = w2.canvas.items.get(got[0]["id"]) if got else None
check("the other PC draws it, and its line is not theirs to move", item is not None and not item.mark.get("mine"))
w2.set_tool("select")
stroke(w2.canvas, [(230, 240), (260, 260)])
check("another reviewer's drag on it moves nothing", M.newest(w2.st["pics"][0])["marks"][0]["geom"] == moved)
w2.close(); w.close()

n = sum(checks)
print(f"QT GRAPHICSREVIEW SCRIBBLE {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
