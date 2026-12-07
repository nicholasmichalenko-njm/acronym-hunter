"""4.126.0 offscreen (S1 of claude/stationkeeper-effort-menu-direction.md, section 5; Nicholas's card of 2026-12-05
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
check("two halves, each above the entry it starts with", NR.HALVES == {"library": "The customer's ask", "setups": "Our response"})
heads = w.half_heads
check("... both labels are in the menu, in plain words", sorted(h.text() for h in heads.values()) == ["Our response", "The customer's ask"])
lay = w.step_btns["home"].parentWidget().layout()
pos = {lay.itemAt(i).widget(): i for i in range(lay.count()) if lay.itemAt(i).widget() is not None}
check("... Overview above both; each label just above its first entry",
      pos[w.step_btns["home"]] < pos[heads["library"]] == pos[w.step_btns["library"]] - 1
      and pos[w.step_btns["outline"]] < pos[heads["setups"]] == pos[w.step_btns["setups"]] - 1)
check("... shown with nothing open (the menu is the same with or without an effort)",
      all(not h.isHidden() for h in heads.values()))
check("the labels are not group headings: Standards and Formatting is still the one",
      [h.text() for h in w.group_heads.values() if h is not None] == ["STANDARDS AND FORMATTING"])

standards = [k for k, _t in MW.RAIL[1][1]]
check("Check a Draft is off Standards and Formatting", "audit" not in standards and "audit" not in w.step_btns, standards)
check("... it is still a Quick tool", any(u[0] == "audit" for u in TH.USES))
check("... its pages light Drafts (4.158.0: Quick tools retired) and carry no Standards crumb",
      all(MW.RAIL_OF[k] == "drafts" and MW.GROUP_OF.get(k, "") == "" for k in ("audit", "applyword", "fixcopy")))

w.open_effort("Kestrel"); app.processEvents()
check("with an effort open both labels still show", all(not h.isHidden() for h in heads.values()))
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

from skqt import programsview as PV
saved = PV.is_open
PV.is_open = lambda _w: True                      # a program open: the effort's steps go, and so do the halves' labels
w.refresh_access(); app.processEvents()
gone = set(PV.PG.OUT)
want = {k: any(e not in gone for e in part) for k, part in (("library", effort[1:5]), ("setups", effort[5:]))}
check("a half's label goes when none of its entries show", all(heads[k].isHidden() == (not v) for k, v in want.items()), want)
PV.is_open = saved
w.refresh_access(); app.processEvents()
w.close()
print(f"QT HALVES 41260 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
