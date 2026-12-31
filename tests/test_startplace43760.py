"""4.376.0 (step SF-1 of claude/stationkeeper-documents-hub-direction.md, "Start an effort from files and folders";
Nicholas 2026-12-30: "give me the option to use the same folder I imported from as the place to save or to pick a new
place"; "Would that double save them to that location?"). Where a new effort lives, from the files it starts with: the
folder itself, his structure copied, or the default folders; never two copies; never an effort inside another. Fictional."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
tmp = tempfile.mkdtemp(); os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import docfolders as F, docintake as DI, docversions as DV, effortfolders as EF, effortlib as EL, startplace as SP, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def put(*parts, text="x"):
    p = os.path.join(tmp, *parts); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    return p


def tree(p):
    return sorted(os.path.relpath(os.path.join(d, x), p).replace(os.sep, "/") for d, ds, fs in os.walk(p) for x in fs + ds)


RFP = os.path.join(tmp, "In", "Kestrel RFP")
a = put("In", "Kestrel RFP", "Section L.txt", text="Section L"); b = put("In", "Kestrel RFP", "Attachments", "Form.txt", text="form one")
c = put("In", "Kestrel RFP", "Pricing", "Form.txt", text="form two"); put("In", "Kestrel RFP", "Stationkeeper Data", "manifest.json")
os.makedirs(os.path.join(RFP, "Empty"))
loose = put("Downloads", "Heron RFP.txt")
saved = os.path.join(tmp, "Saved"); os.makedirs(saved)

# ---- what was picked
got = SP.gather([RFP, loose])
check("a folder brings every file in it and in the folders inside it, with where each sits", [(os.path.basename(p), r) for p, r in got["files"]]
      == [("Section L.txt", "Kestrel RFP"), ("Form.txt", "Kestrel RFP/Attachments"), ("Form.txt", "Kestrel RFP/Pricing"), ("Heron RFP.txt", "")]
      and got["tops"] == [RFP], got)
check("a folder and a file in it: the file is listed once", len(SP.gather([RFP, a])["files"]) == 3)
check("a folder inside one already picked adds nothing", SP.gather([RFP, os.path.join(RFP, "Pricing")]) == SP.gather([RFP]))
check("the name comes from the folder, else the first file", SP.suggest_name(got) == "Kestrel RFP" and SP.suggest_name(SP.gather([loose])) == "Heron RFP")

# ---- where the effort lives
one = SP.gather([RFP])
r = SP.settle(one, "Kestrel", "", here=True)
check("Use This Folder: the effort is the folder, and nothing is copied", r["root"] == RFP and r["own"] and r["copies"] == 0 and not r["why"], r)
r = SP.settle(one, "Kestrel", saved)
check("saved somewhere else: his folders go in a new folder, all three files copied", r["root"] == os.path.join(saved, "Kestrel") and r["own"]
      and r["copies"] == 3 and r["places"][b] == "Attachments" and r["places"][a] == "", r)
r = SP.settle(got, "Kestrel", saved)
check("a folder and a loose file: the folder keeps its own name", r["places"][b] == "Kestrel RFP/Attachments" and r["places"][loose] == "", r["places"])
r = SP.settle(SP.gather([loose]), "Heron", saved)
check("loose files alone get the default folders, and no place of their own", not r["own"] and r["places"] == {} and r["copies"] == 1, r)
r = SP.settle(one, "Kestrel", os.path.dirname(RFP))
check("saved where the folder already is: the folder is used where it is, no second copy", r["root"] == RFP and r["copies"] == 0, r)
r = SP.settle(one, "Kestrel", RFP)
check("... and the folder itself picked as Saved In is the same", r["root"] == RFP and r["copies"] == 0, r)
r = SP.settle(one, "Kestrel", os.path.join(RFP, "Pricing"))
check("a place inside the folder is refused in a sentence", "inside" in r["why"], r)
r = SP.settle(got, "Kestrel", "", here=True)
check("Use This Folder with a loose file as well: only that file is copied in", r["root"] == RFP and r["copies"] == 1, r)
two = SP.gather([os.path.join(RFP, "Attachments"), os.path.join(RFP, "Pricing")])
r = SP.settle(two, "Kestrel", RFP)
check("two folders saved where both already are: used where they are", r["root"] == RFP and r["copies"] == 0, r)
check("... and with two folders there is no one folder to use", not SP.can_use(two) and SP.can_use(one) and not SP.can_use(SP.gather([loose])))
r = SP.settle(one, "Kestrel", "")
check("nothing picked yet: said plainly", r["why"] == "Choose where it is saved.", r)

# ---- never inside another effort, never over others
other = os.path.join(tmp, "Efforts", "Osprey"); lst = os.path.join(other, "Osprey_Effort_List.xlsx")
inside = put("Efforts", "Osprey", "New", "note.txt"); os.makedirs(W.data_dir_for(lst))
r = SP.settle(SP.gather([os.path.dirname(inside)]), "Kestrel", "", here=True)
check("a folder inside another effort's folder is refused, by name", "Osprey" in r["why"], r)
r = SP.settle(one, "Kestrel", other)
check("... and so is saving inside one", "Osprey" in r["why"], r)
r = SP.settle(SP.gather([os.path.join(tmp, "Efforts")]), "Kestrel", "", here=True, roots=[other])
check("a folder that holds an effort cannot be one itself", r["why"] and "holds" in r["why"], r)
ef = os.path.join(tmp, "Efforts"); lone = put("Efforts", "Heron note.txt")
r = SP.settle(SP.gather([lone]), "Heron", ef, roots=[other])
check("a loose file lying among other efforts: a folder of its own is made for the effort", r["root"] == os.path.join(ef, "Heron") and not r["why"], r)

# ---- an effort with its own folders
own = SP.list_path(RFP, "Kestrel")
check("the effort list sits in the folder itself", own == os.path.join(RFP, "Kestrel_Effort_List.xlsx"), own)
W.Workspace(W.data_dir_for(own), "Kestrel").set("own_layout", True)
before = tree(RFP); EF.remember(own, {"Effort": "Kestrel"})
check("asking for a folder of the default tree makes none; it is the effort's own folder", EF.folder(own, "redlines") == RFP
      and EF.place(own, "keywords") == os.path.join(RFP, "Kestrel_Keywords.xlsx"), (EF.folder(own, "redlines"), EF.place(own, "keywords")))
check("... nothing was made", tree(RFP) == before, tree(RFP))
EF.set_own_place(own, "exports", "Pricing")
check("a folder picked for a kind of file is remembered", EF.folder(own, "exports") == os.path.join(RFP, "Pricing")
      and os.path.dirname(EF.place(own, "keywords")) == os.path.join(RFP, "Pricing") and EF.own_places(own) == {"exports": "Pricing"})
os.makedirs(os.path.join(RFP, "02_Customer Documents"))
check("a folder of his that has a default name is used", EF.folder(own, "customer") == os.path.join(RFP, "02_Customer Documents"))
std = os.path.join(saved, "Heron", "Heron_Effort_List.xlsx"); os.makedirs(os.path.dirname(std))
check("any other effort makes its folders as before", os.path.isdir(EF.folder(std, "redlines")) and not EF.own_layout(std))

# ---- files keep their folders and their names when copied in
dst = os.path.join(saved, "Copy"); os.makedirs(dst)
lib = EL.attach(DV.Library(os.path.join(tmp, "data", "documents")).load(), os.path.join(dst, "Copy_Effort_List.xlsx"))
plan = DI.plan(lib, [a, b, c], lambda p: DV.snapshot(os.path.basename(p), [("", open(p, encoding="utf-8").read())]))
for e in plan:
    e.update(choice="new", category="ours", role="not_needed", place={a: "", b: "Attachments", c: "Pricing"}[e["path"]])
made = DI.apply(lib, plan, ""); DI.settle(lib, plan)
check("two files of one name in two folders both keep their name and folder", [x for x in tree(dst) if x.endswith(".txt")]
      == ["Attachments/Form.txt", "Pricing/Form.txt", "Section L.txt"], tree(dst))
check("... and nothing else was made on the way", tree(dst) == ["Attachments", "Attachments/Form.txt", "Pricing", "Pricing/Form.txt", "Section L.txt"], tree(dst))
check("... the originals are untouched", all(os.path.isfile(x) for x in (a, b, c)) and len(made) == 3)
# ---- Windows reads C:\\Work\\Notes and c:\\work\\notes as one folder
one, two = os.path.join(tmp, "Cased"), os.path.join(tmp, "cased")
for d in (one, two):
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "Notes.txt"), "w", encoding="utf-8") as f:
        f.write("x")
_nc = os.path.normcase; os.path.normcase = lambda p: _nc(p).lower()
try:
    got = SP.gather([one, two])
finally:
    os.path.normcase = _nc
check("one folder picked twice in different letter case is one folder with its files", got["tops"] == [one] and len(got["files"]) == 1, got)
print(f"{sum(checks)} of {len(checks)}"); print("START PLACE OK" if all(checks) else "START PLACE FAILED"); sys.exit(0 if all(checks) else 1)
