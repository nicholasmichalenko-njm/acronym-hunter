"""4.363.0 (pick B2, LU-4) offscreen: one Templates page, reached from Template Sets. The templates you built are cards on
it; the ones Effort Profiles make are a list under them; Effort Profiles is a window it opens. The old pages' links open
it. A role that only looks sees the cards. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import roleaccess as RA
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, gotopages as GP
from skqt.mainwin import MainWindow, TABS

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
check("there is one page of templates, with no tabs", "templates" not in TABS and {"tplprofiles", "profiles"}.isdisjoint(w.pages))
w.go("tplsets"); app.processEvents()
b = next((x for x in w.tplsets_page.findChildren(QPushButton) if x.text() == "Other Templates"), None)
check("Template Sets has a way to it", b is not None and b.isVisible())
b.click(); app.processEvents()
pg = w.named_page
check("... which opens Templates, under Template Sets", w.stack.currentWidget() is pg and w.page_crumb.text() == "Template Sets", w.page_crumb.text())
tp = w.templates_page
check("the ones Effort Profiles make are listed on the same page", tp.isVisible() and pg.isAncestorOf(tp) and tp.t.rowCount() == len(tp.rows) > 0)
check("... each with Make, and why it is in its state", tp.t.cellWidget(0, 5).findChild(QPushButton) is not None and tp.t.item(0, 3).text())
more = [a.text() for a in pg.bar.more_menu.actions()]
check("the page's one More has the rest", {"Effort Profiles...", "Make All Ready", "From the Rules in Use", "Open the Folder"} <= set(more), more)
check("one main button at most, none of the old bar on the list", not [x for x in tp.findChildren(QPushButton) if x.objectName() == "primary" or x.text() in ("Make all ready", "Open the folder")])
d = pg.effort_profiles(modal=False); app.processEvents()
pp = w.profiles_page
check("Effort Profiles is a window here", d.isVisible() and d.windowTitle() == "Effort Profiles" and d.isAncestorOf(pp) and pp.cur is not None)
before = len(tp.rows)
pp.new_profile("Kestrel Orals"); pp.save_volumes("Volume IV Orals; Volume V Slides"); d.accept(); app.processEvents()
check("a profile added there is on the list when it closes", len(w.templates_page.rows) == before + 2, (before, len(tp.rows)))
for old in ("tplprofiles", "profiles"):
    w.go("overview"); ok = w.go(old); app.processEvents()
    check(f"an old link ({old}) opens Templates", ok is not False and w.stack.currentWidget() is pg)
check("... and the profiles' own link opens their window too", pg.profiles_window is not None and pg.profiles_window.isVisible())
pg.profiles_window.reject()
names = [n for n, _s, _k in GP.pages(w, lambda k: True)]
check("Ctrl+K has one line for them", [n for n in names if n.endswith("Templates")] == ["Template Sets > Templates"] and not any("rofiles" in n for n in names), [n for n in names if "empl" in n])
check("a team's saved added tool from the old pages is this one", RA._keys({"add": ["tplprofiles", "profiles"]}, "add") == ["templates"])
w.profile = lambda: ("Author", "")
pg.refresh(); app.processEvents()
check("a role that only looks sees the cards, not the list or what makes them", not tp.isVisible() and not any(a.isVisible() for a in pg.bar.more_menu.actions()
      if a.text() in ("Effort Profiles...", "Make All Ready", "From the Rules in Use")))
w.close()
n = sum(checks)
print(f"ONE TEMPLATES PAGE QT 4.363.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if n == len(checks) else 1)
