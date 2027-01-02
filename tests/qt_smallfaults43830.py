"""4.383.0 offscreen, small things seen on screen: a drop-down box has no dark edge round its arrow, in both looks (D118
(3)); the Style Sheet says in full where a name came from (D121 (1)); Styles fits a 1,440 wide screen (D118 (4)).
Made-up names and styles."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import office_pdf as OP
OP.available = lambda: False
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication, QComboBox, QLabel, QVBoxLayout, QWidget
import hangguard
from skqt import design as D
from skqt.mainwin import MainWindow
import techsheet as TS

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def pump(n=6):
    for _ in range(n):
        app.processEvents()


app = QApplication([])
ROOT = os.path.dirname(HERE)
for look in ("light", "dark"):
    D.apply(app, look)
    box = QWidget(); v = QVBoxLayout(box)
    a, c = QComboBox(), QComboBox()
    for x in (a, c):
        x.addItems(["Acronym"]); x.setFixedSize(160, 34); v.addWidget(x)
    box.show(); pump()
    im = c.grab().toImage(); s = im.devicePixelRatio()           # c has no focus: its border is 1 px
    at = lambda x, y: im.pixelColor(int(x * s), int(y * s))
    bare = QColor(D.tokens()["surface"])
    edge = [at(x, y) for x in range(156, 159) for y in range(8, 26)] + [at(x, y) for x in range(140, 156) for y in range(25, 32)]
    bad = [p.name() for p in edge if max(abs(p.red() - bare.red()), abs(p.green() - bare.green()), abs(p.blue() - bare.blue())) > 6]
    check(f"{look}: nothing is drawn at the right and the foot of the box", not bad, sorted(set(bad)))
    arrow = [at(x, y) for x in range(138, 156) for y in range(11, 23)]
    check(f"{look}: the arrow is there", sum(1 for p in arrow if abs(p.lightness() - bare.lightness()) > 40) >= 12)
    box.close()
for spec in ("Stationkeeper.spec", "GraphicsReview.spec"):
    check(f"{spec} ships the arrow", "('assets/drop_arrow.png', 'assets')" in open(os.path.join(ROOT, spec), encoding="utf-8").read())

D.apply(app, "light")
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1440, 860); w.show()
w.settings_page.new_effort({"name": "Kestrel", "path": os.path.join(tmp, "Kestrel", "Kestrel_Effort_List.xlsx"), "first_use": "volume"}); pump()
s = TS.sheet(w.ws); TS.add_right(s, ["Robert Tannerson"], TS.MACRO); TS.add_right(s, ["Dana Okafor"]); TS.save(w.ws, s)
w.go("stylesheet"); pump()
t = w.pages["stylesheet"].proper
said = {t.item(r, 0).text(): t.item(r, 1).text() for r in range(t.rowCount())}
need = max(t.fontMetrics().horizontalAdvance(x) for x in said.values())
check("the Style Sheet has both names", set(said) == {"Robert Tannerson", "Dana Okafor"}, said)
check("where each came from is said in full", t.columnWidth(1) >= need + 6, (t.columnWidth(1), need))
check("and the name keeps its room", t.columnWidth(0) >= t.fontMetrics().horizontalAdvance("Robert Tannerson") + 6 and t.horizontalScrollBar().maximum() == 0)

w.go("styles"); pump()
sp = w.styles_page
for i in range(12):
    sp.new_style(name=f"Body {i}", look={"font": "Arial", "size": 11})
for wide in (1440, 1500, 1920):
    w.resize(wide, 860); pump(8)
    check(f"{wide} wide: the rows are not cut at the side", sp.rows.horizontalScrollBar().maximum() == 0 and sp.wide.horizontalScrollBar().maximum() == 0,
          (sp.rows.horizontalScrollBar().maximum(), sp.wide.horizontalScrollBar().maximum()))
    heads = sorted((x for x in sp.head_box.findChildren(QLabel)), key=lambda x: x.x())
    close = [(a.text(), b.text()) for a, b in zip(heads, heads[1:]) if a.x() + a.fontMetrics().horizontalAdvance(a.text()) + 4 > b.x()]
    check(f"{wide} wide: no heading runs into the next", len(heads) == 8 and not close, close)
n = sum(checks)
print(f"QT SMALL FAULTS 43830 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")

hangguard.end(0 if n == len(checks) else 1)
