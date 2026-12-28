"""4.360.0 (open item 286, his picks 2026-12-27; graphics direction page, "The design"): Graphics Review for people who
only review, in its windows. An updated pack opens on the first picture that needs a look and Files says why on the others
until each is seen; Not Approved with nothing said asks once what needs to change; Send Review writes the pack to the
effort's folder, shows it there, and never says sent. Both editions. Fictional content."""
import json, os, shutil, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.update(QT_QPA_PLATFORM=os.environ.get("QT_QPA_PLATFORM", "offscreen"), AH_TEST="1")
tmp = tempfile.mkdtemp(); os.environ["SK_REVIEW_HOME"] = os.path.join(tmp, "home")
import graphicsreview_main as G, grhere as H, grmodel as M, grstore
from PySide6.QtCore import QMimeData, QPointF, Qt, QTimer, QUrl
from PySide6.QtGui import QDropEvent
from PySide6.QtWidgets import QApplication, QPushButton, QToolButton
from skqt import grdialogs as D, grsendback as SB, grwin

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


app = QApplication([]); G.dark(app)
S = os.path.join(ROOT, "test_samples", "review") + os.sep
F1, F1B, F2, F3 = S + "Kestrel_Figure_1_Flight_Path.png", S + "Kestrel_Figure_1_Flight_Path_v2.png", S + "Kestrel_Figure_2_Ground_Station.jpg", S + "Kestrel_Figure_3_Program_Schedule.png"
asked, told, answers, shown, picks = [], [], [], [], []
D.ask = lambda _p, title, text, buttons, danger=None: asked.append((title, text, list(buttons))) or (answers.pop(0) if answers else None)
D.tell = lambda _p, t, x: told.append((t, x))
real_change = D.ask_change
changes = []                                             # what the box is answered with; asked[] says it opened
D.ask_change = lambda _p, name: asked.append(("change", name)) or changes.pop(0)
SB.show_file = lambda path: shown.append(path)
SB.pick_folder = lambda _w, start: picks.pop(0) if picks else ""
JO, SAM = "Jordan Pike", "Sam Ortiz"


def win(pc, me, designer=False):
    s = grstore.Store(os.path.join(tmp, pc)); s.set_me(me)
    w = grwin.ReviewWindow(s, "4.360.0", edition="app" if designer else "author", me=me if designer else "", designer=designer)
    w.resize(1440, 900); w.show(); app.processEvents(); return w


n = [0]


def pack(w):
    n[0] += 1; o = os.path.join(tmp, "p%d" % n[0]); os.makedirs(o); return w.export_packs(o, [w.eid])[0]


def note(w, words):
    w.drawn("box", [20, 20, 90, 90]); m = w.version()["marks"][-1]["id"]; w.bus.post.emit(m, words); return m


def tag_reads(w):
    """What a person sees: the tag's own blue is painted behind its words, with 4.5 to 1 between them."""
    from skqt import design, grstyle
    app.processEvents()
    c = next(c for c in w.files.card_of.values() if c.look is not None); im = c.grab().toImage()
    at = c.look.geometry(); back = im.pixelColor(at.left() + 3, at.center().y()).name()
    return back.lower() == grstyle.BLUE.lower() and design.contrast(grstyle.TOKENS["accent_fg"], back) >= 4.5, back


def looks(w):
    app.processEvents()
    return {M.picture(w.st, pid)["name"][15:16]: c.look.text() for pid, c in w.files.card_of.items() if c.look is not None}


# ---------------------------------------------------------------- GR-Q2: opens on what changed, the others marked
d = win("d", JO, designer=True); d.upload([F1, F2, F3]); one, two, three = (p["id"] for p in d.st["pics"])
r = win("r", SAM)
r.open_pack(pack(d))
check("a first pack opens on its first picture; the others say New Picture", r.pid == one and looks(r) == {"2": "New Picture", "3": "New Picture"}, looks(r))
check("... in words that can be read: the tag's own color is painted behind them", tag_reads(r)[0], tag_reads(r))
r.pick_picture(two)
check("... until each is seen", looks(r) == {"3": "New Picture"}, looks(r))
r.close(); r = win("r", SAM)
check("... also after the program is closed and started again", looks(r) == {"3": "New Picture"}, looks(r))
r.pick_picture(three); mid = note(r, "Shorten the last bar."); r.pick_picture(two); note(r, "Name the site.")
d.open_pack(pack(r))
check("a pack with only new marks and no reply asks the designer to look at nothing", looks(d) == {}, looks(d))
d.pick_picture(three); d.bus.post.emit(mid, "Shorter by how much?")
d.upload_version(two, F1B); d.pick_picture(one)
r.pick_picture(one)
r.open_pack(pack(d))
check("an updated pack opens on the first picture that changed, not the first one", r.pid == two and r.n == 2, (r.pid, r.n))
check("... and the reply on another picture is marked", looks(r) == {"3": "New Reply"}, looks(r))
r.pick_version(two, 1); r.pick_picture(three)
check("... nothing is marked once all are seen", looks(r) == {}, looks(r))
d.upload_version(one, F1B)
p1 = pack(d); r.open_pack(p1); r.pick_picture(two)
r.open_pack(p1)
check("the same pack again marks nothing", looks(r) == {}, looks(r))
d.upload_version(three, F1B); d.upload_version(one, F2); d.pick_picture(one)
r.pick_picture(two); r.store.save(r.eid, r.st)
packs = [pack(d)]
e = win("e", JO, designer=True); e.upload([F3]); e.store.rename_effort(e.eid, "Kestrel Uplink"); e.st["effort"]["name"] = "Kestrel Uplink"
packs.append(pack(e))
mime = QMimeData(); mime.setUrls([QUrl.fromLocalFile(p) for p in packs])
r.dropEvent(QDropEvent(QPointF(5, 5), Qt.CopyAction, mime, Qt.LeftButton, Qt.NoModifier))
first = next(x["id"] for x in r.store.efforts() if x["name"] == d.st["effort"]["name"])
check("two packs dropped at once: the last one's effort is open", r.st["effort"]["name"] == "Kestrel Uplink")
check("... and what the first one brought still needs a look", set(r.here.looks(first, SAM)) == {one, three}, r.here.looks(first, SAM))
r.open_effort(first)
r.pick_version(three, 1); app.processEvents()
check("an older version picked from a marked card does not count as seeing the new one", three in r.here.looks(first, SAM), r.here.looks(first, SAM))
r.pick_picture(two)
real_needs, H.needs = H.needs, lambda *_a: 1 / 0
for name, go in (("opened", lambda: r.open_pack(packs[0])), ("dropped", lambda: r.dropEvent(QDropEvent(QPointF(5, 5), Qt.CopyAction, mime, Qt.LeftButton, Qt.NoModifier)))):
    try:
        go()
    except ZeroDivisionError:
        pass
    check("a pack %s that fails part way does not stop pictures counting as seen" % name, not r._hold)
    r._hold = False
H.needs = real_needs
r.open_effort(first)
card = r.files.card_of[three]
r.left.setFixedWidth(180); app.processEvents()
check("the mark fits a narrow Files panel", card.look is not None and card.look.mapTo(card, card.look.rect().topRight()).x() <= card.width(),
      card.look and card.look.geometry())

# ---------------------------------------------------------------- GR-Q3: Not Approved asks once what needs to change
r.open_effort(first); r.pick_picture(two); asked.clear()
r.version()["marks"].clear(); r.st["pics"][1]["versions"][0]["marks"].clear(); r.save(); r.refresh()
changes[:] = [None]; r.decide(M.NOT_APPROVED)
check("Go Back decides nothing and the button lifts", asked == [("change", M.picture(r.st, two)["name"])] and not M.my_decision(r.version(), SAM)
      and not r.decide_btns[M.NOT_APPROVED].isChecked() and not r.version()["marks"], asked)
changes[:] = ["Name the site.\nUse the new logo."]; steps = len(r.undo_stack); r.decide(M.NOT_APPROVED)
m = r.version()["marks"]
check("the words are posted as their comment, on a Pin", len(m) == 1 and m[0]["kind"] == "pin" and m[0]["comments"][0]["text"] == "Name the site.\nUse the new logo."
      and M.my_decision(r.version(), SAM) == M.NOT_APPROVED)
check("... with the decision, as one step to undo", len(r.undo_stack) == steps + 1)
r.undo(); check("Ctrl+Z takes both back", not r.version()["marks"] and not M.my_decision(r.version(), SAM))
changes[:] = [""]; r.decide(M.NOT_APPROVED)
check("it can be skipped and the decision stands", not r.version()["marks"] and M.my_decision(r.version(), SAM) == M.NOT_APPROVED)
r.undo_decision(two); asked.clear(); r.decide(M.WITH_CHANGES)
check("the other decisions never ask", not asked and M.my_decision(r.version(), SAM) == M.WITH_CHANGES, asked)
r.undo_decision(two); note(r, "Name the site."); asked.clear(); r.decide(M.NOT_APPROVED)
check("nor does Not Approved where they have said something", not asked and M.my_decision(r.version(), SAM) == M.NOT_APPROVED, asked)
r.undo_decision(two); r.delete_mark(r.version()["marks"][0]["id"]); r.drawn("box", [20, 20, 90, 90])
r.comments.cards[r.version()["marks"][-1]["id"]].reply.setText("Typed, not posted."); asked.clear(); answers[:] = ["Post It"]; r.decide(M.NOT_APPROVED)
check("words typed and not posted are asked about first, and count once posted", [a[0] for a in asked] == ["Decide"], asked)


def in_box(do):
    got = []
    QTimer.singleShot(0, lambda: do(app.activeModalWidget(), got))
    return real_change(r, "Kestrel Ground Station"), got


def names(box, got):
    got += [(b.text(), b.isEnabled()) for b in box.findChildren(QPushButton)]
    box.words.setPlainText("  "); got.append(box.post.isEnabled())
    box.words.setPlainText("Move the key."); got.append(box.post.isEnabled()); box.post.click()


out, got = in_box(names)
check("the box: post only with words, skip, or go back", out == "Move the key." and dict(got[:3]) == {"Post and Decide": False, "Decide Without a Comment": True, "Go Back": True}
      and got[3:] == [False, True], (out, got))
check("... skipping gives no words", in_box(lambda b, _g: b.skip.click())[0] == "")
check("... Esc goes back", in_box(lambda b, _g: b.reject())[0] is None)

# ---------------------------------------------------------------- GR-Q4: Send Review
r.open_effort(first)
share, other = os.path.join(tmp, "SharePoint", "Reviews"), os.path.join(tmp, "Other")
os.makedirs(share); os.makedirs(other)
b = r.send_btn
check("one Send Review button in the header, with an arrow", isinstance(b, QToolButton) and b.isVisible() and b.text() == "Send Review" and b.popupMode() == QToolButton.MenuButtonPopup)
b.click()
check("with no folder picked nothing is written or remembered", not shown and r.here.folder(first) == "")
picks[:] = [share]; b.click()
files = os.listdir(share)
check("the first Send Review asks for the folder and writes this effort's pack there", len(files) == 1 and files[0].endswith(".skrpack") and SAM in files[0], files)
check("... shows the file in it", shown == [os.path.join(share, files[0])], shown)
said = r.statusBar().currentMessage()
check("... says where it was saved, never that it was sent", share in said and "Saved" in said and "sent" not in said.lower(), said)
b.click()
check("the next one asks nothing, and never replaces the first", len(os.listdir(share)) == 2 and not picks and len(shown) == 2, os.listdir(share))
check("the button's hover says the folder", share in b.toolTip(), b.toolTip())
picks[:] = [other]; r.change_folder()
check("the arrow changes the folder and sends nothing", r.here.folder(first) == other and not os.listdir(other))
second = next(x["id"] for x in r.store.efforts() if x["id"] != first)
r.open_effort(second)
check("the folder is each effort's own", r.here.folder(second) == "" and other not in b.toolTip())
r.open_effort(first)
shutil.rmtree(other); asked.clear(); answers[:] = ["Choose Another Folder"]; picks[:] = [share]; b.click()
check("a folder that cannot be reached says so and asks for another", len(asked) == 1 and other in asked[0][1] and "reached" in asked[0][1]
      and len(os.listdir(share)) == 3 and r.here.folder(first) == share, asked)
real = r.store.export_packs
r.store.export_packs = lambda *a, **k: (_ for _ in ()).throw(OSError(28, "No space left on device"))
asked.clear(); answers[:] = []; shown.clear(); b.click()
check("a pack that could not be written is said, and nothing is shown as saved", len(asked) == 1 and "No space left" in asked[0][1] and not shown, asked)
r.store.export_packs = real
keep = r.store.save
r.store.save = lambda *a: (_ for _ in ()).throw(OSError(28, "No space left on device"))
told.clear(); had = len(os.listdir(share)); b.click()
check("a review that could not be saved is not sent without its last changes", len(told) == 1 and len(os.listdir(share)) == had, told)
r.store.save = keep; r.save()
r.pick_picture(one)
note(r, "First."); r.comments.cards[r.version()["marks"][-1]["id"]].reply.setText("Half a thought"); answers[:] = ["Go Back"]; b.click()
check("words typed and not posted are asked about; Go Back sends nothing", len(os.listdir(share)) == had)
answers[:] = ["Leave It Out"]; b.click()
check("... and then it goes", len(os.listdir(share)) == had + 1)
r.store.new_effort("Kestrel Empty"); r.open_effort(r.store.efforts()[-1]["id"])
check("with no pictures there is nothing to send", not b.isEnabled())
start = []
grwin_dialog = SB.QFileDialog.getOpenFileName
import skqt.grpacks as GP
GP.QFileDialog.getOpenFileName = staticmethod(lambda _p, _t, at, _f: start.append(at) or ("", ""))
r.open_effort(first); r.open_pack()
check("Open a Review Pack starts in the same folder", start == [share], start)
newest = max((os.path.join(share, f) for f in os.listdir(share)), key=os.path.getmtime)
d.open_pack(newest)
check("what was sent opens on the designer's side", M.picture(d.st, two)["versions"][-1]["decisions"].get(SAM) == M.NOT_APPROVED)
check("the designer's side has the same button", d.send_btn.isVisible() and d.send_btn.isEnabled())
kept = json.load(open(os.path.join(tmp, "r", H.FILE), encoding="utf-8"))
state = open(os.path.join(r.store.folder(first), "review.json"), encoding="utf-8").read()
check("the folder is kept on this PC, never in the review or a pack", share in json.dumps(kept, ensure_ascii=False).replace("\\\\", "\\") and "SharePoint" not in state)
for w in (d, r):
    app.processEvents()
    check("Reviewing as shows both its lines beside Send Review (%s)" % w.edition, w.person_btn.height() >= w.person_btn.sizeHint().height(), (w.person_btn.size(), w.person_btn.sizeHint()))
for w in (d, e, r):
    check("Help says how it is sent (%s)" % w.edition, "Send Review" in w.help_text)

ok = sum(checks); print(f"QT GR SEND BACK {'OK' if ok == len(checks) else 'FAIL'} ({ok}/{len(checks)})")
sys.path.insert(0, os.path.join(ROOT, "tests")); import hangguard
hangguard.end(0 if ok == len(checks) else 1)
