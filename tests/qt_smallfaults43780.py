"""4.378.0 offscreen (open item 311): small faults written down over earlier releases, on the screen. Each check is named by
its row on the open items page. Fictional (Kestrel, Heron)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt")
tmp = tempfile.mkdtemp(); os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, frame as FR, startfiles as SF
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def pump(n=3):
    for _ in range(n):
        app.processEvents()


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1100, 800); w.show()

# ---------------------------------------------------------------- D113: one window starts an effort, with or without files
opened = []
_exec = SF.StartFiles.exec
SF.StartFiles.exec = lambda self: opened.append((self.windowTitle(), self.files_btn.isVisibleTo(self))) and 0


def start():
    m = FR.effort_menu(w)
    next(a for a in m.actions() if a.text() == "Start an effort...").trigger(); pump()


start()
check("D113: Start an effort... with nothing open: the window that takes files", opened == [("Start an Effort", True)], opened)
deep = os.path.join(tmp, *[f"A long made-up folder name for the Heron effort {i}" for i in range(4)], "Heron")
w.settings_page.new_effort({"name": "Heron", "path": os.path.join(deep, "Heron_Effort_List.xlsx"), "first_use": "volume"}); pump()
start()
check("D113: ... and with an effort open", len(opened) == 2 and opened[1] == opened[0], opened)
w.efforts_page.add_effort(); pump()
check("D113: + Add an Effort with one open: the same window", len(opened) == 3, opened)
SF.StartFiles.exec = _exec

# ---------------------------------------------------------------- D112: a long Saved In path shows whole
w.go("record"); pump()
lab = w.record_page.saved_in
for wide in (1500, 1100, 800, 1500):
    w.resize(wide, 800); pump()
    need = lab.fontMetrics().boundingRect(0, 0, lab.width(), 9999, 0x1000, lab.text()).height()      # Qt.TextWordWrap
    check(f"D112: {wide} wide, every line of Saved In shows", lab.height() >= need > lab.fontMetrics().height() and lab.height() < need + 30, (lab.height(), need))

# ---------------------------------------------------------------- D88: an acronym list that does not open is said once
from skqt import acronympage as AP
pg = w.acronym_page if hasattr(w, "acronym_page") else w.pages["acronyms"]
w.go("acronyms"); pump()
tries, said = [], []
_open, _status = AP.PDP.open_session, w.status


def broken(*_a, **_k):
    tries.append(1); raise OSError("shared")


AP.PDP.open_session = broken
w.status = lambda t, *a, **k: said.append(t) or _status(t, *a, **k)
pg.load(); pump()
check("D88: a list that cannot be opened is tried once and said once", len(tries) == 1 and said.count("The effort's acronym list could not be opened.") == 1, (len(tries), said))
pg.refresh(); pump()
check("D88: the next look tries it again, once", len(tries) == 2, len(tries))
AP.PDP.open_session, w.status = _open, _status
pg.refresh(); pump()
check("D88: ... and it opens when it can", pg.session is not None)

# ---------------------------------------------------------------- D108 (3): a workbook open in Excel is written soon after it closes
import teamlib as T, effort as E
from skqt import booksend as BS
os.environ["SK_TEAMLIB_TEST"] = "1"
book = T.effort_book_path(w.effort_path, w.effort_name, T._effort_cfg()); os.makedirs(os.path.dirname(book), exist_ok=True)
sent, _send = [], BS.send
BS.send = lambda win: sent.append(1) or "written"
lock = E.lock_file(book); open(book, "ab").close(); open(lock, "w").close()
BS.wait(w)
check("D108 (3): an open workbook is looked at again soon", w.book_wait.isActive() and w.book_wait.interval() <= 5000)
check("D108 (3): ... still open: nothing is written, and it looks again", BS.again(w) == "waiting" and w.book_wait.isActive() and not sent, sent)
os.remove(lock)
check("D108 (3): ... closed: it is written", BS.again(w) == "written" and sent == [1], sent)
w.book_wait.stop(); BS.send = _send; os.environ.pop("SK_TEAMLIB_TEST")

# ---------------------------------------------------------------- D50 (1): two previews of one page copy are both told
from PySide6.QtCore import QObject, Signal
from skqt import findtext as FT


class Wait(QObject):
    done = Signal(str)


t, told = Wait(), []
fv = QObject(); keep_again, FT._again = FT._again, lambda f: told.append(f)
t.done.connect(FT._Again(fv).again); t.done.emit("x.docx")
check("D50 (1): the second preview is told when the page copy is ready", told == [fv], told)
FT._again = keep_again

# ---------------------------------------------------------------- D80: light and dark; D52: a long Detail; D107 (5): Shred's own list; D75
import docversions as DV, docxw, redlinedoc as RD, redlineprep as RP, toollists as TL
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem
from skqt import docpicker as DP, namewrap, quickmarkups as QM, redlineview as RV, toolpick as TP


def docx(name, text):
    d = docxw.Doc(); d.para(text); p = os.path.join(tmp, name); d.save(p); return p


class Work:
    marks = []


pv = RV.PageView(); Work.doc = RD.Doc(docx("Page.docx", "Kestrel flies.")); pv.show_work(Work); pv.show()
lab = D.label("<a href='x'>Open the Word copy</a>", "muted"); lab.show(); pump()


def link():
    im = lab.grab().toImage()
    return min((abs(im.pixelColor(x, y).red() - c.red()) + abs(im.pixelColor(x, y).blue() - c.blue()) for c in [app.palette().color(QPalette.Link)]
                for x in range(im.width()) for y in range(im.height())))


for look in ("dark", "light"):
    D.apply(app, look); pump()
    check(f"D80: {look}: the page keeps its own font, and a link has that look's color", pv.document().defaultFont().families() == RV.fonts().families() and link() < 12, (pv.document().defaultFont().families(), link()))
pv.close(); lab.close()

fc = w.pages.get("finalcheck") or __import__("skqt.finalcheckpage", fromlist=["x"]).FinalCheckPage(w)
tree = next(t for t in fc.findChildren(QTreeWidget) if t.columnCount() == 4)
top = QTreeWidgetItem(["Volume I", "", ""]); tree.addTopLevelItem(top)
long = QTreeWidgetItem(["Outline", "Fail", "Not sure which heading is ours: " + "2.1 Risk Management is \u201cManagement Overview\u201d or \u201cHow We Retire Surprises\u201d. " * 3, ""]); top.addChild(long)
short = QTreeWidgetItem(["Outline", "Fail", "Fine", ""]); top.addChild(short); top.setExpanded(True)
fc.resize(1000, 700); fc.show(); pump()
check("D52: a long Detail is shown whole, on more lines", tree.visualItemRect(long).height() >= 2 * tree.visualItemRect(short).height() - 8, (tree.visualItemRect(long).height(), tree.visualItemRect(short).height()))

lib = DV.Library(w.ws.p("documents")).load(); one, _v = lib.add(docx("Section L.docx", "The offeror shall fly."), [{"x": "The offeror shall fly."}], doc_name="Section L")
asked = {}
_choose, _put = DP.choose, DP.add_from_pc
DP.add_from_pc = lambda page, tool, paths=None, then=None: then([one["id"]])
DP.window = lambda *_a, **_k: type("W", (), {"exec": lambda s: 0, "adding": True, "picked": lambda s: []})()
TP.choose(w.assign_page, "shred")
check("D107 (5): a file added from this PC in Shred is on Shred's own list", TL.on(w.ws, "shred") == [one["id"]], TL.on(w.ws, "shred"))
DP.add_from_pc = _put

mine = docx("Volume II.docx", "Kestrel rests."); copy = RP.word_copy(mine, os.path.join(tmp, "Redlines"))["path"]
check("D75: a copy the app prepared: the file it was made from, this one, or neither", [QM.which(w.assign_page, copy, a) for a in (QM.FIRST_FILE, QM.THIS_ONE, "")] == [mine, copy, ""]
      and QM.which(w.assign_page, mine) == mine)

print(("SMALL FAULTS QT 43780 PASS" if all(checks) else "SMALL FAULTS QT 43780 FAIL"), f"({sum(checks)}/{len(checks)})", flush=True)
from hangguard import end
end(0 if all(checks) else 1)
