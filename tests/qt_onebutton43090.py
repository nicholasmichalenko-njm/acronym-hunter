"""4.309.0 offscreen (the page audit, fixes 2 and 7; claude/stationkeeper-look-and-feel-direction.md): with records in
the effort, a page has at most one orange button and it is the last one on the right of its row; a page with nothing on it
shows one line and its button and no table; Copy Review's orange button is Review until it has run, then Accept.
Fictional (Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt")
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.DATA_DIR = os.path.join(tmp, "data")
import effort as E, workspace as W, office_pdf as OP
OP.available = lambda: False
from PySide6.QtCore import QEvent, QPoint
from PySide6.QtWidgets import QAbstractItemView, QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.warning = staticmethod(lambda *a, **k: None)
import hangguard
from skqt import design as D
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info, flush=True)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 1000); w.show()


def settle(s=0.12):
    t = time.time()
    while time.time() - t < s:
        app.processEvents(); app.sendPostedEvents(None, QEvent.DeferredDelete); time.sleep(0.01)


def seen(b):
    return b.isVisible() and b.isVisibleTo(w)


def buttons(pg):
    return [b for b in pg.findChildren(QPushButton) if seen(b)]


def orange(pg):
    return [b for b in buttons(pg) if b.property("kind") == "primary" and b.isEnabled()]


def last_in_row(pg, b):
    """No other button starts to its right in its row, and it ends at the page's right margin (24 px and a scroll bar)."""
    p = b.mapTo(pg, QPoint(0, 0))
    right = [x.text() for x in buttons(pg) if x is not b and x.mapTo(pg, QPoint(0, 0)).x() > p.x()
             and abs(x.mapTo(pg, QPoint(0, 0)).y() - p.y()) < 20]
    return not right and pg.width() - (p.x() + b.width()) <= 60


def go(key):
    ok = w.go(key); settle()
    return w.stack.currentWidget() if ok else None


def tables(pg):
    return [t for t in pg.findChildren(QAbstractItemView) if seen(t) and t.metaObject().className() in ("QTableWidget", "QListWidget", "QTreeWidget")]


# ---- nothing on the page: one line, its button, no table
pg = go("efforts")
check("Efforts and Programs: the orange button ends its row", [b.text() for b in orange(pg)] == ["Start an effort"] and last_in_row(pg, orange(pg)[0]))
w.open_effort("Kestrel"); settle()
for key, says, button in (("rcheck", "No Word copy to check yet", "Open Prepare"),
                          ("exceptions", "No redline read yet", "Read the redline's changes..."),
                          ("mywork", "No name picked yet", "Pick your name..."),
                          ("truth", "No truths yet", "+ Truth..."),
                          ("markups", "No markups yet", "Put a PDF's comments into my Word file..."),
                          ("audit", "No files to check yet", "Select a Document..."),
                          ("tasks", "No tasks yet", "Add a task..."),
                          ("datacalls", "No data calls yet", "+ Data call"),
                          ("meetings", "No meetings yet", "+ Meeting"),
                          ("deliverables", "No deliverables yet", "+ Deliverable...")):
    pg = go(key)
    e = [x for x in pg.findChildren(D.EmptyState) if x.isVisibleTo(w)]
    check(f"{key}, empty: one line that says so", len(e) == 1 and e[0].title.text().lower() == says.lower(), [x.title.text() for x in e])
    check(f"{key}, empty: its one orange button is {button}", [b.text() for b in orange(pg)] == [button], [b.text() for b in orange(pg)])
    check(f"{key}, empty: no empty table", not tables(pg), [t.metaObject().className() for t in tables(pg)])
pg = go("stylesheet")
check("Style Sheet: a list with nothing on it is a line, not an empty box", not [t for t in tables(pg) if not t.model().rowCount()])

# ---- with records
import datacalls as DC, deliverables as DV, effortrec as RR, meetings as MT, walloftruth as WT
r = RR.Record(w.ws.root)
r.add_task("Draft 1.1", owner="A. Lee", due="2027-01-05")
DC.add(r, "Three past performance write-ups", owner="J. Garcia", due="2027-01-06")
for n in ("Technical Volume", "Pricing Workbook", "Management Volume"):
    DV.add(r, n, owner="A. Lee")
MT.add_meeting(r, "Kickoff", "2026-12-28", "09:00", "10:00")
WT.add(r, "Satellites", "142", context=["satellites"])
r.save(); w.open_effort("Kestrel"); settle(0.3)
for key, want in (("tasks", "Add a task..."), ("datacalls", "+ Data call"), ("meetings", "+ Meeting"), ("truth", "+ Truth..."),
                  ("deliverables", "+ Deliverable..."), ("calendar", "Add a date..."), ("reviews", "Build the packet..."),
                  ("keywords", "+ Keyword...")):
    pg = go(key); got = orange(pg)
    if key == "reviews" and not got:
        continue                                    # no matrix in this effort: the packet waits for one
    check(f"{key}: one orange button, {want}", [b.text() for b in got] == [want], [b.text() for b in got])
    check(f"{key}: it is the last one on the right", bool(got) and last_in_row(pg, got[0]), got and got[0].mapTo(pg, QPoint(0, 0)).x())
pg = go("refs")
check("Words and Terms: one orange button, Add, beside the search (4.336.0; his card 2026-12-23, One page, one table)", [b.text() for b in orange(pg)] == ["Add"],
      [b.text() for b in orange(pg)])

# ---- Copy Review: Review, then Accept
pg = go("techedit")
check("Copy Review, not run: Review is the one", [b.text() for b in orange(pg)] == ["Review"] and last_in_row(pg, pg.b_run), [b.text() for b in orange(pg)])
from docx import Document
f = os.path.join(tmp, "Kestrel draft.docx")
d = Document(); d.add_heading("Technical Approach", 1); d.add_paragraph("We will utilize  the Kestrel bus and leverage our world-class team."); d.save(f)
pg.run(f); pg.t.selectRow(0); settle()
check("Copy Review, run: Accept is the one", len(pg.found) > 0 and [b.text() for b in orange(pg)] == ["Accept"], ([b.text() for b in orange(pg)], len(pg.found)))

print(f"QT ONE BUTTON 43090 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})", flush=True)
hangguard.end(0 if all(checks) else 1)
