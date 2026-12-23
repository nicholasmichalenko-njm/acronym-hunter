"""4.310.0 offscreen (the page audit, fix 5): Decide's color key opens from a Key button; its three tick boxes are in
Filter, where a tick does what the box did. The list and the page start right under the bar. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt")
tmp = tempfile.mkdtemp(); os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, hangguard
from PySide6.QtWidgets import QApplication, QLabel
from skqt import acrfilter as FI, design as D, mainwin as MW

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info, flush=True)


app = QApplication([]); D.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR); LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel"); w.go("acronyms"); app.processEvents()
ap = w.acronym_page
check("the bar has Key, and nothing of the key stands on the page", ap.b_key.text() == "Key" and not ap.key_panel.isVisible()
      and ap.decide_split.y() <= 2, ap.decide_split.geometry())
ap.b_key.click(); app.processEvents()
words = [x.text() for x in ap.key_panel.findChildren(QLabel) if x.isVisible()]
check("Key shows every meaning", ap.key_panel.isVisible() and all(any(k in x for x in words) for k in
      ("to decide", "added to effort list", "read with doubt", "for author review", "skipped here", "selected", "Acronym", "outline: no definition yet")), words)
ap.key_panel.hide()
room = w.screen().availableGeometry()
w.move(room.left(), room.bottom() - 260); app.processEvents(); ap.b_key.click(); app.processEvents()
g = ap.key_panel.geometry()
check("with the window low on the screen, Key's panel stays on the screen", g.top() >= room.top() and g.bottom() <= room.bottom(), (g, room))
ap.key_panel.hide(); w.move(room.topLeft()); app.processEvents()
ticks = {a.text(): a for a in FI.menu(ap).actions() if a.isCheckable()}
check("Filter has the three ticks, off at first", list(ticks) == ["Include comments", "Show Not a term", "Keep my zoom and place"]
      and not any(a.isChecked() for a in ticks.values()), list(ticks))
for name, box in (("Include comments", ap.comments_box), ("Show Not a term", ap.show_not_box), ("Keep my zoom and place", ap.keep_view_box)):
    ticks[name].trigger(); app.processEvents()
    again = next(a for a in FI.menu(ap).actions() if a.text() == name)
    check(f"{name}: a tick turns it on, and the menu shows it ticked the next time", box.isChecked() and again.isChecked())
    again.trigger(); app.processEvents()
    check(f"{name}: and off", not box.isChecked())
check("none of the three stands on the page", not any(b.isVisible() for b in FI.ticks(ap)))
n = sum(checks)
print("OK" if n == len(checks) else "FAILED", f"{n}/{len(checks)}", flush=True)
hangguard.end(0 if n == len(checks) else 1)
