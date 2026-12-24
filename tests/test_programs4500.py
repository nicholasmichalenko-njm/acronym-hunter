"""4.50.0 Programs (programs.py) on their own, in a temp folder: a name that cannot be used says why; a program is made
with its list, its Program Documents folder and its registry entry, and no proposal folder tree; programs, efforts and
Unfiled are told apart; the efforts on Home leave programs out; 4.338.0: nothing switches one into the other, and an
effort switched before stays a program; a program's summary counts its program documents. Fictional (Kestrel, Heron, Osprey)."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["AH_TEST"] = "1"
import effort as E, effortrec as RR, effortsummary as ES, programs as PG, unfiled as UF, workspace as W, docversions as DV

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
data = os.path.join(tmp, "Stationkeeper Data")
reg = E.Registry(os.path.join(data, "config", "efforts.json"))


def effort(name, etype=""):
    path = os.path.join(data, "Efforts", name, f"{name}_Effort_List.xlsx")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    L = E.EffortList(path, name); L.pending = True; L.save()
    os.makedirs(W.data_dir_for(path), exist_ok=True)
    if etype:
        json.dump({"prod_std": {"effort_type": etype, "type": "proposal"}}, open(os.path.join(W.data_dir_for(path), "settings.json"), "w"))
    RR.Record(W.data_dir_for(path)).save()
    reg.put(name, path=path)
    return path


effort("Heron")
UF.ensure(reg, data)
check("an empty name says so", PG.check_name(reg, "  ") == "Give the program a name.")
check("Unfiled's name, any case, says so", "Unfiled" in PG.check_name(reg, "unfiled"))
check("a home's name, any case, says so", "already has that name" in PG.check_name(reg, "HERON"))
check("a name with nothing a folder can hold says so", "letter or digit" in PG.check_name(reg, '<>:?*'))
check("a good name passes", PG.check_name(reg, "Kestrel Fleet") == "")
try:
    PG.create(reg, data, "heron")
    bad = False
except ValueError as ex:
    bad = "already has that name" in str(ex)
check("create refuses a name that cannot be used, with the reason", bad)

name = PG.create(reg, data, "Kestrel Fleet")
info = reg.get(name)
root = os.path.join(data, "Programs", "Kestrel_Fleet")
check("create makes the list in Stationkeeper Data\\Programs", info["path"] == os.path.join(root, "Kestrel_Fleet_Program_List.xlsx")
      and os.path.isfile(info["path"]) and PG.programs_dir(data) == os.path.join(data, "Programs"), info)
check("and a Program Documents folder, registered as its documents folders", os.path.isdir(os.path.join(root, PG.DOCS))
      and info["customer_dir"] == info["volumes_dir"] == os.path.join(root, PG.DOCS) and info.get("program") is True)
check("and no proposal folder tree", sorted(os.listdir(root)) == ["Kestrel_Fleet_Program_List.xlsx", PG.DOCS], os.listdir(root))
check("the list reads back as an effort list", E.EffortList(info["path"], name).load() is not None)
check("names, effort_names and is_program tell them apart", PG.names(reg) == ["Kestrel Fleet"] and PG.effort_names(reg) == ["Heron"]
      and PG.is_program(reg, name) and not PG.is_program(reg, "Heron") and not PG.is_program(reg, UF.NAME))
check("the efforts on Home leave programs out", [r["name"] for r in ES.all_efforts(reg)] == ["Heron"])
check("a program with no documents yet", PG.summary(reg, name) == {"name": name, "documents": 0, "missing": False})
check("the words for the count", (PG.count_text(0), PG.count_text(1), PG.count_text(3))
      == ("No program documents yet", "1 program document", "3 program documents"))

# 4.338.0: nothing switches an effort to a program or back; one switched before keeps its mark and its files
op = effort("Osprey", "program")
check("no code switches one into the other", not any(hasattr(PG, n) for n in ("make_program", "make_effort", "keep_as_effort", "candidates")))
odata = W.data_dir_for(op)
lib = DV.Library(os.path.join(odata, "documents")).load()
doc = os.path.join(os.path.dirname(op), "Plan.txt"); open(doc, "w").write("Kestrel plan")
lib.add(doc, [{"x": "Kestrel plan"}]); lib.save()
reg.put("Osprey", program=True, was_effort=True)
check("one switched before is still a program, with its document", PG.names(reg) == ["Kestrel Fleet", "Osprey"]
      and "Osprey" not in PG.effort_names(reg) and PG.summary(reg, "Osprey") == {"name": "Osprey", "documents": 1, "missing": False})
check("and not on Home's efforts", "Osprey" not in [r["name"] for r in ES.all_efforts(reg)])
print(f"PROGRAMS 4.50.0 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
