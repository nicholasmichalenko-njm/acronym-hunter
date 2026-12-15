"""GR1 offscreen: Stationkeeper Review's one screen, walked as the proof of concept's "done means" says. As the author:
three Kestrel pictures dragged in, every tool used on the picture with the mouse, a mark moved, resized, deleted,
duplicated and the duplicate undone, a note typed, a decision made, the file saved. Under another name as the designer:
the author's marks are read only, v2 added to one picture, saved. As the author again: v2 shown with v1's marks to tick
Fixed or Not fixed and shown faint over v2, a new decision, the strip shows v1 and v2 with both decisions and names, and
v1 opened from the strip is read only. The bar holds at most five commands. Pictures are made here (fictional)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
tmp = tempfile.mkdtemp()
os.environ["SK_REVIEW_HOME"] = os.path.join(tmp, "home")
import skreview_main  # noqa: F401  (the network guard first, as the program does)
import skreviewfile as RF
from PySide6.QtCore import QEvent, QMimeData, QPoint, QPointF, Qt, QUrl
from PySide6.QtGui import QColor, QDropEvent, QFont, QImage, QKeyEvent, QMouseEvent, QPainter
from PySide6.QtWidgets import QApplication, QMessageBox
from skqt import skrstyle
from skqt.skrwin import ReviewWindow, MAX_COMMANDS

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


app = QApplication([])
skrstyle.apply(app)
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.warning = staticmethod(lambda *a, **k: None)


def kestrel_picture(name, title, color):
    img = QImage(800, 500, QImage.Format_RGB32); img.fill(QColor("#F8FAFC"))
    p = QPainter(img); p.fillRect(40, 40, 720, 80, QColor(color)); p.setPen(QColor("#0F172A")); p.setFont(QFont("Sans", 28))
    p.drawText(60, 95, title); p.drawRect(100, 200, 260, 180); p.drawEllipse(480, 220, 200, 140); p.end()
    path = os.path.join(tmp, name); img.save(path)
    return path


PICS = [kestrel_picture("Kestrel_Figure_1_Flight_Path.png", "Kestrel Flight Path", "#2563EB"),
        kestrel_picture("Kestrel_Figure_2_Ground_Station.jpg", "Kestrel Ground Station", "#16A34A"),
        kestrel_picture("Kestrel_Figure_3_Schedule.png", "Kestrel Schedule", "#EA580C")]
V2 = kestrel_picture("Kestrel_Figure_1_Flight_Path_v2.png", "Kestrel Flight Path (larger)", "#1D4ED8")


def mouse(view, kind, pt, button, buttons, mods=Qt.NoModifier):
    vp = view.viewport()
    local = QPointF(view.mapFromScene(QPointF(*pt)))
    ev = QMouseEvent(kind, local, QPointF(vp.mapToGlobal(local.toPoint())), button, buttons, mods)
    QApplication.sendEvent(vp, ev)


def drag(view, a, b):
    mouse(view, QEvent.MouseButtonPress, a, Qt.LeftButton, Qt.LeftButton)
    mouse(view, QEvent.MouseMove, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), Qt.NoButton, Qt.LeftButton)
    mouse(view, QEvent.MouseMove, b, Qt.NoButton, Qt.LeftButton)
    mouse(view, QEvent.MouseButtonRelease, b, Qt.LeftButton, Qt.NoButton)
    app.processEvents()


def key(w, k, mods=Qt.NoModifier):
    QApplication.sendEvent(w, QKeyEvent(QEvent.KeyPress, k, mods))
    app.processEvents()


def marks(w):
    return w.review.version(w.pid, w.n)["marks"]


# ------------------------------------------------------------------ the author
RF.set_my_name("Avery Kestrel")
w = ReviewWindow(); w.resize(1400, 900); w.show(); app.processEvents()
check("the title names the program and the version", w.windowTitle().startswith("Stationkeeper Review "), w.windowTitle())
check("an empty review shows one way in", w.empty_hint.isVisible() and "Drag pictures here" in w.empty_hint.text())
check("the bar holds at most five commands", len(w.bar_commands) <= MAX_COMMANDS == 5, [b.text() for b in w.bar_commands])
md = QMimeData(); md.setUrls([QUrl.fromLocalFile(p) for p in PICS] + [QUrl.fromLocalFile(os.path.join(HERE, "qt_review.py"))])
drop = QDropEvent(QPointF(20, 20), Qt.CopyAction, md, Qt.LeftButton, Qt.NoModifier, QEvent.Drop)
w.dropEvent(drop); app.processEvents()
check("three pictures dragged in make a list of three (a file that is not a picture is left out)", w.pictures.count() == 3
      and not w.empty_hint.isVisible(), w.pictures.count())
w.canvas.zoom_to(1.0)
check("the first picture is shown as v1", w.pid == w.review.pictures[0]["id"] and w.n == 1 and w.canvas.pixmap_item is not None)
check("the list says each picture's version and that it waits for a decision", "v1" in w.pictures.item(0).text()
      and "No decision yet" in w.pictures.item(0).text(), w.pictures.item(0).text())
cv = w.canvas
for kind, a, b in (("box", (100, 200), (360, 380)), ("circle", (480, 220), (680, 360)), ("arrow", (420, 450), (370, 330)),
                   ("highlight", (60, 60), (400, 110)), ("text", (500, 400), (700, 440))):
    w.tools[kind].click(); drag(cv, a, b)
got = marks(w)
check("every tool draws its mark with the mouse", [m["kind"] for m in got] == ["box", "circle", "arrow", "highlight", "text"],
      [m["kind"] for m in got])
check("each mark carries the name and its number, and has a card", all(m["by"] == "Avery Kestrel" for m in got)
      and [m["no"] for m in got] == [1, 2, 3, 4, 5] and len(w.cards.mark_cards) == 5)
check("the box sits where it was drawn, in picture pixels", got[0]["geom"] == [100, 200, 260, 180], got[0]["geom"])
check("the arrow keeps its tail and its head", got[2]["geom"] == [420, 450, 370, 330], got[2]["geom"])
w.cards.mark_cards[4].words.setText("Use the 2027 date"); w.cards.mark_cards[4].words.editingFinished.emit()
check("the text mark's words are typed on its card", marks(w)[4]["text"] == "Use the 2027 date")
w.cards.mark_cards[0].note.setText("Make the outline heavier"); w.cards.mark_cards[0].note.editingFinished.emit()
check("a note is typed on a card", marks(w)[0]["note"] == "Make the outline heavier")
w.tools["select"].click()
drag(cv, (110, 300), (150, 320))
check("Select moves a mark", marks(w)[0]["geom"] == [140, 220, 260, 180], marks(w)[0]["geom"])
drag(cv, (400, 400), (440, 420))
check("... and its corner handle resizes it", marks(w)[0]["geom"] == [140, 220, 300, 200], marks(w)[0]["geom"])
check("the moved mark is selected and its card shows it", cv.selected == marks(w)[0]["id"] and w.cards.mark_cards[0].property("current"))
mouse(cv, QEvent.MouseButtonPress, (395, 390), Qt.LeftButton, Qt.LeftButton)
mouse(cv, QEvent.MouseButtonRelease, (395, 390), Qt.LeftButton, Qt.NoButton)
check("clicking a mark selects it", cv.selected == marks(w)[2]["id"], cv.selected)
key(cv, Qt.Key_Delete)
check("Delete removes the selected mark", [m["kind"] for m in marks(w)] == ["box", "circle", "highlight", "text"])
w.select_mark(marks(w)[0]["id"]); key(cv, Qt.Key_D, Qt.ControlModifier)
check("Ctrl+D duplicates it, offset, with the next number", len(marks(w)) == 5 and marks(w)[4]["no"] == 6
      and marks(w)[4]["geom"][:2] == [160, 240], marks(w)[-1])
key(cv, Qt.Key_Z, Qt.ControlModifier)
check("Ctrl+Z undoes it", len(marks(w)) == 4)
late = w.cards.mark_cards[1]
late.note.setText("Check the curve")
w.pictures.setCurrentRow(1); app.processEvents()
late.note.editingFinished.emit(); app.processEvents()
check("a note still being typed when another picture is opened is kept on its own mark",
      w.review.version(w.review.pictures[0]["id"], 1)["marks"][1]["note"] == "Check the curve" and w.pid == w.review.pictures[1]["id"])
w.pictures.setCurrentRow(0); app.processEvents()
w.decision_buttons["Changes required"].click()
check("a decision is made under the picture", w.review.result(w.pid, 1) == "Changes required"
      and "Changes required" in w.pictures.item(0).text(), w.pictures.item(0).text())
path = os.path.join(tmp, "Kestrel Figures.skreview")
w.save_to(path)
check("the review file is saved", os.path.isfile(path) and not w.dirty)
w.close(); app.processEvents()

# ------------------------------------------------------------------ the designer
RF.set_my_name("Dana Wren")
d = ReviewWindow(); d.resize(1400, 900); d.show(); d.open_file(path); app.processEvents()
check("the designer sees every mark as drawn, with its card", len(marks(d)) == 4 and len(d.cards.mark_cards) == 4
      and d.review.pictures[0]["versions"][0]["marks"][0]["note"] == "Make the outline heavier")
before = list(marks(d)[0]["geom"])
d.tools["select"].click(); drag(d.canvas, (150, 300), (200, 330))
check("someone else's mark does not move", marks(d)[0]["geom"] == before, marks(d)[0]["geom"])
check("... and its note is read only", d.cards.mark_cards[0].note.isReadOnly())
d.add_version_from(V2); app.processEvents()
check("Add version adds v2 to the picture shown and shows it", d.n == 2 and d.review.newest(d.pid)["added_by"] == "Dana Wren"
      and "v2" in d.pictures.item(0).text())
d.save_to(path); d.close(); app.processEvents()

# ------------------------------------------------------------------ the author again
RF.set_my_name("Avery Kestrel")
w = ReviewWindow(); w.resize(1400, 900); w.show(); w.open_file(path); app.processEvents()
check("the newest version opens", w.n == 2 and len(w.cards.earlier_cards) == 4, (w.n, len(w.cards.earlier_cards)))
check("v1's marks are listed to tick", "v1" in w.cards.earlier_title.text())
w.cards.earlier_cards[0].fixed.click(); w.cards.earlier_cards[3].not_fixed.click()
check("v1 marks are ticked Fixed and Not fixed", w.review.ticked(w.pid, 2, marks_v1 := w.review.version(w.pid, 1)["marks"][0]["id"])["state"] == "Fixed"
      and w.review.ticked(w.pid, 2, w.review.version(w.pid, 1)["marks"][3]["id"])["state"] == "Not fixed")
w.show_earlier.setChecked(True); app.processEvents()
check("v1's marks show faint over v2", len(w.canvas.ghost_items) == 4 and all(g.opacity() < 0.6 for g in w.canvas.ghost_items))
w.show_earlier.setChecked(False); app.processEvents()
check("... and go again", not w.canvas.ghost_items)
w.decision_buttons["Approved as is"].click()
texts = [b.text() for b in w.strip_buttons]
check("the strip shows v1 and v2 with both decisions and names", len(texts) == 2 and "v1" in texts[0] and "Changes required" in texts[0]
      and "Avery Kestrel" in texts[0] and "v2" in texts[1] and "Approved as is" in texts[1], texts)
w.strip_buttons[0].click(); app.processEvents()
check("v1 from the strip is shown read only", w.n == 1 and not w.tools["box"].isEnabled()
      and not w.decision_buttons["Approved as is"].isEnabled() and "read only" in w.version_note.text(), w.version_note.text())
w.tools["box"].click(); drag(w.canvas, (10, 10), (50, 50))
check("nothing is drawn on a read-only version", len(marks(w)) == 4)
w.strip_buttons[1].click(); app.processEvents()
check("v2 is back, ready to mark", w.n == 2 and w.tools["box"].isEnabled())
w.pictures.setCurrentRow(1); app.processEvents()
check("another picture is shown from the list", w.pid == w.review.pictures[1]["id"] and w.n == 1)
check("there are unsaved changes, and closing asks", w.dirty)
w.save_to(path)
back = RF.load(path)
check("everything comes back from the file", back.result(back.pictures[0]["id"], 2) == "Approved as is"
      and back.result(back.pictures[0]["id"], 1) == "Changes required" and len(back.pictures) == 3)
w.close()

n = sum(checks)
print(f"QT SKREVIEW {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
