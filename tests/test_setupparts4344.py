"""4.344.0 (open item 269): Make the Setup's own template holds the effort's Quick Parts, as Make the Template's does, so
an author who opens the setup has them in Word: a renamed one under its new name, an edited one as it was saved, from the
effort's own set and never the Global one, whichever set the window has in view. The template Rules makes for the effort
holds them too. Edit in Word starts Word itself, whatever program Windows opens a Word file with. Fictional files."""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ.setdefault("SK_DATA_DIR", tempfile.mkdtemp())
import compliance as C, effort as E, effortset as ES, globalsets as GSS, partvariant as PV, prodquickparts as QP, ruleset as RS
import setuptemplate as ST, templatelib as TL, templatelink as TK, wordedit as WE, workspace as W
from _qpfixture import part
from _partsfixture import put, st, t, table_part

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
src = os.path.join(tmp, "Kestrel parts.docx")
put(src, [table_part("Labor table", "Tables", "tbls", "A1111111-1111-1111-1111-111111111111", t("Table 1. Labor by siet")),
          table_part("Risk table", "Tables", "tbls", "A3333333-3333-3333-3333-333333333333", t("Table 2. Risks")),
          part("Page footer", "Footers", "ftrs", "Kestrel page", "A2222222-2222-2222-2222-222222222222")],
    [st("Cap7", "caption"), st("TT9", "Table Text")])


def fill(lib, names):
    k = lib.keep_file(src, "Kestrel parts.docx")
    kinds = {"Labor table": ("Tables", "tbls"), "Risk table": ("Tables", "tbls"), "Page footer": ("Footers", "ftrs")}
    return {n: lib.add("quickpart", n, {"entry": n, "category": kinds[n][0], "gallery": kinds[n][1], "source": k, "source_sha": k},
                       source="Kestrel parts.docx")[0]["id"] for n in names}


fill(TL.Library(cfg), ("Labor table", "Risk table", "Page footer"))                         # the Global set
d = os.path.join(tmp, "Kestrel"); os.makedirs(d); p = os.path.join(d, "Kestrel_Effort_List.xlsx")
L = E.EffortList(p, "Kestrel"); L.pending = True; L.save()
GSS.ensure(cfg); GSS.start(cfg, p, "efforts")                                                # the effort's own set, taken from it
ws = W.Workspace(W.data_dir_for(p), "Kestrel")
with ES.as_effort(ws.root):
    lib = TL.Library(cfg)
    ids = {lib.base_of(i): i["id"] for i in lib.items if i["kind"] == "quickpart"}
    lib.rename(ids["Risk table"], "Kestrel Risk Table")
    it = lib.get(ids["Labor table"])
    out = PV.export(lib, it, os.path.join(tmp, "open"))
    with zipfile.ZipFile(out) as z:
        held = {n: z.read(n) for n in z.namelist()}
    held["word/document.xml"] = held["word/document.xml"].replace(b"siet", b"site")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in held.items():
            z.writestr(n, b)
    new, _st = PV.bring_back(lib, it, out, "")
check("(the effort has three, one renamed and one edited)", len(ids) == 3 and new and new["id"] != it["id"], (ids, new))
M = C.Matrix(os.path.join(d, "Kestrel_Matrix.xlsx"), "Kestrel")
M.outline = C.parse_outline("Volume I Technical\n1.1 Thermal Design\nVolume II Management\n2.1 Schedule")
WANT = ["Kestrel Risk Table", "Labor table", "Page footer"]


def parts(path):
    with zipfile.ZipFile(path) as z:
        g = z.read("word/glossary/document.xml").decode("utf-8") if "word/glossary/document.xml" in z.namelist() else ""
    return sorted(e["name"] for e in QP.read(path) if e["name"] in WANT + ["Risk table"]), g


def holds(what, path):
    got, g = parts(path)
    check(f"{what}: the template holds the effort's Quick Parts, the renamed one under its new name", got == WANT, got)
    check(f"{what}: ... and the edited one as it was saved", "Labor by site" in g and "siet" not in g)


made = ST.make_all(M, os.path.join(tmp, "one"), cfg, ws, "Kestrel")
check("a template and a setup a volume", len(made) == 2)
for x in made:
    holds("Make the Setup, " + x["volume"], x["template"])
    beside = os.path.join(os.path.dirname(x["setup"]), os.path.basename(x["template"]))
    check("... the setup is attached to it, and the copy beside the setup is the same file", TK.linked(x["setup"]) == os.path.abspath(x["template"])
          and open(beside, "rb").read() == open(x["template"], "rb").read())
ES.enter(cfg, ws.root)
holds("with the effort open", ST.make_all(M, os.path.join(tmp, "two"), cfg, ws, "Kestrel", volumes=[made[0]["volume"]], record=False)[0]["template"])
ES.view_global(True, "limited")
holds("with a Global set in view", ST.make_all(M, os.path.join(tmp, "three"), cfg, ws, "Kestrel", volumes=[made[0]["volume"]], record=False)[0]["template"])
ES.view_global(False)
holds("the template Rules makes for the effort", RS.make_template(cfg, ws, os.path.join(tmp, "four"), "Kestrel").copy)
ES.leave()
got, _g = parts(RS.make_template(cfg, None, os.path.join(tmp, "five"), "Global").copy)
check("the Global one's names are its own", got == ["Labor table", "Page footer", "Risk table"], got)
check("with no effort, a setup is still made", len(ST.make_all(M, os.path.join(tmp, "six"), cfg, effort_name="Kestrel", record=False)) == 2)

# ---------------------------------------------------------------- Edit in Word
calls = []


def shell(*a):
    calls.append(a)
    if a[0] in gone:
        raise OSError("not there")


was, had, WE.sys_platform = getattr(os, "startfile", None), hasattr(os, "startfile"), "win32"
os.startfile, gone = shell, set()
f = os.path.join(tmp, "Labor hours table.docx")
check("Word itself is started with the file, not whatever Windows opens it with", WE.open_in_word(f) is True and calls == [("winword.exe", "open", f'"{f}"')], calls)
calls.clear(); gone.add("winword.exe")
check("Word not found that way: Windows opens the file", WE.open_in_word(f) is True and calls[-1] == (f,), calls)
gone.add(f)
check("neither: it says it could not", WE.open_in_word(f) is False)
if had:
    os.startfile = was
else:
    del os.startfile
print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
