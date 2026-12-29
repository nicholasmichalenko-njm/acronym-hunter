"""4.30.3 (Nicholas 2026-11-13 16:34): Documents was adding the app's own published files (Stationkeeper Data: README,
manifest, rules, schema, the effort's template and dictionary). They are never documents: the watch leaves the folder
out, and any already added are taken off the list while the files stay. Fictional effort."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["AH_TEST"] = "1"
import docversions as DV, watch as WA, effortdata as ED

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("ok  " if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
eff = os.path.join(tmp, "Osprey"); cust = os.path.join(eff, "Customer Documents"); os.makedirs(cust)
data = os.path.join(eff, "Osprey_Effort_List - app data"); os.makedirs(os.path.join(data, "documents"))
lib = DV.Library(os.path.join(data, "documents")).load()
S = lambda *xs: [{"x": x, "l": "1", "s": "", "t": ""} for x in xs]
pub = os.path.join(eff, ED.FOLDER)
check("the watch's name for the folder is the publisher's", WA.APP_DATA == ED.FOLDER)
files = ["README.txt", "manifest.json", os.path.join("rules", "rules.json"), os.path.join("rules", ED.SCHEMA_FILE),
         os.path.join("templates", "effort.dotx"), os.path.join("dictionaries", "effort.dic")]
for rel in files:
    p = os.path.join(pub, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write("app")
notes = os.path.join(eff, "Reference", "Osprey notes.txt"); os.makedirs(os.path.dirname(notes)); open(notes, "w").write("ours")
got = WA.walk(eff, data, any_kind=True)
check("a walk of the effort's folder finds our file and none of the app's published files", [os.path.basename(p) for p in got] == ["Osprey notes.txt"], got)
f = WA.check(lib, data, cust, effort_root=eff, not_in=[eff])
seen = [os.path.basename(p) for k in ("new", "auto") for p, _c in f[k]]
check("a check offers none of them, new or added by itself", not any(os.path.basename(x) in seen for x in files), seen)
# two already added by an earlier version, and one real document
for rel in files[:3]:
    lib.add(os.path.join(pub, rel), S("App text."), doc_name=os.path.basename(rel))
lib.add(notes, S("Our notes."), doc_name="Osprey notes")
check("before: the three app files are on the list", len(WA.app_data_docs(lib)) == 3 and len(lib.all) == 4)
gone = WA.drop_app_data(lib)
check("they are taken off the list; our document stays", sorted(gone) == ["README.txt", "manifest.json", "rules.json"] and [d["name"] for d in lib.all] == ["Osprey notes"], gone)
check("the app's files themselves are untouched", all(os.path.isfile(os.path.join(pub, rel)) for rel in files))
lib2 = DV.Library(os.path.join(data, "documents")).load()
check("it is saved, and a second pass finds nothing to do", [d["name"] for d in lib2.all] == ["Osprey notes"] and WA.drop_app_data(lib2) == [])
# 4.329.1: a home kept inside Stationkeeper Data (a program, quick work): only its own published folder is the app's
home = os.path.join(tmp, "Stationkeeper Data", "Programs", "Heron")
hlib = DV.Library(os.path.join(home, "Heron_Program_List - app data", "documents")).load()
for p, nm in ((os.path.join(home, "Program Documents", "Heron Manual.txt"), "Heron Manual"),
              (os.path.join(home, ED.FOLDER, "README.txt"), "README")):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(nm)
    hlib.add(p, S(nm + " text."), doc_name=nm)
check("a program's own documents are never taken for the app's files; its published files still are", WA.drop_app_data(hlib) == ["README"]
      and [d["name"] for d in hlib.all] == ["Heron Manual"], [d["name"] for d in hlib.all])
# 4.356.0 (D58, 7): the dated copies the app keeps of the compliance matrix
import matrixhistory as MH
mx = os.path.join(eff, "Osprey_Compliance_Matrix.xlsx"); open(mx, "w").write("matrix")
copy = MH.keep(mx)
f = WA.check(lib2, data, cust, effort_root=eff, not_in=[eff])
check("the app's own dated matrix copy is not offered, added or read", os.path.basename(copy) not in [os.path.basename(x[0]) for k in f for x in f[k]], f)
lib2.add(copy, S("Matrix row."), doc_name="Osprey_Compliance_Matrix", category="ours")
open(copy, "w").write("matrix, saved again today")
f = WA.check(lib2, data, cust, effort_root=eff, not_in=[eff])
check("one added before is not reported as changed or missing", not f["changed"] and not f["missing"], f)
check("... and is taken off Documents; the copy stays", WA.drop_app_data(lib2) == ["Osprey_Compliance_Matrix"] and os.path.isfile(copy), [d["name"] for d in lib2.all])
theirs = os.path.join(tmp, "Desk", MH.FOLDER, "Osprey matrix.xlsx"); os.makedirs(os.path.dirname(theirs)); open(theirs, "w").write("x")
lib2.add(theirs, S("Row."), doc_name="Osprey matrix")
check("a file someone keeps in a folder of that name elsewhere stays", WA.drop_app_data(lib2) == [])
# 4.371.0 (Nicholas 2026-12-28): the copies the app keeps of a matrix or an outline, in Matrix Versions and Outline Versions
import types, matrixversions as MV, outsideplan as OP, overnew as ON, outlineversions as OV
elist = os.path.join(eff, "Osprey_Effort_List.xlsx"); mv = os.path.join(eff, "Matrix Versions"); ov = os.path.join(eff, "Outline Versions")
out = os.path.join(tmp, "Desk", "Capture matrix.xlsx"); open(out, "w").write("their rows")
M = types.SimpleNamespace(setup={}, log=[], items=[])
kept = [OP.keep_copy(out, elist), OP.keep_copy(out, elist), os.path.join(eff, *OV.record_copy(M, out, elist, 3)["kept"].split("/"))]
kept += [ON.name_for(kept[0], mv), os.path.join(mv, "Osprey_Compliance_Matrix v1.xlsx"), os.path.join(ov, "Osprey_Compliance_Matrix Outline 2026-12-28.xlsx")]
for i, p in enumerate(kept):
    open(p, "w").write(f"copy {i}")
mine = os.path.join(mv, "Notes on the matrix.txt"); open(mine, "w").write("a person's own")
f = WA.check(lib2, data, cust, effort_root=eff, not_in=[eff])
seen = [os.path.basename(x[0]) for k in ("new", "auto") for x in f[k]]
check("the copies kept of a matrix or an outline are not offered or added", not any(os.path.basename(p) in seen for p in kept), seen)
check("... and a person's own file in that folder still comes in", os.path.basename(mine) in seen, seen)
lib2.effort_root = eff                             # effortlib.attach gives it in the app
for p in kept + [mine]:
    lib2.add(p, S("Row."), doc_name=os.path.basename(p), category="ours", role="not_needed")
typed = os.path.join(mv, "Capture matrix v7.xlsx"); open(typed, "w").write("typed")
lib2.add(typed, S("Row."), doc_name="Typed by a person", category="ours", role="deliverable")
before = len(lib2.all)
gone = WA.drop_app_data(lib2)
left = [d["name"] for d in lib2.all]
check("copies added before are taken off the list, and every file stays", sorted(gone) == sorted(os.path.basename(p) for p in kept) and len(left) == before - len(kept)
      and all(os.path.isfile(p) for p in kept), (gone, left))
check("a person's own file there, and a copy a person gave a type, stay", {os.path.basename(mine), "Typed by a person"} <= set(left), left)
f = WA.check(lib2, data, cust, effort_root=eff, not_in=[eff])
check("checked again: none comes back, none is missing", not f["auto"] and not f["missing"] and not any(os.path.basename(x[0]) in map(os.path.basename, kept) for x in f["new"]), f)
n = sum(checks)
print(f"APP FILES 4303 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
