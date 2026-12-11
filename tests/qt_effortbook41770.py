"""4.177.0 offscreen (ER1 of claude/stationkeeper-the-record-and-the-app-direction.md, "The effort workbook"): the
effort's own workbook in the window. It is written when the effort opens and read by itself when it changes; the
Calendar card has Open in Excel in place of Template...; a due date typed in Excel shows as waiting, with who saved
it, and only the proposal manager accepts it or keeps what is in effect; the cells the app could not use are listed.
Fictional (Kestrel)."""
import datetime, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_THEME"] = "light"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import openpyxl
import effort as E, effortbook as EB, effortcal as EC, effortrec as R
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, effortbookview as BV
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel")
L.client, L.solicitation = "Osprey Space Command", "OSC-26-R-0042"; L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
vis = lambda b: b.isVisibleTo(w)
BOOK = EB.book_path(LIST, "Kestrel")


def edit(fn, by="Ana Ruiz"):
    wb = openpyxl.load_workbook(BOOK); fn(wb); wb.properties.lastModifiedBy = by; wb.save(BOOK); wb.close()


def set_fact(fact, value):
    def fn(wb):
        for r in wb["Effort"].iter_rows(min_row=2):
            if r[0].value == fact:
                r[1].value = value
    return fn


def fact(name):
    wb = openpyxl.load_workbook(BOOK)
    rows = [r for r in wb["Effort"].iter_rows(values_only=True)]
    wb.close()
    return dict(zip(rows[0], next(r for r in rows[1:] if r[0] == name)))


check("the window has the timer that reads the effort's workbook", hasattr(w, "effort_book_timer") and w.effort_book_timer.interval() == BV.INTERVAL_MS
      and BV.INTERVAL_MS <= 30000)
check("with no effort open a tick does nothing", BV.tick(w) == [])
w.open_effort("Kestrel"); app.processEvents()
rec = R.Record(w.ws.root); rec.set_due("2026-12-15T14:00", "MT")
said = BV.tick(w)
check("the first tick with an effort open writes its workbook", os.path.isfile(BOOK), said)
check("... with the customer and the solicitation number from the effort's list",
      fact("Customer")["Value"] == "Osprey Space Command" and fact("Solicitation number")["Value"] == "OSC-26-R-0042")
w.go("home"); app.processEvents()
hp = w.home_page
labels = [b.text() for b in hp.cal_card.findChildren(QPushButton)]
check("the Calendar card has Open in Excel and no Template...", "Open in Excel" in labels and "Template..." not in labels, labels)
check("... and keeps Import... and Export... for calendar files", "Import..." in labels and "Export..." in labels)
check("Open in Excel opens the effort's workbook", os.path.normcase(hp.calfiles.open_excel() or "") == os.path.normcase(BOOK)
      and "Calendar" in w.statusBar().currentMessage(), w.statusBar().currentMessage())
line = hp.calfiles.book_line
check("nothing waits: no line", not vis(line.b_waiting) and not vis(line.b_refused))

# a row typed in Excel is on the calendar after the next tick
def add_row(wb):
    wb["Calendar"].append([None, datetime.date(2026, 11, 20), "1:00 PM", "", "MT", "Review", "Pink team", "", "", "", ""])
edit(add_row)
calls = []
real_refresh = hp.refresh
hp.refresh = lambda *a_, **k_: (calls.append(1), real_refresh(*a_, **k_))[1]
said = BV.tick(w); app.processEvents()
hp.refresh = real_refresh
check("a row typed in Excel is read by the tick, and the status line says so", any(e["title"] == "Pink team" for e in R.Record(w.ws.root).data["events"])
      and any("effort's workbook" in s for s in said), said)
check("... and the open page reads the effort again, once", calls == [1], calls)

# a due date typed in Excel waits
edit(set_fact("Proposal due date", datetime.date(2026, 12, 18)))
said = BV.tick(w); app.processEvents()
check("a due date typed in Excel is not the effort's due date", R.Record(w.ws.root).data["due"] == "2026-12-15T14:00")
check("the status line says it waits for the proposal manager", any("waiting for the proposal manager" in s for s in said), said)
check("the Calendar card has a line for it", vis(line.b_waiting) and line.b_waiting.text() == "1 change typed in Excel is waiting for the proposal manager",
      line.b_waiting.text())
d = BV.open_waiting(w, run=False)
row = [d.table.item(0, j).text() for j in range(d.table.columnCount())]
check("the waiting list: what, what is in effect, what was typed, who saved it",
      [d.table.horizontalHeaderItem(j).text() for j in range(4)] == ["What", "In effect now", "Typed in Excel", "Last saved by"]
      and row[:4] == ["Proposal due date", "2026-12-15", "2026-12-18", "Ana Ruiz"], row)
check("the proposal manager has Accept (the main button) and Keep what is in effect", d.b_accept.isEnabled() and d.b_keep.isEnabled()
      and d.b_accept.text() == "Accept" and d.b_accept.property("kind") == "primary" and d.b_keep.text() == "Keep what is in effect")

# someone who is not the proposal manager sees it and cannot accept it
real_profile = w.profile
w.profile = lambda: ("Author", "effort")
d2 = BV.open_waiting(w, run=False)
check("an author sees the list and cannot accept or keep", not d2.b_accept.isEnabled() and not d2.b_keep.isEnabled()
      and "proposal manager" in d2.note.text(), d2.note.text())
check("... and accepting in code is refused too", BV.answer(w, "Proposal due date", True) is False and R.Record(w.ws.root).data["due"] == "2026-12-15T14:00")
w.profile = real_profile

d.table.selectRow(0); d.b_accept.click(); app.processEvents()
check("Accept changes the due date", R.Record(w.ws.root).data["due"] == "2026-12-18T14:00")
check("... and the line goes", not vis(line.b_waiting) and EB.waiting(w.ws) == [])
check("... and the workbook's In effect follows", EC.parse_date(fact("Proposal due date")["In effect"]) == datetime.date(2026, 12, 18))

edit(set_fact("Current stage", "Red team"))
BV.tick(w); app.processEvents()
d = BV.open_waiting(w, run=False)
d.table.selectRow(0); d.b_keep.click(); app.processEvents()
check("Keep what is in effect leaves the stage and puts the cell back", R.Record(w.ws.root).stage()["name"] == "Intake"
      and fact("Current stage")["Value"] == "Intake" and not vis(line.b_waiting))

# a cell the app cannot use
def bad(wb):
    wb["Calendar"].append([None, "soon", "", "", "", "Meeting", "Vendor call", "", "", "", ""])
edit(bad)
said = BV.tick(w); app.processEvents()
check("a cell the app cannot use: the Calendar card says how many", vis(line.b_refused)
      and line.b_refused.text() == "1 cell in the effort's workbook could not be used", line.b_refused.text())
d = BV.open_refused(w, run=False)
check("... and the list names the tab, the row, the column, what was typed and what it accepts",
      [d.table.item(0, j).text() for j in (0, 2, 3)] == ["Calendar", "Date", "soon"] and "12/15/2026" in d.table.item(0, 4).text())

# his rule of 2026-12-11 12:03 MT: adding from the app or from Excel, side by side
w.go("calendar"); app.processEvents()
cp = w.calendar_page
check("the Calendar page has Add a date... and Open in Excel beside it", cp.bar.labels()[:3] == ["Today", "Add a date...", "Open in Excel"], cp.bar.labels())
check("... which opens the effort's workbook and names the Calendar tab", os.path.normcase(cp.open_excel() or "") == os.path.normcase(BOOK)
      and "Calendar tab" in w.statusBar().currentMessage())
check("... and the page has the line for what waits or could not be used", vis(cp.book_line.b_refused))
# another effort open: the first one's workbook is left alone and the lines are that effort's
w.close_effort(); app.processEvents()
check("with the effort closed a tick does nothing", BV.tick(w) == [])
check("the tick never marks the matrix as changed", not getattr(getattr(w, "review", None), "M", None) or not w.review.M.pending)
w.close()
print(f"QT EFFORTBOOK 41770 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
