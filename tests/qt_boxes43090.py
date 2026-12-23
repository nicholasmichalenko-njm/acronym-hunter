"""4.309.0 (FA-1, the page audit's fixes 1 and 8; claude/stationkeeper-look-and-feel-direction.md, "The page audit"): an
empty check box or option button is seen (its outline at least 3 to 1 on every ground, light and dark, in a table too);
the menu lights where you are: on Efforts and Programs and on My Work the effort box is lit and no entry is; no entry
carries a dot for the stage (his card 2026-12-22 21:44 MT, "Remove them")."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_MOTION"] = "0"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.DATA_DIR = os.path.join(tmp, "data")
import effort as E, workspace as W, office_pdf as OP
OP.available = lambda: False
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QCheckBox, QLabel, QRadioButton, QTableWidget, QTableWidgetItem
from skqt import design as D

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def best(widget, ground, size=22):
    """The strongest contrast with the ground among the pixels where the box is drawn (the left of the widget)."""
    im = widget.grab().toImage()
    got = 1.0
    for x in range(min(size, im.width())):
        for y in range(im.height()):
            got = max(got, D.contrast(im.pixelColor(x, y).name(), ground))
    return got


app = QApplication([])
for look in ("dark", "light"):
    os.environ["SK_THEME"] = look
    D.apply(app)
    t = D.tokens()
    for ground in ("bg", "surface", "surface2"):
        check(f"{look}: an empty box's outline is 3 to 1 on {ground}", D.contrast(t["box"], t[ground]) >= 3, D.contrast(t["box"], t[ground]))
    for T in (QCheckBox, QRadioButton):
        b = T(""); b.resize(24, 24); b.setStyleSheet(f"background:{t['surface']}"); b.show(); app.processEvents()
        check(f"{look}: an empty {T.__name__} is seen", best(b, t["surface"]) >= 3, best(b, t["surface"]))
        off = b.grab().toImage()
        b.setChecked(True); app.processEvents()
        im = b.grab().toImage()
        check(f"{look}: a ticked {T.__name__} is filled in the accent", any(im.pixelColor(x, y).name().upper() == t["accent"].upper()
              for x in range(im.width()) for y in range(im.height())))
        check(f"{look}: ... and does not look like an empty one", im != off)
        b.close()
    tb = QTableWidget(1, 1); tb.horizontalHeader().hide(); tb.verticalHeader().hide(); tb.setFrameShape(QTableWidget.NoFrame)
    it = QTableWidgetItem(""); it.setCheckState(Qt.Unchecked); tb.setItem(0, 0, it); tb.setShowGrid(False)
    tb.resize(60, 30); tb.show(); app.processEvents()
    check(f"{look}: an empty box in a table is seen", best(tb.viewport(), t["surface"]) >= 3, best(tb.viewport(), t["surface"]))
    tb.close()

os.environ["SK_THEME"] = "dark"
from skqt.mainwin import MainWindow
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Kestrel")
D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel"); app.processEvents()


def lit():
    return [k for k, b in w.step_btns.items() if b.isChecked()]


w.go("library"); app.processEvents()
check("Documents lights Documents, not the effort box", lit() == ["library"] and not w.rail_effort.property("here") and w.rail_marker.isVisible(), lit())
for key in ("efforts", "mywork"):
    w.go(key); app.processEvents()
    check(f"{key}: the effort box is lit and no entry is", lit() == [] and w.rail_effort.property("here") is True, lit())
    check(f"{key}: the marker goes too", not w.rail_marker.isVisible())
w.go("settings"); app.processEvents()
check("Settings lights Settings again", lit() == ["settings"] and not w.rail_effort.property("here") and w.rail_marker.isVisible(), lit())
w.step_btns["library"].click(); app.processEvents()
check("one entry lit at a time after that", lit() == ["library"], lit())
check("no entry carries a dot for the stage", not any(l.width() == 8 and l.height() == 8 for b in w.step_btns.values() for l in b.findChildren(QLabel))
      and not any("Tools for" in b.toolTip() for b in w.step_btns.values()))
from skqt.roleview import RolesCard
check("... and Settings no longer offers one", not any("stage" in c.text().lower() for c in RolesCard(w).findChildren(QCheckBox)))
print(f"QT BOXES 4.309.0 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
