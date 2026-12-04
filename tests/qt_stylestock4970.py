"""4.97.0 offscreen: Styles, taking stock (step FS1 of claude/stationkeeper-formatting-styles-first-direction.md;
Nicholas 2026-11-30 18:04: "first and foremost, taking stock of styles and being able to see them in the application").
The Styles page says where each style is kept: on the Styles tab of the Global Standards workbook (Approved, Draft or
Retired), in the app only, or in both and different; a count line; a filter for each; the tab's rows the app does not
have are listed greyed with their values; Rename... is a visible button. Nothing is merged, moved or written to the
standard or the workbook. Invented style names; no file is read."""
import copy, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import prodrules as PRL
import standardsbook as SB
import stylelib as SL
import stylestock as SK
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, stylestockview as SV
from skqt.mainwin import MainWindow
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
pg = w.styles_page

# ---------------------------------------------------------------- with nothing anywhere, the page is as it was
w.go("styles"); app.processEvents()
check("no style anywhere: the one way in, no count line, no Rename", pg.empty.isVisible() and not pg.rows.isVisible()
      and not pg.stock_line.isVisible() and not pg.b_rename.isVisible())

# ---------------------------------------------------------------- a fictional Styles tab: three Approved rows, a Draft, a Retired
data = PRL.load(w.config_dir)
data["company"]["style_defs"] = {"Osprey Body": {"type": "paragraph", "font": "Arial", "size": 11},
                                 "Osprey Head": {"type": "paragraph", "font": "Arial", "size": 14, "bold": True},
                                 "Osprey Note": {"type": "paragraph", "font": "Arial", "size": 9}}
data["company"]["book_meta"] = {"Styles": {"_held": {"Osprey Captured": {"type": "paragraph", "font": "Georgia", "size": 10},
                                                     "Osprey Old": {"type": "character", "italic": True}},
                                           "Osprey Captured": {"status": "Draft", "set": "RFP"}, "Osprey Old": {"status": "Retired"}}}
PRL.save(w.config_dir, data)
import teamlib as TLB
st0 = TLB.state(w.config_dir); st0["dirty"] = False; TLB._save_state(w.config_dir, st0)    # the test's own save marked it
before = json.dumps(PRL.load(w.config_dir)["company"], sort_keys=True, default=str)
tab = SK.tab(w.config_dir)
check("the tab is read with each row's status", {r["name"]: r["status"] for r in tab.values()} == {
    "Osprey Body": "Approved", "Osprey Head": "Approved", "Osprey Note": "Approved", "Osprey Captured": "Draft", "Osprey Old": "Retired"}, tab)
check("a row kept aside keeps its values and its set", tab["osprey captured"]["values"].get("font") == "Georgia" and tab["osprey captured"]["set"] == "RFP")

w.go("styles"); app.processEvents()
# 4.110.0 (FS4): the checks of this test that held "nothing is written" are rewritten for the join (Nicholas, 2026-12-04:
# "Rewrite the 21 checks"); qt_tabrows41100 tests the join itself.
check("the tab's Approved rows come into the app; its Draft and Retired rows are listed greyed", pg.rows.isVisible()
      and not pg.empty.isVisible() and pg.rows.count() == 5 and len(pg.row_ids) == 3
      and pg.tab_only_names == ["Osprey Captured", "Osprey Old"], (pg.rows.count(), pg.tab_only_names))
check("the count line says what is on the tab", pg.stock_line.isVisible() and pg.stock_line.text().startswith(
    "On the Styles tab: 5 (3 Approved, 1 Draft, 1 Retired) · In the app only: 0 · In both and different: 0 · On the Styles tab only: 2"),
    pg.stock_line.text())

# ---------------------------------------------------------------- styles in the app: the same, different, and the app's own
body = pg.new_style("Osprey Body", "paragraph", {"font": "Arial", "size": 11})
head = pg.new_style("Osprey Head", "paragraph", {"font": "Arial", "size": 16, "bold": True})
extra = pg.new_style("Osprey Extra", "character", {"italic": True})
app.processEvents()
check("a style made or changed in the app is written as its row", pg.kept[head["id"]]["where"] == SK.BOTH
      and pg.kept[head["id"]]["row"]["values"].get("size") == 16 and pg.kept[extra["id"]]["where"] == SK.BOTH, pg.kept[head["id"]])
data = PRL.load(w.config_dir)                                    # the row changed in the workbook and the style in the app:
data["company"]["style_defs"]["Osprey Head"]["size"] = 14        # both changed, so the row stands and they differ
data["company"]["style_defs"].pop("Osprey Extra")                # a row taken out of the workbook is not written back
PRL.save(w.config_dir, data)
head, _s = SL.change_style(pg.lib, head["id"], {"font": "Arial", "size": 18, "bold": True})
pg.refresh(); app.processEvents()
check("a style with its row's values is kept in both", pg.kept[body["id"]]["where"] == SK.BOTH and pg.kept[body["id"]]["status"] == "Approved", pg.kept[body["id"]])
check("a style with other values is in both and different, and says which value",
      pg.kept[head["id"]]["where"] == SK.DIFFER and pg.kept[head["id"]]["diff"] == [("Size (pt)", "14", "18")], pg.kept[head["id"]])
check("a style with no row is in the app only", pg.kept[extra["id"]]["where"] == SK.APP and pg.kept[extra["id"]]["row"] is None)
check("the count line counts each", pg.stock_line.text() == "On the Styles tab: 5 (3 Approved, 1 Draft, 1 Retired) · In the app only: 1 · "
      "In both and different: 1 · On the Styles tab only: 2 · In two sets with other values: 0", pg.stock_line.text())
check("the list: the app's four styles, then the tab's two the app lacks", len(pg.row_ids) == 4 and pg.rows.count() == 6
      and pg.tab_only_names == ["Osprey Captured", "Osprey Old"], (pg.row_ids, pg.tab_only_names))


def cells(i):
    wd = pg.rows.itemWidget(pg.rows.item(i))
    return [x.text() for x in wd.findChildren(QLabel) if x.objectName() in ("keptIn", "keptStatus")]


by_id = {pg.rows.item(i).data(Qt.UserRole): i for i in range(pg.rows.count()) if pg.rows.item(i).data(Qt.UserRole)}
check("each row has a Kept in cell with the tab's status", cells(by_id[body["id"]]) == ["Styles tab and app", "Approved"]
      and cells(by_id[head["id"]]) == ["Both, and they differ", "Approved"] and cells(by_id[extra["id"]]) == ["App only"],
      [cells(i) for i in range(3)])
kept_cell = pg.rows.itemWidget(pg.rows.item(by_id[head["id"]])).findChild(QLabel, "keptIn").parentWidget()
check("resting on a different one says what the row says and what the app has",
      "Size (pt): the row says 14, the app has 18" in kept_cell.toolTip(), kept_cell.toolTip())
grey = [i for i in range(pg.rows.count()) if pg.rows.item(i).data(SV.TAB_ROLE)]
check("a row of the tab the app lacks is greyed, says Draft or Retired, and cannot be selected",
      [cells(i) for i in grey] == [["Styles tab only", "Draft"], ["Styles tab only", "Retired"]]
      and all(pg.rows.itemWidget(pg.rows.item(i)).graphicsEffect() is not None for i in grey)
      and all(not (pg.rows.item(i).flags() & Qt.ItemIsSelectable) for i in grey), [cells(i) for i in grey])
pg.rows.selectAll(); app.processEvents()
check("... so no action reaches it", sorted(pg.selected_ids()) == sorted(pg.row_ids) and pg.review(None) is None)
pg.rows.clearSelection()

# ---------------------------------------------------------------- a filter for each
seen = {}
for key, _t in SK.WHERE:
    pg.where_f.setCurrentIndex(pg.where_f.findData(key)); app.processEvents()
    seen[key] = (sorted(pg.lib.base_of(pg.lib.get(i)) for i in pg.row_ids), list(pg.tab_only_names))
check("On the Styles tab: the styles with a row, and the rows the app lacks", seen[SK.TAB] == (["Osprey Body", "Osprey Head", "Osprey Note"],
      ["Osprey Captured", "Osprey Old"]), seen[SK.TAB])
check("In the app only", seen[SK.APP] == (["Osprey Extra"], []), seen[SK.APP])
check("In both and different", seen[SK.DIFFER] == (["Osprey Head"], []), seen[SK.DIFFER])
check("Kept anywhere shows all", seen[""] == (["Osprey Body", "Osprey Extra", "Osprey Head", "Osprey Note"], ["Osprey Captured", "Osprey Old"]), seen[""])
check("the count line is for the whole library whatever is filtered", "In the app only: 1" in pg.stock_line.text())
pg.where_f.setCurrentIndex(0)
pg.kind_f.setCurrentIndex(pg.kind_f.findData("character")); app.processEvents()
check("the kind filter holds for the tab's rows too", pg.tab_only_names == ["Osprey Old"] and len(pg.row_ids) == 1, pg.tab_only_names)
pg.kind_f.setCurrentIndex(0)
pg.find.setText("captured"); app.processEvents()
check("Find holds for the tab's rows too", pg.tab_only_names == ["Osprey Captured"] and pg.row_ids == [], pg.tab_only_names)
pg.find.setText(""); app.processEvents()

# ---------------------------------------------------------------- two sets, one name, other values (what U2 waits for)
rfp, rfi = pg.new_set(name="Osprey RFP"), pg.new_set(name="Osprey RFI")
SL.add_to_set(pg.lib, rfp["id"], [body["id"]])
body2, st = SL.change_style(pg.lib, body["id"], {"font": "Arial", "size": 10})
SL.add_to_set(pg.lib, rfi["id"], [body2["id"]])
pg.refresh(); app.processEvents()
check("a name two sets hold with other values is counted and named", SK.in_two_sets(pg.lib) == ["Osprey Body"]
      and pg.stock_line.text().endswith("In two sets with other values: 1") and "Osprey Body" in pg.stock_line.toolTip(),
      (SK.in_two_sets(pg.lib), pg.stock_line.text()))
SL.add_to_set(pg.lib, rfi["id"], [head["id"]]); SL.add_to_set(pg.lib, rfp["id"], [head["id"]])
check("one style in two sets is not counted", SK.in_two_sets(pg.lib) == ["Osprey Body"])
pg.sets.setCurrentRow(1); app.processEvents()
check("a set shows its own styles and none of the tab's rows", pg.sid and pg.tab_only_names == [] and pg.rows.count() == len(pg.row_ids))
pg.sets.setCurrentRow(0); app.processEvents()

# ---------------------------------------------------------------- Rename, a visible button
check("Rename... is a button in the bar and on the row's menu", pg.b_rename.isVisible() and pg.b_rename.text() == "Rename..."
      and pg.b_rename in pg.bar.commands)
pg.select(extra["id"]); app.processEvents()
menu = pg.row_menu(run=False)
check("... and on the row's menu", "Rename..." in [a.text() for a in menu.actions()])
foll = pg.new_style("Osprey Follower", "paragraph", {"font": "Arial", "size": 11})
fv = pg.lib.values(foll); fv["based_on"] = "Osprey Head"; fv["_xml"] = fv["_xml"].replace('w:val="Normal"', 'w:val="OspreyHead"')
pg.lib.update(foll["id"], fv)
n_before = len(pg.lib.items)
kits_before = copy.deepcopy([k["items"] for k in SL.sets(pg.lib)])
pg.select(head["id"]); app.processEvents()
r = pg.rename(name="Osprey Heading")
check("the selected style takes the new name, the same style and versions", r is not None and r["id"] == head["id"]
      and pg.lib.base_of(pg.lib.get(head["id"])) == "Osprey Heading" and len(pg.lib.items) == n_before
      and [k["items"] for k in SL.sets(pg.lib)] == kits_before)
hv = pg.lib.values(pg.lib.get(head["id"]))
check("Word's own definition carries the name", 'w:val="Osprey Heading"' in hv["_xml"] and 'w:styleId="OspreyHeading"' in hv["_xml"], hv["_xml"])
fv = pg.lib.values(pg.lib.get(foll["id"]))
check("a style based on it follows", fv["based_on"] == "Osprey Heading" and 'w:basedOn w:val="OspreyHeading"' in fv["_xml"], fv)
check("it still matches its row on the tab, which keeps its name", pg.kept[head["id"]]["where"] == SK.DIFFER
      and pg.kept[head["id"]]["row"]["name"] == "Osprey Head" and "Osprey Head" not in pg.tab_only_names, pg.kept[head["id"]])
labs = [x.text() for x in pg.rows.itemWidget(pg.rows.item(pg.row_ids.index(head["id"]))).findChildren(QLabel)]
check("its row says the name it has on the tab", "On the tab as Osprey Head" in labs, labs)
both = [i for i in pg.lib.items if i["kind"] == "style" and pg.lib.base_of(i) == "Osprey Body"]
r2 = pg.rename(body["id"], "Osprey Text")
check("every version of a name is renamed", r2 is not None and len(both) == 3 and all(pg.lib.base_of(pg.lib.get(i["id"])) == "Osprey Text" for i in both)
      and len({pg.lib.get(i["id"])["name"].casefold() for i in both}) == 3, [pg.lib.get(i["id"])["name"] for i in both])   # 4.110.0: the tab's version too
check("a name the library has is refused", pg.rename(extra["id"], "osprey text") is None and pg.lib.base_of(pg.lib.get(extra["id"])) == "Osprey Extra")
check("an empty name is refused", pg.rename(extra["id"], "   ") is None)
back = pg.rename(body["id"], "Osprey Body")
check("renamed back to its row's name, it is that row's again", back is not None and not pg.lib.get(body["id"]).get("tab_name")
      and pg.kept[body["id"]]["row"]["name"] == "Osprey Body")
normal, _s = pg.lib.add("style", "Normal", {"type": "paragraph", "font": "Arial", "size": 11,
                                           "_xml": f'<w:style xmlns:w="{SL.W}" w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'})
pg.refresh()
check("one of Word's own styles is not renamed", pg.rename(normal["id"], "Osprey Normal") is None and pg.lib.base_of(pg.lib.get(normal["id"])) == "Normal")
pg.rows.clearSelection()
check("with no style selected, Rename says to select one", pg.rename() is None)

# ---------------------------------------------------------------- nothing was written to the standard or a workbook
after = json.dumps(PRL.load(w.config_dir)["company"], sort_keys=True, default=str)
_c = PRL.load(w.config_dir)["company"]                     # 4.110.0 (FS4): the page works on the Styles tab
check("the standard holds the styles as rows; the row that differs stands, under its name, until answered; the row taken out stays out",
      {"Osprey Body", "Osprey Head", "Osprey Note", "Osprey Follower"} <= set(_c["style_defs"]) and "Osprey Heading" not in _c["style_defs"]
      and _c["style_defs"]["Osprey Head"].get("size") == 14 and "Osprey Extra" not in _c["style_defs"], sorted(_c["style_defs"]))
check("the workbook is marked to be written", TLB.state(w.config_dir).get("dirty"), TLB.state(w.config_dir))
check("the comparison takes Normal as naming no base, and a color with or without #",
      SK.differs({"based_on": "Normal", "color": "#c00000", "bold": False}, {"color": "C00000"}) == [])
check("a workbook's cell words compare as the app's values", SK.differs({"size": 11.0, "jc": "start"}, {"size": "11", "jc": "left"}) == [])

print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
