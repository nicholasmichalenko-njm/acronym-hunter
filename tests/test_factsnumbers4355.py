"""4.355.0 (LU-1, open item 277): the facts check lists a sentence that gives the approved number and a different one
beside the same words, apart (To Look At); says which drafts it read, which it could not, and which facts no draft has;
and reads each volume's newest draft on Documents."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["AH_TEST"] = "1"
import walloftruth as WT, effortrec as R, docxw

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info)


tmp = tempfile.mkdtemp()
N = [0]


def draft(*paras):
    N[0] += 1
    d = docxw.Doc(); d.heading("Approach", 2)
    for p in paras:
        d.para(p)
    path = os.path.join(tmp, f"d{N[0]}.docx"); d.save(path)
    return path


def wall(*truths):
    N[0] += 1
    r = R.Record(os.path.join(tmp, f"e{N[0]}")); os.makedirs(r.folder)
    for label, value, ctx in truths:
        WT.add(r, label, value, "Number", ctx)
    return r


CARGO = ("Cargo capacity", "3,500 kg", ["cargo capacity"])
rec = wall(CARGO)


def look(text, r=rec):
    return [f for f in WT.check(r, [("Volume I", draft(text))])]


got = look("The vehicle offers 3,800 kg of pressurized cargo capacity, above the 3,500 kg threshold.")
check("both numbers beside the words: listed under To Look At", len(got) == 1 and got[0].get("look") is True, got)
check("... and says both", got and got[0]["problem"] == "also says 3,800; the wall says 3,500 kg", got and got[0]["problem"])
check("only the approved number: not listed", look("The vehicle offers 3,500 kg of pressurized cargo capacity.") == [])
got = look("The vehicle offers 3,800 kg of pressurized cargo capacity.")
check("only a different number: a sure disagreement, as before", len(got) == 1 and not got[0].get("look")
      and got[0]["problem"] == "says 3,800; the wall says 3,500 kg", got)
check("a number about something else is not listed", look("Cargo capacity is 3,500 kg across 12 racks.") == [])
check("a year is not listed", look("Cargo capacity reaches 3,500 kg in 2027.") == [])
check("a reference is not listed", look("Cargo capacity is 3,500 kg (Table 4).") == []
      and look("See Section 3 for the cargo capacity of 3,500 kg.") == [])
check("a share beside the approved number is not listed", look("Cargo capacity is 3,500 kg, up 12% over today.") == [])
check("a range is listed", [f.get("look") for f in look("The range is 3,400 to 3,500 kg of cargo capacity.")] == [True])
WT.update(rec, WT.items(rec)[0]["id"], value="3,600 kg")
got = look("Cargo capacity grew from 3,500 kg to 3,600 kg this year.")
check("an old value beside the new one is named as old", len(got) == 1 and got[0].get("look")
      and got[0]["problem"] == "also gives the old value 3,500; now 3,600 kg", got)
check("Right as Written hides it", WT.ignore(rec, got[0]["key"]) if got else False)
check("... next time too", look("Cargo capacity grew from 3,500 kg to 3,600 kg this year.") == [])

# two volumes with different numbers
rec = wall(CARGO, ("Sites", "4", ["sites"]))
a, b = draft("Our cargo capacity is 3,300 kg."), draft("Our cargo capacity is 3,800 kg.")
got = WT.check(rec, [("Volume I", a), ("Volume II", b)])
check("two volumes with different numbers both appear", sorted((f["volume"], f["found"]) for f in got) == [("Volume I", "3,300"), ("Volume II", "3,800")], got)

# what was checked
bad = os.path.join(tmp, "bad.docx"); open(bad, "wb").write(b"not a Word file")
c = WT.checked(rec, [("Volume I", draft("Our cargo capacity is 3,500 kg.")), ("Volume II", bad)])
check("checked: the findings, how many facts, drafts read and not read", c["findings"] == [] and c["facts"] == 2
      and c["read"] == ["Volume I"] and c["unread"] == ["Volume II"], c)
check("checked: a fact in no draft is named", c["absent"] == ["Sites"], c["absent"])
WT.add(rec, "Program name", "Kestrel Thermal Subsystem", "Name", [], ["Kestrel Thermal System"])
c = WT.checked(rec, [("Volume I", draft("The Kestrel Thermal Subsystem flies from all sites."))])
check("... a name is found by how it is written", c["absent"] == ["Cargo capacity"], c["absent"])

x = WT.export_findings(os.path.join(tmp, "f.xlsx"), look("We offer 3,800 kg of cargo capacity, above the 3,500 kg needed.", wall(CARGO)))
from openpyxl import load_workbook
rows = [[c.value for c in r] for r in load_workbook(x).active.iter_rows()]
check("the workbook says which are To Look At", rows[0][0] == "Result" and rows[1][0] == "To look at", rows)

# the drafts read: Documents' newest of each volume, then the loose ones
import workspace as W, draftvols as DV
ws = W.Workspace(os.path.join(tmp, "Kestrel data"), "Kestrel")
S = [{"s": "1", "t": "Approach", "x": "Kestrel keeps the thermal margin."}]
lib = DV._library(ws)
one, two, loose = draft("one"), draft("two"), draft("three")
d, _v = lib.add(one, S, doc_name="Technical", category="ours", draft=True)
d["draft"] = True; d["volume"] = "Volume I"
lib.add(two, S, doc_id=d["id"]); lib.save()
got = WT.drafts_to_read(ws, None, [("Technical old", one), ("Technical new", two), ("Volume II", loose)])
check("the drafts read: Documents' newest of each volume, not its earlier version, then the files kept elsewhere",
      got == [("Volume I", two), ("Volume II", loose)], got)
check("with no effort, only the files given", WT.drafts_to_read(None, None, [("Volume II", loose)]) == [("Volume II", loose)])
n = sum(checks)
print(f"FACTS AND NUMBERS {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
