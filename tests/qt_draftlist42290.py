"""4.229.0 (step DL1 of the acronyms direction; his cards DL-Q1 to DL-Q5, 2026-12-18 19:22 to 19:32 MT), offscreen, on
the fictional Kestrel effort. Acronyms > Lists checks each volume's newest draft against that volume's part of the list,
in three groups with counts: Not in the list yet (green), No longer found (red), In the list. The first two open, In the
list folded; a line names the draft checked. Green: Add to the list (the Meanings window) and Open on Decide. Red: Take
out of this volume's list and Keep (until the volume's next draft), each with Undo. A meaning the draft writes another
way gets an amber mark. The Changes tab is gone (DL-Q1: "On Lists, Changes tab goes"); the Lists tab counts green plus
red. Fictional content only."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A
import acrchecks as AK, acrmore as AM, draftvols as DV, effort as E
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

hangguard.arm("QT DRAFT LIST 42290", 600)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "", flush=True)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
d = os.path.join(tmp, "Kestrel"); os.makedirs(d)
L = E.EffortList(os.path.join(d, "Kestrel_Effort_List.xlsx"), "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=L.path)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def pump(n=10):
    for _ in range(n):
        app.processEvents(); time.sleep(0.02)


w.open_effort("Kestrel"); pump()
TV, MV = "Technical Volume", "Management Volume"


def term(spelled=()):
    return {"text": 1, "figures": [], "para": 3, "head": "1.1 Approach", "spelled_first": True, "spelled_as": list(spelled)}


w.go("acronyms"); pump()
ap = w.acronym_page
s = ap.session
for t, m in (("KGS", "Kestrel Ground Segment"), ("KGONE", "Kestrel Gone Relay"), ("KSTAY", "Kestrel Stay Bus"),
             ("KMV", "Kestrel Mission Vehicle"), ("KMO", "Kestrel Mission Office")):
    AM.add_manual(s, t, "Acronym", m, "", ("results", "list"))
for t, vols in (("KGS", TV), ("KGONE", TV), ("KSTAY", f"{TV}; {MV}"), ("KMV", TV), ("KMO", MV)):
    s.effort.rows[t]["Used in volumes"] = vols
s._save_effort_list()
AK.add(w.ws, TV, {"at": "2026-12-03T10:00:00", "file": "Technical Volume draft 2.docx", "figures": {}, "unread": [],
                  "figure_info": {}, "terms": {"KGS": term(("Kestrel Ground Station",)), "KMV": term(), "KSTAY": term(),
                                               "KNEW": term()}})
AK.add(w.ws, MV, {"at": "2026-12-03T11:00:00", "file": "Management Volume draft 1.docx", "figures": {}, "unread": [],
                  "figure_info": {}, "terms": {"KMO": term()}})
DV.send_unlisted(s, TV, {"findings": [{"term": "KNEW", "kind": "unlisted"}]})
ap.fill(); pump()

# --- the tabs ---------------------------------------------------------------------------------------------------------
w.go("acrlist"); pump()
lp = w.acrlist_page
check("the Changes tab is gone: Decide, Lists, First use", w._tab_keys == ["acronyms", "acrlist", "draftacr"]
      and not hasattr(w, "acrchanges_page"), w._tab_keys)
from skqt import listgroups as LG
lp.fill(); pump()
heads = {g: lp.table.item(i, 0).text() for i, g in lp.heads.items()}
check("three groups with counts, in order", list(heads.values()) == ["Not in the list yet (1)", "No longer found (2)",
                                                                      "In the list (3)"], heads)
check("the green group holds the term found and not in the list", LG.group_of(lp, "KNEW") == LG.GREEN)
check("red: in the volume's list, not in its newest draft", LG.group_of(lp, "KGONE") == LG.RED
      and LG.group_of(lp, "KSTAY") == LG.RED, (LG.group_of(lp, "KGONE"), LG.group_of(lp, "KSTAY")))
check("found and in the list: In the list", LG.group_of(lp, "KGS") == LG.IN and LG.group_of(lp, "KMO") == LG.IN)
row = lp.row_of("KNEW")
check("a green row is tinted green, a red row red", lp.table.item(row, 0).background().color().green() > 120
      and lp.table.item(lp.row_of("KGONE"), 0).background().color().red() > 150,
      (lp.table.item(row, 0).background().color().getRgb(), lp.table.item(lp.row_of("KGONE"), 0).background().color().getRgb()))
check("the first two groups open, In the list folded", not lp.table.isRowHidden(row)
      and not lp.table.isRowHidden(lp.row_of("KGONE")) and lp.table.isRowHidden(lp.row_of("KGS")))
hin = next(i for i, g in lp.heads.items() if g == LG.IN)
LG.clicked(lp, hin, 0); pump()
check("a heading folds and opens", not lp.table.isRowHidden(lp.row_of("KGS")))
check("a line names each draft checked", "Checked against" in lp.dl_line.text() and TV in lp.dl_line.text()
      and MV in lp.dl_line.text(), lp.dl_line.text())
i_tab = w._tab_keys.index("acrlist")
check("the Lists tab counts green plus red", w.page_tabs.tabText(i_tab) == "Lists (3)", w.page_tabs.tabText(i_tab))
dcell = lp.table.item(lp.row_of("KGS"), 1)
check("a meaning the draft writes another way is marked, with the draft's words", "Kestrel Ground Station" in dcell.toolTip(),
      dcell.toolTip())

# --- the rows' commands --------------------------------------------------------------------------------------------
lp.select(["KNEW"])
from skqt import acrlistbar as LB
check("a green row offers Add to the list and Open on Decide", [a for a, _f in LB.row_actions(lp)] == [LG.ADD, LG.DECIDE],
      [a for a, _f in LB.row_actions(lp)])
lp.select(["KGONE"])
acts = [a for a, _f in LB.row_actions(lp)]
check("a red row offers Take out of this volume's list and Keep first", acts[:2] == [LG.TAKE, LG.KEEP], acts)

# Green: Add to the list, in the Meanings window
win = LG.add(lp, "KNEW", run=False)
win.new.setText("Kestrel New Relay"); win.apply(); pump()
r = s.effort.rows.get("KNEW") or {}
check("Add to the list: the meaning picked goes in, with the volume", r.get("Definition") == "Kestrel New Relay"
      and r.get("Used in volumes") == TV and LG.group_of(lp, "KNEW") == LG.IN, r)
lp.undo(); pump()
check("Undo takes it back off the list (to decide again)", "KNEW" not in s.effort.rows and LG.group_of(lp, "KNEW") == LG.GREEN)

# Red: Keep
LG.keep(lp, ["KGONE"]); pump()
check("Keep turns a red row plain", LG.group_of(lp, "KGONE") == LG.IN)
lp.undo(); pump()
check("Undo: red again", LG.group_of(lp, "KGONE") == LG.RED)

# Red: Take out of this volume's list
LG.take_out(lp, ["KSTAY"]); pump()
check("Take out of one volume of two: the term stays, for the other", s.effort.rows["KSTAY"]["Used in volumes"] == TV
      and LG.group_of(lp, "KSTAY") == LG.IN, s.effort.rows["KSTAY"])
lp.undo(); pump()
check("Undo: the volume is back", MV in s.effort.rows["KSTAY"]["Used in volumes"] and LG.group_of(lp, "KSTAY") == LG.RED)
LG.take_out(lp, ["KGONE"]); pump()
check("Take out of its only volume: off the list", "KGONE" not in s.effort.rows and "KGONE" not in lp.terms and lp.row_of("KGONE") == -1)
lp.undo(); pump()
check("Undo: back on the list, red", "KGONE" in s.effort.rows and s.effort.rows["KGONE"].get("Definition") == "Kestrel Gone Relay"
      and LG.group_of(lp, "KGONE") == LG.RED, s.effort.rows.get("KGONE"))

# One volume picked
from skqt import listsvol as VOL
VOL._pick(lp, MV); pump()
check("one volume picked: only its draft, and its own part of the list", MV in lp.dl_line.text() and TV not in lp.dl_line.text()
      and LG.group_of(lp, "KGONE") is None and LG.group_of(lp, "KSTAY") == LG.RED and LG.group_of(lp, "KNEW") is None,
      (lp.dl_line.text(), LG.group_of(lp, "KGONE")))
VOL._pick(lp, VOL.ALL); pump()

# Open on Decide
LG.open_on_decide(lp, "KNEW"); pump()
check("Open on Decide goes to Decide", w.stack.currentWidget() is ap)

# A find decided on Decide (here: part of a longer term) never turns green
s.results["KNEW"]["part_of"] = "KNEWER"; w.go("acrlist"); pump(); lp.fill()
check("a find decided on Decide (part of a longer term) is not green", LG.group_of(lp, "KNEW") is None, LG.group_of(lp, "KNEW"))

print(f"\n{sum(checks)}/{len(checks)} passed", flush=True)
hangguard.end(0 if all(checks) else 1)
