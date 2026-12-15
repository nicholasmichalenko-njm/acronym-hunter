"""GR1 offscreen: Graphics Review walked as "GR1 done means (revised)" says (graphics direction page, "Graphics Review:
the design as tried"). Two efforts made and switched; three Kestrel pictures uploaded, one a see-through PNG on its
white backing; every tool used on the picture with the mouse; a mark moved by its edge with a tool on, and deleted by
its hover trash can; a text box styled; a thread with replies, a thumbs-up and a resolve by the Designer; a decision
that closes the picture for its maker only, and Undo Decision; v2 uploaded and v1 locked; a revert with markups kept;
the Decision List one row per person; a Review Pack exported for one effort and opened on another PC under another
name; the thread card over the picture when Comments is folded. Pictures are made here (fictional)."""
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
from PySide6.QtGui import QColor, QFont, QImage, QMouseEvent, QPainter  # noqa: E402
from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402
from skqt import grdialogs as D  # noqa: E402
from skqt import grwin  # noqa: E402
from skqt.grcanvas import TOOLS  # noqa: E402

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


app = QApplication([])
G.dark(app)
QMessageBox.information = staticmethod(lambda *a, **k: None)
ANSWERS = []                                       # what the next asks answer, in order
D.ask = lambda *a, **k: ANSWERS.pop(0)
D.tell = lambda *a, **k: None
TEXTS = []
D.ask_text = lambda *a, **k: TEXTS.pop(0)


def kestrel_picture(name, title, color, clear=False):
    img = QImage(800, 500, QImage.Format_ARGB32)
    img.fill(QColor(0, 0, 0, 0) if clear else QColor("#F8FAFC"))
    p = QPainter(img); p.fillRect(40, 40, 720, 80, QColor(color)); p.setPen(QColor("#0F172A"))
    p.setFont(QFont("Sans", 28)); p.drawText(60, 95, title); p.drawRect(100, 200, 260, 180); p.end()
    path = os.path.join(tmp, name); img.save(path)
    return path


PICS = [kestrel_picture("Kestrel_Figure_1_Flight_Path.png", "Kestrel Flight Path", "#2563EB", clear=True),
        kestrel_picture("Kestrel_Figure_2_Ground_Station.jpg", "Kestrel Ground Station", "#16A34A"),
        kestrel_picture("Kestrel_Figure_3_Schedule.png", "Kestrel Schedule", "#EA580C")]
V2 = kestrel_picture("Kestrel_Figure_1_Flight_Path_v2.png", "Kestrel Flight Path (larger)", "#1D4ED8")


def mouse(view, kind, pt, button, buttons):
    vp = view.viewport()
    local = QPointF(view.mapFromScene(QPointF(*pt)))
    QApplication.sendEvent(vp, QMouseEvent(kind, local, QPointF(vp.mapToGlobal(local.toPoint())), button, buttons,
                                           Qt.NoModifier))


def drag(view, a, b):
    mouse(view, QEvent.MouseButtonPress, a, Qt.LeftButton, Qt.LeftButton)
    mouse(view, QEvent.MouseMove, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), Qt.NoButton, Qt.LeftButton)
    mouse(view, QEvent.MouseMove, b, Qt.NoButton, Qt.LeftButton)
    mouse(view, QEvent.MouseButtonRelease, b, Qt.LeftButton, Qt.NoButton)
    app.processEvents()


def marks(w):
    return w.version()["marks"]


# ------------------------------------------------------------------ the author, effort one
store = grstore.Store()
store.set_me("Avery Kestrel")
w = grwin.ReviewWindow(store, "9.9.9"); w.resize(1440, 900); w.show(); app.processEvents()
check("the window is Graphics Review", w.windowTitle().startswith("Graphics Review"), w.windowTitle())
TEXTS[:] = ["Kestrel Flight Test"]
w.rename_effort()
TEXTS[:] = ["Kestrel Ground Segment"]
w.new_effort()
check("two efforts, the new one open", len(store.efforts()) == 2 and w.st["effort"]["name"] == "Kestrel Ground Segment")
first = next(e["id"] for e in store.efforts() if e["name"] == "Kestrel Flight Test")
w.open_effort(first)
check("switching efforts opens the other effort's own review", w.st["effort"]["name"] == "Kestrel Flight Test"
      and store.current() == first)
w.upload(PICS)
check("three pictures uploaded into this effort's folder", len(w.st["pics"]) == 3 and all(
    os.path.isfile(store.picture_path(w.eid, p["versions"][0]["file"])) for p in w.st["pics"]))
check("the Files panel shows a numbered card per file", len(w.files.card_of) == 3)
w.pick_picture(w.st["pics"][0]["id"])
check("a white backing the size of the see-through picture sits behind it", w.canvas.backing is not None
      and w.canvas.backing.rect() == w.canvas.pixmap_item.boundingRect()
      and w.canvas.backing.brush().color() == QColor("#FFFFFF"))
spots = {"box": ((40, 40), (200, 140)), "circle": ((420, 200), (560, 300)), "arrow": ((300, 420), (420, 330)),
         "highlight": ((60, 400), (260, 430)), "text": ((500, 360), (720, 410)), "pin": ((600, 150), (600, 150)),
         "strike": ((100, 300), (300, 302)), "replace": ((450, 60), (650, 100)),
         "scribble": ((640, 440), (760, 480))}
for t in TOOLS[1:]:
    w.set_tool(t)
    drag(w.canvas, *spots[t])
kinds = [m["kind"] for m in marks(w)]
check("every tool drew its mark with the mouse", sorted(kinds) == sorted(TOOLS[1:]), kinds)
check("a Pin is a point", next(m for m in marks(w) if m["kind"] == "pin")["geom"] == [600, 150])
check("each mark has its own thread in Comments", len(w.comments.cards) == 9)
box = next(m for m in marks(w) if m["kind"] == "box")
w.set_tool("circle")                                # moving works by the edge with any tool on
drag(w.canvas, (40, 90), (60, 110))
box = M.mark(w.st, w.pid, w.n, box["id"])
check("a press on a mark's edge moves it even with a tool on", box["geom"][:2] == [60, 60] and len(marks(w)) == 9,
      box["geom"])
hl = next(m for m in marks(w) if m["kind"] == "highlight")
it = w.canvas.items[hl["id"]]
it.hover = True
t = it.trash_rect().center()
mouse(w.canvas, QEvent.MouseButtonPress, (t.x(), t.y()), Qt.LeftButton, Qt.LeftButton)
mouse(w.canvas, QEvent.MouseButtonRelease, (t.x(), t.y()), Qt.LeftButton, Qt.NoButton)
app.processEvents()
check("the hover trash can deletes your own mark", not any(m["id"] == hl["id"] for m in marks(w)))
w.undo()
check("Ctrl+Z brings it back", any(m["id"] == hl["id"] for m in marks(w)))
text = next(m for m in marks(w) if m["kind"] == "text")
w.bus.words.emit(text["id"], "Move the legend up")
M.set_style(w.st, w.pid, w.n, text["id"], {"size": 22, "italic": True, "shadow": True, "color": "#c2255c"},
            "Avery Kestrel")
w.save(); w.refresh()
check("a text box takes its words and style", M.mark(w.st, w.pid, w.n, text["id"])["text"] == "Move the legend up"
      and M.mark(w.st, w.pid, w.n, text["id"])["style"]["italic"])
w.bus.post.emit(box["id"], "Use the 2026 logo here.")
check("a reply is posted to the mark's thread", M.mark(w.st, w.pid, w.n, box["id"])["comments"][0]["text"]
      == "Use the 2026 logo here.")
check("an Author has no Resolve", not w.comments.cards[box["id"]].thread_menu
      or "Resolve" not in [a.text() for a in w.comments.cards[box["id"]].thread_menu.menu().actions()])

# ------------------------------------------------------------------ the designer joins
w.switch_person("Jordan Pike")
M.set_role(w.st, "Jordan Pike", "Designer", store.roles()); w.save(); w.refresh()
check("Reviewing as shows the role above the name", w.person_btn.text() == "Designer\nJordan Pike")
cid = M.mark(w.st, w.pid, w.n, box["id"])["comments"][0]["id"]
w.bus.ack.emit(box["id"], cid)
w.bus.post.emit(box["id"], "New logo is in v2.")
w.bus.resolve.emit(box["id"])
m = M.mark(w.st, w.pid, w.n, box["id"])
check("the designer's thumbs-up, reply and resolve", m["comments"][0]["acks"] == ["Jordan Pike"]
      and len(m["comments"]) == 2 and M.is_resolved(m))
check("the author's mark is not the designer's to move", not w.canvas.items[box["id"]].mark["mine"])

# ------------------------------------------------------------------ decisions per person
w.switch_person("Avery Kestrel")
w.decide(M.WITH_CHANGES)
check("a decision closes the picture for its maker", not M.live(w.st, w.pid, w.n, "Avery Kestrel")
      and not w.tool_btns["box"].isEnabled() and w.lock_line.isVisible())
check("the decision shows on the file card", w.files.card_of[w.pid].tag.text() == M.WITH_CHANGES)
w.switch_person("Jordan Pike")
check("someone who has not decided can still mark up", w.tool_btns["box"].isEnabled())
w.switch_person("Avery Kestrel")
w.undo_decision(w.pid)
check("Undo Decision opens it again for its maker", M.live(w.st, w.pid, w.n, "Avery Kestrel"))
w.decide(M.NOT_APPROVED)
rows = M.decision_rows(w.st, w.pid, w.n)
check("the Decision List has one row per person, the latest decision", [(r["by"], r["d"]) for r in rows]
      == [("Avery Kestrel", M.NOT_APPROVED), ("Jordan Pike", M.NO_DECISION)], rows)

# ------------------------------------------------------------------ versions
w.switch_person("Jordan Pike")
pid = w.pid
w.upload_version(pid, V2)
check("v2 uploaded and shown", w.n == 2 and len(w.st["pics"][0]["versions"]) == 2)
check("the version badge becomes a dropdown once v2 exists", w.files.card_of[pid].badge.menu() is not None)
w.pick_version(pid, 1)
check("v1 is locked: faint marks, no tools, the lock line", M.locked(w.st, pid, 1) and not w.tool_btns["box"].isEnabled()
      and "v1 is locked" in w.lock_line.text() and w.canvas.items[box["id"]].opacity() < 0.5)
w.pick_version(pid, 2)
w.set_tool("box"); drag(w.canvas, (100, 100), (220, 180))
check("marks on v2", len(marks(w)) == 1)
ANSWERS[:] = ["Keep Markups"]
w.revert(pid)
check("a revert with markups kept moves v2's marks onto v1 and deletes v2", w.n == 1
      and len(w.st["pics"][0]["versions"]) == 1 and len(marks(w)) == 10)

# ------------------------------------------------------------------ Comments folded: the card over the picture
w.fold(w.right, True)
w.pick_mark(box["id"])
check("with Comments folded a mark's thread opens over the picture", w.floating.isVisible()
      and w.floating.card.mid == box["id"])
w.fold(w.right, False)

# ------------------------------------------------------------------ a Review Pack to another PC
out = os.path.join(tmp, "out"); os.makedirs(out)
packs = w.export_packs(out, [w.eid])
check("one Review Pack for the effort, named with effort, name and time", len(packs) == 1
      and os.path.basename(packs[0]).startswith("Kestrel Flight Test - Review Pack - Jordan Pike - "))
other = grstore.Store(os.path.join(tmp, "pc2")); other.set_me("Riley Quill")
w2 = grwin.ReviewWindow(other); w2.show(); app.processEvents()
eid = w2.open_pack(packs[0])
check("the pack opens on the other PC as the same effort, pictures and all", eid and
      w2.st["effort"]["name"] == "Kestrel Flight Test" and len(w2.st["pics"]) == 3
      and all(os.path.isfile(other.picture_path(eid, v["file"])) for p in w2.st["pics"] for v in p["versions"]))
check("the other side sees the decision and the threads", M.newest(w2.st["pics"][0])["decisions"].get("Avery Kestrel")
      == M.NOT_APPROVED and any(m["comments"] for m in M.newest(w2.st["pics"][0])["marks"]))
check("the other reviewer, who has not decided, can still mark up", w2.tool_btns["box"].isEnabled())
w2.close(); w.close()

n = sum(checks)
print(f"QT GRAPHICSREVIEW {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
