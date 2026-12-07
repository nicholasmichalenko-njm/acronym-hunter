"""4.153.0 (LT2): units in one home. The team's units are the acronym database's Type Unit rows (Always listed, System);
an old units.json is moved in once; a unit captured in Shred joins the effort's list as Type Unit; each list fills its
own template table (one list: everything in the Acronyms table). Fictional Kestrel terms."""
import json, os, sys, tempfile, types
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import app_gui as A
tmp = tempfile.mkdtemp()
A.DB_FILE = os.path.join(tmp, "acronym_database.csv")
A.SETTINGS_FILE = os.path.join(tmp, "settings.json")
with open(A.DB_FILE, "w", encoding="utf-8") as f:
    f.write("Term,Category,Definition,Action\nKSE,Acronym,Kestrel Space Element,Include\n")
import units as UN

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
with open(os.path.join(cfg, "units.json"), "w", encoding="utf-8") as f:
    json.dump({"format": 1, "units": [{"unit": "dBW", "meaning": "decibel watts", "system": "SI", "always": True},
                                      {"unit": "µV", "meaning": "microvolt", "system": "SI", "always": False}]}, f)
got = UN.load(cfg)
check("the old Settings units move into the database as Type Unit", [(u["unit"], u["always"]) for u in got] ==
      [("dBW", True), ("µV", False)], got)
rows = A.read_db_rows()
check("... with Always listed and System columns; the other rows kept", [r[0] for r in rows] == ["KSE", "dBW", "µV"]
      and rows[1][1] == "Unit" and rows[1][4].get("Always listed") == "Yes" and rows[1][4].get("System") == "SI", rows)
old = json.load(open(os.path.join(cfg, "units.json"), encoding="utf-8"))
check("units.json keeps them under moved and is not read twice", old["units"] == [] and len(old["moved"]["units"]) == 2
      and len(UN.load(cfg)) == 2)
UN.save(cfg, [{"unit": "dBW", "meaning": "decibel watts", "system": "SI", "always": True},
              {"unit": "Mbps", "meaning": "megabits per second", "system": "", "always": False}])
check("saving the units changes only the Unit rows", [r[0] for r in A.read_db_rows()] == ["KSE", "dBW", "Mbps"])
inc = A.load_database()[0]
check("the scan knows a database unit as a Unit", inc.get("Mbps", {}).get("category") == "Unit", inc.get("Mbps"))

# a unit captured in Shred joins the effort's list as Type Unit
import excerpts as EX
said = []
sess = types.SimpleNamespace(effort=object(), results={})
import acrmore as AM
AM.add_manual = lambda s, term, cat, dfn, doc, to: said.append((term, cat, dfn, to)) or "added"
host = types.SimpleNamespace(acronym_page=types.SimpleNamespace(session=sess), ws=None)
EX.get = lambda rec, xid: {"value": "", "parts": []}
EX.text_of = lambda x: "dBW"
check("a captured unit joins the list as Type Unit, with the team's meaning", UN.to_effort_list(host, object(), "x1") == "dBW"
      and said == [("dBW", "Unit", "decibel watts", ("results", "list"))], said)

# each list fills its own table
import setuptemplate as ST, acrtypelists as AT, workspace as W
root = os.path.join(tmp, "effort data"); ws = W.Workspace(root)
erows = {"KSE": {"Status": "In the list", "Definition": "Kestrel Space Element", "Type": "Acronym"},
         "Ω": {"Status": "In the list", "Definition": "ohm", "Type": "Symbol"},
         "Gbps": {"Status": "In the list", "Definition": "gigabits per second", "Type": "Unit"}}
import effort as E
out = {"units": [("dBW", "decibel watts", "SI")], "acronyms": []}
ST._by_list(out, erows, root, E)
check("one list: every term and the team's units are in the Acronyms table, A to Z; no Units table",
      [t for t, _d in out["acronyms"]] == ["dBW", "Gbps", "KSE", "Ω"] and out["units"] == [], out)
AT.set_lists(ws, AT.preset("two"))
out = {"units": [("dBW", "decibel watts", "SI")], "acronyms": []}
ST._by_list(out, erows, root, E)
check("two lists: the Acronyms table takes acronyms; Units and symbols takes the team's units and the list's units and symbols",
      [t for t, _d in out["acronyms"]] == ["KSE"] and [u[0] for u in out["units"]] == ["dBW", "Gbps", "Ω"], out)

print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
