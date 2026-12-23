"""4.310.0 offscreen (the page audit, fixes 3, 9 and 10; claude/stationkeeper-look-and-feel-direction.md): Setup's preview
is on white paper in the dark look, its words readable; Deliverables shows the effort's own first, with what the customer's
documents name folded to one line; Rules keeps the page margin and Calendar's month bar is quiet. Fictional (Kestrel)."""
import os, re, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt", SK_THEME="dark")
tmp = tempfile.mkdtemp(); os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import deliverables as DL, effort as E, hangguard
from PySide6.QtCore import QEvent, QPoint
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication, QPushButton, QWidget
from skqt import design as D, mainwin as MW

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info, flush=True)


def lum(c):
    v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in (c.redF(), c.greenF(), c.blueF())]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def ratio(a, b):
    a, b = sorted((lum(QColor(a)), lum(QColor(b))), reverse=True)
    return (a + .05) / (b + .05)


app = QApplication([]); D.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR); LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); w.open_effort("Kestrel")


def pump(n=6):
    for _ in range(n):
        app.processEvents(); app.sendPostedEvents(None, QEvent.DeferredDelete)


# ---- Setup's preview
pane = next(p for p in w.pages.values() if hasattr(p, "preview_pane")).preview_pane
pane.view.resize(500, 300); pane.view.setHtml("")
img = pane.view.grab().toImage()
paper = img.pixelColor(img.width() // 2, img.height() // 2)
check("Setup's preview is on white paper in the dark look", paper.name() == "#ffffff", paper.name())
src = open(os.path.join(os.path.dirname(HERE), "setuppreview.py"), encoding="utf-8").read()
cols = set(re.findall(r"color:(#[0-9A-Fa-f]{6})", src))
check("every color the app gives its words reads on white (4.5 to 1)", cols and all(ratio(c, "#FFFFFF") >= 4.5 for c in cols),
      {c: round(ratio(c, "#FFFFFF"), 1) for c in cols})

# ---- Deliverables
w.go("deliverables"); pump()
pg = w.stack.currentWidget()
named = [{"key": f"k{i}", "subject": f"Attachment J-{i}", "value": f"Attachment J-{i}", "doc": "Section L", "version": "Original"} for i in range(1, 10)]
DL.suggestions = lambda rec, rows: list(named)
DL.add(pg.ctx.rec, "Technical Volume", owner="A. Lee"); pg.refresh(); pump()


def seen(t):
    return [b for b in pg.findChildren(QPushButton) if b.isVisibleTo(w) and b.text() == t]


check("what the customer names is one line, not a list", pg.sugg_line.isVisibleTo(w) and pg.sugg_line.text() == "The customer names 9 more"
      and not pg.sugg.isVisibleTo(w) and not seen("Not ours"), pg.sugg_line.text())
check("the effort's own deliverables start above it", pg.board_split.mapTo(pg, QPoint(0, 0)).y() < pg.sugg_line.mapTo(pg, QPoint(0, 0)).y())
check("... and lines up with them at the left", pg.sugg_line.mapTo(pg, QPoint(0, 0)).x() <= pg.board_split.mapTo(pg, QPoint(0, 0)).x() + 2)
check("the panel beside the board fits with nothing picked: no scroll bar", pg.detail.horizontalScrollBar().maximum() == 0,
      pg.detail.horizontalScrollBar().maximum())
pg.sugg_line.click(); pump()
check("a click opens the list, each with Add and Not Ours", pg.sugg.isVisibleTo(w) and len(seen("Add")) == 9 and len(seen("Not ours")) == 9,
      (len(seen("Add")), len(seen("Not ours"))))
named.pop(); pg.refresh(); pump()
check("it stays open while they are gone through, and the count follows", pg.sugg.isVisibleTo(w) and "8 more" in pg.sugg_line.text(), pg.sugg_line.text())
pg.sugg_line.click(); pump()
check("another click folds it", not pg.sugg.isVisibleTo(w))
del named[1:]; pg.refresh(); pump()
check("one reads as one", pg.sugg_line.text() == "The customer names 1 more", pg.sugg_line.text())
named.clear(); pg.refresh(); pump()
check("with none, there is no line", not pg.sugg_line.isVisibleTo(w))

# ---- spacing
w.go("rules"); pump()
r = w.rules_page
card = r.summary.parentWidget()
while card.parentWidget() is not r:
    card = card.parentWidget()
check("Rules keeps the page margin on both sides", card.x() >= D.SPACE["xl"] - 1 and r.width() - card.geometry().right() - 1 >= D.SPACE["xl"] - 1, card.geometry())
w.go("calendar"); pump()
cal = w.stack.currentWidget().cal
bar = cal.findChild(QWidget, "qt_calendar_navigationbar")
im = bar.grab().toImage(); c = im.pixelColor(im.width() // 6, im.height() // 2)
t = D.tokens()
check("Calendar's month bar is quiet: the panel's color, not the accent", c.name() == t["surface2"].lower(), (c.name(), t["accent"]))
check("... and its month reads (4.5 to 1)", ratio(t["text"], c.name()) >= 4.5, c.name())
arrow = cal.findChild(QWidget, "qt_calendar_nextmonth").grab().toImage()
best = max(ratio(arrow.pixelColor(x, y).name(), c.name()) for x in range(arrow.width()) for y in range(arrow.height()))
check("... and so do its arrows (3 to 1)", best >= 3, round(best, 1))
was = D.tokens()["text"]
os.environ.pop("SK_THEME"); D.apply(app, "light"); pump()
arrow = cal.findChild(QWidget, "qt_calendar_nextmonth").grab().toImage()
c = bar.grab().toImage().pixelColor(im.width() // 6, im.height() // 2)
best = max(ratio(arrow.pixelColor(x, y).name(), c.name()) for x in range(arrow.width()) for y in range(arrow.height()))
check("... also right after the look is changed", D.tokens()["text"] != was and best >= 3, (round(best, 1), c.name(), was))
os.environ["SK_THEME"] = "dark"; D.apply(app, "dark"); pump()
import time
from skqt.motion import RailMarker
m = w.findChild(RailMarker)
for key in ("rules", "calendar", "drafts"):
    w.go(key); end = time.time() + 1.2
    while time.time() < end:
        app.processEvents(); time.sleep(0.02)
    b = m.group.checkedButton()
    check(f"the menu's marker ends on the page's own row ({key})", m.geometry() == m.target(b), (m.geometry(), b.text()))
n = sum(checks)
print("OK" if n == len(checks) else "FAILED", f"{n}/{len(checks)}", flush=True)
hangguard.end(0 if n == len(checks) else 1)
