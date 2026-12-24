"""QP-4 and QP-6 (open item 269): a Quick Part in a made template carries which one it is and what it looks like, as a
hidden bookmark that Word takes into a document with it: in the first cell of a table, round the whole of anything else.
A rename changes neither; a changed part changes its look only. Fictional files."""
import os, re, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
from lxml import etree
import partmark as PM, prodparts as PP, prodquickparts as QP, prodrules as PRL, prodtemplate as PT
from _qpfixture import W, part
from _partsfixture import fld, put, st, t, table_part
from prodengine.engine.ops import glossary as G
from prodengine.engine.pkg import NS, Package

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
pdir = PP.parts_dir(cfg); os.makedirs(pdir, exist_ok=True)
CAP = [st("Cap7", "caption"), st("TT9", "Table Text")]
FIELDS = t("Table ") + fld(r"STYLEREF 1 \s", "3") + t("-") + fld(r"SEQ Table \* ARABIC \s 1", "2") + t(". Hours")
G1, G2 = "A1111111-1111-1111-1111-111111111111", "A2222222-2222-2222-2222-222222222222"


def source(fn, caption=FIELDS, foot="Page"):
    put(os.path.join(pdir, fn), [table_part("Labor table", "Tables", "tbls", G1, caption), part("Page footer", "Footers", "ftrs", foot, G2)], CAP)


def made(fn, names=("Labor table", "Page footer"), folder="t"):
    std = PRL.for_effort(tempfile.mkdtemp())
    std["_parts_dir"] = pdir
    std["quick_parts"] = {"entries": [{"name": names[0], "entry": "Labor table", "entry_category": "Tables", "category": "Tables", "gallery": "tbls", "source": fn, "part": "fam1"},
                                      {"name": names[1], "entry": "Page footer", "entry_category": "Footers", "category": "Footers", "gallery": "ftrs", "source": fn, "part": "fam2"}]}
    return PT.make(std, os.path.join(tmp, folder)).copy


def marks(path):
    pkg = Package(path)
    return {e["name"]: (e["el"].find("w:docPartBody", NS), PM.read(etree.tostring(e["el"]))) for e in G.entries(pkg)}


source("a.docx")
one = marks(made("a.docx"))
tb, tm = one["Labor table"]; fb, fm = one["Page footer"]
check("each Quick Part of a made template carries one mark", len(tm) == 1 and len(fm) == 1, (tm, fm))
check("the mark starts with the part's own number", tm[0][0] == PM.short("fam1") and fm[0][0] == PM.short("fam2"))
cell = tb.find(".//w:tc", NS)
check("a table's stands in its first cell", cell.find(".//w:bookmarkStart", NS) is not None and tb.find("w:bookmarkStart", NS) is None)
check("a footer's goes round all of it", fb[0].tag == f"{{{W}}}bookmarkStart" and fb.find("w:bookmarkEnd", NS) is not None and
      not fb.find("w:bookmarkEnd", NS).getnext() is not None)
check("Word's rules for a bookmark name are kept", all(re.fullmatch(r"_\w{1,39}", b.get(f"{{{W}}}name")) for x in (tb, fb) for b in x.iter(f"{{{W}}}bookmarkStart")))
two = marks(made("a.docx", ("Kestrel Hours Table", "Page footer"), "t2"))
check("a rename leaves the mark as it was", two["Kestrel Hours Table"][1] == tm)
source("b.docx", caption=FIELDS.replace("Hours", "Rates"))
three = marks(made("b.docx", folder="t3"))
check("a changed part has the same number and another look", three["Labor table"][1][0][0] == tm[0][0] and three["Labor table"][1][0][1] != tm[0][1])
check("... and one that did not change keeps its look", three["Page footer"][1] == fm)
d = QP.as_design(os.path.join(pdir, "a.docx"), "Page footer", "footer", "fam2")
check("a footer made from a Quick Part carries the same mark", PM.read(d["footer"].encode()) == fm, PM.read(d["footer"].encode()))
again = etree.fromstring(etree.tostring(fb))
PM.stamp(again, "fam2", "12345678")
check("a new mark takes the old one's place", PM.read(etree.tostring(again)) == [(PM.short("fam2"), "12345678")])

# one name once in a document
doc = os.path.join(tmp, "twice.docx")
bm = lambda n, i: f'<w:bookmarkStart w:id="{i}" w:name="{n}"/><w:bookmarkEnd w:id="{i}"/>'
nm = PM.name("fam1", "0a0a0a0a")
with zipfile.ZipFile(doc, "w") as z:
    z.writestr("word/document.xml", f'<w:document xmlns:w="{W}"><w:body><w:p>{bm(nm, 1)}{bm("_Toc1", 2)}{bm(nm, 3)}</w:p></w:body></w:document>')
    z.writestr("word/header1.xml", f'<w:hdr xmlns:w="{W}"><w:p>{bm(nm, 1)}</w:p></w:hdr>')
check("the second and third of one name get their own", PM.tidy(doc) == 2)
with zipfile.ZipFile(doc) as z:
    all_ = z.read("word/document.xml") + z.read("word/header1.xml")
found = re.findall(rb'w:name="([^"]+)"', all_)
check("... each still says which part it is", found == [nm.encode(), b"_Toc1", nm.encode() + b"_2", nm.encode() + b"_3"] and PM.read(all_) == [(PM.short("fam1"), "0a0a0a0a")] * 3, found)
check("... and a second look changes nothing", PM.tidy(doc) == 0)
print(f"{sum(checks)}/{len(checks)} passed"); sys.exit(0 if all(checks) else 1)
