"""4.202.0: the company logo spot (his words 2026-12-16): "Ignore the need for a logo. Just put a line in the settings of
the app that tells me where to put it in the app files if I need to add it." "I'd like to have ... a logo on dark mode
and a logo for the light mode, so they're both visible regardless of what the user chooses." "I'm fine with the
600-pixel width and height restriction. But I'm inclined to put a square logo there, and I would want it to fill the
space a little bit better." Logos are made here (fictional colors only)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A  # noqa: E402
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import branding as BR  # noqa: E402
from PySide6.QtGui import QColor, QImage  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402
from skqt import design as D  # noqa: E402

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def logo(folder, name, w, h, color):
    img = QImage(w, h, QImage.Format_ARGB32); img.fill(QColor(color)); p = os.path.join(folder, name); img.save(p); return p


# ---- the names: logo_01.png for both looks, logo_01_dark.png and logo_01_light.png for one look
d = os.path.join(tmp, "names"); os.makedirs(d)
for n in ("logo_01.png", "logo_01_dark.png", "logo_01_light.png", "logo_02_dark.png", "logo_03.png", "logo_04.png", "notes.txt"):
    logo(d, n, 60, 60, "#1F5FAD") if n.endswith(".png") else open(os.path.join(d, n), "w").write("x")
names = lambda dark: [os.path.basename(p) for p in BR._logo_files(d, dark)]
check("dark look: each slot's dark file first", names(True) == ["logo_01_dark.png", "logo_02_dark.png", "logo_03.png"], names(True))
check("light look: each slot's light file, then the plain one, then the dark one",
      names(False) == ["logo_01_light.png", "logo_02_dark.png", "logo_03.png"], names(False))
check("no look given (a team pack): the plain file first", names(None) == ["logo_01.png", "logo_02_dark.png", "logo_03.png"], names(None))
check("at most three logos, logo_01 to logo_03", len(names(True)) == 3)
check("a dark file sits on the dark menu; every other on the white plate",
      BR.on_dark("x/logo_01_dark.png") and not BR.on_dark("x/logo_01_light.png") and not BR.on_dark("x/logo_01.png"))
check("no folder: no logos, no error", BR._logo_files(os.path.join(tmp, "none"), True) == [])
sys._MEIPASS = os.path.join(tmp, "prog")
check("where the logo goes: assets\\brand in the program files", BR.logo_folder() == os.path.join(tmp, "prog", "assets", "brand"))
del sys._MEIPASS
check("... in the program folder when run from the source", BR.logo_folder() == os.path.join(ROOT, "assets", "brand"))

app = QApplication([]); D.apply(app)
from PySide6.QtWidgets import QFrame, QHBoxLayout  # noqa: E402
from skqt import logoplate as LP  # noqa: E402

# ---- a square logo fills the space
sq = logo(tmp, "logo_01.png", 600, 600, "#C2410C")
wide = logo(tmp, "logo_02.png", 600, 150, "#1F5FAD")
plate = QFrame(); plate.setObjectName("logoPlate"); row = QHBoxLayout(plate)
labs = LP.fill(plate, row, [sq], 196)
pm = labs[0].pixmap()
check("one square logo shows 128 by 128 (it was 44 by 44)", (pm.width(), pm.height()) == (128, 128), (pm.width(), pm.height()))
labs = LP.fill(plate, row, [wide], 196)
check("one wide logo fills the width", labs[0].pixmap().width() == 196 and labs[0].pixmap().height() == 49,
      (labs[0].pixmap().width(), labs[0].pixmap().height()))
labs = LP.fill(plate, row, [sq, wide], 196)
check("two logos share the width, up to 64 high", all(l.pixmap().height() <= 64 and l.pixmap().width() <= 93 for l in labs)
      and labs[0].pixmap().height() == 64)
check("filling again empties the row first", len([1 for i in range(row.count()) if row.itemAt(i).widget()]) == 2)
check("plain logos: a white plate", "#FFFFFF" in plate.styleSheet().upper())
dk = logo(tmp, "logo_01_dark.png", 300, 300, "#FFFFFF")
labs = LP.fill(plate, row, [dk], 196)
check("a dark-look logo: no white plate behind it, so a white logo shows", "transparent" in plate.styleSheet()
      and "#FFFFFF" not in labs[0].styleSheet().upper())
labs = LP.fill(plate, row, [dk, wide], 196)
check("mixed: the plain logo gets its own white box, the dark one none", "transparent" in plate.styleSheet()
      and "#FFFFFF" not in labs[0].styleSheet().upper() and "#FFFFFF" in labs[1].styleSheet().upper())

# ---- Stationkeeper: the menu follows the look, and Settings says where the logo goes
from skqt.mainwin import MainWindow  # noqa: E402
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
prog = os.path.join(tmp, "program"); brand = os.path.join(prog, "assets", "brand"); os.makedirs(brand)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show(); app.processEvents()
check("no logo: nothing at the top of the menu", not w.rail_brand.plate.isVisibleTo(w))
w.go("settings"); w.settings_page.jump(w.settings_page.branding_card); app.processEvents()
bc = w.settings_page.branding_card
sys._MEIPASS = prog
bc.refresh()
txt = bc.where.text()
check("Settings has one line saying where to put the logo, with the folder", brand in txt and "logo_01.png" in txt
      and "restart" in txt.lower(), txt)
check("... and the names for the dark and light looks", "logo_01_dark.png" in txt and "logo_01_light.png" in txt)
check("... and the size: up to 600 pixels", "600 pixels" in txt)
check("no logo is not a problem: no warning, nothing about who builds it", not bc.note.isVisibleTo(w)
      and "No company logo" not in txt and "build" not in txt.lower(), bc.note.text())
logo(brand, "logo_01_dark.png", 600, 600, "#FFFFFF"); logo(brand, "logo_01_light.png", 600, 600, "#0F1E33")
BR.baked_dir = lambda: brand
D.apply(app, "dark"); D.retheme(); app.processEvents()
check("dark look: the menu shows the dark logo, filling the space",
      [os.path.basename(p) for p in w.rail_brand.paths] == ["logo_01_dark.png"]
      and w.rail_brand.labels[0].pixmap().height() == 128 and w.rail_brand.plate.isVisibleTo(w), w.rail_brand.paths)
D.apply(app, "light"); D.retheme(); app.processEvents()
check("light look: the menu changes to the light logo at once",
      [os.path.basename(p) for p in w.rail_brand.paths] == ["logo_01_light.png"], w.rail_brand.paths)
bc.refresh()
check("Settings shows the logo in use", bc.row.count() == 2)
w.close()
del sys._MEIPASS

n = sum(checks)
print(f"QT LOGOLOOKS42020 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
