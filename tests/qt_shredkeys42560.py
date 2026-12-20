"""4.256.0 (H3 of claude/stationkeeper-hotkeys-direction.md, open item B26; open item 206, the small batch): Shred's
one-menu options are in Settings > Keyboard shortcuts with no key. A key set there works on Shred (the option is marked
on the selected piece) and shows in the option's hover and its "?" card; a key taken by another Shred option is named
first; while a box in the menu has the typing, a key alone types there instead. Fictional (Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import compmark as CM, effort as E, keys as K, workspace as W
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLineEdit, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, shredcardview as CV
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
PDF = os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", "SOW.pdf")
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
K.load(cfg)
names = [n for n, wh, t, k, _c in K.rows() if n.startswith("shred:")]
check("every option of Shred's menu is in the list, on Shred, with no key",
      len(names) >= 20 and all(K.KEYS[n][0] == "Shred" and K.key(n) == "" for n in names)
      and K.KEYS.get("shred:instruction", ("", "", ""))[1] == "Response Instruction (L)", names[:5])
check("a letter alone can be set for a Shred option", K.why_not("shred:instruction", "P") == "")
check("... but not one of Shred's own keys", K.why_not("shred:instruction", "J") != "")
check("set: P is Response Instruction (L)", K.set_key("shred:instruction", "P") == ("set", None))
check("P again for another Shred option names the first", K.set_key("shred:evaluation", "P") == ("clash", "shred:instruction"))

w.open_effort("Kestrel"); app.processEvents()
w.read_page.read([PDF], os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
t0 = time.time()
while not (w.review is not None and w.stack.currentWidget() is w.assign_page) and time.time() - t0 < 120:
    app.processEvents(); time.sleep(0.02)
pg = w.assign_page
SM = __import__("skqt.shredmenu", fromlist=["x"])
w.go("comppass"); app.processEvents()
rows = [it for it in pg.R.rows_of(pg.file) if it.get("type") != "Heading"]
a = rows[3]
pg.select(a["id"]); app.processEvents(); SM.refresh(pg); app.processEvents()
f = pg.sel_bar
check("the option's hover says its key", "Key: P" in f.options["instruction"].toolTip(), f.options["instruction"].toolTip())
check("... an option with no key says none", "Key:" not in f.options["evaluation"].toolTip())
c = CV.show(pg, "instruction")
check("its \"?\" card says its key", c is not None and "Key:" in c.body.text() and "P" in c.body.text(), c.body.text() if c else None)
CV.hide(pg)
pg.view.setFocus(); app.processEvents()
QTest.keyClick(pg.view, Qt.Key_P); app.processEvents()
a = next(x for x in pg.R.rows_of(pg.file) if x["id"] == a["id"])
check("on Shred, P marks the selected piece Response Instruction (L)", "instruction" in CM.kinds_of(a), CM.kinds_of(a))
box = QLineEdit(); pg.sel_bar.col.addWidget(box); box.setFocus(); app.processEvents()
typed = []
box.textChanged.connect(typed.append)
QTest.keyClick(box, Qt.Key_P); app.processEvents()
a = next(x for x in pg.R.rows_of(pg.file) if x["id"] == a["id"])
check("with a box in the menu holding the typing, P types there and marks nothing", typed == ["p"] and "instruction" in CM.kinds_of(a),
      (typed, CM.kinds_of(a), QApplication.focusWidget()))
K.clear("shred:instruction"); app.processEvents()
SM.refresh(pg); app.processEvents()
check("a key cleared leaves the hover", "Key:" not in pg.sel_bar.options["instruction"].toolTip())
K.set_key("shred:instruction", "P")
w.go("home"); app.processEvents()
check("the keys do nothing off Shred", getattr(pg, "option_keys", None) and all(not sc.isEnabled() or not sc.parent().isVisible() for sc in pg.option_keys))
print(f"QT SHREDKEYS 42560 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
