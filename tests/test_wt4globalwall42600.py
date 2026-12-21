"""4.260.0 (WT4, Put on the Global Wall, design 8 of claude/stationkeeper-acronyms-direction.md, "Right forms on the Wall
of Truth"; parked, then built at his words 2026-12-20 14:10 MT: "I want to release all releases before sign off"), without
screens: the Global Wall of Truth workbook gains a Facts tab; a truth put on the Global Wall goes to Facts (numbers and
facts) or Terms (terms and names); Add the Global facts reads the Facts tab; this PC's old Global facts
(wall_of_truth.json) move into the workbook once, the shared rows winning, the old file kept beside as
wall_of_truth.moved.json; a workbook open in Excel moves nothing. Invented facts."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A  # noqa: F401
import teamsheet as TSH, walloftruth as WT, effortrec as R, formats as F

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info)


lib = os.path.join(tmp, "lib"); os.makedirs(lib)
rec = R.Record(os.path.join(tmp, "e1")); os.makedirs(rec.folder)
a = WT.add(rec, "Cleared staff", "145", "Number", ["cleared staff"], [], source="HR")
b = WT.add(rec, "Customer", "the Government", "Term", [], ["the client"])
c = WT.add(rec, "Program name", "Kestrel Thermal Subsystem", "Name", [], ["Kestrel Thermal System"])
check("no facts before anything is put", TSH.facts(lib) == [])
check("a number goes to the Facts tab", TSH.put(WT.get(rec, a), "Kestrel", lib) == "added"
      and [f["label"] for f in TSH.facts(lib)] == ["Cleared staff"] and TSH.facts(lib)[0]["value"] == "145"
      and TSH.facts(lib)[0]["context"] == ["cleared staff"] and TSH.facts(lib)[0]["from"] == "Kestrel", TSH.facts(lib))
check("putting it again changes nothing", TSH.put(WT.get(rec, a), "Kestrel", lib) == "same")
check("a term goes to the Terms tab with its wrong forms, its What as the note",
      TSH.put(WT.get(rec, b), "Kestrel", lib) == "added" and TSH.find("the Government", lib)["wrong"] == ["the client"]
      and TSH.find("the Government", lib)["note"] == "Customer" and TSH.find("the Government", lib)["kind"] == "Term")
check("a name goes to Terms as a Name", TSH.put(WT.get(rec, c), "Kestrel", lib) == "added"
      and TSH.find("Kestrel Thermal Subsystem", lib)["kind"] == "Name")
check("terms are not facts", [f["label"] for f in TSH.facts(lib)] == ["Cleared staff"])
WT.update(rec, a, value="150")
check("a changed value changes the fact's row", TSH.put(WT.get(rec, a), "Kestrel", lib) == "changed"
      and TSH.facts(lib)[0]["value"] == "150")
import openpyxl
p = os.path.join(lib, "Global Wall of Truth.xlsx")
wb = openpyxl.load_workbook(p)
check("the workbook has Terms and Facts tabs and says Format 2", {"Terms", "Facts"} <= set(wb.sheetnames)
      and F.number("global wall of truth workbook") == TSH.FORMAT == 2, wb.sheetnames)
wb["Facts"].append(["Years supporting the customer", "Number", "12", "years, supporting", "", "Contracts", "", "2026-12-01", "typed in Excel"])
wb.save(p); os.utime(p, (os.path.getmtime(p) + 5, os.path.getmtime(p) + 5))
check("a fact typed in Excel is read at once", [f["label"] for f in TSH.facts(lib)] == ["Cleared staff", "Years supporting the customer"]
      and TSH.facts(lib)[1]["context"] == ["years", "supporting"])
# Add the Global facts: from the Facts tab, only what the effort lacks
rec2 = R.Record(os.path.join(tmp, "e2")); os.makedirs(rec2.folder)
WT.add(rec2, "Cleared staff", "140", "Number")
check("Add the Global facts brings only what the effort lacks", TSH.from_facts(rec2, lib) == 1
      and sorted(t["label"] for t in WT.items(rec2)) == ["Cleared staff", "Years supporting the customer"]
      and next(t for t in WT.items(rec2) if t["label"] == "Cleared staff")["value"] == "140")
check("... and says where it came from", next(t for t in WT.items(rec2) if t["label"].startswith("Years"))["source"] == "Contracts")
check("... terms are not added by it (they come when found)", not any(t["kind"] in ("Term", "Name") for t in WT.items(rec2)))
check("how many the effort could add", TSH.facts_new(rec2, lib) == 0 and TSH.facts_new(R.Record(os.path.join(tmp, "e3")), lib) == 2)
check("remove a fact", TSH.remove_fact("Years supporting the customer", lib) and len(TSH.facts(lib)) == 1)
check("a format 1 workbook (Terms only) reads with no facts", (lambda q: (os.makedirs(q), TSH.add("PoP", ["POP"], folder=q),
      (lambda w: (w.remove(w["Facts"]), w.save(os.path.join(q, TSH.BOOK))))(openpyxl.load_workbook(os.path.join(q, TSH.BOOK))),
      TSH.facts(q) == [] and TSH.find("PoP", q) is not None)[-1])(os.path.join(tmp, "old")))
# this PC's old Global facts move into the workbook once
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
WT.team_save(cfg, [{"label": "Cleared staff", "value": "999", "kind": "Number", "context": ["cleared"], "wrong": []},
                   {"label": "Employees", "value": "1,800", "kind": "Number", "context": ["employees"], "wrong": [], "source": "HR"},
                   {"label": "Company", "value": "Osprey Systems", "kind": "Name", "context": [], "wrong": ["Osprey Inc."]}])
check("the PC's Global facts move in: new ones added, the shared row wins", TSH.move_pc_facts(cfg, lib) == 2
      and next(f for f in TSH.facts(lib) if f["label"] == "Cleared staff")["value"] == "150"
      and next(f for f in TSH.facts(lib) if f["label"] == "Employees")["value"] == "1,800"
      and TSH.find("Osprey Systems", lib)["wrong"] == ["Osprey Inc."], TSH.facts(lib))
check("... the old file is kept beside, renamed, and not read again", not os.path.isfile(os.path.join(cfg, "wall_of_truth.json"))
      and os.path.isfile(os.path.join(cfg, "wall_of_truth.moved.json")) and WT.team_load(cfg) == [])
check("... moving again does nothing", TSH.move_pc_facts(cfg, lib) == 0)
cfg2 = os.path.join(tmp, "cfg2"); os.makedirs(cfg2)
WT.team_save(cfg2, [{"label": "Sites", "value": "4", "kind": "Number", "context": [], "wrong": []}])
real = TSH._save
TSH._save = lambda *a_, **k_: (_ for _ in ()).throw(PermissionError("open in Excel"))
try:
    got = TSH.move_pc_facts(cfg2, lib)
finally:
    TSH._save = real
check("the workbook open in Excel: nothing moves, the PC's file stays", got == 0 and WT.team_load(cfg2) != []
      and not os.path.isfile(os.path.join(cfg2, "wall_of_truth.moved.json")))
check("the Read me says what the Facts tab is", any("Facts" in str(r[0] or "") for r in openpyxl.load_workbook(p)["Read me"].iter_rows(values_only=True)))
n = sum(checks)
print(f"TEST WT4 GLOBAL WALL {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
