"""4.356.0 (errors E31 to E34): the Graphics Review round trip for someone who only reviews. A withdrawn decision stays
withdrawn when an older pack is opened; Undo Decision stays in reach after a long decision; words typed and not posted
are never dropped without asking; what came in says which decision, on which version. Fictional content."""
import json, os, sys, tempfile, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.update(QT_QPA_PLATFORM=os.environ.get("QT_QPA_PLATFORM", "offscreen"), AH_TEST="1")
tmp = tempfile.mkdtemp(); os.environ["SK_REVIEW_HOME"] = os.path.join(tmp, "home")
import graphicsreview_main as G, grjoin as J, grmodel as M, grstore
from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication, QScrollArea
from skqt import grdialogs as D, grwin

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


app = QApplication([]); G.dark(app)
S = os.path.join(ROOT, "test_samples", "review") + os.sep
F1, F1B, F2 = S + "Kestrel_Figure_1_Flight_Path.png", S + "Kestrel_Figure_1_Flight_Path_v2.png", S + "Kestrel_Figure_2_Ground_Station.jpg"
asked, told, answer = [], [], [""]


def ask(_p, title, text, buttons, danger=None):
    asked.append((title, text, list(buttons)))
    return answer[0] or buttons[0]


D.ask, D.tell = ask, lambda _p, t, x: told.append((t, x))
clock = [0]


def tick():
    """The next second: a review keeps times to the second."""
    clock[0] += 1
    return "2030-01-01T%02d:%02d:%02d" % (clock[0] // 3600, clock[0] // 60 % 60, clock[0] % 60)


M.now = tick


def win(pc, me, designer=False):
    s = grstore.Store(os.path.join(tmp, pc)); s.set_me(me)
    w = grwin.ReviewWindow(s, "4.356.0", edition="app" if designer else "author", me=me if designer else "", designer=designer)
    w.resize(1440, 900); w.show(); app.processEvents(); return w


n = [0]


def pack(w):
    n[0] += 1; o = os.path.join(tmp, "p%d" % n[0]); os.makedirs(o); return w.export_packs(o, [w.eid])[0]


def note(w, words):
    w.drawn("box", [20, 20, 90, 90]); m = w.version()["marks"][-1]["id"]; w.bus.post.emit(m, words); return m


def dec(w, pid):
    return dict(M.newest(M.picture(w.st, pid))["decisions"])


def news(w):
    app.processEvents(); return w.news.said.text() if w.news.isVisible() else ""


JO, SAM, AV = "Jordan Pike", "Sam Ortiz", "Avery Kestrel"
d = win("d", JO, True); d.store.rename_effort(d.eid, "Kestrel"); d.open_effort(d.eid); d.upload([F1, F2])
P, Q = [p["id"] for p in d.st["pics"]]
p1 = pack(d)
a = win("a", SAM); a.open_pack(p1); a.pick_picture(P)

# ---------------------------------------------------------------- E31: a withdrawn decision stays withdrawn
a.decide(M.APPROVED_AS_IS); d.open_pack(pack(a))
check("what came in says which decision, and whose", M.APPROVED_AS_IS in news(d) and SAM in news(d), news(d))
stale = pack(d)
a.undo_decision(P); a.open_pack(stale)
check("the designer's older pack does not bring the withdrawn decision back", dec(a, P) == {}, dec(a, P))
check("... and the picture stays open to the reviewer", a.decide_btns[M.APPROVED_AS_IS].isEnabled())
d.open_pack(pack(a))
check("the designer sees it withdrawn", dec(d, P) == {}, dec(d, P))
check("... and is told so", "withdrawn" in news(d) and SAM in news(d), news(d))
b = win("b", AV); b.open_pack(stale); d.open_pack(pack(b))
check("another reviewer's older copy does not bring it back", dec(d, P) == {}, dec(d, P))
a.decide(M.NOT_APPROVED); d.open_pack(pack(a)); d.open_pack(pack(b))
check("a decision made again counts, whatever older packs say", dec(d, P) == {SAM: M.NOT_APPROVED}, dec(d, P))

# ---------------------------------------------------------------- E32: the file's menu stays in reach
note(b, "Move the label."); b.pick_picture(Q); note(b, "Add the mast."); b.decide(M.NOT_APPROVED)
for _ in range(3):
    app.processEvents()
card = b.files.card_of[Q]
area = card.parent()
while not isinstance(area, QScrollArea):
    area = area.parent()
right = card.dots.mapTo(area.viewport(), QPoint(card.dots.width(), 0)).x()
check("after the longest decision and a comment, the card's menu is inside Files", right <= area.viewport().width(), (right, area.viewport().width()))
check("... with Undo Decision in it", "Undo Decision" in [x.text() for x in card.dots.menu().actions()])
check("... and both labels whole", card.tag.width() >= card.tag.fontMetrics().horizontalAdvance(card.tag.text())
      and card.open_tag.width() >= card.open_tag.sizeHint().width())

# ---------------------------------------------------------------- E33: words typed and not posted
c = win("c", "Riley Quill"); c.open_pack(p1); c.pick_picture(P)
c.drawn("box", [10, 10, 80, 80]); m1 = c.version()["marks"][-1]["id"]
c.comments.cards[m1].reply.setText("Typed, not posted.")
c.drawn("pin", [200, 200]); app.processEvents()
check("typed words stay in their box when another mark is drawn", c.comments.cards[m1].reply.text() == "Typed, not posted.")
c.pick_picture(Q); c.pick_picture(P)
check("... and after looking at another picture", c.comments.cards[m1].reply.text() == "Typed, not posted.")
asked.clear(); answer[0] = "Go Back"
c.decide(M.NOT_APPROVED); app.processEvents()
check("a decision asks about them first", len(asked) == 1 and "not posted" in asked[0][1] and asked[0][2] == ["Post It", "Leave It Out", "Go Back"], asked)
check("... Go Back decides nothing and keeps the words", dec(c, P) == {} and c.comments.cards[m1].reply.text() == "Typed, not posted."
      and not c.decide_btns[M.NOT_APPROVED].isChecked())
check("... an export asks too, and Go Back writes no pack", c.export_packs(tmp, [c.eid]) == [] and len(asked) == 2, asked)
answer[0] = "Post It"
c.decide(M.NOT_APPROVED); app.processEvents()
check("Post It posts them, then decides", [x["text"] for x in M.mark(c.st, P, 1, m1)["comments"]] == ["Typed, not posted."]
      and dec(c, P) == {"Riley Quill": M.NOT_APPROVED}, M.mark(c.st, P, 1, m1)["comments"])
asked.clear(); pack(c)
check("... and nothing is asked again", not asked, asked)
c.undo_decision(P); c.comments.cards[m1].reply.setText("Second thought."); answer[0] = "Leave It Out"; got = pack(c)
check("Leave It Out sends without them", len(asked) == 1 and os.path.isfile(got) and len(M.mark(c.st, P, 1, m1)["comments"]) == 1)
c.comments.cards[m1].reply.setText("Third."); c.comments.cards[m1].post.click(); app.processEvents()
check("Post empties the box", c.comments.cards[m1].reply.text() == "" and M.mark(c.st, P, 1, m1)["comments"][-1]["text"] == "Third.")
c.comments.cards[m1].reply.setText("At the end."); asked.clear(); answer[0] = "Go Back"
check("closing the window asks as well, and Go Back keeps it open", not c.close() and c.isVisible() and len(asked) == 1, asked)
answer[0] = "Post It"; c.close()
check("... Post It keeps the words", M.mark(c.store.load(c.eid), P, 1, m1)["comments"][-1]["text"] == "At the end.")

# ---------------------------------------------------------------- E34: small words
r = win("r", SAM); r.open_pack(p1); r.pick_picture(P); m = note(r, "Is this 4.0?"); d.open_pack(pack(r))
d.pick_picture(P); d.bus.post.emit(m, "Yes, fixed in the next one."); d.upload_version(P, F1B); r.open_pack(pack(d))
check("a reply written before v2 is not called late", "late" not in news(r) and "comment on v1" in news(r), news(r))
r.pick_version(P, 1); r.decide_btns
check("a locked version tells a reviewer what a reviewer can do", "revert" not in r.lock_line.text().lower() and "v2" in r.lock_line.text(), r.lock_line.text())
d.pick_version(P, 1)
check("... and a designer how to go back to it", "revert" in d.lock_line.text().lower(), d.lock_line.text())


def changed(path, name, head=None, drop=False):
    out = os.path.join(tmp, name)
    with zipfile.ZipFile(path) as z, zipfile.ZipFile(out, "w") as o:
        for x in z.namelist():
            if x == "pack.json":
                h = json.loads(z.read(x)); h.update(head or {}); o.writestr(x, json.dumps(h))
            elif not drop:
                o.writestr(x, z.read(x))
    return out


e = win("e", "Riley Quill"); e.open_pack(changed(p1, "newer.skrpack", {"format": 99}))
check("a pack from a newer Graphics Review opens and says so", "newer" in news(e) and len(e.st["pics"]) == 2, news(e))
f = win("f", "Riley Quill"); f.open_pack(changed(p1, "bare.skrpack", drop=True))
check("a pack without its pictures says so", "2 pictures" in news(f) and "missing" in news(f), news(f))
f.open_pack(p1)
check("... and nothing is said once they are here", "missing" not in news(f), news(f))

print(f"QT GRAPHICS REVIEWER {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
__import__("hangguard").end(0 if all(checks) else 1) if os.path.exists(os.path.join(ROOT, "tests", "hangguard.py")) or os.path.exists(os.path.join(ROOT, "hangguard.py")) else sys.exit(0 if all(checks) else 1)
