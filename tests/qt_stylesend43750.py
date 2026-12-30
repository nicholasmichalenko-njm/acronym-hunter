"""4.375.0 (error E40, PC night of 2026-12-29): a style changed on Styles reaches the effort's standards workbook, which Word's
macros read, soon after it is saved, when the person leaves for Word, and when the window closes; not only on the
two-minute check. Unsaved changes on Formatting don't hold it back, unless someone changed the workbook. The box above the
list says the new size at once. Fictional (Kestrel)."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_TEAMLIB_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
import effortdata as ED, teamlib as T, macrocapture as MC, prodrules as PRL, stylestock as SK

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
from skqt import teamlibview as TV
TV.tick = lambda *a, **k: []                             # the check at opening and every two minutes is not on trial
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel"); app.processEvents()
DATA = ED.folder(LIST); os.makedirs(DATA, exist_ok=True)
SAID = []
w.toast = lambda t: SAID.append(t)


def put(kind, added):
    with open(os.path.join(DATA, MC.FILES[kind]), "w", encoding="utf-8") as f:
        json.dump({"format": 1, "added": added}, f)


def to_front():
    w.changeEvent(QEvent(QEvent.Type.ActivationChange)); app.processEvents()



def book():
    import openpyxl
    p = T.effort_book_path(LIST, "Kestrel", cfg)
    sh = openpyxl.load_workbook(p)["Styles"]
    head = [c.value for c in sh[1]]
    return {r[head.index("Name")]: dict(zip(head, r)) for r in sh.iter_rows(min_row=2, values_only=True) if r[head.index("Name")]}


def shown():
    return {pg.lib.base_of(pg.lib.get(pg.rows.item(i).data(Qt.UserRole))): pg.rows.item(i) for i in range(pg.rows.count())
            if pg.rows.item(i).data(Qt.UserRole)}


from PySide6.QtCore import Qt


def size():
    return book().get("ZZ Body", {}).get("Size (pt)")


from PySide6.QtCore import Qt
w.go("styles"); app.processEvents()
pg = w.styles_page
put("styles", [{"name": "ZZ Note", "row": {"Type": "Paragraph", "Font": "Arial", "Size (pt)": 9},
                "document": "Kestrel Draft 2.docx", "at": "2026-12-26 09:12:00"},
               {"name": "ZZ Body", "row": {"Type": "Paragraph", "Font": "Arial", "Size (pt)": 13},
                "document": "Kestrel Draft 2.docx", "at": "2026-12-26 09:12:00"}])
w.isActiveWindow = lambda: True
to_front()
from skqt import booksend as BS, offthread as OT
import time
w.effort_book_timer.stop()
T.effort_tick(w.ws, w.effort_path, "Kestrel")
check("the workbook starts with the style as Word gave it", size() == 13, size())


def change(n):
    i = next(x for x in pg.row_ids if pg.lib.base_of(pg.lib.get(x)) == "ZZ Body")
    pg.select(i)
    pg.review(i, dict(pg.lib.values(pg.lib.get(i)), size=n))
    app.processEvents()


def wait(n, s=6):
    end = time.time() + s
    while size() != n and time.time() < end:
        app.processEvents(); time.sleep(0.02)
    return size() == n


change(14)
check("the box above the list says the new size at once", "14 pt" in pg.strip.name.text() + pg.strip.pick.currentText(), (pg.strip.name.text(), pg.strip.pick.currentText()))
check("a style saved on Styles is in the workbook a moment later", wait(14), size())

w.book_soon.stop(); w.book_soon.setInterval(3600000)     # from here nothing is written unless it is asked for
change(15)
BS.left(w, Qt.ApplicationState.ApplicationActive)
check("coming to the front writes nothing", size() == 14, size())
BS.left(w, Qt.ApplicationState.ApplicationInactive)
check("leaving for Word writes it before Word reads it", size() == 15, size())

w.prodstd_page.dirty = True
change(16)
BS.send(w)
check("unsaved changes on Formatting don't hold it back", size() == 16, size())
check("... and they are still unsaved", w.prodstd_page.dirty)

p = T.effort_book_path(LIST, "Kestrel", cfg)
import openpyxl
wb = openpyxl.load_workbook(p); sh = wb["Styles"]; hd = [c.value for c in sh[1]]
row = next(r for r in sh.iter_rows(min_row=2) if r[hd.index("Name")].value == "ZZ Note")
row[hd.index("Font")].value = "Georgia"; wb.save(p)
change(17)
SAYS = []; w.status = lambda t: SAYS.append(t)
BS.send(w)
check("a workbook someone changed waits while Formatting has unsaved changes", size() == 16 and book()["ZZ Note"]["Font"] == "Georgia", book())
check("... and the status line says so", any("Formatting" in t for t in SAYS), SAYS)
n = len(SAYS); BS.send(w)
check("... once", len(SAYS) == n, SAYS)
w.prodstd_page.dirty = False
BS.send(w)
check("... then both changes are kept", size() == 17 and book()["ZZ Note"]["Font"] == "Georgia", book())
check("... and Styles shows what was read", pg.lib.values(pg.lib.get(shown()["ZZ Note"].data(Qt.UserRole)))["font"] == "Georgia")

real, OT.busy = OT.busy, lambda host: True
w.book_soon.setInterval(300); change(18); BS.send(w)
check("nothing is written while a job runs", size() == 17, size())
OT.busy = real
check("... it is written after the job", wait(18), size())

w.book_soon.stop(); w.book_soon.setInterval(3600000)
hold = T._effort_write
def locked(*a, **k): raise PermissionError("open in Excel")
T._effort_write = locked
change(19); SAYS.clear(); BS.send(w)
check("a workbook open in Excel is said, and the change waits", any("open in Excel" in t for t in SAYS) and size() == 18, (SAYS, size()))
T._effort_write = hold

change(20)
w.close(); app.processEvents()
check("closing the window writes what is waiting", size() == 20, size())

print(f"{sum(checks)}/{len(checks)} passed")
import hangguard
hangguard.end(0 if all(checks) else 1)
