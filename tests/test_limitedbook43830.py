"""4.383.0 (open item D119 (1)): the values a page-limited effort has reach its workbook, where Word's macros read them,
also for an effort that did not start from the Page-Limited set; and a volume's setup says which volume kind it is, so the
macros can use the rows set for that kind alone. Fictional (Kestrel)."""
import os, re, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import openpyxl
import app_gui as A
import effortformat as EFM, effortset as ES, prodrules as PRL, rulelimits as RL, ruleset as RS, teamlib as T
import workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("ok  " if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "Stationkeeper Data", "config"); os.makedirs(cfg, exist_ok=True)
A.CONFIG_DIR = cfg
LIST = os.path.join(tmp, "Kestrel", "Kestrel_Effort_List.xlsx"); os.makedirs(os.path.dirname(LIST))
ws = W.Workspace(os.path.join(tmp, "Kestrel", "ws"), "Kestrel")
ES.enter(cfg, ws.root)
BOOK = T.effort_book_path(LIST, "Kestrel", cfg)
tick = lambda: T.effort_tick(ws, LIST, "Kestrel")                       # noqa: E731
mine = lambda: PRL.load(cfg)["company"]["variables"]                    # noqa: E731
used = lambda: PRL.for_effort(cfg, ws)["variables"]                     # noqa: E731


def settings():
    sh = openpyxl.load_workbook(BOOK)["Settings"]
    head = [c.value for c in sh[1]]
    rows = [dict(zip(head, r)) for r in sh.iter_rows(min_row=2, values_only=True)]
    return {r["Name"]: r["Value"] for r in rows if r["Name"] and not r["Volume"] and r["Value"] not in (None, "")}


def type_in(name, value):
    wb = openpyxl.load_workbook(BOOK); sh = wb["Settings"]
    col = [c.value for c in sh[1]].index("Value") + 1
    r = next(x for x in range(2, sh.max_row + 1) if sh.cell(x, 1).value == name)
    sh.cell(r, col).value = value
    wb.save(BOOK); os.utime(BOOK, ns=(1, os.stat(BOOK).st_mtime_ns + 5_000_000_000))


tick()
check("an effort that is not page-limited says nothing", settings() == {}, settings())
glob, own = dict(mine()), dict(mine())
ws.set(RS.EFFORT_KEY, {"page_limited": True, "limits": {"table_size": [8, "x", "y"]}})
want = {k: v for k, v in RL.preset_layer(cfg, ws)["variables"].items() if str(v) != str(glob.get(k))}
check("marked page-limited, the next look writes its values", tick() == "written" and {k: str(v) for k, v in settings().items()} == {k: str(v) for k, v in want.items()}
      and "table_size" in want and len(want) > 2, (settings(), want))
check("... what the app itself uses", all(str(used()[k]) == str(v) for k, v in settings().items()), used())
check("... written once", tick() is None)
os.utime(BOOK, ns=(1, os.stat(BOOK).st_mtime_ns + 5_000_000_000)); tick()
check("read back unchanged, the effort's set and formatting changes are as they were", mine() == own and EFM.layer(ws) == {}, EFM.layer(ws))

type_in("caption_size", 10); tick()
check("one changed in Excel wins, as a formatting change", used()["caption_size"] == 10 and EFM.layer(ws) == {"variables": {"caption_size": 10}}
      and mine() == own, (used()["caption_size"], EFM.layer(ws)))
type_in("table_size", None); tick()
check("one made blank is the Global value again", str(used()["table_size"]) == str(glob["table_size"]), (used()["table_size"], glob["table_size"]))
tick(); check("... and the workbook keeps saying so", str(settings().get("table_size", glob["table_size"])) == str(glob["table_size"])
              and settings()["caption_size"] == 10, settings())
EFM.set_layer(ws, {}); ws.set(RS.EFFORT_KEY, {}); tick()
check("no longer page-limited: they are gone", settings() == {}, settings())

# ---- which volume kind a volume's setup is
import compliance as C, setuptemplate as ST  # noqa: E402
import zipfile  # noqa: E402
data = PRL.load(cfg)
data["types"] += [{"id": "tech", "name": "Technical", "match": ["technical"]}, {"id": "cost", "name": "Cost", "match": ["cost", "price"]}]
PRL.save(cfg, data)
usual = PRL.type_of(PRL.load(cfg), PRL.load(cfg)["default"])["name"]
M = C.Matrix(os.path.join(tmp, "Kestrel_Matrix.xlsx"), "Kestrel")
M.outline = C.parse_outline("Volume I Technical\n1.1 Thermal Design\nVolume II Price\n2.1 Basis\nVolume III\n3.1 Past Work")
got = [x["kind"] for x in ST.plan(M, cfg, ws, "Kestrel")]
check("a volume's kind: by the words in its name, else the usual one", got == ["Technical", "Cost", usual], got)
made = ST.make_all(M, os.path.join(tmp, "made"), cfg, ws=ws, effort_name="Kestrel", record=False)
said = [re.search(r'name="StationkeeperSetupKind"[^>]*>\s*<vt:lpwstr>([^<]*)', zipfile.ZipFile(x["setup"]).read("docProps/custom.xml").decode()) for x in made]
check("each setup says its kind", [m and m.group(1) for m in said] == got, said)

print(f"{sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
