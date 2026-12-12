"""4.184.0 (ER4) without a screen: the folder a person sees, and the names that follow his rule. A new install gets
Global Standards and Efforts beside the launcher; an install made before is moved over once, each folder by one rename,
with the efforts this PC knows pointed at the new place; a folder Settings points elsewhere, an effort in a folder the
person picked and a data folder moved by Settings are left alone; a move Windows refuses leaves the old place in use and
is tried again; the program's parts and the PC's settings are marked hidden, the four things in view never. The
acronym database's file is Acronyms Database.csv (renamed once; an older PC's Acronyms.csv is read, never deleted, said
once); an effort's standards workbook is {Effort}_Effort_Standards.xlsx and a program's {Program}_Program_Standards.xlsx
(renamed once, with the copy the merge compares with). Fictional content (Kestrel, Osprey, Heron)."""
import json, os, shutil, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.environ["AH_TEST"] = "1"
import bookmerge as BM, datahome as DH, effort as E, folderplan as FP, hidefolders as HF, homefolders as HO
import programs as PG, teamlib as T, updatepack as U, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()


def install(tag):
    """A program folder with its data folder beside it, as a download unzips and first starts."""
    top = os.path.join(tmp, tag)
    base, data = os.path.join(top, "Stationkeeper"), os.path.join(top, "Stationkeeper Data")
    for d in (os.path.join(base, "_internal"), os.path.join(base, "About Stationkeeper"), os.path.join(base, "_local_sandbox"),
              os.path.join(data, "config")):
        os.makedirs(d, exist_ok=True)
    open(os.path.join(base, "Stationkeeper.exe"), "wb").write(b"exe")
    return base, data, os.path.join(data, "config")


# ---- a new install
base, data, cfg = install("new")
got = HO.setup(base, data, "beside", {}, cfg)
check("a new install gets Global Standards and Efforts beside the launcher", os.path.isdir(os.path.join(base, "Global Standards"))
      and os.path.isdir(os.path.join(base, "Efforts")) and got["moved"] == [] and got["said"] == [], got)
check("... and where they are is written with this PC's settings", HO.read(data) == {
    "efforts": os.path.join(base, "Efforts"), "standards": os.path.join(base, "Global Standards")}, HO.read(data))
check("a new effort's folder starts in that Efforts folder", DH.efforts_dir(data) == os.path.join(base, "Efforts"))
check("the Global Standards are kept in that folder when Settings names no other",
      T.folder(cfg, {}) == os.path.join(base, "Global Standards") and T.folder(cfg, {"team_library": "S:\\Shared"}) == "S:\\Shared")
check("programs stay with this PC's settings", PG.programs_dir(data) == os.path.join(data, "Programs"))
check("a second start changes nothing", HO.setup(base, data, "beside", {}, cfg) == {
    "moved": [], "said": [], "efforts": os.path.join(base, "Efforts"), "standards": os.path.join(base, "Global Standards")})

# ---- an install made before: moved over once
base, data, cfg = install("old")
lib = os.path.join(data, "Team library"); os.makedirs(os.path.join(lib, "Lists"))
open(os.path.join(lib, "Global Standards.xlsx"), "wb").write(b"book")
os.makedirs(os.path.dirname(BM.base_path(cfg, "x")), exist_ok=True)
open(BM.base_path(cfg, os.path.join(lib, "Global Standards.xlsx")), "wb").write(b"base")
old_eff = os.path.join(data, "Efforts")
root = os.path.join(old_eff, "Kestrel"); os.makedirs(os.path.join(root, "Customer Documents"))
LIST = os.path.join(root, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
kd = W.data_dir_for(LIST); os.makedirs(os.path.join(kd, "documents"))
rfp = os.path.join(root, "Customer Documents", "Kestrel RFP.pdf"); open(rfp, "wb").write(b"%PDF-1.4 fictional")
mat = os.path.join(root, "Kestrel_Compliance_Matrix.xlsx"); open(mat, "wb").write(b"x")
W.write_json(os.path.join(kd, "documents", "index.json"), {"docs": [{"name": "RFP", "versions": [{"file": "Kestrel RFP.pdf", "path": rfp}]}]})
W.write_json(os.path.join(kd, "settings.json"), {"compliance_path": mat})
ebook = os.path.join(root, "Kestrel Effort Standards.xlsx"); open(ebook, "wb").write(b"effort book")
open(BM.base_path(cfg, ebook), "wb").write(b"effort base")
picked = os.path.join(tmp, "old", "Documents", "Osprey"); os.makedirs(picked)       # an effort in a folder he picked
PLIST = os.path.join(picked, "Osprey_Effort_List.xlsx"); E.EffortList(PLIST, "Osprey").save(); os.makedirs(W.data_dir_for(PLIST))
reg = E.Registry(os.path.join(cfg, "efforts.json"))
reg.put("Kestrel", path=LIST, customer_dir=os.path.join(root, "Customer Documents"), client="Fictional")
reg.put("Osprey", path=PLIST, customer_dir=os.path.join(picked, "Customer Documents"))
reg.current = "Kestrel"
settings = {"last_export": os.path.join(root, "Exports"), "appearance": "Light", "recent": [LIST, PLIST]}
saved = []
got = HO.setup(base, data, "beside", settings, cfg, save_settings=lambda s: saved.append(json.loads(json.dumps(s))))
new_eff, new_lib = os.path.join(base, "Efforts"), os.path.join(base, "Global Standards")
NLIST = os.path.join(new_eff, "Kestrel", "Kestrel_Effort_List.xlsx")
check("the Team library folder becomes Global Standards beside the launcher, with what it held",
      not os.path.exists(lib) and open(os.path.join(new_lib, "Global Standards.xlsx"), "rb").read() == b"book"
      and os.path.isdir(os.path.join(new_lib, "Lists")), os.listdir(base))
check("... and the copy its next merge compares with follows it", open(BM.base_path(cfg, os.path.join(new_lib, "Global Standards.xlsx")), "rb").read() == b"base"
      and not os.path.exists(BM.base_path(cfg, os.path.join(lib, "Global Standards.xlsx"))))
check("the Efforts folder moves beside the launcher with every effort in it", not os.path.exists(old_eff) and E.present(NLIST)
      and os.path.isdir(W.data_dir_for(NLIST)), os.listdir(new_eff))
reg = E.Registry(os.path.join(cfg, "efforts.json"))
check("the effort this PC knew is pointed at the new place", reg.get("Kestrel") == {
    "path": NLIST, "customer_dir": os.path.join(new_eff, "Kestrel", "Customer Documents"), "client": "Fictional"}
    and reg.current == "Kestrel", reg.get("Kestrel"))
nd = W.data_dir_for(NLIST)
idx = W.read_json(os.path.join(nd, "documents", "index.json"), {})
check("... and the paths it saved follow (its customer document, its matrix)",
      idx["docs"][0]["versions"][0]["path"] == os.path.join(new_eff, "Kestrel", "Customer Documents", "Kestrel RFP.pdf")
      and W.read_json(os.path.join(nd, "settings.json"), {})["compliance_path"] == os.path.join(new_eff, "Kestrel", "Kestrel_Compliance_Matrix.xlsx"),
      (idx, W.read_json(os.path.join(nd, "settings.json"), {})))
check("... and its standards workbook keeps the copy its merge compares with",
      open(BM.base_path(cfg, os.path.join(new_eff, "Kestrel", "Kestrel Effort Standards.xlsx")), "rb").read() == b"effort base")
check("an effort in a folder the person picked is not touched", reg.get("Osprey")["path"] == PLIST and E.present(PLIST))
check("a path the settings saved under the old folder follows; the rest is as it was", saved and saved[-1] == {
    "last_export": os.path.join(new_eff, "Kestrel", "Exports"), "appearance": "Light", "recent": [NLIST, PLIST]}, saved)
check("the person is told once where the two folders are now", got["moved"] == ["Global Standards", "Efforts"] and len(got["said"]) == 2
      and new_lib in got["said"][0] and new_eff in got["said"][1] and "1 effort moved with it" in got["said"][1], got["said"])
again = HO.setup(base, data, "beside", settings, cfg)
check("the next start moves nothing and says nothing", again["moved"] == [] and again["said"] == [] and again["efforts"] == new_eff)

# ---- left alone
base, data, cfg = install("shared")
lib = os.path.join(data, "Team library"); os.makedirs(lib); open(os.path.join(lib, "Global Standards.xlsx"), "wb").write(b"b")
got = HO.setup(base, data, "beside", {"team_library": os.path.join(tmp, "SharePoint")}, cfg)
check("with the Global Standards pointed at a shared folder nothing of theirs is moved or made beside the launcher",
      os.path.isdir(lib) and not os.path.exists(os.path.join(base, "Global Standards")) and got["standards"] == "" and "Global Standards" not in got["moved"], got)
base, data, cfg = install("named")
lib = os.path.join(data, "Team library"); os.makedirs(lib); open(os.path.join(lib, "Global Standards.xlsx"), "wb").write(b"b")
st2 = {"team_library": lib}; saved2 = []
got = HO.setup(base, data, "beside", st2, cfg, save_settings=lambda s: saved2.append(dict(s)))
check("Settings naming the old default folder itself is the default: it moves, and Settings follows",
      got["moved"][:1] == ["Global Standards"] and st2["team_library"] == os.path.join(base, "Global Standards") and saved2
      and T.folder(cfg, st2) == os.path.join(base, "Global Standards") and not os.path.exists(lib), (got, st2))
for why in ("pointer", "env", "source"):
    b2, d2, c2 = install("why_" + why)
    os.makedirs(os.path.join(d2, "Efforts", "Heron"))
    got = HO.setup(b2, d2, why, {}, c2)
    check(f"a data folder that is {why} is left as it is", got == {"moved": [], "said": [], "efforts": "", "standards": ""}
          and os.path.isdir(os.path.join(d2, "Efforts", "Heron")) and not os.path.exists(os.path.join(b2, "Efforts"))
          and HO.hide(b2, d2, why, lambda p, a: True) == [os.path.join(b2, "_internal"), os.path.join(b2, "_local_sandbox")], got)

# ---- a move Windows refuses
base, data, cfg = install("held")
os.makedirs(os.path.join(data, "Efforts", "Heron")); os.makedirs(os.path.join(data, "Team library", "Lists"))


def refuse(a, b):
    raise PermissionError("in use")


got = HO.setup(base, data, "beside", {}, cfg, mover=refuse)
check("a move Windows refuses moves nothing: the old places stay in use and nothing is recorded",
      got["moved"] == [] and got["said"] == [] and HO.read(data) == {"efforts": "", "standards": ""}
      and DH.efforts_dir(data) == os.path.join(data, "Efforts") and T.folder(cfg, {}) == os.path.join(data, "Team library")
      and os.path.isdir(os.path.join(data, "Efforts", "Heron")), (got, HO.read(data)))
got = HO.setup(base, data, "beside", {}, cfg)
check("... and it is done at the next start", got["moved"] == ["Global Standards", "Efforts"] and os.path.isdir(os.path.join(base, "Efforts", "Heron")), got)
base, data, cfg = install("both")
os.makedirs(os.path.join(data, "Efforts", "Heron")); os.makedirs(os.path.join(base, "Efforts", "Something of his"))
got = HO.setup(base, data, "beside", {"team_library": "S:\\x"}, cfg)
check("an Efforts folder already beside the launcher with things in it is never merged into: the old place stays in use",
      got["moved"] == [] and DH.efforts_dir(data) == os.path.join(data, "Efforts") and os.path.isdir(os.path.join(data, "Efforts", "Heron")), got)

# ---- a newer download unzipped beside the old one: the folders follow the launcher that is started
base, data, cfg = install("old")                 # the moved-over install above, with Kestrel in its Efforts folder
newer = os.path.join(tmp, "old", "Stationkeeper_US_9.9.9"); os.makedirs(os.path.join(newer, "_internal"))
VLIST = os.path.join(newer, "Efforts", "Kestrel", "Kestrel_Effort_List.xlsx")
got = HO.setup(newer, data, "beside", {}, cfg, mover=refuse)
check("a newer download whose move Windows refuses keeps using the folders in the old program folder",
      got["moved"] == [] and got["efforts"] == os.path.join(base, "Efforts") and DH.efforts_dir(data) == os.path.join(base, "Efforts")
      and not os.path.exists(os.path.join(newer, "Efforts")), got)
got = HO.setup(newer, data, "beside", {}, cfg)
reg = E.Registry(os.path.join(cfg, "efforts.json"))
check("a newer download beside the old one takes the two folders with it", got["moved"] == ["Global Standards", "Efforts"]
      and E.present(VLIST) and os.path.isfile(os.path.join(newer, "Global Standards", "Global Standards.xlsx"))
      and reg.get("Kestrel")["path"] == VLIST and DH.efforts_dir(data) == os.path.join(newer, "Efforts"), (got, reg.get("Kestrel")))
check("... so the old program folder holds only the program and can be deleted",
      sorted(os.listdir(base)) == ["About Stationkeeper", "Stationkeeper.exe", "_internal", "_local_sandbox"], os.listdir(base))
proj = os.path.join(tmp, "project"); out_dir = os.path.join(proj, "dist", "Stationkeeper"); os.makedirs(os.path.join(out_dir, "_internal"))
open(os.path.join(proj, "build.ps1"), "w").write("# build"); pdata = os.path.join(proj, "dist", "Stationkeeper Data")
os.makedirs(os.path.join(pdata, "Efforts", "Heron")); os.makedirs(os.path.join(pdata, "config"))
got = HO.setup(out_dir, pdata, "beside", {}, os.path.join(pdata, "config"))
check("a build's own output folder is never used: the next build clears it", got["moved"] == [] and not os.path.exists(os.path.join(out_dir, "Efforts"))
      and os.path.isdir(os.path.join(pdata, "Efforts", "Heron")) and HO.hide(out_dir, pdata, "beside", lambda p, a: True) == [], got)

# ---- data kept in the program folder (a folder IT installed)
top = os.path.join(tmp, "pf", "Stationkeeper")
for d in ("_internal", "config", "Efforts/Heron", "Team library"):
    os.makedirs(os.path.join(top, *d.split("/")))
open(os.path.join(top, "Team library", "Global Standards.xlsx"), "wb").write(b"b")
open(os.path.join(top, "settings.json"), "w").write("{}"); open(os.path.join(top, "My notes.txt"), "w").write("his")
got = HO.setup(top, top, "program folder", {}, os.path.join(top, "config"))
check("with the data in the program folder the Efforts folder is already in place and Team library becomes Global Standards",
      got["efforts"] == os.path.join(top, "Efforts") and os.path.isdir(os.path.join(top, "Efforts", "Heron"))
      and os.path.isdir(os.path.join(top, "Global Standards")) and not os.path.exists(os.path.join(top, "Team library")), got)
marked = []
hid = HO.hide(top, top, "program folder", lambda p, a: marked.append((os.path.basename(p), a)) or True)
check("... and its settings folder is marked hidden; the three folders in view and every file are not (Windows refuses to write over a hidden file)",
      sorted(n for n, _a in marked) == ["_internal", "config"] and all(a == HF.HIDDEN for _n, a in marked), marked)

# ---- hidden marks
base, data, cfg = install("new")
open(os.path.join(base, "data_location.txt"), "w").write("")
marked = []
hid = HO.hide(base, data, "beside", lambda p, a: marked.append(p) or True)
check("the program's parts and this PC's settings are marked hidden", sorted(marked) == sorted([
    os.path.join(base, "_internal"), os.path.join(base, "_local_sandbox"), data]) and hid == marked, marked)
os.makedirs(os.path.join(base, "_update", "backup"))
marked2 = []
HO.hide(base, data, "beside", lambda p, a: marked2.append(p) or True)
check("the folder an update pack leaves (_update) is marked hidden too, so four things stay in view",
      os.path.join(base, "_update") in marked2 and not any(p.endswith("backup") for p in marked2), marked2)
import shutil as _sh; _sh.rmtree(os.path.join(base, "_update"))
_sm = open(os.path.join(ROOT, "skqt_main.py"), encoding="utf-8").read() if "ROOT" in dir() else open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skqt_main.py"), encoding="utf-8").read()
check("the hiding runs again once the window is up, after the update's folder is made on a first start (4.186.0)",
      _sm.count('.hide(A.BASE_DIR, A.DATA_DIR, A.DATA_WHY)') == 2 and _sm.index("UPK.signal_started(") < _sm.rindex('.hide(A.BASE_DIR, A.DATA_DIR, A.DATA_WHY)'))
check("the launcher, About Stationkeeper, Global Standards and Efforts are never marked",
      not any(os.path.basename(p) in ("Stationkeeper.exe", "About Stationkeeper", "Global Standards", "Efforts") for p in marked))
check("off Windows nothing is marked and nothing fails", os.name == "nt" or HO.hide(base, data, "beside") == [])
src = open(os.path.join(ROOT, "skqt_main.py"), encoding="utf-8").read()
i = src.index("_HO.setup(A.BASE_DIR"); guard = src.rfind('if "--selftest" not in args and getattr(sys, "frozen", False):', 0, i)
check("the folders are set up only at a start of the installed window, never while the program is built or tested",
      guard > 0 and i - guard < 900 and "_HO.hide(A.BASE_DIR, A.DATA_DIR, A.DATA_WHY)" in src)
ps = open(os.path.join(ROOT, "build.ps1"), encoding="utf-8").read()
check("the build clears the hidden mark before it lists and zips the program", ps.count('attrib -h "$out\\_internal"') >= 2
      and ps.index('attrib -h "$out\\_internal"') < ps.index("Test-PublicPackage $out") and ps.rindex('attrib -h "$out\\_internal"') < ps.index("Compress-Archive -Path $out"))
check("an update pack can never change the Efforts or Global Standards folders",
      not U.is_program_path("Efforts/Kestrel/Kestrel_Effort_Record.xlsx", "Stationkeeper")
      and not U.is_program_path("Global Standards/Global Standards.xlsx", "Stationkeeper") and U.is_program_path("_internal/x.dll", "Stationkeeper"))

# ---- the acronym database's file
base, data, cfg = install("db")
HO.setup(base, data, "beside", {}, cfg)
lists = os.path.join(base, "Global Standards", "Lists"); os.makedirs(lists)
db = os.path.join(data, "acronym_database.csv")
open(db, "w", encoding="utf-8").write("Term,Definition\nGCS,Ground Control Station\n")
open(os.path.join(lists, "Acronyms.csv"), "w", encoding="utf-8").write("Term,Definition\nGCS,Ground Control Station\n")
st = T.state(cfg); st.setdefault("content", {})["Lists/Acronyms.csv"] = T._sha(db); T._save_state(cfg, st)
T.take_said()
out = T.sync_lists(cfg, {})
check("Lists\\Acronyms.csv is renamed Acronyms Database.csv once, with nothing in it changed",
      sorted(os.listdir(lists)) == ["Acronyms Database.csv", "Dictionaries"] or sorted(f for f in os.listdir(lists) if f.endswith(".csv")) == ["Acronyms Database.csv"],
      os.listdir(lists))
check("... and nothing is read or written for it", out["in"] == [] and out["out"] == [] and out["both"] == []
      and open(os.path.join(lists, "Acronyms Database.csv"), encoding="utf-8").read().endswith("Ground Control Station\n")
      and "Lists/Acronyms.csv" not in T.state(cfg)["content"] and T.state(cfg)["content"]["Lists/Acronyms Database.csv"] == T._sha(db), (out, T.state(cfg)["content"]))
with open(db, "a", encoding="utf-8") as f:
    f.write("UAS,Uncrewed Aircraft System\n")
out = T.sync_lists(cfg, {})
check("a term added in the app is written to Acronyms Database.csv only", out["out"] == ["Lists/Acronyms Database.csv"]
      and "UAS" in open(os.path.join(lists, "Acronyms Database.csv"), encoding="utf-8").read() and not os.path.exists(os.path.join(lists, "Acronyms.csv")), out)
older = os.path.join(lists, "Acronyms.csv")
open(older, "w", encoding="utf-8").write("Term,Definition\nGCS,Ground Control Station\nUAS,Uncrewed Aircraft System\nRPA,Remotely Piloted Aircraft\n")
t = time.time() + 5; os.utime(older, (t, t))
out = T.sync_lists(cfg, {})
said = T.take_said()
check("a PC on an older version wrote Acronyms.csv again: the newer file is taken", "RPA" in open(db, encoding="utf-8").read()
      and "RPA" in open(os.path.join(lists, "Acronyms Database.csv"), encoding="utf-8").read(), out)
check("... its file is left where it is and the person is told once", os.path.isfile(older) and said == [T.OLDER_PC]
      and "older version" in said[0] and "Acronyms Database.csv" in said[0], said)
with open(db, "a", encoding="utf-8") as f:
    f.write("ISR,Intelligence Surveillance and Reconnaissance\n")
out = T.sync_lists(cfg, {})
check("... this PC keeps writing only Acronyms Database.csv and does not say it again",
      "ISR" in open(os.path.join(lists, "Acronyms Database.csv"), encoding="utf-8").read() and "ISR" not in open(older, encoding="utf-8").read()
      and "ISR" in open(db, encoding="utf-8").read() and T.take_said() == [], out)
check("this PC's own hidden file keeps its name", os.path.basename(db) == "acronym_database.csv")

# ---- the standards workbooks' names
FP.apply(cfg)
ed = os.path.join(tmp, "names"); os.makedirs(ed)
el = os.path.join(ed, "Kestrel_Effort_List.xlsx")
check("an effort's standards workbook is {Effort}_Effort_Standards.xlsx", os.path.basename(T.effort_book_path(el, "Kestrel", cfg)) == "Kestrel_Effort_Standards.xlsx")
check("... and the pattern is a row in Settings > Folders and file names", FP.OUT["effort_standards"][2:] == ("{Effort}_Effort_Standards", ".xlsx")
      and FP.name_of("effort_standards", {"Effort": "Kestrel"}) == "Kestrel_Effort_Standards.xlsx")
pl = os.path.join(ed, "Osprey" + PG.LIST_TAIL)
check("a program's is {Program}_Program_Standards.xlsx", os.path.basename(T.effort_book_path(pl, "Osprey", cfg)) == "Osprey_Program_Standards.xlsx")
spaced = os.path.join(ed, "Kestrel Effort Standards.xlsx"); open(spaced, "wb").write(b"book")
os.makedirs(os.path.dirname(BM.base_path(cfg, spaced)), exist_ok=True)
open(BM.base_path(cfg, spaced), "wb").write(b"base")
p = T.effort_book_path(el, "Kestrel", cfg)
check("a workbook under the name with spaces is renamed once", os.path.basename(p) == "Kestrel_Effort_Standards.xlsx" and open(p, "rb").read() == b"book"
      and not os.path.exists(spaced), os.listdir(ed))
check("... with the copy its merge compares with", open(BM.base_path(cfg, p), "rb").read() == b"base" and not os.path.exists(BM.base_path(cfg, spaced)))
oldest = os.path.join(ed, "Heron Effort Formatting.xlsx"); open(oldest, "wb").write(b"oldest")
hl = os.path.join(ed, "Heron_Effort_List.xlsx")
check("one under its first name (Effort Formatting) is renamed the same way", os.path.basename(T.effort_book_path(hl, "Heron", cfg)) == "Heron_Effort_Standards.xlsx"
      and not os.path.exists(oldest))
open(os.path.join(ed, "Kestrel Effort Standards.xlsx"), "wb").write(b"made by the macros before 1.34.0")
check("with both names there the new one is used and the other is left", T.effort_book_path(el, "Kestrel", cfg) == p
      and open(p, "rb").read() == b"book" and os.path.isfile(os.path.join(ed, "Kestrel Effort Standards.xlsx")))
op = os.path.join(ed, "Osprey Program Standards.xlsx"); open(op, "wb").write(b"program")
real = os.replace


def held(a, b):
    raise PermissionError("Excel has it open")


os.replace = held
try:
    got = T.effort_book_path(pl, "Osprey", cfg)
finally:
    os.replace = real
check("a workbook Excel has open is used as it is", got == op and os.path.isfile(op), got)
check("... and renamed the next time", os.path.basename(T.effort_book_path(pl, "Osprey", cfg)) == "Osprey_Program_Standards.xlsx" and not os.path.exists(op))
check("the names a workbook has had, the one in use first", T.effort_book_names(el, "Kestrel") == [
    "Kestrel_Effort_Standards.xlsx", "Kestrel Effort Standards.xlsx", "Kestrel Effort Formatting.xlsx"], T.effort_book_names(el, "Kestrel"))

shutil.rmtree(tmp, ignore_errors=True)
print(f"\n{sum(checks)}/{len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
