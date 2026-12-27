"""MP1 offscreen (claude/stationkeeper-effort-menu-direction.md section 6; Nicholas's cards of 2026-12-18 20:07 to 20:11 MT:
"One entry, its pages as tabs", "Shred, Matrix, Outline, Setup", "Drafts, Redlining, Submit", "Your pillars first, then the
rest"; open items 201 and 202). The Effort group reads Overview, Documents, Shred, Acronyms (Technical Editing), a thin
line, Drafts, Redlining, Submit. Shred's tabs are Shred, Matrix, Outline, Setup; Submit's are Deliverables, Submission
Check, After Submission. Outline's second tab, Setup's Effort Formatting and Template Studio, and Submission Check's
Keywords are buttons. Old keys still open their page and light their pillar (call f); a pillar opens on the tab last used
in this effort (call c). Fictional (Kestrel)."""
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
from skqt import design as theme, menudef as MD, navrail as NR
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

TE = "techedit" in MD.PILLARS and any(k == "techedit" for k, _t in MW.RAIL[0][1])
effort = [t for _k, t in MW.RAIL[0][1]]
want = ["Overview", "Documents", "Shred", "Acronyms"] + (["Technical Editing"] if TE else []) + ["Rules"] + ["Graphics Review", "Drafts", "Redlining", "Submit"]   # 4.285.0 (GI-A)
check("the Effort group: his pillars first, then Drafts, Redlining, Submit", effort == want, effort)
check("... Matrix, Outline, Setup, Deliverables and Submission Check are no entries",
      not ({"matrix", "outline", "setups", "finalcheck"} & set(w.step_btns)) and "Submission Check" not in effort)
check("... no Technical Editing group of its own", [g for g, _i in MW.RAIL] == ["Effort", "Template", "Global", "Settings"],
      [g for g, _i in MW.RAIL])
lay = w.step_btns["home"].parentWidget().layout()
pos = {lay.itemAt(i).widget(): i for i in range(lay.count()) if lay.itemAt(i).widget() is not None}
line = w.menu_line
before = "graphicsreview"   # 4.285.0 (GI-A): Graphics Review ends the pillars
check("the thin line sits between the pillars and Drafts", line is not None and line.height() <= 2
      and pos[w.step_btns[before]] + 1 == pos[line] == pos[w.step_btns["drafts"]] - 1)
check("... Overview, Documents, Shred and Acronyms next to each other",
      [pos[w.step_btns[k]] for k in ("home", "library", "assign", "acronyms")] == list(range(pos[w.step_btns["home"]], pos[w.step_btns["home"]] + 4)))
check("Shred's tabs", MW.TABS["assign"] == [("assign", "Shred"), ("matrix", "Matrix"), ("outline", "Outline"), ("setups", "Setup")])
check("Submit's tabs", MW.TABS["deliverables"] == [("deliverables", "Deliverables"), ("finalcheck", "Submission Check"), ("postsub", "After Submission")])
check("Outline, Setup and Submission Check have no tabs of their own",
      not any(k in MW.TABS for k in ("outline", "setups", "finalcheck")))
check("no tab is a pillar's tab twice", all(len(set(k for k, _t in t)) == len(t) for t in MW.TABS.values()))
check("the six steps navsteps counts are as they were", MW.STEP_KEYS == ("home", "library", "assign", "matrix", "setups", "drafts", "finalcheck"))

w.open_effort("Kestrel"); app.processEvents()


def tabs():
    return [w.page_tabs.tabText(i) for i in range(w.page_tabs.count())] if not w.page_tabs_box.isHidden() else []


def lit():
    return w.page_tabs.tabText(w.page_tabs.currentIndex()) if not w.page_tabs_box.isHidden() else ""


w.rail_go("assign"); app.processEvents()
check("Shred opens on its Shred tab, with the tab row", w.stack.currentWidget() is w.assign_page and tabs() == ["Shred", "Matrix", "Outline", "Setup"]
      and lit() == "Shred" and w.step_btns["assign"].isChecked(), (tabs(), lit()))
for key, page, name in (("matrix", "matrix_page", "Matrix"), ("outline", "outline_page", "Outline"), ("setups", "setups_page", "Setup")):
    ok = w.go(key); app.processEvents()
    check(f"the old key {key} opens {name} as Shred's tab (call f)", ok is not False and w.stack.currentWidget() is getattr(w, page)
          and lit() == name and w.step_btns["assign"].isChecked() and w.page_title.text() == "Shred", (lit(), w.page_title.text()))
w.page_tabs.setCurrentIndex(1); app.processEvents()
check("clicking the Matrix tab opens Matrix", w.stack.currentWidget() is w.matrix_page)
w.go("home"); app.processEvents()
w.rail_go("assign"); app.processEvents()
check("Shred opens on the tab last used in this effort (call c)", w.stack.currentWidget() is w.matrix_page and lit() == "Matrix")
w.go("assign"); app.processEvents()

w.go("place"); app.processEvents()
check("placing requirements lights Matrix under Shred", w.stack.currentWidget() is w.assign_page and lit() == "Matrix"
      and w.step_btns["assign"].isChecked(), lit())
w.go("structpass"); app.processEvents()
check("the customer's document for the outline lights Outline", lit() == "Outline" and tabs() == ["Shred", "Matrix", "Outline", "Setup"], tabs())
w.go("subpass"); app.processEvents()
check("a pass of the Shred lights Shred", lit() == "Shred")

w.go("outline"); app.processEvents()
check("Outline's command bar has From the customer's document", w.outline_page.b_custdoc.text() == "From the customer's document"
      and w.outline_page.b_custdoc in w.outline_page.bar.commands and len(w.outline_page.bar.commands) <= 5)
w.outline_page.b_custdoc.click(); app.processEvents()
check("... and it opens the customer's document on the Shred page", w.stack.currentWidget() is w.assign_page and lit() == "Outline")

w.go("setups"); app.processEvents()
sp = w.setups_page
check("Setup's bar has Template Studio... (five commands at most)", sp.b_studio in sp.bar.commands and len(sp.bar.commands) <= 5)
check("... and Effort Formatting left its More (4.305.0: Formatting in the menu)", not any("Effort Formatting" in a.text() for a in sp.bar.more_menu.actions()))
sp.b_studio.click(); app.processEvents()
check("Template Studio opens with its own title, lighting Setup", w.stack.currentWidget() is w.studio_page and lit() == "Setup"
      and w.page_title.text() == "Template Studio" and w.step_btns["assign"].isChecked(), (lit(), w.page_title.text()))
w.rail_go("prodstd"); app.processEvents()
check("Formatting opens the effort's page, titled with the effort's name, lighting Formatting", w.stack.currentWidget() is w.effortfmt_page
      and w.page_title.text() == f"{w.effort_name} Formatting" and w.step_btns["prodstd"].isChecked(), w.page_title.text())
w.go("prodstd"); app.processEvents()
check("the full editor on the effort's side leads back to Formatting", not w.std_bar.b_back.isHidden() and w.std_bar.side() == "effort")
w.std_bar.b_back.click(); app.processEvents()
check("... which opens it", w.stack.currentWidget() is w.effortfmt_page)
w.std_bar.open_from(); app.processEvents()
check("... and a Global set's Formatting is that editor, with no way back to need", w.std_bar.b_back.isHidden() and w.std_bar.side() == "shared")
w.go("home"); app.processEvents()

w.rail_go("deliverables"); app.processEvents()
check("Submit opens on Deliverables, titled Submit", w.stack.currentWidget() is w.deliverables_page and lit() == "Deliverables"
      and tabs() == ["Deliverables", "Submission Check", "After Submission"] and w.page_title.text() == "Submit"
      and w.step_btns["deliverables"].text().strip().startswith("Submit"), (tabs(), w.page_title.text()))
w.go("finalcheck"); app.processEvents()
check("the old key finalcheck opens Submission Check under Submit", w.stack.currentWidget() is w.finalcheck_page
      and lit() == "Submission Check" and w.step_btns["deliverables"].isChecked())
fc = w.finalcheck_page
check("Submission Check's bar has no Keywords... (4.355.0, LU-5: out of sight)", "Keywords..." not in [b.text() for b in fc.bar.commands] and len(fc.bar.commands) <= 5)
w.go("keywords"); app.processEvents()
check("... and its page, opened from code, lights Submission Check", w.stack.currentWidget() is w.keywords_page and lit() == "Submission Check"
      and w.page_title.text() == "Keywords", (lit(), w.page_title.text()))
w.go("qa"); app.processEvents()
check("a report line's page is a tab after Submission Check while open (DETAIL)",
      tabs()[:2] == ["Deliverables", "Submission Check"] and len(tabs()) == 4 and tabs()[-1] == "After Submission"
      and w.page_tabs.currentIndex() == 2, tabs())
w.go("postsub"); app.processEvents()
check("After Submission is Submit's third tab", lit() == "After Submission" and tabs() == ["Deliverables", "Submission Check", "After Submission"])
w.rail_go("deliverables"); app.processEvents()
check("Submit is no pillar: it opens on Deliverables each time", lit() == "Deliverables")

if TE:
    w.rail_go("techedit"); app.processEvents()
    check("Technical Editing is one entry: Copy Review, Style Sheet, Readability, Facts and Numbers as tabs",
          tabs() == ["Copy Review", "Style Sheet", "Readability", "Facts and Numbers"] and lit() == "Copy Review" and w.page_title.text() == "Technical Editing"
          and w.step_btns["techedit"].isChecked() and not {"stylesheet", "readability"} & set(w.step_btns), (tabs(), w.page_title.text()))
    w.go("readability"); app.processEvents()
    check("... the old key readability opens its tab", lit() == "Readability" and w.step_btns["techedit"].isChecked())
    w.go("home"); w.rail_go("techedit"); app.processEvents()
    check("... and the entry opens on the tab last used", lit() == "Readability")
    check("Copy Review left Drafts", "techedit" not in dict(MW.TABS["drafts"]))
from skqt import programsview as PV
_was = PV.is_open; PV.is_open = lambda _w: True          # a program in view (call e)
w.go("deliverables"); app.processEvents()
check("a program's Submit leaves Submission Check out", tabs() == ["Deliverables", "After Submission"], tabs())
ok = w.go("finalcheck") is not False; app.processEvents()
check("... and Submission Check of a file opens with no tab row, no error", ok and w.stack.currentWidget() is w.finalcheck_page and tabs() == [], tabs())
PV.is_open = _was
ok = all(k in MD.RAIL_OF for k in ("matrix", "outline", "setups", "finalcheck", "deliverables", "postsub", "keywords", "effortfmt", "studio"))
check("every moved key lights an entry", ok and MD.RAIL_OF["matrix"] == MD.RAIL_OF["outline"] == MD.RAIL_OF["setups"] == "assign"
      and MD.RAIL_OF["finalcheck"] == MD.RAIL_OF["keywords"] == "deliverables")

ok = all(checks)
print(f"{sum(checks)}/{len(checks)} checks passed")
w.close(); app.processEvents()
sys.exit(0 if ok else 1)
