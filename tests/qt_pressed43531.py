"""4.353.1 (D53) The buttons, pressed. A button tells what it runs whether it is checked (False). Where that has an optional
first answer (a path, a name, a day), False was taken for it, and the window that asks never opened: Export to Excel on
Matrix, and more made the same way. The other tests called what the button runs, so none pressed it. Fictional content."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, ROOT)
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["AH_TEST"] = "1"; os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import docxw, effort as E, setupmake as SM
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog, QInputDialog, QMenu, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt.mainwin import MainWindow

checks, asked, errors = [], [], []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def named(w, words):
    return next(b for b in w.findChildren(QPushButton) if b.text() == words)


def press(b):
    """Press it. Returns (what it asked, what went wrong)."""
    asked.clear(); errors.clear(); b.click(); app.processEvents()
    return list(asked), list(errors)


answer = {"file": "", "folder": "", "open": "", "text": ("", False)}     # what the person answers; "" is Cancel
QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (asked.append("save"), (answer["file"], ""))[1])
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (asked.append("open"), (answer["open"], ""))[1])
QFileDialog.getExistingDirectory = staticmethod(lambda *a, **k: (asked.append("folder"), answer["folder"])[1])
QInputDialog.getText = staticmethod(lambda *a, **k: (asked.append("text"), answer["text"])[1])

cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel"); app.processEvents()
M = SM.start(os.path.join(EDIR, "Kestrel_Compliance_Matrix.xlsx"), "Kestrel",
             "Volume I Technical\n1.1 Technical Approach\nVolume II Management\n2.1 Program Management")
w.set_matrix(M, new=True); app.processEvents()
sys.excepthook = lambda t, e, tb: errors.append(f"{t.__name__}: {e}")
outs = lambda: {f for f in os.listdir(tmp)}

# ---------------------------------------------------------------- the exports: ask where, then write the file
mp, cp, sp = w.matrix_page, w.matrix_page.lm, w.setups_page.builder
for name, b, file in (("Matrix > Export to Excel...", mp.bar.main, "m.xlsx"), ("Export the crosswalk...", named(cp, "Export the crosswalk..."), "x.xlsx")):
    answer["file"] = ""; got = press(b)
    check(f"{name} asks where to save", got == (["save"], []), got)
    answer["file"] = os.path.join(tmp, file); got = press(b)
    check(f"{name} writes the file", got == (["save"], []) and file in outs(), got)
got = press(named(sp, "Export the setup..."))
check("Export the setup... asks for the folder", got == (["folder"], []), got)
answer["folder"] = os.path.join(tmp, "setup"); got = press(named(sp, "Export the setup..."))
check("... and writes a document per volume", got == (["folder"], []) and len(os.listdir(answer["folder"])) >= 2, got)
import setupdoc as SD
was, SD.changes_since_last = SD.changes_since_last, lambda _M: [{"any": 1}]        # something changed since that export
answer["file"] = ""; got = press(named(sp, "Export changes only...")); SD.changes_since_last = was
check("Export changes only... asks where to save", got == (["save"], []), got)

# ---------------------------------------------------------------- Matrix > Design: Add a column...
n = mp.cols.count(); answer["text"] = ("Risk owner", True); got = press(named(mp, "Add a column..."))
check("Add a column... asks for its heading and adds it", got == (["text"], []) and mp.cols.count() == n + 1, got)

# ---------------------------------------------------------------- the outline from a Word document
from skqt.structure import StructurePage
st = next(iter(w.findChildren(StructurePage)), None) or StructurePage(w)
d = docxw.Doc(); d.heading("Osprey Approach", 1); d.para("Fictional."); d.save(os.path.join(tmp, "outline.docx"))
answer["open"] = os.path.join(tmp, "outline.docx"); got = press(named(st, "Word outline..."))
check("Word outline... asks for the document and reads its headings", got == (["open"], []) and "Osprey Approach" in st.text.toPlainText(), got)

# ---------------------------------------------------------------- the header and footer builder: Add a line
from skqt.hfbuilder import HFBuilder
hf = HFBuilder(None, {}, "header", "body")
n = hf.lines.rowCount(); got = press(hf.add_line_btn)
check("Add a line adds an empty line", got == ([], []) and hf.lines.rowCount() == n + 1 and hf.cell()["lines"][-1]["text"] == "", (got, hf.cell()))

# ---------------------------------------------------------------- a stage's date: the calendar opens
from skqt import stagesedit as STE
opened = []


class Menu(QMenu):                                               # the calendar's own menu, not left open here
    def exec(self, *a):
        opened.append(self)


STE.QMenu = Menu
cell = STE.WhenCell("2026-12-25"); got = press(cell.btn)
check("a stage's date opens the calendar", len(opened) == 1 and got == ([], []), (opened, got))

# ---------------------------------------------------------------- a button made in a loop runs with its own answer, not False
seen = []
for k in ("one", "two"):
    press(D.button(k, None, lambda k=k: seen.append(k)))
check("a button made in a loop keeps its own answer", seen == ["one", "two"], seen)


class Page:
    def ask(self, path=None):
        seen.append(path)

    def on(self, on):
        seen.append(on)


seen.clear(); pg = Page()
b = D.button("Ask", None, pg.ask); press(b)
c = D.button("Show", None, pg.on); c.setCheckable(True); press(c); press(c)
check("what has an optional answer gets none; what needs the tick still gets it", seen == [None, True, False], seen)

print(f"QT PRESSED43531 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
import hangguard; hangguard.end(0 if all(checks) else 1)
