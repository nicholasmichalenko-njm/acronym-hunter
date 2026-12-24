"""QP-1 (open item 269): what is set in the app reaches Word. A renamed Quick Part has its new name in the template, its
category and Word menu are the ones on its row, its styles are matched to the template's by name (never two styles of one
name), a caption and a page number inside it follow Formatting, and the template's check names a part that does not fit.
Fictional files."""
import os, re, shutil, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
from lxml import etree
import partfields as PFL, prodparts as PP, prodquickparts as QP, prodrules as PRL, prodtemplate as PT, stylelib as SL
import partlib as PLB, partstyles as PS, templatelib as TL, templatesets as TS
from _qpfixture import W, part, with_glossary
from prodengine.engine.pkg import NS, Package

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def put(path, parts, styles, numbering=None):
    """A Word file whose Quick Parts are these docPart xmls, with these style xmls."""
    with_glossary(os.path.join(os.path.dirname(HERE), "test_samples", "Kestrel_Technical_Volume.docx"), path, numbered=bool(numbering))
    zin = zipfile.ZipFile(path); items = {i.filename: zin.read(i.filename) for i in zin.infolist()}; zin.close()
    items["word/glossary/document.xml"] = (f'<w:glossaryDocument xmlns:w="{W}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                                           f'<w:docParts>{"".join(parts)}</w:docParts></w:glossaryDocument>').encode()
    items["word/glossary/styles.xml"] = f'<w:styles xmlns:w="{W}">{"".join(styles)}</w:styles>'.encode()
    if numbering:
        items["word/glossary/numbering.xml"] = numbering.encode()
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for k, b in items.items():
            z.writestr(k, b)


def st(sid, name, extra="", based="", typ="paragraph"):
    b = f'<w:basedOn w:val="{based}"/>' if based else ""
    return f'<w:style w:type="{typ}" w:customStyle="1" w:styleId="{sid}"><w:name w:val="{name}"/>{b}{extra}</w:style>'


def fld(instr, shown):
    return (f'<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> {instr} </w:instrText></w:r>'
            f'<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>{shown}</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r>')


def t(s):
    return f'<w:r><w:t xml:space="preserve">{s}</w:t></w:r>'


def table_part(name, cat, gallery, guid, caption, cell="TT9", tblpr=""):
    x = part(name, cat, gallery, "@@", guid)
    tbl = (f'<w:tbl><w:tblPr><w:tblW w:w="9000" w:type="dxa"/>{tblpr}</w:tblPr><w:tblGrid><w:gridCol w:w="6000"/><w:gridCol w:w="3000"/></w:tblGrid>'
           f'<w:tr><w:tc><w:tcPr><w:tcW w:w="9000" w:type="dxa"/><w:gridSpan w:val="2"/><w:shd w:val="clear" w:fill="1F3864"/></w:tcPr>'
           f'<w:p><w:pPr><w:pStyle w:val="Cap7"/></w:pPr>{caption}</w:p></w:tc></w:tr>'
           f'<w:tr><w:tc><w:p><w:pPr><w:pStyle w:val="{cell}"/></w:pPr>{t("Item")}</w:p></w:tc><w:tc><w:p><w:pPr><w:pStyle w:val="{cell}"/></w:pPr>{t("Hours")}</w:p></w:tc></w:tr></w:tbl><w:p/>')
    return re.sub(r"<w:docPartBody>.*?</w:docPartBody>", lambda _m: f"<w:docPartBody>{tbl}</w:docPartBody>", x, flags=re.S)


def shown(p):
    return "".join("\t" if e.tag.endswith("}tab") else (e.text or "") for e in p.iter(f"{{{W}}}t", f"{{{W}}}tab") if e.getparent().tag.endswith("}r"))


def instrs(root):
    return [" ".join((e.text or "").split()) for e in root.iter(f"{{{W}}}instrText")]


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
CAP = [st("Cap7", "caption"), st("TT9", "Table Text", '<w:rPr><w:sz w:val="16"/></w:rPr>')]
FIELDS = t("Table ") + fld(r"STYLEREF 1 \s", "3") + t("-") + fld(r"SEQ Table \* ARABIC \s 1", "2") + t(". Labor by site")
a = os.path.join(tmp, "A.docx")
put(a, [table_part("Labor table", "Tables", "tbls", "A1111111-1111-1111-1111-111111111111", FIELDS, tblpr=""),
        part("Page footer", "Footers", "ftrs", "x", "A2222222-2222-2222-2222-222222222222").replace(
            "<w:r><w:t>x</w:t></w:r>", t("Page ") + fld(r"PAGE \* roman \* MERGEFORMAT", "ii"))], CAP)
b = os.path.join(tmp, "B.docx")                        # the same entry name, another look, and an id that means another style
put(b, [table_part("Labor table", "Tables", "tbls", "B1111111-1111-1111-1111-111111111111", t("Table 4-7. Typed caption"), cell="Cap9")],
    [st("Cap7", "caption"), st("Cap9", "Table Text"), st("TT9", "Risk Note", '<w:rPr><w:b/></w:rPr>')])

lib = TL.Library(cfg)
ids = {}
for path in (a, b):
    k = lib.keep_file(path, os.path.basename(path))
    for e in QP.read(path):
        it, _s = lib.add("quickpart", "Monthly Labor Table" if path == b else e["name"], {"entry": e["name"], "category": e["category"], "gallery": e["gallery"], "source": k, "source_sha": k}, source=os.path.basename(path))
        ids[(os.path.basename(path), e["name"])] = it["id"]
one, two, foot = ids[("A.docx", "Labor table")], ids[("B.docx", "Labor table")], ids[("A.docx", "Page footer")]
check("a rename is said to have worked", lib.rename(one, "Kestrel Labor Table") and lib.base_of(lib.get(one)) == "Kestrel Labor Table")
check("a rename with no name is refused", lib.rename(one, "  ") is False)
check("the category and the Word menu are set on the part", lib.set_menu(one, "03 Tables", "docParts") and lib.menu_of(lib.get(one)) == ("03 Tables", "docParts"))
check("... and one never set keeps its file's", lib.menu_of(lib.get(foot)) == ("Footers", "ftrs"))
lib = TL.Library(cfg)
check("kept when the library is read again", lib.base_of(lib.get(one)) == "Kestrel Labor Table" and lib.menu_of(lib.get(one)) == ("03 Tables", "docParts"))
check("the styles a renamed part uses are still found", PS.of_item(lib, lib.get(one)) == ["Caption", "Table Text"], PS.of_item(lib, lib.get(one)))
s2 = lib.save_version(one, dict(lib.values(lib.get(one)), note="second"), label="wide")[0]
check("a new version has the family's name and menu", lib.base_of(s2) == "Kestrel Labor Table" and lib.menu_of(s2) == ("03 Tables", "docParts"), s2)
lib.rename(s2["id"], "Kestrel Hours Table")
check("a rename is the whole family's", lib.base_of(lib.get(one)) == "Kestrel Hours Table", lib.base_of(lib.get(one)))
lib.remove(s2["id"])
check("a name another Quick Part has is refused", lib.rename(one, "monthly labor table") is False and lib.base_of(lib.get(one)) == "Kestrel Hours Table")
check("its file, read again with changes, finds it by the name the file has", lib.match("quickpart", "Labor table", {"entry": "Labor table", "note": "x"})[1]["id"] == one)

std = PRL.for_effort(tempfile.mkdtemp())
std["_parts_dir"] = PP.parts_dir(cfg)
for c in std["captions"]:
    if c["label"] == "Table" and c["part"] == "body":
        c["separator"], c["after_number"], c["chapter_level"] = ".", "colon_space", 1
        rule = c
ps = SL.new_set(lib, "Kestrel parts", kind="part")
PLB.add_to_set(cfg, lib, ps["id"], ["q:" + i for i in (one, two, foot)])
TS.set_recipe(std, part_set=ps["id"])
std["_config_dir"] = cfg
std["style_defs"]["Table Text"] = {"type": "paragraph", "based_on": "Normal", "size": 9}
rows = TS.quick_parts(lib, cfg, TS.recipe(std))
check("each Quick Part of the set with its name in Word, its menu, and the entry it comes from",
      [(r["name"], r["category"], r["gallery"], r["entry"], r["entry_category"]) for r in rows] ==
      [("Kestrel Hours Table", "03 Tables", "docParts", "Labor table", "Tables"), ("Monthly Labor Table", "Tables", "tbls", "Labor table", "Tables"),
       ("Page footer", "Footers", "ftrs", "Page footer", "Footers")], rows)
real = TS.config_of
TS.config_of = lambda _s: cfg
job = PT.make(std, os.path.join(tmp, "out"))
TS.config_of = real
step = next((s for s in job.steps if s.get("key") == "quick_parts"), {})
got = [(e["name"], e["category"], e["gallery"]) for e in QP.read(job.copy)]
check("RENAME, CATEGORY AND MENU REACH WORD: each part under its new name, in the menu on its row", sorted(got) ==
      [("Kestrel Hours Table", "03 Tables", "docParts"), ("Monthly Labor Table", "Tables", "tbls"), ("Page footer", "Footers", "ftrs")], (got, step))
pk = Package(job.copy)
groot, sroot = pk.tree("word/glossary/document.xml"), pk.tree(pk.word_part("/styles"))
gsroot = pk.tree(next(x for (ty, x, m) in pk.rels_of("word/glossary/document.xml").values() if ty.endswith("/styles")))
by_part = {dp.find("w:docPartPr/w:name", NS).get(f"{{{W}}}val"): dp for dp in groot.iter(f"{{{W}}}docPart")}


def names(root):
    return [(s.get(f"{{{W}}}type"), s.find("w:name", NS).get(f"{{{W}}}val").casefold()) for s in root.findall("w:style", NS)]


def used(dp):
    nm = {s.get(f"{{{W}}}styleId"): s.find("w:name", NS).get(f"{{{W}}}val") for s in sroot.findall("w:style", NS)}
    return [nm.get(e.get(f"{{{W}}}val"), "NOT THERE " + e.get(f"{{{W}}}val")) for e in dp.iter(f"{{{W}}}pStyle")]


check("STYLES BY NAME: no two styles of one name in the template or its Quick Parts", len(set(names(sroot))) == len(names(sroot))
      and len(set(names(gsroot))) == len(names(gsroot)), (names(sroot), names(gsroot)))
check("... and every paragraph is on the template's style of its name", [x.casefold() for x in used(by_part["Kestrel Hours Table"])] == ["caption", "table text", "table text"]
      and [x.casefold() for x in used(by_part["Monthly Labor Table"])] == ["caption", "table text", "table text"], (used(by_part["Kestrel Hours Table"]), used(by_part["Monthly Labor Table"])))
sz = next(s for s in gsroot.findall("w:style", NS) if s.find("w:name", NS).get(f"{{{W}}}val") == "Table Text").find("w:rPr/w:sz", NS)
check("... with the template's look, not the file's", sz is not None and sz.get(f"{{{W}}}val") == "18")
cap = next(by_part["Kestrel Hours Table"].iter(f"{{{W}}}p"))
check("NUMBERING FROM FORMATTING: the caption in the part takes the separator and what follows the number", shown(cap) == "Table 3.2: Labor by site", shown(cap))
check("... still as fields", [i.split()[0] for i in instrs(cap)] == ["STYLEREF", "SEQ"] and rule["identifier"] in instrs(cap)[1], instrs(cap))
cap2 = next(by_part["Monthly Labor Table"].iter(f"{{{W}}}p"))
check("a typed caption becomes fields, showing the same number", shown(cap2) == "Table 4.7: Typed caption" and [i.split()[0] for i in instrs(cap2)] == ["STYLEREF", "SEQ"], (shown(cap2), instrs(cap2)))
check("a page number in a part leaves its format to the section", instrs(by_part["Page footer"]) == ["PAGE"], instrs(by_part["Page footer"]))
check("the design's fill, merge and widths are as built", all(x in etree.tostring(by_part["Kestrel Hours Table"]).decode() for x in ('w:fill="1F3864"', 'w:gridSpan w:val="2"', 'w:w="6000"')))
check("nothing in this template fails to fit", PFL.misfits(job.copy, std) == [], PFL.misfits(job.copy, std))
check("the template passes its own check", job.check.count() == 0, [f["what"][:90] for f in job.check.findings])

# ---------------------------------------------------------------- a part that does not fit is named
std["captions"] = [dict(c, separator="-") if c is rule else c for c in std["captions"]]
bad = PFL.misfits(job.copy, std)
check("after Formatting changes, each part with the old numbering is named with the reason", [p for p, _w in bad] == ["Kestrel Hours Table", "Monthly Labor Table"]
      and all("caption" in w.lower() for _p, w in bad), bad)

import namedtemplates as NT
tpl = {"id": "t", "name": "Kestrel", "sets": {"part_set": ps["id"]}}
_std_of, NT.std_of = NT.std_of, lambda *_a: std
f1 = NT.fingerprint(cfg, tpl, None, lib); lib.set_menu(foot, category="Page footers"); f2 = NT.fingerprint(cfg, tpl, None, lib)
NT.std_of = _std_of
check("a made template says it needs making again after a rename or a move", f1 != f2)
lib.set_menu(foot, category="Footers")

# ---------------------------------------------------------------- on the standards page's own list
work = {}
TL.use_in_standard(lib, one, work)
check("put on the Global Standards' own list, it has the same name and menu", [(e["name"], e["category"], e["gallery"]) for e in work["quick_parts"]["entries"]]
      == [("Kestrel Hours Table", "03 Tables", "docParts")], work)
for x in lib.family(foot):
    x.pop("menu", None)
v = dict(lib.values(lib.get(foot)), category="04 Footers"); lib.update(foot, v)       # as the app changed a category before this step
r2 = [e for e in TS.quick_parts(lib, cfg, TS.recipe(std)) if e["id"] == foot]
job2 = PT.make(dict(PRL.for_effort(tempfile.mkdtemp()), quick_parts={"one_gallery": False, "entries": r2}), os.path.join(tmp, "out2"))
check("a part whose category was changed before is still found in its file", [(e["name"], e["category"]) for e in QP.read(job2.copy)] == [("Page footer", "04 Footers")])

# ---------------------------------------------------------------- one paragraph at a time
R2 = dict(rule, separator="-", after_number="period_tab")


def one_caption(inner, rules=None):
    p = etree.fromstring(f'<w:p xmlns:w="{W}"><w:pPr><w:pStyle w:val="Caption"/></w:pPr>{inner}</w:p>')
    said = PFL.fix_caption(p, rules or [R2], is_caption=True)
    return said, shown(p), instrs(p)


said, s, i = one_caption(t("Tab") + t("le 2") + t("-1. ") + t("Split over runs"))
check("a typed number split over runs", said == "fixed" and s == "Table 2-1.\tSplit over runs", (said, s, i))
said, s, i = one_caption(fld(r"SEQ Table \* ARABIC", "1") + t(" No label"))
check("a number with no label is not guessed at", said == "no label" and s == "1 No label", (said, s))
said, s, i = one_caption(t("Table of our own words"))
check("words that are not a number stay", said == "" and s == "Table of our own words", (said, s))
said, s, i = one_caption(t("Table 5. One number"))
check("a typed number with no chapter gets the chapter field", said == "fixed" and s == "Table 1-5.\tOne number" and len(i) == 2, (said, s, i))
R3 = dict(R2, chapter_level=0)
said, s, i = one_caption(FIELDS, [R3])
check("a rule with no chapter takes the chapter field out", said == "fixed" and s == "Table 2.\tLabor by site" and len(i) == 1, (said, s, i))
said, s, i = one_caption(FIELDS + t(" ") + fld(r"REF KestrelTotal \h", "Total"))
check("a field in the caption's words is kept", s == "Table 3-2.\tLabor by site Total" and i[-1].startswith("REF"), (s, i))
said2 = one_caption(t("Table ") + fld(r"STYLEREF 1 \s", "3") + t("-") + fld(f"SEQ {R2['identifier']} \\* ARABIC \\s 1", "2") + "<w:r><w:t>.</w:t><w:tab/><w:t>Right</w:t></w:r>")
check("a caption already right is left alone", said2[0] == "", said2)
shutil.rmtree(tmp, ignore_errors=True)
print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
