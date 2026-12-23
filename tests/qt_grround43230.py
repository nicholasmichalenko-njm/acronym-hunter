"""4.323.0 (GV-1, open item 255; his words 2026-12-23 12:20 MT: "Proceed with all and in the most efficient way"):
Graphics Review, a round you can trust, in its windows. A designer and two authors pass Review Packs: v1's open comments
are checked on v2 (Fixed or Not Fixed), late feedback and a second v2 are told and kept, marks carry initials, v1 and v2
are compared (v1, Slide, What Changed), and three questions sit under the decision buttons."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
tmp = tempfile.mkdtemp()
os.environ["SK_REVIEW_HOME"] = os.path.join(tmp, "home")
import graphicsreview_main as G  # noqa: E402  (the network guard first, as the program does)
import grjoin as J, grmodel as M, grstore  # noqa: E402
from PySide6.QtCore import QEvent, QMimeData, QPointF, Qt, QUrl  # noqa: E402
from PySide6.QtGui import QColor, QDropEvent, QFont, QImage, QMouseEvent, QPainter  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QPushButton  # noqa: E402
from skqt import grcompare as GC, grdialogs as D, grwin  # noqa: E402

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


app = QApplication([]); G.dark(app)
S = os.path.join(ROOT, "test_samples", "review")
F1, F1B, F2, F3 = (os.path.join(S, f) for f in ("Kestrel_Figure_1_Flight_Path.png", "Kestrel_Figure_1_Flight_Path_v2.png",
                                                "Kestrel_Figure_2_Ground_Station.jpg", "Kestrel_Figure_3_Program_Schedule.png"))
JO, SA, AV, RI = "Jordan Pike", "Sam Ortiz", "Avery Kestrel", "Riley Quill"
asked, reply = [], ["Decide Anyway"]
D.ask = lambda _p, title, text, buttons, danger=None: asked.append((text, buttons)) or (reply[0] if reply[0] in buttons and reply[0] not in D.BACK else None)


def win(pc, me, edition="full", designer=False):
    s = grstore.Store(os.path.join(tmp, pc)); s.set_me(me)
    w = grwin.ReviewWindow(s, "", edition=edition, me=me, designer=designer); w.resize(1440, 900); w.show(); app.processEvents()
    if edition == "full" and designer:
        M.set_role(w.st, me, "Designer", s.roles()); w.save(); w.refresh()
    return w


def pack(w, tag):
    o = os.path.join(tmp, tag); os.makedirs(o)
    return w.export_packs(o, [w.eid])[0]


def note(w, kind, geom, text):
    w.drawn(kind, geom); mid = w.version()["marks"][-1]["id"]; w.bus.post.emit(mid, text)
    return mid


def words(card):
    return [b.text() for b in card.findChildren(QPushButton) if b.isVisibleTo(card)]


def button(card, text):
    return next(b for b in card.findChildren(QPushButton) if b.text() == text)


# ---------------------------------------------------------------- a round: two authors on v1, then v2
d = win("d", JO, designer=True); d.upload([F1]); pid = d.pid
p0 = pack(d, "p0")
a, b = win("a", AV, "author"), win("b", RI, "author")
a.open_pack(p0); b.open_pack(p0)
check("with one version there is nothing to compare and nothing carried", not a.compare.bar.isVisibleTo(a)
      and a.comments.old_head is None)
check("three questions sit under the decision buttons until you decide", a.questions.isVisibleTo(a)
      and "requirement" in a.questions.text() and "message" in a.questions.text() and "other graphics" in a.questions.text())
m1 = note(a, "box", [48, 648, 400, 44], "Endurance is 4.5 hours now.")
m2 = note(b, "circle", [975, 500, 205, 115], "Recovery is at the launch site.")
m3 = note(a, "pin", [300, 200], "Use the new logo.")
a.decide(M.NOT_APPROVED)
check("... and go once you have", not a.questions.isVisibleTo(a) and not asked)
d.open_pack(pack(a, "pa"))
check("opening a pack says what came in, by picture", d.news.isVisibleTo(d) and "2 marks" in d.news.said.text()
      and "1 decision" in d.news.said.text(), d.news.said.text())
d.open_pack(pack(b, "pb"))
labels = {m["id"]: J.label(d.st, m) for m in d.version()["marks"]}
check("two authors' first marks are told apart, on the picture and in Comments", (labels[m1], labels[m2]) == ("AK 1", "RQ 1")
      and d.canvas.items[m1].mark["label"] == "AK 1" and "RQ&nbsp;1" in d.comments.cards[m2].head.text(), labels)
check("... in their own colors", len({p["color"] for p in d.st["people"]}) == 3)
d.bus.resolve.emit(m3)
d.upload_version(pid, F1B); app.processEvents()
card = d.files.card_of[pid]
check("v2 keeps v1's open comments: the card counts them", card.open_tag is not None and card.open_tag.text() == "2 Open Comments")
check("... Comments shows them above the new ones, with what is left to check", d.comments.old_head.text()
      == "From earlier versions: 2 left to check" and {m1, m2} <= set(d.comments.cards) and m3 not in d.comments.cards)
check("... their marks are drawn faint on v2", d.canvas.items[m1].mark["faint"] and not d.canvas.items[m1].mark["editable"])
fold = next(x for x in d.comments.findChildren(QPushButton) if x.text().startswith("Resolved on v1"))
check("... a thread resolved on v1 is folded under its own line", "(1)" in fold.text())
fold.click(); app.processEvents()
check("... which opens to it, with Not Fixed to open it again", m3 in d.comments.cards and "Not Fixed" in words(d.comments.cards[m3]))

# ---------------------------------------------------------------- an author checks v2
p2 = pack(d, "p2")
a.open_pack(p2); app.processEvents()
check("an author opens on v2 and sees both, but answers only their own", a.n == 2 and "Fixed" in words(a.comments.cards[m1])
      and "Fixed" not in words(a.comments.cards[m2]))
reply[0] = "Go Back"
a.decide(M.APPROVED_AS_IS); app.processEvents()
check("deciding with comments not checked asks once; Go Back decides nothing", asked and "2 comments from earlier versions are not checked"
      in asked[-1][0] and asked[-1][1] == ["Decide Anyway", "Go Back"] and not M.my_decision(a.version(), AV)
      and not a.decide_btns[M.APPROVED_AS_IS].isChecked(), asked)
button(a.comments.cards[m1], "Not Fixed").click(); app.processEvents()
check("Not Fixed keeps it open and says who and where", J.open_in(M.picture(a.st, pid)) == 2
      and "Not fixed on v2" in a.comments.cards[m1].checked.text() and AV in a.comments.cards[m1].checked.text())
a.bus.post.emit(m1, "Still says 4.0."); app.processEvents()
check("a carried thread takes a reply on v2", "Still says 4.0." in [c["text"] for c in M.mark(a.st, pid, 1, m1)["comments"]])
button(a.comments.cards[m1], "Fixed").click(); app.processEvents()
check("... and the answer can be changed to Fixed", J.open_in(M.picture(a.st, pid)) == 1
      and a.comments.old_head.text() == "From earlier versions: 1 left to check")
a.undo(); check("... Undo takes the answer back", J.open_in(M.picture(a.st, pid)) == 2)
a.bus.fixed.emit(m1, True)
reply[0] = "Decide Anyway"; a.decide(M.WITH_CHANGES)
check("Decide Anyway decides", M.my_decision(a.version(), AV) == M.WITH_CHANGES)
a.comments.set_filter("open"); check("the Open filter holds carried threads too", m2 in a.comments.cards and m1 not in a.comments.cards)
a.comments.set_filter("all")
a.fold(a.right, True); a.pick_mark(m2)
check("a carried mark picked with Comments folded shows its thread over the picture", a.floating.isVisibleTo(a) and a.floating.card.mid == m2)
a.fold(a.right, False)

# ---------------------------------------------------------------- late feedback on v1
late = note(b, "pin", [800, 600], "Late: add the date."); b.decide(M.NOT_APPROVED)
d.open_pack(pack(b, "late")); app.processEvents()
check("late feedback on v1 is told and shows on v2", "1 late mark on v1" in d.news.said.text() and "1 late decision on v1" in d.news.said.text()
      and late in d.comments.cards and d.n == 2, d.news.said.text())
check("... the late decision is under that person's name, and not v2's", "On v1: " + M.NOT_APPROVED in d.files.decisions.was.get(RI, "")
      and M.strictest(d.version()) == M.NO_DECISION and d.files.card_of[pid].tag.text() == M.NO_DECISION, d.files.decisions.was)
two = [pack(a, "drop1"), pack(b, "drop2")]
k = win("k", SA, designer=True)
carry = QMimeData(); carry.setUrls([QUrl.fromLocalFile(x) for x in [p0] + two])
drop = QDropEvent(QPointF(5, 5), Qt.CopyAction, carry, Qt.LeftButton, Qt.NoModifier); k.dropEvent(drop); app.processEvents()
check("several packs dropped at once: what each brought in is told", "new, from " + JO in k.news.said.text() and "late" in k.news.toolTip() + k.news.said.text(),
      k.news.said.text())
o = win("o", JO, designer=True); o.eid = o.store.new_effort("Harrier"); o.open_effort(o.eid); o.upload([F3])
carry = QMimeData(); carry.setUrls([QUrl.fromLocalFile(x) for x in (p0, pack(o, "drop3"))])
k = win("k2", SA, designer=True)
k.dropEvent(QDropEvent(QPointF(5, 5), Qt.CopyAction, carry, Qt.LeftButton, Qt.NoModifier)); app.processEvents()
said = k.news.said.text().split("\n")[1:]
check("... and a pack of another effort's says which effort", len(said) == 2 and said[0].startswith("My effort, ")
      and not said[1].startswith("Harrier"), said)
d.news.close_btn.click(); check("the line about the pack can be closed", not d.news.isVisibleTo(d))

# ---------------------------------------------------------------- two designers upload apart
e = win("e", SA, designer=True); e.open_pack(p0); M.set_role(e.st, SA, "Designer", e.store.roles()); e.save()
e.pick_picture(pid); e.upload_version(pid, F2); sam = note(e, "box", [10, 10, 80, 80], "On my own v2")
d.open_pack(pack(e, "pe")); app.processEvents()
vs = M.picture(d.st, pid)["versions"]
check("two v2s are both kept, the later one as v3, and the person is told", [(v["n"], v["by"]) for v in vs] == [(1, JO), (2, JO), (3, SA)]
      and "v3 also from " + SA in d.news.said.text() and [m["id"] for m in vs[2]["marks"]] == [sam], d.news.said.text())
check("... both pictures are there", all(os.path.isfile(d.store.picture_path(d.eid, v["file"])) for v in vs))

# the same in one shared effort folder, both windows open (Stationkeeper)
sh = os.path.join(tmp, "shared")
grstore.Store(sh)
x = grwin.ReviewWindow(grstore.Store(sh), "", edition="app", me=JO, designer=True); x.show(); x.upload([F1]); q = x.pid
y = grwin.ReviewWindow(grstore.Store(sh), "", edition="app", me=SA, designer=True); y.show()
x.upload_version(q, F1B); jf = x.version()["file"]
y.upload_version(q, F2); sf = y.version()["file"]
st = grstore.Store(sh); st = st.load(st.current())
got = [(v["n"], v["by"], v["file"]) for v in st["pics"][0]["versions"]]
check("in a shared folder both v2s are kept, and the second person is told", got[1:] == [(2, JO, jf), (3, SA, sf)]
      and y.n == 3 and y.version()["file"] == sf and "Jordan Pike" in y.news.said.text(), (got, y.n, y.news.said.text()))
z = note(x, "pin", [5, 5], "Jordan's"); y.drawn("pin", [9, 9]); y.undo()
st = grstore.Store(sh); st = st.load(st.current())
check("Undo after another person's work came in takes back only your own", [m["id"] for v in st["pics"][0]["versions"] for m in v["marks"]] == [z])

# ---------------------------------------------------------------- compare
c = win("c", JO, designer=True); c.upload([F1]); c.upload_version(c.pid, F1B); app.processEvents()
cm = c.compare
check("with two versions a row above the picture compares them", cm.bar.isVisibleTo(c)
      and [k.text() for k in cm.btns.values()] == ["v2", "v1", "Slide", "What Changed"] and cm.mode == "cur")
own = note(c, "pin", [50, 50], "mine")
cm.btns["changed"].click(); app.processEvents()
check("What Changed outlines each changed area", len(cm.items) == 3 and all(i.scene() is c.canvas.scene() for i in cm.items)
      and c.canvas.editable, len(cm.items))
n_marks = len(c.version()["marks"])
c.drawn("box", [5, 5, 40, 40]); app.processEvents()
check("... the outlines stay while you mark up, and are never marks", len(cm.items) == 3 and len(c.version()["marks"]) == n_marks + 1
      and "changed" not in open(os.path.join(c.store.folder(c.eid), "review.json"), encoding="utf-8").read())
cm.btns["prev"].click(); app.processEvents()
check("v1 shows the version before, with no marks and nothing to draw on it", not c.canvas.editable and not c.canvas.items[own].isVisible()
      and c.n == 2 and not c.tool_btns["box"].isEnabled() and not c.lock_line.isVisibleTo(c))
cm.btns["slide"].click(); app.processEvents()
vp = c.canvas.viewport(); mid = QPointF(vp.width() / 2, vp.height() / 2)


def mouse(kind, at, btn=Qt.LeftButton):
    QApplication.sendEvent(vp, QMouseEvent(kind, at, vp.mapToGlobal(at), btn, btn, Qt.NoModifier))


was = cm.at
mouse(QEvent.MouseButtonPress, mid); mouse(QEvent.MouseMove, mid + QPointF(120, 0)); mouse(QEvent.MouseButtonRelease, mid + QPointF(120, 0))
check("Slide puts one over the other with a divider to drag", cm.at > was and cm.items and cm.items[0].isVisible(), (was, cm.at))
was = cm.at; QTest.keyClick(c.canvas, Qt.Key_Left)
check("... or to move with the arrow keys", cm.at < was)
c.bus.picked.emit(own); app.processEvents()
check("picking a comment comes back to the picture with its marks", cm.mode == "cur" and c.canvas.items[own].isVisible() and c.canvas.editable
      and c.tool_btns["box"].isEnabled())
cm.btns["changed"].click(); c.pick_version(c.pid, 1); app.processEvents()
check("on v1 there is nothing before it to compare", not cm.bar.isVisibleTo(c) and cm.mode == "cur" and cm.items == [])


# ---------------------------------------------------------------- what counts as changed
def img(path):
    return QImage(path)


def saved(im, name, q=-1):
    f = os.path.join(tmp, name); im.save(f, quality=q)
    return QImage(f)


v1, v2 = img(F1), img(F1B)
boxes, said = GC.changes(v1, v2)
check("the Kestrel pair: three changes", len(boxes) == 3 and not said, (boxes, said))
for n, f in (("Figure 1", F1), ("Figure 2", F2), ("Figure 3", F3)):
    check(n + ": a picture against its own JPEG copy shows no change", all(
        GC.changes(img(f), saved(img(f), "q%d.jpg" % q, q))[0] == [] for q in (95, 85, 75)))
    im = img(f)
    check(n + ": ... nor against a larger copy", GC.changes(im, im.scaled(im.width() * 3 // 2, im.height() * 3 // 2,
                                                                          Qt.IgnoreAspectRatio, Qt.SmoothTransformation))[0] == [])
boxes, said = GC.changes(v1, saved(v2, "v2.jpg", 80))
check("the pair saved as a PNG and a JPEG: the same three changes, and small ones may be missed", len(boxes) == 3 and "small" in said, (boxes, said))


def typed(word):
    im = QImage(v2); p = QPainter(im); f = QFont("DejaVu Sans"); f.setPixelSize(14); p.setFont(f); p.setPen(QColor("#333333"))
    p.fillRect(600, 400, 100, 20, Qt.white); p.drawText(600, 414, word); p.end()
    return im


b1, _ = GC.changes(typed("4.5 hours"), typed("4.6 hours"))
b2, _ = GC.changes(typed("4.5 hours"), saved(typed("4.6 hours"), "digit.jpg", 80))
check("one changed digit is outlined, across a JPEG too", len(b1) == 1 and len(b2) == 1 and b1[0][0] < 640 < b1[0][0] + b1[0][2] + 30, (b1, b2))
low = saved(v2, "low.jpg", 25)
check("too rough a JPEG says it cannot tell, and outlines nothing", GC.changes(v1, low)[0] == [] and "can't" in GC.changes(v1, low)[1], GC.changes(v1, low))
other = QImage(v1); other.invertPixels()
check("a different picture says most of it changed", GC.changes(v1, other) == ([], GC.MOST), GC.changes(v1, other))
check("a different shape says so", GC.changes(v1, v2.copy(0, 0, 1200, 500)) == ([], GC.SHAPE))
clear = QImage(1200, 750, QImage.Format_ARGB32); clear.fill(Qt.transparent)
white = QImage(1200, 750, QImage.Format_RGB32); white.fill(Qt.white)
check("a see-through picture compares as it shows, on white", GC.changes(clear, white) == ([], GC.NONE), GC.changes(clear, white))

n = sum(checks)
print(f"QT GRAPHICS REVIEW ROUND 4.323.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
