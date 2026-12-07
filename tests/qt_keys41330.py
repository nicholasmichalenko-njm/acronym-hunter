"""4.133.0 offscreen: Settings > Keyboard shortcuts (steps H1 and H2 of the hotkeys direction; open item B26). One list
of the keys; Set key, Clear key and Back to the starting keys; a key taken where this one acts is named first; keys
that stay as Windows has them cannot be set; a key alone (no Ctrl or Alt) only on Shred's page; kept on this PC; a key
already made takes a new one at once; Help's Keyboard shortcuts opens this section. Fictional; no proposal data."""
import json, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A
import keys as K
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
toasts, says = [], []
w.toast = lambda t, *a, **k: toasts.append(t)
w.status = lambda t, *a, **k: says.append(t)


def pump(n=3):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


def sc_keys(name):
    return [sc.key().toString() for sc in K._live.get(name, [])]


pump()
sp = w.settings_page
kc = sp.keys_card
check("Settings has a Keyboard shortcuts section", "Keyboard shortcuts" in [n for n, _k in sp.SECTIONS])
check("... holding the keys card", sp.section_of.get(id(kc)) == [n for n, _k in sp.SECTIONS].index("Keyboard shortcuts"))
check("the card has three buttons, Set key... first", [b.text() for b in kc.findChildren(type(kc.findChildren(
    __import__("PySide6.QtWidgets", fromlist=["x"]).QPushButton)[0]))][:3] == ["Set key...", "Clear key", "Back to the starting keys"]
      or all(t in [b.text() for b in kc.findChildren(__import__("PySide6.QtWidgets", fromlist=["x"]).QPushButton)]
             for t in ("Set key...", "Clear key", "Back to the starting keys")))
n_all = kc.fill()
check("the list holds every settable key and the Windows ones", n_all == len(K.KEYS) + len(K.FIXED), n_all)
check("the main window's keys are made through the list", sc_keys("search") == ["Ctrl+F"] and sc_keys("finder") == ["Ctrl+K"]
      and sc_keys("guide") == ["F1"], (sc_keys("search"), sc_keys("finder"), sc_keys("guide")))
check("... and Quick note, Note this, Walk notes", sc_keys("quick_note") and sc_keys("note_this") and sc_keys("walk_notes"))
kc.find.setText("guide"); check("Find narrows the list", kc.t.rowCount() == 1, kc.t.rowCount()); kc.find.setText("")

# ---------------------------------------------------------------- set, clash, refuse
says.clear()
check("Set key with no row says to select one", kc.set_key("Ctrl+G") is None and says and "Select a row" in says[-1])
kc.select("guide")
check("Set key gives Guide Ctrl+G", kc.set_key("Ctrl+G") == "set" and K.key("guide") == "Ctrl+G")
check("... and the live key takes it at once", sc_keys("guide") == ["Ctrl+G"], sc_keys("guide"))
check("... kept on this PC", json.load(open(os.path.join(cfg, K.FILE)))["keys"]["guide"] == "Ctrl+G")
check("... the row shows the new key", kc.t.item(kc.t.currentRow(), 2).text() == "Ctrl+G")
kc.select("guide"); says.clear()
check("a key taken where it also acts is named, and Cancel changes nothing",
      kc.set_key("Ctrl+K", move=False) == "kept" and K.key("guide") == "Ctrl+G" and K.key("finder") == "Ctrl+K"
      and says and "Ctrl+K is Find a page" in says[-1], says)
kc.select("guide")
check("Use it here instead moves it; the other is left with none",
      kc.set_key("Ctrl+K", move=True) == "set" and K.key("guide") == "Ctrl+K" and K.key("finder") == "")
kc.select("finder"); says.clear()
check("Ctrl+Z stays as Windows has it", kc.set_key("Ctrl+Z") == "no" and K.key("finder") == "" and "Windows" in says[-1], says)
says.clear()
check("a letter alone is refused off Shred's page", kc.set_key("G") == "no" and "Ctrl or Alt" in says[-1], says)
check("a key Shred already uses is refused there", K.set_key("shred_sort", "S")[0] == "no" and K.key("shred_sort") == "Ctrl+T")
check("... and for Everywhere too (Alt+1 is a bin on Shred)", K.set_key("guide", "Alt+1")[0] == "no")
check("... but a free key alone is allowed on Shred's page", K.set_key("shred_sort", "W")[0] == "set" and K.key("shred_sort") == "W")
check("the same key on two pages that never meet is no clash", K.clash("shred_fit", "Ctrl+Q") is None)
kc.select("quick_note")
check("Clear key leaves it with none", kc.clear_key() and K.key("quick_note") == "" and sc_keys("quick_note") == [""])
check("greyed Windows rows cannot be picked", all(kc.t.item(r, 0).data(K.__dict__.get("NAME_ROLE", 256)) is None
      for r in range(kc.t.rowCount()) if not (kc.t.item(r, 0).flags() & __import__("PySide6.QtCore", fromlist=["x"]).Qt.ItemIsEnabled)))

# ---------------------------------------------------------------- a Shred key acts only while Shred is shown
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt as _Qt
fits = []
fit_sc = K.make("shred_fit", w.assign_page.view, lambda: fits.append(1))
w.go("settings"); pump()
w.activateWindow(); pump(); QTest.keyClick(w, _Qt.Key_0, _Qt.ControlModifier); pump()
check("Shred's fit key does nothing while another page is shown", fits == [], fits)
fit_sc.setEnabled(False)

# ---------------------------------------------------------------- back, again from disk
check("Back to the starting keys", kc.reset() and K.key("guide") == "F1" and K.key("finder") == "Ctrl+K"
      and K.key("quick_note") == "Ctrl+Shift+N" and sc_keys("guide") == ["F1"])
K.set_key("walk_notes", "Alt+W")
check("a new start reads this PC's keys", K.load(cfg).get("walk_notes") == "Alt+W" and K.key("walk_notes") == "Alt+W")
K.reset()

# ---------------------------------------------------------------- Help's button opens the section
from skqt import keyspage as KP
i = KP.open_section(w); pump()
check("Help's Keyboard shortcuts opens this section", w.stack.currentWidget() is sp and sp.stack.currentIndex() == i and i >= 0)
from skqt import helpcenter as HC
src = open(HC.__file__, encoding="utf-8").read()
check("... and the Help card's button goes there", "keyspage" in src and "open_section" in src)

print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
