"""4.332.0 (TS-1, open item 243): several Global template sets. Made once from the standards as they were, each with its
own values; an effort's set starts from one; the shared folder carries them past an app that does not know them; their
workbooks. Fictional."""
import json, os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
DATA = os.path.join(tmp, "Stationkeeper Data")
os.environ["SK_DATA_DIR"] = DATA
import effortset as ES, formats as F, globalfile as GX, globalfolder as GF, globalsets as GSS, globalstd as GS
import prodrules as PRL, rulelimits as RL, ruleset as RS, teamlib as T, templatelib as TL, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("ok  " if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(DATA, "config"); os.makedirs(cfg)
LIST = os.path.join(tmp, "Kestrel", "Kestrel_Effort_List.xlsx")
rd = lambda p: json.load(open(p, encoding="utf-8"))


def co(c, sid=""):
    with ES.as_set(sid):
        return PRL.load(c)["company"]["variables"]


def put(c, sid, key, v):
    with ES.as_set(sid):
        d = PRL.load(c); d["company"]["variables"][key] = v; PRL.save(c, d)


# the standards before this release: values for every effort, for the page-limited type, a volume of it, and RFQs
d = PRL.load(cfg)
d["company"]["variables"].update(body_font="Georgia", body_size=12)
d["types"] = [{"id": "proposal", "name": "Proposal volume"}, {"id": "cost", "name": "Cost volume", "match": ["cost"], "variables": {"table_size": 9}}]
et = lambda i: PRL.effort_type_of(d, i)
for e in d["effort_types"]:
    e["profiles"] = ["proposal", "cost"]
et("rfp_limited")["variables"] = {"body_size": 11}
et("rfp_limited")["profile_over"] = {"cost": {"variables": {"body_size": 10}}}
et("rfq")["variables"] = {"body_font": "Verdana"}
PRL.save(cfg, d)
lib = TL.Library(cfg)
lib.add("style", "Kestrel Body", {"font": "Georgia", "size": 12}); lib.keep_file(b"a kept file", "Cover.docx")
RL.set_preset(cfg, "caption_size", 8)
TL.Library(cfg)                                  # any start of the app reads it, and fills in what an older version left out
before = {m: GS._sha_file(p) for m, p in ES._members(cfg).items()}
was = {t: PRL.resolved_type(d, t, "rfp_limited") for t in ("proposal", "cost")}

check("before anything is made there is one set, Efforts, in the config folder", [s["name"] for s in GSS.sets(cfg)] == ["Efforts"] and ES.dir_of(cfg, "efforts") == cfg)
made = GSS.ensure(cfg)
check("the first time makes Page-Limited Efforts, Programs, and one for a type with values of its own", made == ["limited", "programs", "rfq"]
      and [s["name"] for s in GSS.sets(cfg)] == ["Efforts", "Page-Limited Efforts", "Programs", "RFQ response"], GSS.sets(cfg))
check("their list is a saved format", rd(os.path.join(cfg, GSS.FILE))["format"] == F.number("template sets") == GSS.FORMAT)
check("the first set's files are not touched", {m: GS._sha_file(p) for m, p in ES._members(cfg).items()} == before)
check("a second time makes nothing", GSS.ensure(cfg) == [])
check("no work file is left among the sets", not [n for _r, _d, fs in os.walk(os.path.join(cfg, "template_sets")) for n in fs + _d if n.startswith("_") or "state" in n])
with ES.as_set("limited"):
    data = PRL.load(cfg)
v = data["company"]["variables"]
check("the page-limited values are written into its set", (v["body_size"], v["line_spacing"], v["space_after_body"], v["heading_before"], v["caption_size"], v["body_font"])
      == (11, "single", 6, 6, 8, "Georgia"), v)
now = {t: PRL.resolved_type(data, t, "rfp_limited") for t in ("proposal", "cost")}
want = {t: PRL.merge(was[t], {"variables": {k: x for k, x in RL.preset(cfg).items() if RL.plain(k)}}) for t in was}
check("... and every volume comes out as it did", now == want, [PRL.diff(now[t], want[t]) for t in now])
check("the RFQ set has its type's font", co(cfg, "rfq")["body_font"] == "Verdana" and co(cfg)["body_font"] == "Georgia")
with ES.as_set("programs"):
    check("a set has its own styles and kept files", [i["name"] for i in TL.Library(cfg).items] == ["Kestrel Body"] and os.listdir(os.path.join(ES.base(cfg), "template_library", "sources")))

put(cfg, "programs", "body_size", 13)
check("a change in one set stays in it", (co(cfg, "programs")["body_size"], co(cfg)["body_size"], co(cfg, "limited")["body_size"]) == (13, 12, 11))
ES.view_global(True, "programs")
check("the set in view is the one every page reads", ES.base(cfg).endswith("programs") and ES.set_here() == "programs" and ES.shared(cfg) == cfg)
ES.view_global(False)
check("a value of the preset is a value of the Page-Limited set", RL.set_preset(cfg, "space_after_body", 3) == 3 and co(cfg, "limited")["space_after_body"] == 3 and RL.preset(cfg)["space_after_body"] == 3)
check("... and the customer's smallest stays on Rules", RL.preset(cfg)["table_size"] == RL.CUSTOMER_MIN and RL.set_preset(cfg, "table_size", 8) == 8 and "table_size" in str(rd(os.path.join(cfg, "rules.json"))))
RL.set_preset(cfg, "table_size", RL.CUSTOMER_MIN)

# names
bad = [GSS.name_problem(cfg, n) for n in ("", "efforts", "A/B", "CON", "Ends.", "x" * 61)]
check("a name it cannot have is refused in a sentence", all(bad), bad)
s = GSS.new(cfg, "  Navy   Efforts ", "efforts", "limited")
check("a new set has the values of the one it starts with", s["name"] == "Navy Efforts" and co(cfg, s["id"])["body_size"] == 11 and s["base"] == "limited", s)
try:
    GSS.new(cfg, "navy efforts"); check("a second set of that name is refused", False)
except ValueError as e:
    check("a second set of that name is refused", "already" in str(e))
check("rename", GSS.rename(cfg, s["id"], "Coast Efforts") == "" and GSS.name_of(cfg, s["id"]) == "Coast Efforts" and GSS.rename(cfg, s["id"], "Programs") != "")

# an effort started from a set, and one from before
ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")
ES.start(cfg, ws.root, sid="limited", name="Page-Limited Efforts")
ES.enter(cfg, ws.root)
check("an effort started from a set has its values", PRL.load(cfg)["company"]["variables"]["body_size"] == 11 and ES.starts(cfg, ws.root) == "limited")
check("... and nothing is offered while neither changed", ES.offer(cfg, ws.root)["rows"] == [])
ws.set(RS.EFFORT_KEY, {"page_limited": True, "limits": {"table_size": [9, "x", "y"]}})
lay = RS.preset_layer(cfg, ws)
check("the page-limited values are not laid over it again; the customer's smallest still is", lay.get("variables") == {"table_size": 9}, lay)
put(cfg, "limited", "caption_size", 9)
of = ES.offer(cfg, ws.root)
check("a change in its set is offered", of["files"] == ["production_standards.json"] and [r["new"] for r in of["rows"]] == ["9"], of)
check("... in words that name the set", "Page-Limited Efforts" in ES.line(cfg, ws.root), ES.line(cfg, ws.root))
put(cfg, "", "caption_size", 7)
check("a change in another set is not", len(ES.offer(cfg, ws.root)["rows"]) == 1)
ES.take(cfg, ws.root)
check("taken", PRL.load(cfg)["company"]["variables"]["caption_size"] == 9 and not ES.offer(cfg, ws.root)["rows"])
ES.leave()

OLD = os.path.join(tmp, "Heron", "Heron_Effort_List.xlsx")
wo = W.Workspace(W.data_dir_for(OLD), "Heron")
ES.start(cfg, wo.root)
wo.set("prod_std", {"effort_type": "rfp_limited", "type": "proposal"}); wo.set(RS.EFFORT_KEY, {"page_limited": True})
sha = ES._shas(ES.set_dir(wo.root)); lay = RS.preset_layer(cfg, wo)
got = GSS.adopt(cfg, wo, OLD)
check("an effort under way is named for the set it is closest to", got == {"id": "limited", "name": "Page-Limited Efforts", "kept": True}, got)
check("... its own values are untouched, and the preset goes on applying", ES._shas(ES.set_dir(wo.root)) == sha and RS.preset_layer(cfg, wo) == lay != {})
check("... and the difference is not offered as news", ES.offer(cfg, wo.root)["rows"] == [])
check("adopting twice changes nothing", GSS.adopt(cfg, wo, OLD) is None)
prog = os.path.join(tmp, "Osprey", "Osprey_Program_List.xlsx"); wp = W.Workspace(W.data_dir_for(prog), "Osprey"); ES.start(cfg, wp.root)
check("a program starts from Programs", GSS.adopt(cfg, wp, prog)["id"] == "programs")


class Reg(dict):
    def names(self):
        return list(self)


reg = Reg(Kestrel={"path": LIST}, Heron={"path": OLD}, Osprey={"path": prog, "program": True})
check("who uses each set", GSS.used_by(cfg, reg)["limited"] == ["Heron", "Kestrel"] and GSS.used_by(cfg, reg)["programs"] == ["Osprey"])
check("a set can be taken out, never the first", GSS.remove(cfg, s["id"]) and not GSS.remove(cfg, "efforts") and not GSS.get(cfg, s["id"]))
gone = GSS.new(cfg, "Short Life"); ES.start(cfg, os.path.join(tmp, "x"), sid=gone["id"], name="Short Life"); GSS.remove(cfg, gone["id"])
check("an effort whose set is gone keeps its values and reads the first", ES.starts(cfg, os.path.join(tmp, "x")) == "" and ES.has(os.path.join(tmp, "x")))

# the shared folder
fold = os.path.join(tmp, "Shared"); os.makedirs(fold)
m1 = GF.update(cfg, fold)
check("a version carries the sets and says so", m1["sets"] is True and "config/template_sets.json" in m1["files"] and m1["format"] == 2)
other = os.path.join(tmp, "PC 2", "config"); os.makedirs(other)
GF.take(other, fold)
check("another PC takes them", [x["name"] for x in GSS.sets(other)] == [x["name"] for x in GSS.sets(cfg)] and co(other, "programs")["body_size"] == 13)
check("... and has nothing waiting", GF.waiting(other, fold) == [])
# an app from before this release writes a version: the sets are not in it
old_parts = GS.MORE.pop("sets")
put(other, "", "body_size", 14); m2 = GF.update(other, fold)
GS.MORE["sets"] = old_parts
raw = rd(os.path.join(fold, "v0002", "manifest.json"))
check("a version from an older app lacks them", m2["version"] == 2 and "sets" not in raw and not any("template_sets" in m for m in raw["files"]))
check("... and is read with the sets of the version before", GF.current(fold)["sets_from"] == 1 and GF.has_sets(GF.current(fold)))
check("... so it takes none away", GF.waiting(other, fold) == [], GF.waiting(other, fold))
GF.take(cfg, fold)
check("... from a PC that takes it either", co(cfg)["body_size"] == 14 and co(cfg, "programs")["body_size"] == 13 and len(GSS.sets(cfg)) == 4)
skgs = GX.write(fold, 2)
p3 = os.path.join(tmp, "PC 3", "config"); os.makedirs(p3); GX.install(p3, skgs)
check("the version as a file has them too", len(GSS.sets(p3)) == 4 and co(p3, "limited")["body_size"] == 11)
p4 = os.path.join(tmp, "PC 4", "config"); shutil.copytree(cfg, p4)
os.remove(os.path.join(p4, GSS.FILE)); shutil.rmtree(os.path.join(p4, "template_sets"))
check("a PC that updated its app on that version takes the folder's sets, not ones of its own", GF.bring_sets(p4, fold) and co(p4, "programs")["body_size"] == 13 and GF.waiting(p4, fold) == [])
p5, f5 = os.path.join(tmp, "PC 5", "config"), os.path.join(tmp, "Old shared"); os.makedirs(p5); os.makedirs(f5)
GS.MORE.pop("sets"); put(p5, "", "body_size", 10); GF.update(p5, f5); GS.MORE["sets"] = old_parts
GSS.ensure(p5)
check("a folder from before the sets: a PC that can write offers its own", any(r["part"] == "Template Sets" for r in GF.waiting(p5, f5)))
can = GF.can_update; GF.can_update = lambda _f: False
check("... one that only reads has nothing waiting", GF.waiting(p5, f5) == [])
GF.can_update = can
GF.take(p5, f5)
check("... and taking that version leaves its sets", len(GSS.sets(p5)) == 3)
A = [GS._sha_file(p) for _m, p in sorted(GS.parts(p5)["sets"][1].items())]
shutil.rmtree(os.path.join(p5, "template_sets")); os.remove(os.path.join(p5, GSS.FILE)); GSS.ensure(p5)
check("the same standards make the same sets", A == [GS._sha_file(p) for _m, p in sorted(GS.parts(p5)["sets"][1].items())])

# the workbooks
import openpyxl
S = {"team_library": os.path.join(tmp, "Lib")}
T._settings = lambda: S
r = T.tick_all(cfg, S)
names = sorted(f for f in os.listdir(S["team_library"]) if f.endswith(".xlsx"))
check("one workbook a set, beside Global Standards.xlsx", names == ["Global Standards.xlsx", "Page-Limited Efforts Template Set.xlsx", "Programs Template Set.xlsx",
                                                                   "RFQ response Template Set.xlsx"], (names, r))
wb = openpyxl.load_workbook(os.path.join(S["team_library"], "Programs Template Set.xlsx")); g = openpyxl.load_workbook(os.path.join(S["team_library"], "Global Standards.xlsx"))
check("it says it is Global Standards and whose", wb["Read me"]["B1"].value == "Global Standards" and wb["Read me"]["B2"].value == "Programs")
check("the lists, the rules and the fields are in the first only", not {"Fields", "Rules", "Phrases"} & set(wb.sheetnames) and "Fields" in g.sheetnames, wb.sheetnames)

row = next(r for r in wb["Settings"].iter_rows(min_row=2) if "body" in str(r[0].value).lower() and "size" in str(r[0].value).lower())
check("it holds that set's values", float(row[1].value) == 13, row[1].value)
row[1].value = 15; wb.save(os.path.join(S["team_library"], "Programs Template Set.xlsx"))
r = T.tick_all(cfg, S)
check("a value typed in it reaches that set only", (co(cfg, "programs")["body_size"], co(cfg)["body_size"]) == (15, 14) and any("Programs Template Set" in x for x in r["said"]), r)
check("... and its state is kept beside the sets, not among them", os.listdir(os.path.join(cfg, "template_sets_state")) and not GF.waiting(other, fold))
GSS.rename(cfg, "programs", "Program Plans"); T.tick_all(cfg, S)
names = os.listdir(S["team_library"])
check("a set's new name is its workbook's", "Program Plans Template Set.xlsx" in names and "Programs Template Set.xlsx" not in names, names)
with ES.as_global():
    T.write_effort_book(ws, LIST, "Kestrel", cfg)
eb = openpyxl.load_workbook(T.effort_book_path(LIST, "Kestrel", cfg))["Read me"]
line = lambda sh: next((r[1].value for r in sh.iter_rows() if r[0].value == "It starts from"), None)
check("an effort's workbook says the set it starts from", line(eb) == "Page-Limited Efforts" and eb["B1"].value == "Effort Standards", [c.value for c in eb["A"]])
T.write_effort_book(ws, LIST, "Kestrel", cfg)
check("... once", [c.value for c in openpyxl.load_workbook(T.effort_book_path(LIST, "Kestrel", cfg))["Read me"]["A"]].count("It starts from") == 1)
# 4.335.0 review: the name on that line is how the macros find the set's workbook, so it follows the set
import app_gui as A
A.CONFIG_DIR = cfg
told = lambda: line(openpyxl.load_workbook(T.effort_book_path(LIST, "Kestrel", cfg))["Read me"])
GSS.rename(cfg, "limited", "Short Efforts"); T.effort_tick(ws, LIST, "Kestrel")
check("a set renamed: the effort's workbook says the new name, with nothing else changed", told() == "Short Efforts", told())
at = os.stat(T.effort_book_path(LIST, "Kestrel", cfg)).st_mtime_ns; T.effort_tick(ws, LIST, "Kestrel")
check("... written once, not on every look", os.stat(T.effort_book_path(LIST, "Kestrel", cfg)).st_mtime_ns == at)
check("no other set can be called Global Standards, which means the first one", GSS.name_problem(cfg, "global  standards") != "" and GSS.name_problem(cfg, "Global Standards 2") == "")
GSS.rename(cfg, "efforts", "Proposals")
check("nor Efforts once the first one has another name", GSS.name_problem(cfg, "Efforts") != "" and GSS.name_problem(cfg, "Efforts", "efforts") == "")

# 4.335.0 review of PR 163: a list of sets that is there but cannot be read (locked, garbled) is never written over
LISTF = os.path.join(cfg, GSS.FILE)
good = open(LISTF, encoding="utf-8").read()
own = GSS.new(cfg, "Kept Set")["id"]
good = open(LISTF, encoding="utf-8").read()
mark = os.path.join(ES.dir_of(cfg, "limited"), "kept.txt"); open(mark, "w").close()
def says(f):
    try:
        return f()
    except ValueError as e:
        return str(e)
def held(what, f):
    """f with the list unreadable: it leaves the list, every set's folder and nothing half made."""
    open(LISTF, "w", encoding="utf-8").write("{half")
    dirs = sorted(os.listdir(os.path.join(cfg, ES.SETS)))
    r = says(f)
    check(what, open(LISTF, encoding="utf-8").read() == "{half" and sorted(os.listdir(os.path.join(cfg, ES.SETS))) == dirs and os.path.exists(mark), r)
    open(LISTF, "w", encoding="utf-8").write(good)
    return r
r = held("an unreadable list: a rename leaves it", lambda: GSS.rename(cfg, "efforts", "Other"))
check("... and says why", "cannot be read" in str(r), r)
r = held("... a new set leaves it", lambda: GSS.new(cfg, "Another"))
check("... and says why", "cannot be read" in str(r), r)
held("... a set from an effort leaves it", lambda: GSS.from_effort(cfg, ws, "Another"))
held("... taking one out leaves it", lambda: GSS.remove(cfg, own))
held("... opening the app does not make the starting sets again", lambda: GSS.ensure(cfg))
real = GSS._place
def lost(c, sid, fill):
    real(c, sid, fill); open(LISTF, "w", encoding="utf-8").write("{half")
GSS._place = lost
held("... nor when it goes while a set is being copied", lambda: GSS.new(cfg, "Another"))
held("... or made from an effort", lambda: GSS.from_effort(cfg, ws, "Another"))
GSS._place = real
check("read again, every set is there", {"Kept Set", "Short Efforts"} <= {s["name"] for s in GSS.sets(cfg)}, [s["name"] for s in GSS.sets(cfg)])
bare = tempfile.mkdtemp()
check("no list saved yet: the first set can still be renamed", GSS.rename(bare, "efforts", "Ours") == "" and GSS.name_of(bare, "efforts") == "Ours")
shutil.rmtree(bare, ignore_errors=True)

print(f"TEST TPLSETS43320 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
shutil.rmtree(tmp, ignore_errors=True)
sys.exit(0 if all(checks) else 1)
