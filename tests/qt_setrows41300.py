"""4.130.0 offscreen: the app writes a style set's own rows on the Styles tab (open item B25's second half; the
Stationkeeper Macros read Name and Set since 1.32.0). A style one set holds alone, while the library has more than one
style set, is written with that Set; a name held in two lines is written as a row per line; a Set a person typed
stays; a set's own row changed in the workbook comes back as a new version of its line; a set's own row the library
no longer has is taken off; two lines that each sit in several sets still wait. Invented style names; no file is read."""
import os, sys, tempfile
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
import stylehistory as SH
import stylelib as SL
import stylerows as SR
import stylestock as SK
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, stylestockview as SV
from skqt.mainwin import MainWindow
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def company():
    return PRL.load(w.config_dir)["company"]


def own(name):
    return {x["set"]: x for x in SR.set_rows_of(company()) if x["name"] == name}


def join():
    pg.joined_at = None
    return SV.join(pg)


# ---------------------------------------------------------------- where each line goes (no window)
class Lib:                                                   # just enough of a library for targets
    pass


def it(i, line=""):
    return {"id": i, "line": line}


hold = {"a": ["RFP"], "b": ["PL"], "c": ["RFP", "PL"], "d": ["X", "Y"]}
check("one line in one set of several: written with that Set", SR.targets(Lib(), [it("a")], hold, 2) == [(it("a"), "RFP", False)])
check("one line in one set while the library has one set: a blank Set", SR.targets(Lib(), [it("a")], hold, 1) == [(it("a"), "", False)])
check("one line in several sets: a blank Set", SR.targets(Lib(), [it("c")], hold, 3) == [(it("c"), "", False)])
check("two lines: the one in several sets is the name's row, the other a set's own",
      SR.targets(Lib(), [it("c"), it("b", "x")], hold, 3) == [(it("c"), "", False), (it("b", "x"), "PL", True)])
check("two lines each in one set: the first line is the name's row, with its Set",
      SR.targets(Lib(), [it("b", "x"), it("a")], hold, 3) == [(it("a"), "RFP", False), (it("b", "x"), "PL", True)])
check("two lines each in several sets cannot be told apart: the name waits",
      SR.targets(Lib(), [it("c"), it("d", "x")], hold, 4) is None)

# ---------------------------------------------------------------- the app writes them
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
pg = w.styles_page
lib = pg.lib
w.go("styles") if hasattr(w, "go") else None
app.processEvents()
rfp = SL.new_set(lib, "Heron RFP")
pl = SL.new_set(lib, "Heron PL")
body, _s = SL.new_style(lib, "Heron Body", "paragraph", {"font": "Arial", "size": 11})
head, _s = SL.new_style(lib, "Heron Head", "paragraph", {"font": "Arial", "size": 14, "bold": True})
note, _s = SL.new_style(lib, "Heron Note", "paragraph", {"font": "Arial", "size": 9})
SL.add_to_set(lib, rfp["id"], [body["id"], head["id"]])
SL.add_to_set(lib, pl["id"], [body["id"]])
join()                                                      # the first join: a style only the app had goes as a Draft
for n in ("Heron Body", "Heron Head", "Heron Note"):
    SR.approve(w.config_dir, n)
join()
c = company()
meta = c["book_meta"]["Styles"]
check("a style one set holds alone is written with that Set", meta["Heron Head"].get("set") == "Heron RFP", meta["Heron Head"])
check("a style in every set is written with a blank Set", not meta["Heron Body"].get("set"), meta["Heron Body"])
check("a style in no set is written with a blank Set", not meta["Heron Note"].get("set"), meta["Heron Note"])

other, _n = SH.create_version(lib, body["id"], [pl["id"]])
SH.save(lib, other["id"], dict(lib.values(other) or {}, size=10))
join()
o = own("Heron Body")
check("a name held in two lines: the line one set holds is that set's own row", list(o) == ["Heron PL"]
      and float(o["Heron PL"]["props"].get("size")) == 10, o)
check("... and the other line, now in Heron RFP alone, is the name's row with that Set",
      float(company()["style_defs"]["Heron Body"]["size"]) == 11
      and company()["book_meta"]["Styles"]["Heron Body"].get("set") == "Heron RFP", company()["book_meta"]["Styles"]["Heron Body"])
check("... the name does not wait", "Heron Body" not in pg.waits, pg.waits)
line = SH.top(lib, other["id"])
tab = SK.tab(company=company())
check("Kept in reads the set's own row for that line", SK.where_of(lib, line, tab)["where"] == SK.BOTH,
      SK.where_of(lib, line, tab))

# ---------------------------------------------------------------- the workbook
book = os.path.join(tmp, "Global Standards.xlsx")
SB.write(book, company())
got = SB.read(book)
rows = sorted(((r.get("Name"), r.get("Set") or "", r.get("Size (pt)")) for r in got["sheets"]["Styles"]
               if str(r.get("Name")).startswith("Heron")), key=str)
check("the workbook holds a row per name and set", rows == sorted([("Heron Body", "Heron RFP", 11), ("Heron Body", "Heron PL", 10),
                                                                    ("Heron Head", "Heron RFP", 14), ("Heron Note", "", 9)], key=str), rows)
res = SB.apply(company(), [], got)
back = {x["set"]: x for x in SR.set_rows_of(res["company"]) if x["name"] == "Heron Body"}
check("read back, the set's own row is the same row", list(back) == ["Heron PL"], back)

# ---------------------------------------------------------------- a set's own row changed in the workbook
data = PRL.load(w.config_dir)
for x in data["company"]["book_meta"]["Styles"]["_sets"]:
    if x["name"] == "Heron Body":
        x["props"]["size"] = 12
PRL.save(w.config_dir, data)
res = join()
now = SH.top(lib, line["id"])
check("changed in the workbook: a new version of that line", res["counts"]["read"] == 1 and float(lib.values(now)["size"]) == 12
      and now.get("label") == SR.WORKBOOK, (res["counts"], lib.values(now).get("size")))
check("... the name's row is untouched", float(company()["style_defs"]["Heron Body"]["size"]) == 11)

# ---------------------------------------------------------------- both changed: the row stands, three answers
data = PRL.load(w.config_dir)
for x in data["company"]["book_meta"]["Styles"]["_sets"]:
    if x["name"] == "Heron Body":
        x["props"]["size"] = 13
PRL.save(w.config_dir, data)
SH.save(lib, now["id"], dict(lib.values(now) or {}, size=8))
mine = SH.top(lib, now["id"])
join()
check("changed on both sides: the set's own row stands and the line waits", mine["id"] in pg.clash_ids
      and float(own("Heron Body")["Heron PL"]["props"]["size"]) == 13, own("Heron Body"))
SV.answer(pg, mine["id"], "mine")
check("Keep mine: the set's own row takes the app's values", float(own("Heron Body")["Heron PL"]["props"]["size"]) == 8,
      own("Heron Body"))
join()
check("... and nothing waits after", mine["id"] not in pg.clash_ids)

data = PRL.load(w.config_dir)
for x in data["company"]["book_meta"]["Styles"]["_sets"]:
    if x["name"] == "Heron Body":
        x["props"]["size"] = 15
PRL.save(w.config_dir, data)
SH.save(lib, mine["id"], dict(lib.values(mine) or {}, size=7))
mine = SH.top(lib, mine["id"])
join()
dup, st = SR.answer(w.config_dir, lib, mine["id"], "both", new_name="Heron Body Seven")
cp = next((i for i in lib.items if i.get("kind") == "style" and lib.base_of(i) == "Heron Body Seven"), None)
check("Keep both: the copy is in the set its row names", cp is not None and cp["id"] in SL.get_set(lib, pl["id"])["items"]
      and company()["book_meta"]["Styles"]["Heron Body Seven"].get("set") == "Heron PL", (st, cp and SL.sets_of(lib, cp["id"])))
join()

# ---------------------------------------------------------------- a Set a person typed stays
data = PRL.load(w.config_dir)
data["company"]["book_meta"]["Styles"]["Heron Note"]["set"] = "Heron Letters"
PRL.save(w.config_dir, data)
join()
check("a Set a person typed on the tab is left as it is", company()["book_meta"]["Styles"]["Heron Note"].get("set") == "Heron Letters")
SL.add_to_set(lib, pl["id"], [head["id"]])
join()
check("a style that joins a second set goes back to a blank Set", not company()["book_meta"]["Styles"]["Heron Head"].get("set"),
      company()["book_meta"]["Styles"]["Heron Head"])

# ---------------------------------------------------------------- the line taken out of the set
k = SL.get_set(lib, pl["id"])
k["items"] = [i for i in k["items"] if lib.get(i) is None or lib.get(i).get("family") != body["family"]]
lib.save()
join()
check("a set's own row the library no longer has is taken off", "Heron PL" not in own("Heron Body"), own("Heron Body"))
check("... and the line in no set is now the name's row, blank Set", float(company()["style_defs"]["Heron Body"]["size"]) == 15   # Keep both above took the row's 15 as the line's new version
      and not company()["book_meta"]["Styles"]["Heron Body"].get("set"), company()["book_meta"]["Styles"]["Heron Body"])

# ---------------------------------------------------------------- two lines each in several sets wait
x = SL.new_set(lib, "Heron X"); y = SL.new_set(lib, "Heron Y")
two, _s = SL.new_style(lib, "Heron Two", "paragraph", {"font": "Arial", "size": 10})
SL.add_to_set(lib, rfp["id"], [two["id"]]); SL.add_to_set(lib, pl["id"], [two["id"]])
t2, _n = SH.create_version(lib, two["id"], [x["id"], y["id"]])
join()
check("two lines each in several sets still wait, kept in the app only", "Heron Two" in pg.waits
      and "Heron Two" in SR.waiting_words(pg.waits), pg.waits)
check("... with words that say how to let it be written", "single set" in SR.waiting_words(pg.waits))

print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
