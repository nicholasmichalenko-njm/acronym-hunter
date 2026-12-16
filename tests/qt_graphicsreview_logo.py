"""Graphics Review shows the company logos the same way Stationkeeper does (his ask 2026-12-15 11:08 MT: "I need the same
for the graphics review app. Place for logo"; 11:05 MT: "Don't want it to be a setting, I want to be able to place it
in the app files"). The logos are the files in assets/brand (logo_01.png to logo_03.png), read by branding.baked_logos
and bundled by GraphicsReview.spec; they show at the top of the Files panel on a white plate. No logo file: no plate.
There is no way to add one inside the program. Logos are made here (fictional), and never go to git."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
tmp = tempfile.mkdtemp()
os.environ["SK_REVIEW_HOME"] = os.path.join(tmp, "home")
import graphicsreview_main as G  # noqa: E402
import branding  # noqa: E402
import grstore  # noqa: E402
from PySide6.QtGui import QColor, QImage  # noqa: E402
from PySide6.QtWidgets import QApplication, QLabel  # noqa: E402

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


app = QApplication([])
G.dark(app)
from skqt.grwin import ReviewWindow  # noqa: E402

# a program folder with two logos placed in its assets\brand, as the built program has
prog = os.path.join(tmp, "prog"); brand = os.path.join(prog, "assets", "brand"); os.makedirs(brand)
for n, c in ((1, "#1F5FAD"), (2, "#C2410C")):
    img = QImage(600, 200, QImage.Format_ARGB32); img.fill(QColor(c)); img.save(os.path.join(brand, "logo_%02d.png" % n))
open(os.path.join(brand, "notes.txt"), "w").write("not a logo")
sys._MEIPASS = prog
check("the program's logos are the ones in its assets\\brand", [os.path.basename(p) for p in branding.baked_logos()]
      == ["logo_01.png", "logo_02.png"], branding.baked_logos())

store = grstore.Store(os.path.join(tmp, "s")); store.set_me("Pat Author")
w = ReviewWindow(store, "test"); w.show(); app.processEvents()
plate = w.files.logos
pics = [l for l in plate.findChildren(QLabel) if l.pixmap() is not None and not l.pixmap().isNull()]
check("the Files panel shows a logo plate", plate.isVisible())
check("... with both logos, in order", len(pics) == 2, len(pics))
check("... each fits the panel", all(l.pixmap().width() <= 240 and l.pixmap().height() <= 64 for l in pics))   # 4.202.0: up to 64 high for two or three
check("the plate sits above FILES", w.files.layout().indexOf(plate) == 0)
check("the plate is white, as on Stationkeeper's menu", "#FFFFFF" in plate.styleSheet().upper())
w.close()
# 4.202.0: Graphics Review is always dark, so a logo's dark file wins and sits on the panel itself (a white logo shows)
img = QImage(600, 600, QImage.Format_ARGB32); img.fill(QColor("#FFFFFF")); img.save(os.path.join(brand, "logo_01_dark.png"))
w = ReviewWindow(store, "test"); w.show(); app.processEvents()
plate = w.files.logos
check("a logo's dark file wins in Graphics Review", os.path.basename(plate.paths[0]) == "logo_01_dark.png", plate.paths)
check("... with no white plate behind it", "transparent" in plate.styleSheet())
w.close()
os.remove(os.path.join(brand, "logo_01_dark.png"))
os.remove(os.path.join(brand, "logo_01.png")); os.remove(os.path.join(brand, "logo_02.png"))
img = QImage(600, 600, QImage.Format_ARGB32); img.fill(QColor("#C2410C")); img.save(os.path.join(brand, "logo_01.png"))
w = ReviewWindow(store, "test"); w.show(); app.processEvents()
pm = w.files.logos.labels[0].pixmap()
check("one square logo fills the space (128 by 128)", (pm.width(), pm.height()) == (128, 128), (pm.width(), pm.height()))
w.close()

# no logos placed: no plate, and nothing to add one with
sys._MEIPASS = os.path.join(tmp, "bare"); os.makedirs(sys._MEIPASS)
real = branding.baked_dir
branding.baked_dir = lambda: ""
w2 = ReviewWindow(store, "test"); w2.show(); app.processEvents()
check("with no logo files there is no plate", not w2.files.logos.isVisible())
check("there is no button to add a logo", not [b for b in w2.findChildren(QLabel) if "logo" in (b.text() or "").lower()])
w2.close()
branding.baked_dir = real
del sys._MEIPASS

spec = open(os.path.join(ROOT, "GraphicsReview.spec"), encoding="utf-8").read()
check("the build bundles assets\\brand logos into Graphics Review", "assets/brand" in spec and "logo_" in spec)
ign = open(os.path.join(ROOT, ".gitignore"), encoding="utf-8").read()
check("a logo placed in assets\\brand never goes to git", "assets/brand/logo_*" in ign)
readme = open(os.path.join(ROOT, "assets", "brand", "README.txt"), encoding="utf-8").read()
check("the folder's note says Graphics Review shows them too", "Graphics Review" in readme)

n = sum(checks)
print(f"QT GRAPHICSREVIEW LOGO {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
