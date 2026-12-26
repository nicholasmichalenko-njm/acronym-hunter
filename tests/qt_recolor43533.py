"""4.353.3 offscreen (open item D58, 18): a change of colors, or of light and dark, no longer stops the window for 20
seconds. One style sheet was put in place of another, and Qt then works every widget out again once for each widget it
sits in. The old one is taken off first and the style is set once, so each is worked out once. Counted, not only timed:
how often Qt asks the style about the widgets. Every page still follows. Fictional content."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
hangguard.arm("QT RECOLOR 43533")
import app_gui as A
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import appearance as AP, design as D, motion as MO
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info, flush=True)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
asks = [0]
hint = MO._Style.styleHint


def counted(self, *a, **k):
    asks[0] += 1
    return hint(self, *a, **k)


MO._Style.styleHint = counted                          # before the style is made: Qt keeps the first answer to "is it overridden"
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.settings_page.new_effort({"name": "Heron", "path": os.path.join(tmp, "Efforts", "Heron", "Heron_Effort_List.xlsx"), "first_use": "volume"})
for k in ("library", "assign", "acronyms", "rules", "settings"):
    w.go(k); app.processEvents()
q = app.styleSheet()
asks[0] = 0; app.setStyleSheet(""); app.setStyleSheet(q); once = asks[0]        # the sheet off and on: each widget once
style = app._sk_style
page = w.settings_page
for name, run in (("light", lambda: AP.set_look(page, "light")), ("dark", lambda: AP.set_look(page, "dark")), ("other colors", lambda: AP.set_colors(page, "slate"))):
    asks[0] = 0; t = time.time(); run(); took = time.time() - t
    check(f"{name}: every widget is worked out about once, not once for each it sits in", 0 < asks[0] < once * 1.6, (asks[0], once, round(took, 2)))
check("the style itself is set once", app._sk_style is style)
AP.reset_colors(page)
AP.set_look(page, "dark"); dark = w.grab().toImage().pixelColor(700, 900).lightness()
AP.set_look(page, "light"); light = w.grab().toImage().pixelColor(700, 900).lightness()
check("the page in view follows", dark < 90 < 180 < light, (dark, light))
w.go("library"); app.processEvents(); there = w.grab().toImage().pixelColor(700, 900).lightness()
check("... and a page built before follows too", there > 180, there)
check("the app's sheet is the one for the look in use", app.styleSheet() == D.qss(D.tokens()))
AP.set_look(page, "windows")

n = sum(checks)
print(f"QT RECOLOR 43533 {'OK' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})", flush=True)
hangguard.end(0 if n == len(checks) else 1)
