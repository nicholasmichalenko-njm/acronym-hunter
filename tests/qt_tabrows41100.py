"""4.110.0 offscreen: one record, the Styles page works on the Styles tab (step FS4 of
claude/stationkeeper-formatting-styles-first-direction.md). A style saved, renamed or removed on the Styles page is
written as its row; a row changed in the workbook comes back as a new version; a row the library lacks comes in; the
first join writes nothing over (U1); a style both sides changed waits with three answers; a Draft row has Approve.
The tab is told apart by Name and Set (U2, Nicholas 2026-12-03 22:20 MT): a set's own row is kept apart and written
back as it is; a name two styles hold waits. Invented style names; no file is read."""
import json, os, sys, tempfile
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
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, stylestockview as SV
from skqt.mainwin import MainWindow
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


import stylerows as SR

# ---------------------------------------------------------------- the tab's key: Name and Set (no window)
rows = [{"Name": "Osprey Body", "Set": "", "Size (pt)": 11}, {"Name": "Osprey Body", "Set": "Osprey PL", "Size (pt)": 10},
        {"Name": "Osprey Head", "Set": "Osprey RFP", "Size (pt)": 14}, {"Name": "osprey head", "Set": "Osprey PL", "Size (pt)": 13}]
check("a name's blank-Set row is the standard's; its other rows are the sets' own", SR.set_rows(rows) == {1, 3}, SR.set_rows(rows))
check("with no blank Set, the first row is the standard's", SR.set_rows(rows[2:]) == {1})
check("a name held once has no set row", SR.set_rows(rows[:1]) == set())

cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
pg = w.styles_page
book = os.path.join(tmp, "Global Standards.xlsx")
data = PRL.load(w.config_dir)
data["company"]["style_defs"] = {"Osprey Body": {"type": "paragraph", "font": "Arial", "size": 11}}
SB.write(book, data["company"])
import openpyxl
wb = openpyxl.load_workbook(book); ws = wb["Styles"]
head = [c.value for c in ws[1]]
row = [c.value for c in ws[2]]
row[head.index("Set")] = "Osprey PL"; row[head.index("Size (pt)")] = 10; row[head.index("ID")] = "pl-row"
ws.append(row); wb.save(book)
got = SB.read(book)
res = SB.apply(data["company"], [], got)
c = res["company"]
check("read: the standard keeps the blank-Set row", c["style_defs"]["Osprey Body"].get("size") == 11, c["style_defs"])
sets = SR.set_rows_of(c)
check("read: the set's own row is kept apart with its set and values", len(sets) == 1 and sets[0]["set"] == "Osprey PL"
      and sets[0]["props"].get("size") == 10 and sets[0]["meta"]["id"] == "pl-row", sets)
SB.write(book, c)
again = SB.read(book)
names = [(r.get("Name"), r.get("Set") or "", r.get("Size (pt)")) for r in again["sheets"]["Styles"]]
check("written back: both rows, the set's as it was", names == [("Osprey Body", "", 11), ("Osprey Body", "Osprey PL", 10)], names)
import bookmerge as BM
theirs = SB.read(book)
for r in theirs["sheets"]["Styles"]:
    if r.get("Set") == "Osprey PL":
        r["Size (pt)"] = 9
merged, rep = BM.merge(SB.read(book), SB.read(book), theirs)
ms = [(r.get("Set") or "", r.get("Size (pt)")) for r in merged["sheets"]["Styles"]]
check("the merge tells the two rows apart by Name and Set", ms == [("", 11), ("Osprey PL", 9)] and rep["both"] == [], (ms, rep))

# ---------------------------------------------------------------- the first join: nothing written over (U1)
data = PRL.load(w.config_dir)
data["company"]["style_defs"] = {"Osprey Body": {"type": "paragraph", "font": "Arial", "size": 11},
                                 "Osprey Head": {"type": "paragraph", "font": "Arial", "size": 14, "bold": True}}
data["company"]["book_meta"] = {"Styles": {"_held": {"Osprey Captured": {"type": "paragraph", "font": "Georgia", "size": 10}},
                                           "Osprey Captured": {"status": "Draft"}}}
PRL.save(w.config_dir, data)
lib = pg.lib
own, _s = SL.new_style(lib, "Osprey Own", "paragraph", {"font": "Arial", "size": 12})
diff, _s = SL.new_style(lib, "Osprey Head", "paragraph", {"font": "Arial", "size": 16, "bold": True})
_st = w.status
w.status = lambda t, *a, **k: (said.append(t), _st(t, *a, **k))[1]
said = []
w.go("styles"); app.processEvents()
c = PRL.load(w.config_dir)["company"]
check("the tab's row stands where the app's style differs", c["style_defs"]["Osprey Head"]["size"] == 14
      and diff["id"] in pg.clash_ids, (c["style_defs"]["Osprey Head"], pg.clash_ids))
check("a style only the app had is offered as a Draft row, not used yet", "Osprey Own" not in c["style_defs"]
      and c["book_meta"]["Styles"]["_held"]["Osprey Own"]["size"] == 12
      and c["book_meta"]["Styles"]["Osprey Own"]["status"] == "Draft", c["book_meta"]["Styles"].get("Osprey Own"))
bodies = [i for i in lib.items if i["kind"] == "style" and lib.base_of(i) == "Osprey Body"]
check("an Approved row the library lacked comes in from the Styles tab", len(bodies) == 1
      and bodies[0].get("source") == SR.FROM_TAB and lib.values(bodies[0])["size"] == 11, bodies)
check("a Draft row the library lacks stays on the tab, greyed", "Osprey Captured" in pg.tab_only_names
      and not any(lib.base_of(i) == "Osprey Captured" for i in lib.items if i["kind"] == "style"), pg.tab_only_names)
check("the status line says what was taken across", any(t.startswith("Styles: ") and "1 written to the Styles tab" in t
      and "1 new from the Styles tab" in t for t in said), said)

# ---------------------------------------------------------------- the three answers on a row that differs
pg.select(diff["id"]); app.processEvents()
menu = pg.row_menu(run=False)
sub = [a for a in menu.actions() if a.menu() is not None and a.text() == "The Styles tab's row differs"]
check("the row's menu has the three answers", sub and [x.text() for x in sub[0].menu().actions()] == [t for _k, t in SR.CHOICES],
      [a.text() for a in menu.actions()])
new = SV.answer(pg, diff["id"], "theirs")
c = PRL.load(w.config_dir)["company"]
check("take the row's: a new version, labelled, with the row's values", new is not None and new["id"] != diff["id"]
      and new.get("label") == SR.WORKBOOK and lib.values(new)["size"] == 14 and c["style_defs"]["Osprey Head"]["size"] == 14, new)
check("... and the row no longer waits", new["id"] not in pg.clash_ids and diff["id"] not in pg.clash_ids, pg.clash_ids)

# ---------------------------------------------------------------- a change on one side is taken across
heads = lambda: lib.latest(new["id"])        # noqa: E731
ch, _s = SL.change_style(lib, heads()["id"], {"font": "Arial", "size": 15, "bold": True})
pg.fill_rows(); app.processEvents()
c = PRL.load(w.config_dir)["company"]
check("changed in the app: written as its row", c["style_defs"]["Osprey Head"]["size"] == 15, c["style_defs"]["Osprey Head"])
import teamlib as TLB
check("... and the workbook is marked to be written", TLB.state(w.config_dir).get("dirty"))
data = PRL.load(w.config_dir); data["company"]["style_defs"]["Osprey Body"]["size"] = 12; PRL.save(w.config_dir, data)
pg.fill_rows(); app.processEvents()
bl = lib.latest(bodies[0]["id"])
check("changed in the workbook: a new version of the style, labelled", bl["id"] != bodies[0]["id"]
      and bl.get("label") == SR.WORKBOOK and lib.values(bl)["size"] == 12, (bl, lib.values(bl)))

# ---------------------------------------------------------------- both sides changed: the row stands and waits
SL.change_style(lib, bl["id"], {"font": "Arial", "size": 13})
data = PRL.load(w.config_dir); data["company"]["style_defs"]["Osprey Body"]["size"] = 14; PRL.save(w.config_dir, data)
pg.fill_rows(); app.processEvents()
c = PRL.load(w.config_dir)["company"]
bl2 = lib.latest(bl["id"])
check("changed on both sides: the row stands and the style waits", c["style_defs"]["Osprey Body"]["size"] == 14
      and bl2["id"] in pg.clash_ids, (c["style_defs"]["Osprey Body"], pg.clash_ids))
SV.answer(pg, bl2["id"], "mine")
c = PRL.load(w.config_dir)["company"]
check("keep mine: the row takes the app's values", c["style_defs"]["Osprey Body"]["size"] == 13 and bl2["id"] not in pg.clash_ids)

SL.change_style(lib, lib.latest(bl2["id"])["id"], {"font": "Arial", "size": 10})
data = PRL.load(w.config_dir); data["company"]["style_defs"]["Osprey Body"]["size"] = 18; PRL.save(w.config_dir, data)
pg.fill_rows(); app.processEvents()
mine_now = lib.latest(bl2["id"])
check("changed on both sides again: it waits", mine_now["id"] in pg.clash_ids, pg.clash_ids)
kb = SV.answer(pg, mine_now["id"], "both", "Osprey Body Tight")
c = PRL.load(w.config_dir)["company"]
tight = [i for i in lib.items if i["kind"] == "style" and lib.base_of(i) == "Osprey Body Tight"]
check("keep both: the row keeps its name with its values, yours is a row of its own", kb is not None
      and c["style_defs"]["Osprey Body"]["size"] == 18 and c["style_defs"]["Osprey Body Tight"]["size"] == 10
      and len(tight) == 1 and lib.values(lib.latest(bl2["id"]))["size"] == 18, (c["style_defs"].get("Osprey Body Tight"), tight))
check("a name the library has is refused for keep both", SV.answer(pg, lib.latest(bl2["id"])["id"], "both", "osprey head") is None)

# ---------------------------------------------------------------- Approve a Draft row
menu = SV.tab_menu(pg, run=False, name="Osprey Captured")
check("a greyed Draft row has Approve", menu is not None and [a.text() for a in menu.actions()] == ["Approve"])
SV.approve(pg, "Osprey Captured")
c = PRL.load(w.config_dir)["company"]
check("approved: the row is the standard's, and Approved", c["style_defs"].get("Osprey Captured", {}).get("font") == "Georgia"
      and c["book_meta"]["Styles"]["Osprey Captured"]["status"] == "Approved", c["book_meta"]["Styles"].get("Osprey Captured"))
check("... and the library takes it in", any(lib.base_of(i) == "Osprey Captured" for i in lib.items if i["kind"] == "style"))
check("a row of the app's own Draft is not a clash", own["id"] not in pg.clash_ids)
SV.approve(pg, "Osprey Own")
c = PRL.load(w.config_dir)["company"]
check("the app's own Draft approved is used", c["style_defs"].get("Osprey Own", {}).get("size") == 12)

# ---------------------------------------------------------------- rename, remove, a row taken out
data = PRL.load(w.config_dir); data["company"]["book_meta"]["Styles"]["Osprey Own"]["id"] = rid = "own-row"
PRL.save(w.config_dir, data)                                  # the ID the workbook gives a row when it is written
r = SV.rename(pg, own["id"], "Osprey Mine")
c = PRL.load(w.config_dir)["company"]
check("renamed: the row is renamed and keeps its ID", r is not None and "Osprey Own" not in c["style_defs"]
      and "Osprey Mine" in c["style_defs"] and c["book_meta"]["Styles"]["Osprey Mine"].get("status") == "Approved"
      and rid and c["book_meta"]["Styles"]["Osprey Mine"].get("id") == rid, (list(c["style_defs"]), rid))
cap = next(i for i in lib.items if i["kind"] == "style" and lib.base_of(i) == "Osprey Captured")
pg.remove([cap["id"]])
c = PRL.load(w.config_dir)["company"]
check("removed from the library: the row is taken off", "Osprey Captured" not in c["style_defs"], list(c["style_defs"]))
data = PRL.load(w.config_dir); data["company"]["style_defs"].pop("Osprey Mine"); PRL.save(w.config_dir, data)
pg.fill_rows(); app.processEvents()
c = PRL.load(w.config_dir)["company"]
check("a row taken out of the workbook is not written back", "Osprey Mine" not in c["style_defs"]
      and any(lib.base_of(i) == "Osprey Mine" for i in lib.items if i["kind"] == "style"))

# ---------------------------------------------------------------- a name two styles hold waits for the macros
import stylehistory as SH
two, _s = SL.new_style(lib, "Osprey Two", "paragraph", {"font": "Arial", "size": 10})
pg.fill_rows(); app.processEvents()
check("a name held once is written", "Osprey Two" in PRL.load(w.config_dir)["company"]["book_meta"]["Styles"])
k = SL.new_set(lib, "Osprey PL")
other, _n = SH.create_version(lib, two["id"], [k["id"]])
SL.change_style(lib, other["id"], {"font": "Arial", "size": 9})
pg.joined_at = None; pg.fill_rows(); app.processEvents()
# 4.130.0 (open item B25's second half, at his word): the macros read Name and Set since 1.32.0, so a name two styles
# hold, one of them in a single set, is written as that set's own row instead of waiting.
check("a name two styles hold, one in a single set, no longer waits (4.130.0)", "Osprey Two" not in pg.waits, pg.waits)
c = PRL.load(w.config_dir)["company"]
check("... its set's own row is written with the Set (4.130.0)", [x["set"] for x in SR.set_rows_of(c) if x["name"] == "Osprey Two"]
      == ["Osprey PL"], SR.set_rows_of(c))

# ---------------------------------------------------------------- the macros' person, and an effort's own library
check("who made a change is the Windows user name, as the macros stamp it",
      SR._who() == (os.environ.get("USERNAME") or __import__("getpass").getuser()))
import effortset as ES
ES.view_global(False)                          # 4.333.0: with nothing open the page was on the first Global set
ES.enter(w.config_dir, os.path.join(tmp, "effort"))
import templatelib as TL
elib = TL.Library(w.config_dir)
elib.add("style", "Osprey Effort Only", {"type": "paragraph", "font": "Arial", "size": 9}, source="test", summary="")
SR.apply(w.config_dir, elib)
check("with an effort open, its own styles are joined to its own set (4.354.1, error E21)",
      "Osprey Effort Only" in PRL.load(w.config_dir)["company"]["style_defs"])
with ES.as_global():
    check("... and never to the Global Standards", "Osprey Effort Only" not in PRL.load(w.config_dir)["company"]["style_defs"])
ES.leave()

print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
