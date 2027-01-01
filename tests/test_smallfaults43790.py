"""4.379.0 (open item 312): the last small faults, in the core modules. Each check is named by its row on the open items
page. Fictional (Kestrel, Heron)."""
import json, os, sys, tempfile, types
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A   # noqa: F401
import docreplace as RPL, doctrash as DT, docversions as DV, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def put(name, text):
    p = os.path.join(tmp, name); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(text)
    return p


# ---------------------------------------------------------------- D25: a document whose file is gone; a page read again at the same second
ws = W.Workspace(W.data_dir_for(os.path.join(tmp, "Kestrel", "Kestrel_Effort_List.xlsx")), "Kestrel")
lib = DV.Library(ws.p("documents")).load()
d, v = lib.add(put("in/Kestrel SOW.txt", "The contractor shall fly."), [{"x": "The contractor shall fly."}])
os.remove(lib.path_of(v))
new = put("in/new.txt", "The contractor shall land.")
got = RPL.replace(ws, lib, d["id"])
check("D25: a document whose file is gone, read again: refused, with nothing in the Trash", got is None and not DT.entries(ws), (got, DT.entries(ws)))
got = RPL.replace(ws, lib, d["id"], new_path=new, reader=lambda p: [{"x": open(p).read()}])
check("D25: ... and replaced: the new file takes its place, with its own words", got is not None and os.path.isfile(lib.path_of(got["version"]))
      and open(lib.path_of(got["version"])).read() == "The contractor shall land." and got["version"]["sentences"] == 1 and not got["had"], got)

import pagesent as PS
pdf, seen, _read = put("one.pdf", "x"), [], PS.read
PS.read = lambda p: seen.append(1) or {"pages": []}
os.utime(pdf, ns=(10 ** 18, 10 ** 18)); PS.doc_of(pdf); PS.doc_of(pdf)
os.utime(pdf, ns=(10 ** 18, 10 ** 18 + 5 * 10 ** 8)); PS.doc_of(pdf)
PS.read = _read
check("D25: a page file changed twice in one second is read again", len(seen) == 2, seen)

# ---------------------------------------------------------------- D42 (n): Check Picture's outline sits on the word
import numpy as np
import picacrcheck as PC
gray = np.full((40, 400), 255, np.uint8)
for x in list(range(10, 190, 10)) + [300, 320, 340]:      # a long word of thin letters, a wide gap, then three wide capitals
    gray[10:30, x:x + (6 if x < 200 else 14)] = 0
line = [((10, 8, 354, 32), "iiiiiiiiiiiiiiiiii KTV", .9, "read")]
box = PC.check(line, set(), [], gray=gray)[0]["box"]
check("D42 (n): the outline is on the word's own ink", 298 <= box[0] <= 301 and 353 <= box[2] <= 356 and box[1] >= 9 and box[3] <= 31, box)

# ---------------------------------------------------------------- D117 (1): an old .xls keeps its own name
import docintake as DI, oldexcel as OX, openpyxl
_convert = OX.convert


def excel(path, **_k):
    work = tempfile.mkdtemp(); wb = openpyxl.Workbook(); wb.active.title = "Prices"
    wb.active.append(["The contractor shall deliver the Kestrel radiator within 30 days."]); p = os.path.join(work, "book.xlsx"); wb.save(p)
    return p


OX.convert = excel
old = os.path.join(tmp, "Kestrel prices.xls"); open(old, "wb").write(b"\xd0\xcf\x11\xe0")
got = DI.read(old); OX.convert = _convert
check("D117 (1): a place in an old .xls is named by the file", got and all("Prices" in x["l"] and "book.xlsx" not in x["l"] for x in got), got)

# ---------------------------------------------------------------- D117 (5): a list of deliverables in the wrong form
import deliverables as DL, effortrec as RR
for n, wrong in enumerate(({"SF 33": {"status": "Final"}}, ["SF 33", {"name": "No id"}, {"id": "a1"}, {"id": "b2", "name": "Volume I"}], "text", None)):
    f = os.path.join(tmp, f"rec{n}"); os.makedirs(f)
    json.dump({"v": 1, "deliverables": wrong}, open(os.path.join(f, "record.json"), "w"))
    rec = RR.Record(f)
    got = DL.items(rec)
    check(f"D117 (5): a deliverables list in the wrong form ({type(wrong).__name__}) opens", isinstance(got, list)
          and all(isinstance(x, dict) and x.get("id") and x.get("name") for x in got), got)
    DL.suggestions(rec, []); DL.add(rec, "Volume II")
    if n == 1:
        check("D117 (5): ... the good ones stay", [x["name"] for x in RR.Record(f).data["deliverables"]] == ["No id", "Volume I", "Volume II"], got)
    if wrong:
        check("D117 (5): ... and what could not be used is kept in the file", RR.Record(f).data.get("deliverables_unread"), RR.Record(f).data)
    check("D117 (5): ... once, however often it is opened", len(RR.Record(f).data.get("deliverables_unread") or []) == (2 if n == 1 else 1 if wrong else 0), RR.Record(f).data)

# ---------------------------------------------------------------- D108: the last plus-minus
import symbolread as SR


def read(text, *signs):
    return [r[1] for r in SR.place([((0, 0, 300, 20), text, .9, "read")], [(b, x, c) for b, x, c in signs])]


check("D108 (1): +\u00a3 before a number is the plus-minus seen there", read("\u00d8 0.375 +\u00a30.005 THRU", ((100, 0, 220, 20), "\u00b10.005", .95)) == ["\u00d8 0.375 \u00b10.005 THRU"],
      read("\u00d8 0.375 +\u00a30.005 THRU", ((100, 0, 220, 20), "\u00b10.005", .95)))
check("D108 (1): ... a price stays when no sign is seen", read("COST \u00a30.005") == ["COST \u00a30.005"])

# ---------------------------------------------------------------- D108 (2): a hole with its center lines is not letters
import ocrjoin as OJ
pic = np.full((900, 1100), 255, np.uint8)
yy, xx = np.mgrid[:900, :1100]
ring = np.hypot(yy - 300, xx - 300); pic[(ring > 27) & (ring < 31)] = 0
pic[300, 250:351] = 0; pic[250:351, 300] = 0                                     # the hole's center lines
pic[600:603, 500:1000] = 0; pic[680:683, 500:1000] = 0; pic[600:683, 500:503] = 0; pic[600:683, 750:753] = 0; pic[600:683, 998:1001] = 0
bare = A.remove_lines(pic)
half, whole, side = (270, 270, 331, 299, "NI", .5), (272, 272, 329, 328, "ON", .7), (302, 270, 331, 331, "NY", .5)
cell, over = (520, 615, 620, 660, "KTV", .9), (700, 560, 800, 596, "GCS", .9)       # in a table's cell, and above the line between two cells
got = OJ.without_holes([half, cell, whole, over, side], pic, bare)
check("D108 (2): a hole's arcs, left when its center lines are taken out, are not read as letters", [x[4] for x in got] == ["KTV", "GCS"], got)

# ---------------------------------------------------------------- D33 (d): a .docx and a .docm of one name; a library whose folders cannot be told
import acrversions as AV, draftvols as DVS, effortlib as EL
from skqt import acrtoeffort as AE
_snap = AV.snapshot
AV.snapshot = lambda s, name: {"terms": {name: {}}}
first = AE._first_checks(types.SimpleNamespace(scanned_paths={"Volume I.docx": "a", "Volume I.docm": "b", "x.pdf": "c"})); AV.snapshot = _snap
got = AE._by_draft(first, {"Volume I.docx": "Volume I", "Volume I.docm": "Volume I macros"})
check("D33 (d): two Word files of one name keep a first check each", {k: list(x["terms"]) for k, x in got.items()}
      == {"Volume I": ["Volume I.docx"], "Volume I macros": ["Volume I.docm"]}, got)
_attach = EL.attach
EL.attach = lambda *_a: (_ for _ in ()).throw(OSError("away"))
got = DVS._library(ws); EL.attach = _attach
check("D33 (d): Documents is still read when the effort's folder cannot be told", got is not None and len(got.docs) == 1, got)

print(f"{sum(checks)}/{len(checks)} passed"); sys.exit(0 if all(checks) else 1)
