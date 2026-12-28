"""4.364.0 offscreen (open item 282; his picks 2026-12-27 on the pressure test's results page): page layouts.
I6 "One More menu per page": Styles, Formatting, Quick Parts and Templates have one bar, one More, and one way in while they
are empty. I8 "Keep main buttons on the screen": bars wrap, and no page is wider than its room in a window of 1024 by 700.
Fictional (Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E, menufocus as MF, workspace as W, office_pdf as OP
OP.available = lambda: False
from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QAbstractButton, QApplication, QMessageBox, QPushButton, QWidget
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.warning = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt.commandbar import CommandBar
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n1.2 Risk")
app = QApplication([]); D.apply(app)


def pump(n=6):
    for _ in range(n):
        app.processEvents(); time.sleep(0.005)


# ---- I8: a bar with less room than its buttons need
holder = QWidget(); from PySide6.QtWidgets import QVBoxLayout
hv = QVBoxLayout(holder); bar = CommandBar(); hv.addWidget(bar); hv.addStretch(1)
for t in ("Bring in an Outline...", "Choose the Word Template...", "Order Under Each Heading..."):
    bar.add(t, lambda: None)
bar.more("Something else", lambda: None); main = bar.primary("Make the Setup", lambda: None)
holder.resize(1200, 300); holder.show(); pump()
ys = {b.y() for b in bar.commands + [bar.b_more]}
check("with room, a bar is one row with its main button at the right edge", len(ys) == 1 and bar.width() - main.geometry().right() <= 2,
      (ys, main.geometry(), bar.width()))
check("... and More follows the other buttons", bar.commands[2].geometry().right() < bar.b_more.x() < main.x())
holder.resize(420, 300); pump()
check("I8: with less room it wraps, and every button is whole inside it", len({b.y() for b in bar.commands}) > 1
      and all(b.x() >= 0 and b.geometry().right() < bar.width() and b.geometry().bottom() < bar.height() and b.width() >= b.minimumSizeHint().width()
              for b in bar.commands + [bar.b_more]), [(b.text(), b.geometry()) for b in bar.commands] + [bar.geometry()])
check("... the main button still at the right", bar.width() - main.geometry().right() <= 2, (main.geometry(), bar.width()))
from PySide6.QtWidgets import QPushButton, QWidget
from skqt.flow import FlowLayout
fw = QWidget(); fl = FlowLayout(fw); fb = [QPushButton(x) for x in ("One", "Two", "Three", "First")]
for x in fb[:2]:
    fl.addWidget(x)
fl.addStretch(); fl.addWidget(fb[2]); fl.insertWidget(0, fb[3]); fw.resize(900, 60); fw.show(); pump(3)
near = fb[1].x() - fb[0].geometry().right(); far = fb[2].x() - fb[1].geometry().right()
check("a control put in ahead of a gap leaves the gap where it was", far > near, (near, far))
fw.close()
holder.close()

w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show()
w.open_effort("Kestrel"); pump(20)
sb = w.std_bar


def mores(page):
    """Every More button on the screen: the page's and the bar's over it."""
    return [b for top in (page, sb) for b in top.findChildren(QAbstractButton) if b.isVisible() and b.text().strip(". ") == "More"]


def entries(b):
    b.menu().aboutToShow.emit()
    return [a.text() for a in b.menu().actions() if a.isVisible() and a.text()]


def words(page, text):
    return [b for top in (page, sb) for b in top.findChildren(QPushButton) if b.isVisible() and b.text().lower() == text.lower()]


# ---- I6: one bar, one More, one Bring In
want = {"styles": ["Bring in from Another Set...", "New set...", "Open the Folder", "Other Templates"],
        "effortfmt": ["Reference text in the setup...", "Open the Folder", "Other Templates"],
        "designs": ["Bring in from Another Set...", "New part set...", "Open the Folder", "Other Templates"],
        "templates": ["Effort Profiles...", "Page Layouts and Numbering...", "Open the Folder"], "formatstd": []}
for step, has in want.items():
    w.go(step); pump()
    got = mores(w.pages[step])
    check(f"I6: {step} has one More", len(got) == 1, len(got))
    low = [x.lower() for x in entries(got[0])] if got and has else []
    check(f"... with everything the page and its template line had ({step})", all(x.lower() in low for x in has), low)
    said = [b.text() for b in [sb.b_add, sb.b_bring, sb.b_excel] + (sb.joined[step].commands if step in sb.joined else []) if b.isVisible()]
    check(f"... at most five buttons beside More ({step})", len(said) <= 5, said)
    check(f"... and one bar of commands ({step})", not [b for b in w.pages[step].findChildren(CommandBar) if b.isVisible()])
for step in ("styles", "designs"):
    w.go(step); pump()
    check(f"I6: {step} with nothing in it offers Bring In once", len(words(w.pages[step], "Bring in from a Word file...")) == 1,
          len(words(w.pages[step], "Bring in from a Word file...")))
w.go("templates"); pump()
check("I6: Templates with none yet offers Add once", len(words(w.named_page, "Add...")) == 1)
w.go("styles"); pump()
sp = w.styles_page
sp.new_style("Kestrel Body"); pump()
check("I6: once there is a style, Bring In is on the bar, once", sp.empty.isHidden() and sb.b_bring.isVisible()
      and len(words(sp, "Bring in from a Word file...")) == 1)
check("... Rename and Make a Word File are on the same bar", sp.b_rename.isVisible() and sb.isAncestorOf(sp.b_rename) and sb.isAncestorOf(sp.b_file))
w.go("rules"); pump()
check("... and none of it stays on the bar of another page", not sp.bar.isVisible() and not sb.tpl.isVisible())
w.go("home"); w.go("styles"); pump()
check("... it is back with its page", sp.bar.isVisible() and len(mores(sp)) == 1)

# ---- I8: a window of 1024 by 700 (Size 150% on a 1920 by 1080 screen leaves 1280 by 720)
w.resize(1024, 700); pump(20)
off, seen, wide, gone = MF.hidden({}), [], [], []


def right_edge(b):
    """How far the button reaches past the room of anything it is in (pixels)."""
    r = b.mapTo(w, QPoint(0, 0)).x() + b.width()
    over, p = 0, b.parentWidget()
    while p is not None and p is not w:
        over = max(over, r - (QWidget.mapTo(p, w, QPoint(0, 0)).x() + QWidget.width(p)))
        p = p.parentWidget()
    return over


for key, pg in w.pages.items():
    if key in off or pg in seen or not w.go(key):
        continue
    pump()
    if not pg.isVisible():                               # its name opens another page now
        continue
    seen.append(pg)
    area = pg.parentWidget()                             # the viewport the page sits in (adaptive.PageStack)
    if QWidget.width(pg) > area.width():
        wide.append(f"{key}: {QWidget.width(pg)} in {area.width()}")
    for b in (b for top in (pg, sb) for b in top.findChildren(QPushButton)):
        if b.isVisible() and b.property("kind") == "primary" and right_edge(b) > 1:
            gone.append(f"{key}: {b.text()} by {right_edge(b)}")
check("every page was opened", len(seen) >= 40, len(seen))
check("I8: no page is wider than its room", not wide, wide)
check("I8: every main button is on the screen", not gone, gone)

w.go("overview"); pump(10)
ov = w.pages["overview"]
check("I8: in a small window the Overview's cards are one under the other", ov.cust.y() > ov.stand.y() + ov.stand.height() - 1, (ov.stand.geometry(), ov.cust.geometry()))
w.resize(1500, 950); pump(20)
check("... and side by side again when there is room", ov.cust.x() > ov.stand.geometry().right(), (ov.stand.geometry(), ov.cust.geometry()))

w.close()
print(f"QT LAYOUTS {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1) if hasattr(hangguard, "end") else sys.exit(0 if all(checks) else 1)
