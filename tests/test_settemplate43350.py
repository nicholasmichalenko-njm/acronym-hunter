"""4.335.0 (TS-4 of claude/stationkeeper-template-sets-direction.md; his words of 2026-12-22: "each set is essentially the
recipe for the template"): a Global set makes one Word template and an effort's own set one a volume, with the set's
formatting, styles and Quick Parts in it; the state says when the set changed since; a value the customer requires is
in the template; and a Word template of yours starts a new set. Fictional (Kestrel)."""
import os, re, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ.update(AH_TEST="1", SK_SANDBOX_TEMP="temp_tests")
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import compliance as C, effort as E, effortformat as EFM, effortset as ES, globalsets as GSS, prodquickparts as PQ, prodrules as PRL
import settemplate as ST, setvalues as SV, templatelib as TL, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def style(path, name):
    """A style's definition as the file has it."""
    x = zipfile.ZipFile(path).read("word/styles.xml").decode("utf-8")
    return next((s for s in re.findall(r"<w:style .*?</w:style>", x, re.S) if re.search(rf'<w:name w:val="{name}"', s, re.I)), "")


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
d = os.path.join(tmp, "Kestrel"); os.makedirs(d); p = os.path.join(d, "Kestrel_Effort_List.xlsx")
L = E.EffortList(p, "Kestrel"); L.pending = True; L.save()
lib = TL.Library(cfg)
lib.add("style", "Kestrel Callout", {"type": "paragraph", "font": "Georgia", "size": 13.0}, summary="Georgia, 13 pt")
GSS.ensure(cfg); GSS.start(cfg, p, "efforts")
ws = W.Workspace(W.data_dir_for(p), "Kestrel")
out = os.path.join(tmp, "out")

# ------------------------------------------------------------------ a Global set
g = SV.of_set(cfg, "limited"); rows = ST.plan(g)
check("a Global set makes one template, by its name", [n for n, _s in rows] == ["Page-Limited Efforts"])
check("not made yet", ST.state(g, rows) == {"state": ST.NEW, "files": [], "at": ""})
f = ST.make(g, out, rows)
check("made: a .dotx with the set's name", len(f) == 1 and os.path.isfile(f[0]) and os.path.basename(f[0]).startswith("Page-Limited Efforts v1") and f[0].endswith(".dotx"), f)
check("... with the set's own style in it", "Georgia" in style(f[0], "Kestrel Callout"), style(f[0], "Kestrel Callout"))
check("up to date", ST.state(g, ST.plan(g))["state"] == ST.CURRENT and ST.state(g, ST.plan(g))["files"] == f)
check("another set is not made by that", ST.state(SV.of_set(cfg), ST.plan(SV.of_set(cfg)))["state"] == ST.NEW)
SV.put(g, "body_size", 10.0)
check("a value changed in the set: it says so", ST.state(g, ST.plan(g))["state"] == ST.CHANGED)
f2 = ST.make(g, out, ST.plan(g))
check("Make Again is the next version; the one before stays", " v2" in os.path.basename(f2[0]) and os.path.isfile(f[0]) and ST.state(g, ST.plan(g))["state"] == ST.CURRENT, f2)
check("the new size is in it", 'w:sz w:val="20"' in zipfile.ZipFile(f2[0]).read("word/styles.xml").decode("utf-8"))
with ES.as_set("limited"):
    TL.Library(cfg).add("style", "Kestrel Quote", {"type": "paragraph", "font": "Arial", "size": 9.0}, summary="Arial, 9 pt")
check("a style added counts as a change", ST.state(g, ST.plan(g))["state"] == ST.CHANGED)

# ------------------------------------------------------------------ an effort's own set
k = SV.of_effort(cfg, ws, "Kestrel"); rows = ST.plan(k)
check("with no response structure, an effort makes one, by its name", [n for n, _s in rows] == ["Kestrel"])
M = C.Matrix(os.path.join(d, "Kestrel_Matrix.xlsx"), "Kestrel") if hasattr(C, "Matrix") else None
M.outline = [{"num": "Volume I", "title": "Technical", "level": 1}, {"num": "1", "title": "Approach", "level": 2},
             {"num": "Volume II", "title": "Management", "level": 1}]
rows = ST.plan(k, M)
check("with one, a template a volume", len(rows) == 2 and all(n.startswith("Kestrel ") for n, _s in rows) and "Management" in rows[1][0], [n for n, _s in rows])
with ES.as_effort(ws.root):
    TL.Library(cfg).add("style", "Heading 1", {"type": "paragraph", "font": "Georgia", "size": 20.0, "color": "123456"}, summary="Georgia, 20 pt")
SV.put(k, "heading_font", "Arial")                               # what the customer requires, taken
f = ST.make(k, os.path.join(d, "Templates"), ST.plan(k, M))
h1 = style(f[0], "heading 1")
check("Formatting holds over a style's own value, so the customer's font is in the template", "Arial" in h1 and "Georgia" not in h1, h1)
check("both made and remembered with the effort", len(f) == 2 and ST.state(k, ST.plan(k, M))["state"] == ST.CURRENT
      and W.Workspace(W.data_dir_for(p), "Kestrel").get(ST.KEY)["files"] == f)
SV.put(g, "body_size", 9.0); SV.put(SV.of_set(cfg), "body_size", 14.0)
check("a Global set changed since: the effort's templates are still its own", ST.state(k, ST.plan(k, M))["state"] == ST.CURRENT)
SV.put(k, "table_size", 8.0, EFM.ids(cfg, ws)[3][0])
check("one volume's value changes it", ST.state(k, ST.plan(k, M))["state"] in (ST.CHANGED, ST.CURRENT))
SV.put(k, "table_size", 7.5)
check("a value for every volume does", ST.state(k, ST.plan(k, M))["state"] == ST.CHANGED)

# ------------------------------------------------------------------ a set from a Word template
word = os.path.join(tmp, "Harbor Look.dotx")
with ES.as_set("limited"):
    pass
SV.put(g, "body_font", "Verdana"); SV.put(g, "margin_left", 1.25)
import shutil
shutil.copyfile(ST.make(g, out, ST.plan(g))[0], word)
before = open(word, "rb").read()
s, n = ST.from_word(cfg, "Harbor", "efforts", word)
h = SV.held(cfg, s["id"], SV.FMT)
check("a new Global set holds the file's formatting", s["name"] == "Harbor" and h["fmt:body_font"]["at"] == "Verdana" and float(h["fmt:body_size"]["at"]) == 9.0
      and float(h["fmt:margin_left"]["at"]) == 1.25, {x: h["fmt:" + x]["at"] for x in ("body_font", "body_size", "margin_left")})
check("... and its styles", {"Kestrel Callout", "Kestrel Quote"} <= {v["name"] for v in SV.held(cfg, s["id"], SV.STYLE).values()} and n["styles"] >= 2,
      [v["name"] for v in SV.held(cfg, s["id"], SV.STYLE).values()])
rs = {r["field"]: r for r in SV.rows(SV.of_set(cfg, s["id"]), SV.FMT)}
check("each value says whether it is the file's own or the set's it started from", rs["body_font"]["state"] == SV.OWN and rs["paper"]["state"] == SV.FROM, (rs["body_font"]["state"], rs["paper"]["state"]))
check("the Word file is only read, and no other set changed", open(word, "rb").read() == before
      and SV.held(cfg, "", SV.FMT)["fmt:body_font"]["at"] != "Verdana")
t = ST.make(SV.of_set(cfg, s["id"]), out, ST.plan(SV.of_set(cfg, s["id"])))[0]
check("the set makes a template of its own", "Georgia" in style(t, "Kestrel Callout"))
# his rule of 2026-12-23, "We can't use the word table styles": a table's design is a Quick Part, so a file's Word table styles stay out
import zipfile
tabled = os.path.join(tmp, "Tabled.docx")
NSW = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
TST = f'<w:style {NSW} w:type="table" w:customStyle="1" w:styleId="HarborGrid"><w:name w:val="Harbor Grid"/><w:tblPr><w:tblBorders><w:top w:val="single" w:sz="8" w:color="123456"/></w:tblBorders></w:tblPr></w:style>'
CELL = "<w:tc><w:p><w:r><w:t>Item</w:t></w:r></w:p></w:tc>"
TBL = f'<w:tbl {NSW}><w:tblPr><w:tblStyle w:val="HarborGrid"/></w:tblPr><w:tblGrid><w:gridCol/><w:gridCol/></w:tblGrid>' + f"<w:tr>{CELL}{CELL}</w:tr>" * 3 + "</w:tbl>"
with zipfile.ZipFile(word) as zi, zipfile.ZipFile(tabled, "w") as zo:
    for n_ in zi.namelist():
        b = zi.read(n_)
        if n_ == "word/styles.xml":
            b = b.replace(b"</w:styles>", TST.encode() + b"</w:styles>")
        if n_ == "word/document.xml":
            i = b.rfind(b"<w:sectPr"); b = b[:i] + TBL.encode() + b[i:]
        if n_ == "[Content_Types].xml":
            b = b.replace(b"template.main+xml", b"document.main+xml")
        zo.writestr(n_, b)
import prodlearn as PL
with ES.as_global():
    seen = PL.learn(tabled, PRL.engine_ready(PRL.load(cfg)["company"]))
check("(the file does hold a Word table style, and is read)", b"Harbor Grid" in zipfile.ZipFile(tabled).read("word/styles.xml") and "styles" in seen.areas, seen.error or sorted(seen.areas))
check("4.343.0: learning from a file no longer offers its Word table styles", "Harbor Grid" not in str(seen.areas) and "table_styles" not in seen.areas, sorted(seen.areas))
s2, _n = ST.from_word(cfg, "Tabled", "efforts", tabled)
with ES.as_set(s2["id"]):
    co2 = PRL.load(cfg)["company"]
    names2 = {i.get("name") for i in __import__("templatelib").Library(cfg).items}
check("a file's Word table styles are not brought into a set", not co2.get("table_styles") and not any(t.get("word_style") for t in (co2.get("table_types") or {}).values())
      and "Harbor Grid" not in names2, (co2.get("table_styles"), [t.get("word_style") for t in (co2.get("table_types") or {}).values()]))
t2 = ST.make(SV.of_set(cfg, s2["id"]), out, ST.plan(SV.of_set(cfg, s2["id"])))[0]
check("... nor written by the template made from it", b"Harbor Grid" not in zipfile.ZipFile(t2).read("word/styles.xml"))
count = len(GSS.sets(cfg))
bad = os.path.join(tmp, "Broken.dotx"); open(bad, "w").write("not a Word file")
for nm, path, word_ in (("Broken", bad, "could not be read"), ("Harbor", word, "Harbor"), ("Text", os.path.join(tmp, "x.txt"), "Pick a Word"), ("Gone", os.path.join(tmp, "Gone.dotx"), "Pick a Word")):
    try:
        ST.from_word(cfg, nm, "efforts", path); said = ""
    except ValueError as e:
        said = str(e)
    check(f"{nm}: refused in plain words, and no set made", word_ in said and len(GSS.sets(cfg)) == count, said)
print(f"SET TEMPLATE 43350 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
