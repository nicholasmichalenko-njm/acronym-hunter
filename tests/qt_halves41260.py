"""4.126.0 offscreen, reworded for 4.175.0 (RA1 took the two labels away at his words of 2026-12-10) (S1 of claude/stationkeeper-effort-menu-direction.md, section 5; Nicholas's card of 2026-12-05
17:37 MT, "Two halves plus small moves"): the Effort group has two labels under Overview, The customer's ask (Documents,
Shred, Matrix, Outline) and Our response (Setup, Drafts, Acronyms, Deliverables, Redlining, Submission Check);
Deliverables and Redlining sit after Acronyms; Check a Draft is off Standards and Formatting, stays in Quick tools and
has a button on Drafts. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import effort as E
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, navrail as NR, toolshome as TH
import skqt.mainwin as MW
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()

effort = [k for k, _t in MW.RAIL[0][1]]
check("the Effort group in the direction's order", effort == ["home", "library", "assign", "matrix", "outline", "setups", "drafts",
                                                              "acronyms", "deliverables", "redline", "finalcheck"], effort)
# 4.175.0 (RA1; his words of 2026-12-10 16:07 MT): the two labels are gone; Documents sits under Overview with a thin
# line below it (tests/qt_menu41750.py holds the new menu). What is left here: the order, and Check a Draft's home
check("4.175.0: no halves and no labels; a thin line under Documents", not hasattr(NR, "HALVES") and not hasattr(w, "half_heads")
      and w.menu_line is not None and not w.menu_line.isHidden())
check("the group headings are Technical Editing (4.229.0, TE1) and Standards and Formatting",
      [h.text() for h in w.group_heads.values() if h is not None] == ["TECHNICAL EDITING", "STANDARDS AND FORMATTING"])

standards = list(MW.STANDARDS)   # 4.229.0: Technical Editing is RAIL[1]
check("Check a Draft is off Standards and Formatting", "audit" not in standards and "audit" not in w.step_btns, standards)
check("... it is still a Quick tool", any(u[0] == "audit" for u in TH.USES))
check("... its pages light Drafts (4.158.0: Quick tools retired) and carry no Standards crumb",
      all(MW.RAIL_OF[k] == "drafts" and MW.GROUP_OF.get(k, "") == "" for k in ("audit", "applyword", "fixcopy")))

w.open_effort("Kestrel"); app.processEvents()
check("with an effort open the line still shows", not w.menu_line.isHidden())
w.go("drafts"); app.processEvents()
dp = w.drafts_page
check("Drafts has a Check a Draft button in its bar", dp.b_check.isVisibleTo(dp) and dp.b_check.text() == "Check a Draft"
      and dp.b_check in dp.bar.commands and len(dp.bar.visible_commands()) <= 5)
draft = os.path.join(tmp, "Kestrel_Vol_I_Technical.docx"); open(draft, "wb").write(b"PK")
dp.drafts = lambda: [draft, os.path.join(tmp, "gone.docx")]
dp.b_check.click(); app.processEvents()
check("... it opens Check a Draft with the volumes' drafts added (a file not there is left out)",
      w.stack.currentWidget() is w.audit_page and w.audit_page.paths() == [draft] and w.page_title.text() == "Check a Draft",
      w.audit_page.paths())
check("... the menu lights Drafts, not a Standards entry (4.158.0)", w.step_btns["drafts"].isChecked())

w.close()
print(f"QT HALVES 41260 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
