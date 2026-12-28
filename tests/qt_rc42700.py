"""4.270.0 (RC-A to RC-C of claude/stationkeeper-rules-direction.md, open item 215, his cards RC1 to RC5 of 2026-12-20): the
Rules page offscreen as the central place for standards and guardrails. View tabs with counts, sections down the left,
one search, one Filter with counts and chips, Applies and Must columns; Graphics and Submission sections; strength and
the page-limited value on the Global Standards only; Make template on Templates, not Rules; Submission Check says when a
Must holds Submit and Mark submitted asks first. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
HELD = []
QMessageBox.exec = lambda self: (HELD.append(self.text()), QMessageBox.Cancel)[1]
from skqt import design as theme
from skqt.mainwin import MainWindow
import ruleguard as RG, rulefacets as F, ruleset as RS, submithold as SH
from skqt.rulecells import COL_APPLIES, COL_MUST, EDITABLE

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel"); app.processEvents()
w.go("rules"); app.processEvents()
pg = w.rules_page; v = pg.view


def ids():
    return [v.t.item(i, 0).data(Qt.UserRole) for i in range(v.t.rowCount()) if v.t.item(i, 0) and v.t.item(i, 0).data(Qt.UserRole)]


def views():
    return [v.views.tabData(i) for i in range(v.views.count())]


def texts(w_):
    return [b.text() for b in w_.findChildren(QPushButton) if b.isVisibleTo(w_)]


# RC1: views, sections, search, Filter, chips
v.set_scope("standards"); v.clear_show(); app.processEvents()
check("Global Standards: views All rules and Page-limited", views() == [F.ALL, F.PLV], views())
check("... each view tab shows its count", all(v.views.tabText(i).split()[-1].isdigit() for i in range(v.views.count())))
v.set_scope("effort"); app.processEvents()
check("this effort: All rules, Breaks a customer limit, Page-limited (Set for effort only while one is set)",
      views() == [F.ALL, F.BREAKS, F.PLV], views())
nav = [v.nav.topLevelItem(i).text(0) for i in range(v.nav.topLevelItemCount())]
check("five sections down the left (his card \"Split Writing in two\")", nav[:6] == ["All sections", "Technical Editing", "Style and Voice", "Formatting", "Graphics", "Submission"], nav)
v.show_tab("Graphics"); app.processEvents()
check("a section opens its rules, with its categories under it", ids() and all(i.startswith("G-") for i in ids())
      and v.nav.topLevelItem(4).childCount() > 0 if v.nav.topLevelItem(4) else False)
v.show_tab("Technical Editing"); app.processEvents()
n_all = len(ids())
v.bar.search.setText("comma before"); app.processEvents()
check("one search box narrows the list as you type", 0 < len(ids()) < n_all and "serial_comma" in ids(), ids()[:5])
v.bar.search.setText(""); app.processEvents()
panel = v.open_filter(); app.processEvents()
check("one Filter button opens From, Applies, Affects, Strength with counts", panel.isVisible()
      and {k for k, _v in panel.boxes} == {"from", "applies", "affects", "strength"})
b, lab = panel.boxes[("strength", RG.MUST)]
b.click(); app.processEvents()
check("ticking Must narrows the list and shows a chip", ids() and all(RG.by_id(v.every)[i]["strength"] == RG.MUST for i in ids())
      and [c.key for c in v.bar.chips] == ["strength"] and v.bar.b_filter.text() == "Filter (1)")
check("... Clear all shows with it", v.bar.b_clear.isVisibleTo(v))
panel.hide()
v.remove_chip("strength"); app.processEvents()
check("taking the chip off shows every rule again", len(ids()) == n_all and not v.bar.chips)

# columns: Applies and Must
check("columns Rule, Value, Slides, From, Applies, Required", [v.t.horizontalHeaderItem(i).text() for i in range(6)] == ["Rule", "Value", "Slides", "From", "Applies", "Required"])
v.show_tab("Submission"); app.processEvents()
i = v.row_of("S-pages")
check("a page-limited rule carries its Applies tag; a Required rule its ticked box", v.t.item(i, COL_APPLIES).text() == RG.PL
      and v.t.item(i, COL_MUST).data(Qt.UserRole) is True)
r = v.select("S-file_size")
check("a value read from Shred says so, with Change it: Shred", v.p_read.isVisibleTo(v) and "Read from Shred" in v.p_read.text()
      and v.b_where.isVisibleTo(v) and v.b_where.text() == "Change it: Shred")

# Graphics value and the page-limited value on the Global Standards
v.set_scope("standards"); v.show_tab("Graphics"); app.processEvents()
v.select("G-min_text_pt"); app.processEvents()
check("Global Standards: the value by choice buttons, the page-limited value under it",
      [b.text() for b in v.opt_buttons][:2] == ["6", "7"] and bool(v.pl_buttons))
v.use_value("9"); app.processEvents()
check("a graphics value changed for every effort", RG.by_id(RG.graphics(cfg))["G-min_text_pt"]["value"] in (9, "9"))
i = v.row_of("G-min_text_pt")
check("Global Standards, a PC that keeps them: the Required box can be ticked", v.t.item(i, COL_MUST).data(EDITABLE) is True
      and v.t.item(i, COL_MUST).data(Qt.UserRole) is False)
v._clicked(i, COL_MUST); app.processEvents()
i = v.row_of("G-min_text_pt")
check("... ticking it makes the rule Required for every effort", RG.strength_of(cfg, "G-min_text_pt") == RG.MUST
      and v.t.item(i, COL_MUST).data(Qt.UserRole) is True)
v._clicked(i, COL_MUST); app.processEvents()
check("... unticking it puts it back", RG.strength_of(cfg, "G-min_text_pt") == RG.SHOULD)
real_keep = RG.can_keep
RG.can_keep = lambda settings=None: False                  # a PC that only reads the shared Global Standards folder
v.fill(); i = v.row_of("G-min_text_pt")
v._clicked(i, COL_MUST); app.processEvents()
check("a PC that cannot update the shared folder sees the box greyed, and a click changes nothing",
      v.t.item(i, COL_MUST).data(EDITABLE) is False and RG.strength_of(cfg, "G-min_text_pt") == RG.SHOULD)
RG.can_keep = real_keep
v.set_scope("effort"); v.select("G-min_text_pt"); app.processEvents()
i = v.row_of("G-min_text_pt")
check("this effort: the Required box is greyed (set on the Global Standards) and no page-limited buttons",
      v.t.item(i, COL_MUST).data(EDITABLE) is False and not v.pl_buttons)

# Make template is on Templates, not Rules
check("Rules has no Make template", not any("template" in t.lower() for t in texts(pg)), [t for t in texts(pg) if "emplate" in t])
w.go("templates"); app.processEvents()
tp = w.templates_page
check("Templates has From the Rules in Use, in More (4.363.0)", w.named_page.bar.action("From the Rules in Use") is not None and hasattr(tp, "make_from_rules"))

# RC4: the Submit hold
fc = w.finalcheck_page
rep = [{"volume": "Volume 1", "docx": "", "pdf": "", "counts": {"Pass": 0, "Fail": 2, "Needs a person": 0, "Needs the PDF": 0},
        "lines": [{"section": "Markings", "check": "Proprietary legend on the cover", "status": "Fail", "detail": "", "open": ""},
                  {"section": "Format rules", "check": "Page size", "status": "Fail", "detail": "A4", "open": ""}]}]
SH.mark(cfg, w.ws, rep)
fc.reports = rep; fc.last = {"at": "", "files": {}, "reports": rep}; fc.fill(); app.processEvents()
check("Submission Check says Submit is held, with the count", fc.hold.isVisibleTo(fc) or fc.hold.text().startswith("Submit is held: 1 Required"),
      fc.hold.text())
w.ws.set("final_last", fc.last)
ps = w.postsub_page
got = ps.mark_submitted("2026-12-21T10:00")
check("Mark submitted asks first while a Must holds; Cancel marks nothing", got is None and HELD and "Submit is held" in HELD[-1], HELD[-1:])
w.ws.set("final_last", {"reports": []})
check("... nothing held: it marks at once", ps.mark_submitted("2026-12-21T10:00") is not None)

w.close()
print(f"QT RC RULES {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if all(checks) else 1)
