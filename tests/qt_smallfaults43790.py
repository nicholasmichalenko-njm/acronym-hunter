"""4.379.0 offscreen (open item 312): the last small faults, on the screen. Each check is named by its row on the open items
page. Fictional (Kestrel, Heron)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt")
tmp = tempfile.mkdtemp(); os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def pump(n=4):
    for _ in range(n):
        app.processEvents()


def until(ok, most=20):
    end = time.monotonic() + most
    while not ok() and time.monotonic() < end:
        app.processEvents(); time.sleep(0.01)
    pump()
    return ok()


def put(name, text):
    p = os.path.join(tmp, name); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(text)
    return p


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1100, 800); w.show()
w.settings_page.new_effort({"name": "Kestrel", "path": os.path.join(tmp, "Kestrel", "Kestrel_Effort_List.xlsx"), "first_use": "volume"}); pump()

# ---------------------------------------------------------------- D3: what was to follow an add that added nothing is not done by the next one
lp = w.library_page; w.go("library"); pump()
after, _exec = [], QDialog.exec
QDialog.exec = lambda self: 0                                # the window is closed without adding
lp.then = lambda made: after.append(made)
lp.add([put("in/one.txt", "The contractor shall fly.")]); until(lambda: not lp.running())
check("D3: the window closed without adding", not lp.lib.docs and lp.then is None, lp.then)
QDialog.exec = _exec
import docintake as DI
plan_, apply_ = DI.plan, DI.apply


def add_(got):
    DI.plan = lambda *_a, **_k: got
    lp.add([put("in/two.txt", "The contractor shall land.")]); until(lambda: not lp.running()); DI.plan = plan_


def full():
    DI.apply = lambda *_a, **_k: (_ for _ in ()).throw(OSError("full"))
    lp.add([put("in/two.txt", "The contractor shall land.")], choices={}); until(lambda: not lp.running()); DI.apply = apply_


for how, end_ in (("stopped", lambda: add_(DI.Stopped())), ("failed", lambda: add_(OSError("away"))),
                  ("stopped by closing the app", lp.drop_read), ("failed while adding", full)):
    lp.then = lambda made: after.append(made)
    end_()
    check(f"D3: ... nor once it {how}", lp.then is None and not after, (lp.then, after))
lp.then = lambda made: after.append(made)
lp.add([put("in/four.txt", "The contractor shall wait.")], choices={}); until(lambda: not lp.running())
check("D3: ... and an add that adds still does", len(after) == 1 and lp.then is None, after)

# ---------------------------------------------------------------- D25: reading a document again when its file is gone says so
from skqt import docmanage as DM
lib = lp.lib; d = next(x for x in lib.docs if "four" in x["name"]); os.remove(lib.path_of(lib.latest(d)))
said, _status = [], w.status
w.status = lambda t, *a, **k: said.append(t) or _status(t, *a, **k)
got = DM.read_again(lp, d); w.status = _status
check("D25: a document whose file is gone, read again: said", got is None and any("not here to read" in t for t in said), said)

# ---------------------------------------------------------------- D103 (6): a row deleted in Excel is said where it matters
import effortbookhold as EH, effortrec as RR
from skqt import effortbookview as BV
rec = RR.Record(w.ws.root); rec.add_task("Book the review room", owner="Pat Lee"); rec.save()
opened, _open = [], BV.open_held
BV.open_held = lambda win, run=True: opened.append(win)
held = {"key": "tasks", "id": "t1", "tab": "Tasks", "label": "Book the review room", "at": "2027-01-04T09:00", "by": "Pat Lee"}
for rows, where, text in (([], "nothing", ""), ([held], "a task", "1 row deleted in Excel is waiting for the proposal manager"),
                          ([dict(held, key="meetings", tab="Meetings")], "a meeting", "1 row deleted in Excel is waiting for the proposal manager")):
    rec = RR.Record(w.ws.root); rec.data["held_in_excel"] = rows; rec.save()
    w.go("home"); pump(); BV.refresh_lines(w); ov = w.overview_page.held_line
    check(f"D103 (6): Overview, {where} deleted in Excel", ov.text() == text and ov.isVisibleTo(w.overview_page) == bool(rows), ov.text())
    w.go("tasks"); pump(); tl = w.tasks_page.held_line
    want = text if where == "a task" else ""
    check(f"D103 (6): Tasks, {where} deleted in Excel", tl.text() == want and tl.isVisibleTo(w.tasks_page) == bool(want), tl.text())
ov.click(); tl.click()
check("D103 (6): each opens the list of them", opened == [w, w], opened)
BV.open_held = _open
rec = RR.Record(w.ws.root); rec.data["held_in_excel"] = []; rec.save()

# ---------------------------------------------------------------- D117 (2): a change on Formatting goes to the workbook soon
from skqt import booksend as BS
soon, _soon = [], BS.soon
BS.soon = lambda win: soon.append(win)
w.go("effortfmt"); pump(); w.effortfmt_page.after()
check("D117 (2): a change on Formatting is written to the workbook soon", soon == [w], soon)
ps = w.prodstd_page; ps.edit_effort(w.effortfmt_page.tid()); pump(); soon.clear()
check("D117 (2): ... and one saved in Every Setting", ps.save() and soon == [w], soon)
BS.soon = _soon

# ---------------------------------------------------------------- D117 (3) and (4): Settings at Size 150%; the picked section in the list
S = w.settings_page; w.go("settings"); pump()
at = {S.section_list.item(i).text(): i for i in range(S.section_list.count())}
for wide in (843, 1440):
    w.resize(wide, 620); pump(6)
    S.section_list.setCurrentRow(at["Efforts"]); pump(6)
    S.cust.setText("C:/Efforts/Kestrel Ground Stations/Customer Documents"); pump()
    need = S.cust.fontMetrics().horizontalAdvance(S.cust.text())
    check(f"D117 (3): at {wide} wide the folder's box has the card's width", S.cust.width() >= (250 if wide == 843 else need), (S.cust.width(), need))
    check(f"D117 (3): at {wide} wide the whole path is in the box's tip", S.cust.toolTip() == S.cust.text(), S.cust.toolTip())
    S.section_list.setCurrentRow(at["General"]); pump(6)
    fm = S.tz_other.fontMetrics().horizontalAdvance(S.tz_other.placeholderText())
    check(f"D117 (3): at {wide} wide the other time zone's box shows its words", S.tz_other.width() >= fm + 8, (S.tz_other.width(), fm))
    check(f"D117 (3): at {wide} wide nothing goes past the edge", S.scrolls[at["General"]].horizontalScrollBar().maximum() == 0)


def apart(a, b):
    """WCAG contrast of two colors."""
    def lum(c):
        v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in (c.redF(), c.greenF(), c.blueF())]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


for look in ("light", "dark"):
    S.set_look(look); pump(6); S.section_list.setCurrentRow(at["General"]); pump(4)
    img = S.section_list.viewport().grab().toImage(); k = img.devicePixelRatio()
    r, other = (S.section_list.visualItemRect(S.section_list.item(at[x])) for x in ("General", "People"))
    left = img.pixelColor(int((r.left() + 1) * k), int(r.center().y() * k)); plain = img.pixelColor(int((other.left() + 1) * k), int(other.center().y() * k))
    check(f"D117 (4): the picked section stands out in the {look} look", apart(left, plain) >= 3, (left.name(), plain.name(), apart(left, plain)))
S.set_look("light"); pump()

# ---------------------------------------------------------------- E35: a note at the window's foot while a long file is read
from skqt import closing as CL
t = w.toaster; t.show_text("1 added to the library", ms=60000); pump()
check("E35: a note is drawn plainly, not through an effect that draws the window again", t.isVisible() and not t.eff.isEnabled())
CL._quick(t, True)
try:
    t.timer.stop(); t._fade(); pump()
    check("E35: ... and goes at once while a file is read", not t.isVisible() and not t.eff.isEnabled())
finally:
    CL._quick(t, False)
t.show_text("Saved", ms=60000); t.timer.stop(); t._fade()
check("E35: ... and fades when nothing is read", t.eff.isEnabled() and until(lambda: not t.isVisible(), 3) and not t.eff.isEnabled())

# ---------------------------------------------------------------- D24: the Styles page's columns
import stylelib as SL
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QLabel
was = w.size(); w.resize(1500, 950); w.go("styles"); pump()
SP_ = w.styles_page
for n, typ, look in (("Lead In", "character", {"bold": True}), ("Table Heading", "paragraph", {"based_on": "Normal"})):
    SL.new_style(SP_.lib, n, typ, look, {})
SP_.fill_rows(); pump(); pump()
row = SP_.rows.itemWidget(SP_.rows.item(0)); seen = SP_.rows.viewport().width()
cut = []
for i in range(SP_.rows.count()):
    for x in SP_.rows.itemWidget(SP_.rows.item(i)).findChildren(QLabel):
        if not x.text() or x.textFormat() == Qt.RichText:
            continue
        need = max(x.fontMetrics().horizontalAdvance(p) for p in (x.text().split() if x.wordWrap() else x.text().split("\n")))
        if need > x.contentsRect().width() or x.mapTo(SP_.rows.viewport(), QPoint(need, 0)).x() > seen:
            cut.append((x.text(), need, x.contentsRect().width()))
check("D24: no words of a style's row are cut in a window of 1,500 by 950", not cut, cut)
heads = {x.text(): x.mapTo(SP_.wide.widget(), QPoint(0, 0)).x() for x in SP_.head_box.findChildren(QLabel)}
size = row.findChild(QLabel, "styleSize").mapTo(SP_.wide.widget(), QPoint(0, 0)).x()
check("D24: ... and each heading stands over its column", abs(heads["Size"] - size) <= 2, (heads, size))
w.resize(was)

# ---------------------------------------------------------------- D2: after an effort is closed it opens again, and archives
w.efforts_page.refresh(); w.close_effort(); pump()
check("D2: a closed effort opens again from its card", w.efforts_page.open("Kestrel") and w.ws is not None)
w.close_effort(); pump()
check("D2: ... and archives when none is open", w.efforts_page.archive("Kestrel", True) and (w.efforts.get("Kestrel") or {}).get("archived"))

# ---------------------------------------------------------------- D33 (c): First Use in a program says a program's words
import programs as PG
from skqt import programsview as PV
name = PG.create(w.efforts, A.DATA_DIR, "Osprey"); PV.open_program(w, name); pump()
pg = w.draftacr_page
pg.refresh(); pump()
words = " ".join(e.title.text() + " " + e.body_text for e in (pg.empty, getattr(pg, "prog_empty", None)) if e is not None and e.isVisibleTo(pg))
check("D33 (c): a program's First Use with nothing to read does not speak of volumes", "program" in words and "volume" not in words.lower(), words)

print(("SMALL FAULTS QT 43790 PASS" if all(checks) else "SMALL FAULTS QT 43790 FAIL"), f"({sum(checks)}/{len(checks)})", flush=True)
from hangguard import end
end(0 if all(checks) else 1)
