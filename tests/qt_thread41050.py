"""4.105.0 Note this, the thread (N3 of claude/stationkeeper-note-this-direction.md), offscreen: Ctrl+Enter in the Note
this box starts a thread, a note that holds several places; a strip stays at the foot of the window while it is open,
with its line, how many places it holds, Add this place and Close thread; the strip stays as he changes page, and the
pages he passes through are the route; Add this place takes the place he is on and lets him click the control there,
which is not pressed; Ctrl+Enter in the box adds a place too; a control pointed at says which other controls are wired
to the same action (a button, a button on another page, a More entry), and never one wired to something else; Enter in
the box is still a note by itself; Close thread ends it and the strip goes; an open thread comes back after a restart
and waits while Note this is turned off; Walk notes lists a thread as one note and writes every place, the route and
the other places of each action; nothing of the effort is in it; the note's format number is unchanged.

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
from PySide6.QtCore import QEvent, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox, QVBoxLayout, QWidget
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, notethis as NT
from skqt.commandbar import CommandBar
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
pressed = []


class Sender(QWidget):
    """A part of a page with one action reached three ways, and one other action."""

    def __init__(self):
        super().__init__()
        v = QVBoxLayout(self)
        self.send_btn = theme.button("Send 3 packets...", "primary", self.send)
        self.again_btn = theme.button("Send them again", None, lambda: self.send())
        self.later_btn = theme.button("Later", None, self.later)
        for x in (self.send_btn, self.again_btn, self.later_btn):
            v.addWidget(x)

    def send(self):
        pressed.append("send")

    def later(self):
        pressed.append("later")


class Other(QWidget):
    """A part of another page: a button and a More entry that do what Sender's button does."""

    def __init__(self, sender):
        super().__init__()
        v = QVBoxLayout(self)
        self.bar = CommandBar()
        self.bar.more("Send packets...", sender.send)
        self.from_here = theme.button("Send from here", None, lambda: sender.send())
        self.effort_btn = theme.button("Open Osprey Lancer", None, sender.later)
        v.addWidget(self.bar); v.addWidget(self.from_here); v.addWidget(self.effort_btn)


def put(panel, key):
    w.go(key); app.processEvents()
    page = w.stack.currentWidget()
    panel.setParent(page); panel.setGeometry(40, 60, 700, 300); panel.show(); panel.raise_(); app.processEvents()
    return page


def thread():
    got = WN.open_thread()
    return got[1] if got else None


sender = Sender(); other = Other(sender)
put(other, "library")
put(sender, "record")
from skqt import notethread as NTH

# ---- before any thread
strip = getattr(w, "note_strip", None)
check("the strip is a part of the window's foot, and not showing with no thread", strip is not None and not strip.isVisibleTo(w)
      and strip.parent() is not None and WN.open_thread() is None)
box = NT.open_box(w); app.processEvents()
check("the box says how a thread starts, and still that a control can be clicked", "Ctrl+Enter" in box.hint.text()
      and "thread" in box.hint.text() and "Alt+click a control" in box.hint.text(), box.hint.text())

# ---- Ctrl+Enter starts a thread
QTest.keyClick(box.line, Qt.Key_Return, Qt.ControlModifier); app.processEvents()
check("Ctrl+Enter on an empty line starts nothing", WN.notes() == [] and box.isVisible())
box.line.setText("Sending packets is in two places and I cannot tell which to use")
box.kind.setCurrentIndex(box.kind.findData("Duplicate"))
QTest.mouseClick(sender.send_btn, Qt.LeftButton, Qt.AltModifier); app.processEvents()
QTest.keyClick(box.line, Qt.Key_Return, Qt.ControlModifier); app.processEvents()
t = thread() or {}
check("Ctrl+Enter keeps the line as a thread, open, and the box goes", len(WN.notes()) == 1 and not box.isVisible()
      and (t.get("thread") or {}).get("open") is True and t.get("kind") == "Duplicate" and pressed == [], t)
check("the note's format number is unchanged", t.get("format") == WN.FORMAT == 1)
check("its first place is where he was, with the control he clicked", (t.get("stamp") or {}).get("page") == "record"
      and ((t.get("stamp") or {}).get("point") or {}).get("name") == "Sender.send_btn", t.get("stamp"))
check("no window opened and the page did not change", not [x for x in app.topLevelWidgets() if isinstance(x, QDialog) and x.isVisible()]
      and w.stack.currentWidget() is sender.parentWidget())
check("the strip shows at the foot of the window: the line and how many places", strip.isVisibleTo(w)
      and "Sending packets" in strip.text.text() and "1 place" in strip.text.text() and strip.window() is w
      and strip.mapTo(w, strip.rect().center()).y() > w.height() - 80, (strip.text.text(), strip.geometry()))
check("the strip has two commands: Add this place and Close thread", [b.text() for b in (strip.add_btn, strip.close_btn)]
      == ["Add this place", "Close thread"])
check("the status line says a thread is open", "Thread" in w.statusBar().currentMessage(), w.statusBar().currentMessage())

# ---- the other places the same action is wired
also = ((t.get("stamp") or {}).get("point") or {}).get("also") or []
names = {a.get("name") or a.get("words") for a in also}
check("the control says which others do the same: a button beside it, one on another page, a More entry",
      {"Sender.again_btn", "Other.from_here"} <= names and any(a.get("kind") == "menu entry" and a.get("words") == "Send packets..."
                                                               for a in also), also)
check("... each with the page it is on", any(a.get("name") == "Other.from_here" and a.get("page") == "library" for a in also)
      and any(a.get("name") == "Sender.again_btn" and a.get("page") == "record" for a in also), also)
check("... and never a control wired to something else, nor itself", not ({"Sender.later_btn", "Sender.send_btn", "Other.effort_btn"} & names), names)
check("... each says where it was made", all(str(a.get("made", "")).startswith("qt_thread41050.py:") for a in also), also)

# ---- the strip stays as he moves; the pages are the route
w.go("tasks"); app.processEvents()
w.go("library"); app.processEvents()
t = thread() or {}
route = [s.get("page") for s in (t.get("thread") or {}).get("route") or []]
check("the strip is still there on another page", strip.isVisibleTo(w) and "1 place" in strip.text.text())
check("the pages he passed through are kept as the route, with how long after the start", route == ["tasks", "library"]
      and all(isinstance(s.get("s"), int) for s in t["thread"]["route"]), t.get("thread"))

# ---- Add this place on the strip, then a click on the second control
QTest.mouseClick(strip.add_btn, Qt.LeftButton); app.processEvents()
box = w.note_box
check("Add this place opens the small box with no line to type: it says which place this is", box.isVisible() and not box.line.isVisible()
      and not box.kind.isVisible() and "Place 2" in box.hint.text() and "Enter" in box.hint.text(), box.hint.text())
QTest.mouseClick(other.from_here, Qt.LeftButton, Qt.AltModifier); app.processEvents()
check("a click on the second control points at it and does not press it", pressed == [] and box.point.get("name") == "Other.from_here"
      and box.isVisible(), box.point)
QTest.keyClick(box, Qt.Key_Return); app.processEvents()
t = thread() or {}
places = WN.places(t)
check("Enter adds the place: the thread holds two, in order", len(places) == 2 and not box.isVisible() and len(WN.notes()) == 1
      and places[0].get("page") == "record" and places[1].get("page") == "library", places)
check("the second place has its control, the page he came from and its own time", (places[1].get("point") or {}).get("name") == "Other.from_here"
      and places[1].get("from_page") == "tasks" and places[1].get("time"), places[1] if len(places) > 1 else "")
check("the strip counts two places", "2 places" in strip.text.text(), strip.text.text())
check("the status line says the place was added", "Place 2" in w.statusBar().currentMessage(), w.statusBar().currentMessage())

# ---- Esc in the place box adds nothing
QTest.mouseClick(strip.add_btn, Qt.LeftButton); app.processEvents()
QTest.keyClick(box, Qt.Key_Escape); app.processEvents()
check("Esc leaves: no place added", len(WN.places(thread())) == 2 and not box.isVisible())

# ---- the key while a thread is open: Enter is a note by itself, Ctrl+Enter a place
w.go("settings"); app.processEvents()
box = NT.open_box(w); app.processEvents()
check("the key opens the box with its line, and says Ctrl+Enter adds this place", box.line.isVisible() and box.kind.isVisible()
      and "adds this place" in box.hint.text(), box.hint.text())
box.line.setText("A word typed here")
QTest.keyClick(box.line, Qt.Key_Return, Qt.ControlModifier); app.processEvents()
check("Ctrl+Enter with a line typed adds no place and says why; the line is not lost", len(WN.places(thread())) == 2 and box.isVisible()
      and box.line.text() == "A word typed here" and "empty line" in w.statusBar().currentMessage(), w.statusBar().currentMessage())
QTest.keyClick(box.line, Qt.Key_Return); app.processEvents()
items = WN.notes()
check("Enter keeps it as a note of its own, not in the thread", len(items) == 2 and "thread" not in items[-1][1]
      and len(WN.places(thread())) == 2 and "Noted (2)" in w.statusBar().currentMessage(), [n.get("n") for _p, n in items])
box = NT.open_box(w); app.processEvents()
QTest.keyClick(box.line, Qt.Key_Return, Qt.ControlModifier); app.processEvents()
places = WN.places(thread())
check("Ctrl+Enter on an empty line adds the place he is on", len(places) == 3 and places[2].get("page") == "settings" and not box.isVisible()
      and "3 places" in strip.text.text(), places[-1])

# ---- a note by itself: the other places only when its kind is Duplicate
w.go("record"); app.processEvents()
box = NT.open_box(w); app.processEvents()
box.line.setText("This button is hard to see"); QTest.mouseClick(sender.send_btn, Qt.LeftButton, Qt.AltModifier); app.processEvents()
n3 = box.keep(); app.processEvents()
check("a note by itself has no list of other places", n3 and "also" not in n3["stamp"]["point"] and n3["stamp"]["point"].get("name") == "Sender.send_btn", n3)
box = NT.open_box(w); app.processEvents()
box.line.setText("The same thing twice"); box.kind.setCurrentIndex(box.kind.findData("Duplicate"))
QTest.mouseClick(sender.send_btn, Qt.LeftButton, Qt.AltModifier); app.processEvents()
n4 = box.keep(); app.processEvents()
check("... unless its kind is Duplicate", n4 and len(n4["stamp"]["point"].get("also") or []) >= 3, n4)
check("a control with no action known lists nothing", NTH.PA.same_action(w, sender, None) == [])
had = len(NTH.PA.WIRED)
gone = [theme.button(f"Row {i}", None, sender.later) for i in range(5000)]
grew = len(NTH.PA.WIRED)
for g in gone:
    g.deleteLater()
del gone, g
app.sendPostedEvents(None, QEvent.DeferredDelete); app.processEvents()
NTH.PA.same_action(w, sender.send_btn, None)
check("controls that are gone are let go, so a long session does not keep them", grew >= had + 1000 and len(NTH.PA.WIRED) <= had + 5,
      (had, grew, len(NTH.PA.WIRED)))

# ---- words of the effort never go out
put(other, "library")
QTest.mouseClick(strip.add_btn, Qt.LeftButton); app.processEvents()
QTest.mouseClick(sender.parentWidget() and other.from_here, Qt.LeftButton, Qt.AltModifier); app.processEvents()
QTest.keyClick(w.note_box, Qt.Key_Return); app.processEvents()
t = thread() or {}
check("a control whose words hold the effort's name is listed without them", "Osprey" not in json.dumps(t)
      and any(a.get("words_left_out") for p in WN.places(t) for a in (p.get("point") or {}).get("also") or []) is False, "")
later_also = NTH.PA.same_action(w, sender.later_btn, IL.guard_for(w, cfg))
check("... its words left out, its name kept", any(a.get("name") == "Other.effort_btn" and a.get("words_left_out") and "words" not in a
                                                   for a in later_also), later_also)

# ---- Walk notes: one row, and the export
d = w.open_notes(run=False); app.processEvents()
row = next((r for r in range(d.table.rowCount()) if d.table.item(r, 0).text() == "1"), -1)
check("Walk notes lists the thread as one note that says how many places", row >= 0 and "Thread, 4 places, open" in d.table.item(row, 3).text(),
      d.table.item(row, 3).text() if row >= 0 else "")
check("... and its three commands are as they were", [b.text() for b in (d.export_btn, d.reword_btn, d.remove_btn)]
      == ["Export Walk notes...", "Reword...", "Remove"])
text, paths, held = WN.walk_text(IL.guard_for(w, cfg), app_version=A.APP_VERSION)
block = text.split("Note 1 |", 1)[1].split("\n\nNote ", 1)[0] if "Note 1 |" in text else ""
check("the export writes the thread as one note: still open, four places", "thread, 4 places, still open" in block.splitlines()[0], block[:200])
check("... each place with where it is and what it points at", all(f"Place {i}: " in block for i in (1, 2, 3, 4))
      and block.count("Points at: ") == 3 and "Place 2: Documents" in block, block)
check("... the other places of each action", "The same action is also on: " in block and "Other.from_here" in block
      and 'the menu entry "Send packets..."' in block and "on Documents" in block, block)
check("... and the route between them", "Route: " in block and "Tasks" in block and block.index("Route: ") > block.index("Place 4: "), block)
check("a note by itself is written as before", "Note 2 |" in text and "Place 1" not in text.split("Note 2 |", 1)[1].split("\n\nNote ", 1)[0])
check("nothing of the effort is in it", all(x not in text for x in ("Osprey", "Lancer")), "")
d.close()

# ---- Close thread
QTest.mouseClick(strip.close_btn, Qt.LeftButton); app.processEvents()
done = next(n for _p, n in WN.notes() if n["n"] == 1)
check("Close thread ends it: the strip goes, the note says when", not strip.isVisibleTo(w) and WN.open_thread() is None
      and done["thread"]["open"] is False and done["thread"].get("closed"), done.get("thread"))
check("the status line says so", "closed" in w.statusBar().currentMessage(), w.statusBar().currentMessage())
w.go("tasks"); app.processEvents()
check("a closed thread takes no more of the route", len(next(n for _p, n in WN.notes() if n["n"] == 1)["thread"]["route"])
      == len(done["thread"]["route"]))
check("its export line says closed", "thread, 4 places, closed" in WN.note_text(done).splitlines()[0], WN.note_text(done).splitlines()[0])
check("nothing is listening to the application's clicks", not w.note_box.pointer.on)
QTest.mouseClick(sender.parentWidget() and other.from_here, Qt.LeftButton); app.processEvents()
check("... and a click presses again", pressed == ["send"], pressed)

# ---- exported, then a place added: it goes out again
out = os.path.join(tmp, "walk.txt")
WN.export(out, IL.guard_for(w, cfg), app_version=A.APP_VERSION)
box = NT.open_box(w); app.processEvents()
box.line.setText("A second thread, on the tasks page")
QTest.keyClick(box.line, Qt.Key_Return, Qt.ControlModifier); app.processEvents()
t2 = thread() or {}
check("after one is closed, Ctrl+Enter starts another", t2.get("n") == 5 and strip.isVisibleTo(w) and "second thread" in strip.text.text(), t2.get("n"))
WN.export(os.path.join(tmp, "walk2.txt"), IL.guard_for(w, cfg), app_version=A.APP_VERSION)
w.go("record"); app.processEvents()
box = NT.open_box(w); app.processEvents()
QTest.keyClick(box.line, Qt.Key_Return, Qt.ControlModifier); app.processEvents()
check("a place added after an export puts the thread in the next export", (thread() or {}).get("exported") == ""
      and "Note 5 |" in WN.walk_text(IL.guard_for(w, cfg))[0])

# ---- turned off, a restart, and where notes are not kept
NT.set_on(False); app.processEvents()
check("with Note this turned off the strip goes; the thread waits", not strip.isVisibleTo(w) and (thread() or {}).get("n") == 5)
NT.set_on(True); app.processEvents()
check("turned on again, the strip is back", strip.isVisibleTo(w) and "2 places" in strip.text.text(), strip.text.text())
strip.hide(); strip.path = None
NTH.refresh(w); app.processEvents()
check("an open thread comes back when the window is made again", strip.isVisibleTo(w) and "second thread" in strip.text.text())
import secure, sensitivity as S
secure.EFFORT_LEVEL = S.CUI + 1
NTH.refresh(w); app.processEvents()
check("with an effort above CUI open there is no strip", not strip.isVisibleTo(w))
secure.EFFORT_LEVEL = S.CUI
NTH.refresh(w); app.processEvents()

# ---- a held line, and Remove
d = w.open_notes(run=False); app.processEvents()
row = next(r for r in range(d.table.rowCount()) if d.table.item(r, 0).text() == "5")
d.table.selectRow(row); got = d.reword("Osprey Lancer has this twice"); app.processEvents()
check("a thread's line is reworded like any note's, and held when it holds the effort's words", got and got["held"]
      and "thread" in got and "until reworded" in strip.text.text(), (strip.text.text(), (got or {}).get("held")))
row = next(r for r in range(d.table.rowCount()) if d.table.item(r, 0).text() == "5")
d.table.selectRow(row); d.remove(); app.processEvents()
check("Remove takes the open thread away, and the strip with it", WN.open_thread() is None and not strip.isVisibleTo(w))
d.close()

n = sum(checks)
print(f"QT THREAD 41050 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if n == len(checks) else 1)
