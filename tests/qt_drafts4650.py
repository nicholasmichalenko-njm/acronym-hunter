"""4.65.0 offscreen (Nicholas 2026-11-23): Drafts opens on Acronyms; Status, Edit and the rest are the tabs after it;
nothing is removed. Fictional (Merlin)."""
# 4.121.0 (AC1): checks rewritten for The list as Acronyms' own tab, at Nicholas's word of 2026-12-05 on a card, "Rewrite them (Recommended)".
# 4.112.0 (SM1): checks rewritten at Nicholas's word of 2026-12-04, on a card, "Rewrite them (Recommended)": Customer's acronyms is a Drafts tab.
# 4.114.0: checks rewritten for Acronyms as its own menu item (Head start, Our drafts) and Drafts opening on Status, at Nicholas's word of 2026-12-05 on a card, "Rewrite them (Recommended)".
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import effort as E, workspace as W
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
import skqt.mainwin as MW
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Merlin"); os.makedirs(ED)
LIST = os.path.join(ED, "Merlin_Effort_List.xlsx"); L = E.EffortList(LIST, "Merlin"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Merlin", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Merlin")
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Merlin"); app.processEvents()
keys = [k for k, _t in MW.TABS["drafts"]]
check("Status is the first of Drafts' tabs; the acronyms are Acronyms' tabs (4.114.0), every other tab still there", keys[0] == "drafts"
      and sorted(keys) == sorted(["drafts", "audit", "resumes", "reviews", "markups", "graphics"])   # 4.355.0 (LU-1): Wall of Truth is Technical Editing's Facts and Numbers   # 4.229.0 (TE1): Edit left for Technical Editing   # 4.118.0: Graphics (M4), at his card answer of 2026-12-05
      and [k for k, _t in MW.TABS["acronyms"]] == ["acronyms", "acrlist", "draftacr"], keys)   # 4.169.0
w.step_btns["drafts"].click(); app.processEvents()
check("the Drafts entry opens Status", w.stack.currentWidget() is w.drafts_page and w.step_btns["drafts"].isChecked()
      and w.page_title.text() == "Drafts" and w._tab_keys[0] == "drafts" and w.page_tabs.currentIndex() == 0, w._tab_keys)
check("Status is the first tab", w._tab_keys[0] == "drafts" and w.page_tabs.tabText(0) == "Status", w._tab_keys)
w.page_tabs.setCurrentIndex(0); app.processEvents()
check("... and still opens", w.stack.currentWidget() is w.drafts_page and w.step_btns["drafts"].isChecked())
w.go("drafts"); app.processEvents()
check("a link to Draft Status from another page still lands on Status", w.stack.currentWidget() is w.drafts_page)
w.close()
print(f"QT DRAFTS 4650 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
