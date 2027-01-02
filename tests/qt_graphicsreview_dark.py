"""Graphics Review is dark like Stationkeeper (his ask 2026-12-15 10:26 MT: "Graphics review needs to be in dark mode like
stationkeeper"). Its colors come from Stationkeeper's own design system (skqt/design.py, the DARK tokens and the
style sheet), not a set of its own: the window, header, panels and cards are dark, the Files panel is Stationkeeper's
navy menu color, words read on every surface (WCAG 2.1 AA), and no white panel is left. Pictures are made here
(fictional)."""
import os, re, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ.pop("SK_THEME", None)
tmp = tempfile.mkdtemp()
os.environ["SK_REVIEW_HOME"] = os.path.join(tmp, "home")
import graphicsreview_main as G  # noqa: E402
import grmodel as M  # noqa: E402
import grstore  # noqa: E402
from PySide6.QtGui import QColor, QImage, QPalette  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402
from skqt import design as D  # noqa: E402

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


app = QApplication([])
check("the program has one dark look and no light one", hasattr(G, "dark") and not hasattr(G, "light"))
G.dark(app)
T = D.DARK
pal = app.palette()
check("the window color is Stationkeeper's dark background", pal.color(QPalette.Window).name().upper() == T["bg"].upper(),
      pal.color(QPalette.Window).name())
check("text is Stationkeeper's dark-theme text", pal.color(QPalette.WindowText).name().upper() == T["text"].upper())
check("inputs sit on Stationkeeper's dark surface", pal.color(QPalette.Base).name().upper() == T["surface"].upper())
check("the app uses Stationkeeper's style sheet", app.styleSheet() == D.qss(T))

from skqt import grstyle as S  # noqa: E402
check("Graphics Review's colors are Stationkeeper's dark tokens", S.TOKENS is D.DARK)
check("the Files panel is Stationkeeper's navy menu", S.NAVY.upper() == T["rail"].upper())

# words read on every surface they sit on
pairs = [("text on the page", T["text"], T["bg"]), ("text on a panel", T["text"], T["surface"]),
         ("muted words on a panel", T["muted"], T["surface"]), ("a file's name on its card", S.CARD_TEXT, S.CARD),
         ("a file's number on its card", S.CARD_MUTED, S.CARD), ("names in the Decision List", "#ced4da", S.NAVY)]
for word in M.DECISIONS + [M.NO_DECISION]:
    bg, fg = S.DECISION_FILL[word]
    pairs.append(("the %s button" % word, fg, bg))
    pairs.append(("%s in the Decision List" % word, S.DECISION_TEXT[word], S.NAVY))
for c in M.COLORS:                                # a person's color as their name's words in a thread
    pairs.append(("a name in %s on a thread" % c, S.readable(c), T["surface2"]))
    pairs.append(("a name in %s on the folded thread card" % c, S.readable(c), T["surface"]))
check("a light person color is left as it is", S.readable("#ffd43b").lower() == "#ffd43b")
for name, fg, bg in pairs:
    c = D.contrast(fg, bg)
    check("%s reads (AA)" % name, c >= 4.5, "%.2f" % c)

# no white or light panel is left in Graphics Review's own code
light = re.compile(r"background:\s*(#[0-9a-f]{6})", re.I)
left = []
for f in ("grstyle.py", "grwin.py", "grfiles.py", "grthreads.py", "grdialogs.py"):
    src = open(os.path.join(ROOT, "skqt", f), encoding="utf-8").read()
    left += ["%s: %s" % (f, m.group(0)) for m in light.finditer(src) if QColor(m.group(1)).lightness() > 180
             and "logoPlate" not in src[src.rfind("\n", 0, m.start()):m.start()]]   # the logo plate is white, as Stationkeeper's
check("no light background is written in Graphics Review's screens", not left, left)

# the window itself, painted
from skqt.grwin import ReviewWindow  # noqa: E402
img = QImage(400, 300, QImage.Format_RGB32); img.fill(QColor("#F8FAFC"))
pic = os.path.join(tmp, "Kestrel_Concept.png"); img.save(pic)
store = grstore.Store(os.path.join(tmp, "s")); store.set_me("Pat Author")
w = ReviewWindow(store, "test"); w.show(); app.processEvents()
w.upload([pic]); w.drawn("box", [10, 10, 50, 30]); app.processEvents()
shot = w.grab().toImage()


def dark_at(x, y):
    return QColor(shot.pixel(x, y)).lightness() < 80


check("the header is dark", dark_at(w.width() - 300, 12 + w.menuBar().height()))
check("the Comments panel is dark", dark_at(w.width() - 40, w.height() - 40))
check("the Files panel is dark", dark_at(20, w.height() - 40))
check("the picture keeps its own colors on the dark surround", QColor(shot.pixel(w.width() // 2, w.height() // 2)).lightness() > 200)


def drawn(btn, text):
    """How many pixels of the button, with these words on it, are not its background."""
    was = btn.text(); btn.setText(text); img = btn.grab().toImage(); btn.setText(was)
    back = img.pixel(1, 1)
    return sum(img.pixel(x, y) != back for x in range(2, img.width() - 2) for y in range(2, img.height() - 2))


check("the effort's name has its own arrow", "\u25be" in w.effort_btn.text(), w.effort_btn.text())
check("and no second one is drawn over it (D122)", drawn(w.effort_btn, "") == 0, drawn(w.effort_btn, ""))
w.close()

n = sum(checks)
print(f"QT GRAPHICSREVIEW DARK {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
