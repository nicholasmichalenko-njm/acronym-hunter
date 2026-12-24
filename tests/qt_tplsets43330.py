"""4.333.0 offscreen (TS-2 of claude/stationkeeper-template-sets-direction.md; his cards of 2026-12-22): the menu's Styles,
Formatting and Quick Parts are the open effort's own, under its name; Rules sits under Technical Editing; Page Layout is
part of Formatting; Template Sets lists the Global sets and each effort's own, with New Set, Duplicate, Rename and Remove;
the switch every standards page had is gone. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt", SK_THEME="light")
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, effortset as ES, globalsets as GSS, prodrules as PRL
from PySide6.QtWidgets import QApplication
from skqt import design as theme, mainwin as MW, noeffort as NE, setplace as SP
import libstyle as LS

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
reg = E.Registry(os.path.join(cfg, "efforts.json"))
for n in ("Kestrel", "Osprey"):
    d = os.path.join(tmp, n); os.makedirs(d)
    p = os.path.join(d, f"{n}_Effort_List.xlsx"); L = E.EffortList(p, n); L.pending = True; L.save()
    reg.put(n, path=p)
app = QApplication([]); theme.apply(app)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
bar = w.std_bar
vis = lambda b: b.isVisibleTo(w)
pump = lambda: [app.processEvents() for _ in range(4)]

# ------------------------------------------------------------------ the menu
rail = dict(MW.RAIL)
first = [t for _k, t in rail["Effort"]]
check("Rules is its own entry, under Technical Editing", first[first.index("Technical Editing") + 1] == "Rules", first)
check("the effort's own set is three entries", [t for _k, t in rail[MW.FORMATTING]] == ["Styles", "Formatting", "Quick Parts"], rail)
check("Template Sets and Words and Terms are for every effort and program", [t for _k, t in rail["Global"]] == ["Template Sets", "Words and Terms"])
check("Page Layout and Templates are no entries", not {"formatstd", "templates"} & set(w.step_btns))
head = w.group_heads[MW.FORMATTING]
check("with nothing open the group is Template", head.text() == "TEMPLATE", head.text())
for k in ("styles", "prodstd", "designs"):
    w.rail_go(k); pump()
    check(f"with nothing open the menu's {k} says so, and that the sets are under Template Sets",
          w.stack.currentWidget() is w.noeffort_page and "Template Sets" in w.noeffort_page.say.text() and not ES.viewing_global() and not vis(bar))
w.go("styles"); pump()
check("a link to Styles with nothing open shows the first Global set", w.stack.currentWidget() is w.styles_page and ES.viewing_global()
      and w.page_title.text() == "Efforts" and w.page_crumb.text() == "Template Sets" and w.step_btns["tplsets"].isChecked(), w.page_title.text())

# ------------------------------------------------------------------ an effort open
w.open_effort("Kestrel"); pump()
check("opening an effort puts its own set in view", not ES.viewing_global())
check("the group has the effort's name", head.text() == "KESTREL TEMPLATE" and head.toolTip() == "Kestrel Template", head.text())
want = {"styles": ("Kestrel Styles", w.styles_page), "prodstd": ("Kestrel Formatting", w.effortfmt_page), "designs": ("Kestrel Quick Parts", w.designs_page)}
for k, (t, pg) in want.items():
    w.rail_go(k); pump()
    check(f"{t}: the page, its title, its entry lit", w.stack.currentWidget() is pg and w.page_title.text() == t and w.step_btns[k].isChecked()
          and w.page_crumb.text() == "Kestrel Template", (w.page_title.text(), w.page_crumb.text()))
    check(f"{t}: no switch; it says which Global set it starts from", not hasattr(bar, "b_global") and vis(bar.b_from) and bar.b_from.text() == "Starts from the Global set Efforts"
          and not vis(bar.b_all) and not vis(bar.tabs["styles"]) and "Kestrel_Effort_Standards.xlsx" in bar.where.text(), bar.b_from.text())
w.rail_go("prodstd"); pump()
check("Page Layout is a button of Formatting", vis(bar.b_layout))
bar.b_layout.click(); pump()
check("... it opens Kestrel's own, still under Formatting, with a way back", w.stack.currentWidget() is w.formatstd_page and w.page_title.text() == "Kestrel Page Layout"
      and w.step_btns["prodstd"].isChecked() and vis(bar.b_back) and bar.side() == "effort", w.page_title.text())
m = w.formatstd_page.layout().contentsMargins()
check("... it no longer runs to the window's edge", m.left() >= 16 and m.right() >= 16, m.left())
bar.b_back.click(); pump()
check("... Back to Formatting", w.stack.currentWidget() is w.effortfmt_page)
names = [r[1] for r in LS.rows({"name": "Letter", "w": 8.5, "h": 11, "orient": "portrait", "top": 1})]
check("Page Layout names its values in words", names == ["Name", "Width (in)", "Height (in)", "Orientation", "Top margin (in)"], names)
check("... an edge of a table is not called a margin", [r[1] for r in LS.rows({"top": "single"})] == ["Top"])

# ------------------------------------------------------------------ Rules
w.rail_go("rules"); pump()
check("Rules is Kestrel's, with one link to the rules for everyone", w.page_title.text() == "Kestrel Rules" and vis(bar.b_rules)
      and bar.b_rules.text() == "Rules for Every Effort and Program" and not vis(bar.b_from))
bar.b_rules.click(); pump()
check("... which puts them in view, on the same page", w.stack.currentWidget() is w.rules_page and ES.viewing_global() and ES.set_here() == ""
      and w.page_title.text() == "Rules for Every Effort and Program" and bar.b_rules.text() == "Back to Kestrel's Rules" and w.step_btns["rules"].isChecked())
bar.b_rules.click(); pump()
check("... and back", not ES.viewing_global() and w.page_title.text() == "Kestrel Rules")

# ------------------------------------------------------------------ Template Sets
w.rail_go("tplsets"); pump()
sp = w.tplsets_page
check("Template Sets lists the Global sets", [c.title.text() for c in sp.cards.values()] == ["Efforts", "Page-Limited Efforts", "Programs"]
      and w.page_title.text() == "Template Sets" and not vis(bar))
check("... each with what it is for and who uses it", sp.cards["efforts"].used.text() == "For efforts. Used by Kestrel."
      and sp.cards["programs"].used.text() == "For programs. Not used yet.", sp.cards["efforts"].used.text())
check("... and its sizes", sp.cards["limited"].sizes.text() == "Body 11 pt, tables 9 pt, captions 9 pt", sp.cards["limited"].sizes.text())
check("... then each effort's own set", list(sp.effort_cards) == ["Kestrel"] and "Made from Efforts" in sp.effort_cards["Kestrel"].line.text())
sp.effort_cards["Kestrel"].b_open.click(); pump()
check("an effort's card opens its own Formatting", w.stack.currentWidget() is w.effortfmt_page)
w.go("globalstd"); pump()
check("the old name still reaches the page", w.stack.currentWidget() is sp)
sp.cards["limited"].b_open.click(); pump()
check("Open shows the set: its name, three tabs, All Sets, its own workbook", w.page_title.text() == "Page-Limited Efforts" and ES.set_here() == "limited"
      and [b.text() for b in bar.tabs.values()] == ["Styles", "Formatting", "Quick Parts"] and bar.tabs["prodstd"].isChecked() and vis(bar.b_all)
      and vis(bar.b_version) and not vis(bar.b_from) and "Page-Limited Efforts Template Set.xlsx" in bar.where.text(), bar.where.text())
check("... Template Sets stays lit", w.step_btns["tplsets"].isChecked())
bar.tabs["designs"].click(); pump()
check("a tab keeps the set", ES.set_here() == "limited" and w.stack.currentWidget() is w.designs_page and bar.tabs["designs"].isChecked())
bar.b_all.click(); pump()
check("All Sets goes back, and the set leaves view", w.stack.currentWidget() is sp and not ES.viewing_global())
sp.cards["limited"].b_open.click(); pump(); w.rail_go("styles"); pump()
check("the menu's Styles is Kestrel's again, straight from a set", not ES.viewing_global() and w.page_title.text() == "Kestrel Styles" and bar.side() == "effort")
bar.b_from.click(); pump()
check("Starts from opens that Global set on the same page", ES.viewing_global() and w.page_title.text() == "Efforts" and w.stack.currentWidget() is w.styles_page)

# ------------------------------------------------------------------ new, duplicate, rename, remove
w.rail_go("tplsets"); pump()
sp.b_new.click(); pump()
check("New Set asks a name, what it is for and where its values start", vis(sp.form) and not vis(sp.b_new) and [sp.f_for.itemText(i) for i in range(sp.f_for.count())] == ["Efforts", "Programs"]
      and sp.f_from.count() == 4)     # the three sets, and A Word Template... (4.335.0)
check("... no name: it says so and makes nothing", sp.create() is None and vis(sp.f_why) and sp.f_why.text() == "Give the set a name." and len(GSS.sets(cfg)) == 3)
sp.f_name.setText("programs")
check("... a name in use is refused", sp.create() is None and "already a set named Programs" in sp.f_why.text(), sp.f_why.text())
w.rail_go("tplsets"); pump()
sp.cards["limited"].b_dup.click(); pump()
check("Duplicate fills the form", sp.form.title.text() == "Duplicate Page-Limited Efforts" and sp.f_name.text() == "Page-Limited Efforts Copy" and sp.f_from.currentData() == "limited")
sp.f_name.setText("White Papers"); s = sp.create(); pump()
check("Create Set makes it and opens it", s is not None and w.page_title.text() == "White Papers" and ES.set_here() == s["id"])
with ES.as_set(s["id"]):
    v = PRL.load(cfg)["company"]["variables"]
check("... with the values it started from", v["caption_size"] == 9, v)
w.rail_go("tplsets"); pump()
check("... and it has a card", s["id"] in sp.cards and not vis(sp.form))
check("Rename", sp.rename(s["id"], "Short Papers") == "" and sp.cards[s["id"]].title.text() == "Short Papers" and sp.rename(s["id"], "Efforts") != "")
import openpyxl, teamlib as T
A.CONFIG_DIR = cfg
hp = os.path.join(tmp, "Heron", "Heron_Effort_List.xlsx"); os.makedirs(os.path.dirname(hp)); hl = E.EffortList(hp, "Heron"); hl.pending = True; hl.save()
w.efforts.put("Heron", path=hp); GSS.start(cfg, hp, s["id"]); T.effort_tick(sp._ws("Heron"), hp, "Heron")
told = lambda: [r[1].value for r in openpyxl.load_workbook(T.effort_book_path(hp, "Heron", cfg))["Read me"].iter_rows() if r[0].value == "It starts from"]
was = told(); sp.rename(s["id"], "Shorter Papers"); pump()
check("... and the workbook of an effort that starts from it, not open, says the new name (4.335.0)", (was, told()) == (["Short Papers"], ["Shorter Papers"]), (was, told()))
check("Remove asks first", not sp.remove(s["id"], sure=False) and s["id"] in sp.cards)
check("... then takes it out", sp.remove(s["id"], sure=True) and s["id"] not in sp.cards)
check("the first set has no Remove", [a.text() for a in sp.cards["efforts"].b_more.menu().actions()] == ["Rename..."])
w.close()
print(f"QT TPLSETS 43330 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
