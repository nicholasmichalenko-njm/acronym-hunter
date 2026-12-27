"""4.354.1 (error E21, S40 "Both read the same rows"): the Styles page with an effort open. A style captured in Word is one of
the page's styles (it opens, it is counted, it says Added from Macro), the words name the effort's workbook, and the
workbook has the same rows the page shows. Fictional (Kestrel)."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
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
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel"); app.processEvents()
DATA = ED.folder(LIST); os.makedirs(DATA, exist_ok=True)
SAID = []
w.toast = lambda t: SAID.append(t)


def put(kind, added):
    with open(os.path.join(DATA, MC.FILES[kind]), "w", encoding="utf-8") as f:
        json.dump({"format": 1, "added": added}, f)


def banned():
    return {b["find"]: b for b in PRL.load(cfg)["company"]["terms"]["banned"]}


def to_front():
    w.changeEvent(QEvent(QEvent.Type.ActivationChange)); app.processEvents()



def look():
    """The workbook's look, as the window's clock does it."""
    T.effort_tick(w.ws, w.effort_path, "Kestrel")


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
w.go("styles"); app.processEvents()
pg = w.styles_page
put("styles", [{"name": "ZZ Body", "row": {"Type": "Paragraph", "Font": "Arial", "Size (pt)": 10},
                "document": "Kestrel Draft 2.docx", "at": "2026-12-26 09:12:00"}])
w.isActiveWindow = lambda: True
to_front()
check("a style captured in Word shows on the open Styles page at once, as a style", "ZZ Body" in shown() and pg.tab_only_names == [], (list(shown()), pg.tab_only_names))
it = pg.lib.get(shown()["ZZ Body"].data(Qt.UserRole)) if "ZZ Body" in shown() else None
check("... it can be picked", it is not None and bool(shown()["ZZ Body"].flags() & Qt.ItemIsSelectable))
check("... it says where it came from", it is not None and "Added from Macro, Kestrel Draft 2.docx" in pg.lib.get(it["id"])["source"])
check("... and it is counted on both sides", pg.stock["tab"] == 1 and pg.stock[SK.BOTH] == 1 and pg.stock["tab_only"] == 0, pg.stock)
check("the words name the effort's workbook", "the effort's standards workbook" in pg.stock_line.toolTip() and "Global" not in pg.stock_line.toolTip()
      and "the effort's standards workbook" in pg.where_f.toolTip(), pg.stock_line.toolTip())
look()
check("the workbook the macros read has the row", book().get("ZZ Body", {}).get("Font") == "Arial", book())
import styleown as SO
if it is not None:
    SO.save(pg.lib, it["id"], dict(pg.lib.values(it), size=13)); pg.refresh(); app.processEvents(); look()
    check("changed on the page, the workbook follows", book()["ZZ Body"].get("Size (pt)") == 13, book()["ZZ Body"])
from skqt import teamlibview as TV


def type_in(value):
    """A person changes the size in the effort's workbook, in Excel."""
    import openpyxl
    p = T.effort_book_path(LIST, "Kestrel", cfg)
    wb = openpyxl.load_workbook(p); sh = wb["Styles"]; head = [c.value for c in sh[1]]
    sh.cell(next(r for r in range(2, sh.max_row + 1) if sh.cell(r, head.index("Name") + 1).value == "ZZ Body"), head.index("Size (pt)") + 1).value = value
    wb.save(p); os.utime(p, ns=(1, os.stat(p).st_mtime_ns + 5_000_000_000))


def size():
    return PRL.load(cfg)["company"]["style_defs"]["ZZ Body"]["size"]


type_in(15); w.prodstd_page.dirty = True; TV.tick(w)
check("while the Formatting page has changes not saved, the workbook is not read yet (its save would write over it)", size() == 13, size())
w.prodstd_page.dirty = False; TV.tick(w)
check("... and is once they are", size() == 15, size())
app.processEvents()
now = shown().get("ZZ Body")
check("the open Styles page shows it at once", now is not None and pg.lib.values(pg.lib.get(now.data(Qt.UserRole)))["size"] == 15)
from skqt import stylestockview as SV
got = SV.make_file(pg, os.path.join(tmp, "Kestrel styles.docx"))
check("Make a Word file works with an effort open", got is not None and os.path.isfile(got[0]))
import effortset as ES
with ES.as_global():
    check("the Global Standards have none of it", "ZZ Body" not in PRL.load(cfg)["company"].get("style_defs", {}))

w.close()
print(f"QT EFFORT STYLES {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
