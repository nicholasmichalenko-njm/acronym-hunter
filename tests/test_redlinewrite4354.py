"""4.354.0 (RL-A): the two Word exports of a redline. With tracked changes: real insertions, deletions and comments under
each maker's name. In red text: removed words red and struck, added words red, no names, comments or tracked changes.
Each is read back from its file and checked: ours undone gives the customer's words, ours taken gives the page's."""
import os, re, sys, tempfile, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests"))
import redlinecheck as CK
import redlinedoc as RD
import redlineexcept as EX
import redlinemarks as RM
import redlinewrite as RW
from prodengine.engine.ordered import check_order
from _redlinekit import OFF, W_NS, docx, p, r, ins, dele

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


d = tempfile.mkdtemp()
fld = lambda c, t: (f'<w:r><w:fldChar w:fldCharType="{c}"/></w:r>' if c != "x" else f'<w:r><w:instrText> {t} </w:instrText></w:r>')   # noqa: E731
FIELD = fld("begin", "") + fld("x", "REF a") + fld("separate", "") + r("Section 3.2") + fld("end", "")
LINK = '<w:hyperlink r:id="rId1"><w:r><w:rPr><w:rStyle w:val="Hyperlink"/></w:rPr><w:t>the site</w:t></w:r></w:hyperlink>'
CORE = ('<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/">'
        '<dc:title>SOW</dc:title><dc:creator>Morgan Reyes</dc:creator><cp:lastModifiedBy>Avery Cole</cp:lastModifiedBy></cp:coreProperties>')
BODY = (p("H.4 Deliverables", style="Heading1") +
        p("Deliver the report within ", r("five (5)", "<w:b/>"), r(" calendar", "<w:b/><w:u w:val=\"single\"/>"), " days of month end.") +
        p("Keep all source code in the Government repository.", r("1", '<w:vertAlign w:val="superscript"/>'), '<w:r><w:footnoteReference w:id="2"/></w:r>') +
        p("See ", FIELD, " and visit ", LINK, " daily.") +
        '<w:tbl><w:tr><w:tc>' + p("Operators") + '</w:tc><w:tc>' + p("two (2)") + '</w:tc></w:tr></w:tbl>' +
        p("Before ", '<w:r><w:drawing/></w:r>', " after") + p(""))
SRC = docx(os.path.join(d, "sow.docx"), BODY, core=CORE)
D = RD.Doc(SRC)
T = [b["text"] for b in D.blocks]


def mark(kind, para, words, new="", note="", who="Avery Cole", at=None):
    s = T[para].index(words) if at is None else at
    return {"id": f"{kind}{para}{s}", "kind": kind, "para": para, "s": s, "e": s + len(words), "words": words, "new": new, "note": note,
            "author": who, "date": "2026-12-26T23:10:00Z", "group": ""}


M = [mark("Replace", 1, "five (5) calendar", "ten (10) business"), mark("Strike", 1, " of month end"),
     mark("Strike", 2, "all "), mark("Insert", 2, "", ", Monday through Friday,", at=T[2].index("Government") - 5),
     mark("Comment", 2, "Government repository", note="Which repository?", who="Rowan Hale"),
     mark("Strike", 3, "Section 3.2"), mark("Insert", 3, "", " twice", at=T[3].index("the site") + 8),
     mark("Replace", 5, "two (2)", "one (1)"), mark("Comment", 6, RD.OBJ, note="Show the ground site."),
     mark("Insert", 7, "", "A new line.", at=0)]
WANT = list(T)
WANT[1] = "Deliver the report within ten (10) business days."
WANT[2] = "Keep source code in, Monday through Friday, the Government repository.1".replace("in, Monday through Friday, the", "in, Monday through Friday, the")
WANT[3] = "See  and visit the site twice daily."
WANT[5] = "one (1)"; WANT[7] = "A new line."
M[3]["s"] = M[3]["e"] = T[2].index(" the Government")

check("the page's words with every redline taken", RW.taken(T, M) == WANT, RW.taken(T, M))
out = os.path.join(d, "t.docx")
res = RW.tracked(SRC, M, out)
check("tracked: every redline made, none off its place, no difference", (res["made"], res["comments"], res["not_placed"], res["differences"]) == (8, 2, [], []), res)
back = RM.read_back(out)
strip = lambda x: x.replace(RD.OBJ, "")   # noqa: E731
check("Word's own reading: undone it is the customer's, taken it is the page's", [strip(x) for x in T] == back["rejected"] and [strip(x) for x in WANT] == back["accepted"], back)
check("each under its maker's name, and the comment too", {a for a, _t in back["deleted"] + back["inserted"]} == {"Avery Cole"} and
      [(c["author"], c["text"], c["range"]) for c in back["comments"]] == [("Rowan Hale", "Which repository?", "Government repository"), ("Avery Cole", "Show the ground site.", "")], back["comments"])
check("the exceptions table reads them", [(x["Kind"], x["Original text"], x["Our text"]) for x in EX.rows(out)][:3] ==
      [("Replaced", "five (5) calendar", "ten (10) business"), ("Deleted", " of month end", ""), ("Deleted", "all ", "")], EX.rows(out)[:3])
xml = zipfile.ZipFile(out).read("word/document.xml").decode()
root = RD.etree.fromstring(xml.encode())
check("its parts are in the order Word asks for", not check_order(root), check_order(root))
check("a struck cross-reference goes with its field, not only its words", "delInstrText" in xml and re.search(r'<w:del [^>]*><w:r><w:fldChar w:fldCharType="begin"', xml), xml)
inserted = {"".join(t.text for t in i.iter(RD.W + "t")): i for i in root.iter(RD.W + "ins")}
check("words added after a link are not part of the link", next(inserted[" twice"].iterancestors(RD.W + "hyperlink"), None) is None and
      "Hyperlink" not in RD.etree.tostring(inserted[" twice"]).decode())
check("a footnote's mark is never struck", not any(True for x in root.iter(RD.W + "del") for _f in x.iter(RD.W + "footnoteReference")))
check("read again as a document, it has the same redlines", [(m["kind"], m["words"], m["new"]) for m in RD.Doc(out).found] == [(m["kind"], m["words"], m["new"]) for m in M], RD.Doc(out).found)

pl = os.path.join(d, "p.docx")
res = RW.plain(SRC, M, pl)
check("plain: every redline made, the comments left out and counted, no difference", (res["made"], res["left_out"], res["not_placed"], res["differences"], res["left"]) == (8, 2, [], [], []), res)
z = zipfile.ZipFile(pl)
allxml = " ".join(z.read(n).decode("utf-8", "replace") for n in z.namelist() if n.endswith((".xml", ".rels")))
check("no tracked change, comment or name in any part of it", not re.search(r"<w:(ins|del|comment\w*)[ >]|delText|delInstr|comments\.xml", allxml) and
      not any(n in allxml for n in ("Avery", "Rowan", "Morgan")), re.findall(r"<w:(?:ins|del|comment\w*)[ >]|Avery|Morgan", allxml))
check("its title stays", "<dc:title>SOW</dc:title>" in allxml)
root = RD.etree.fromstring(z.read("word/document.xml"))
check("in Word's order too", not check_order(root), check_order(root))
look = {}
for run in root.iter(RD.W + "r"):
    t = "".join(x.text or "" for x in run.iter(RD.W + "t"))
    rp = run.find(RD.W + "rPr")
    has = lambda k: rp is not None and rp.find(RD.W + k) is not None and rp.find(RD.W + k).get(RD.W + "val") not in ("0", "none")   # noqa: B023,E731
    if t:
        look[t] = (rp.find(RD.W + "color").get(RD.W + "val") if has("color") else "", has("strike"), has("u"), has("b"))
check("removed words are red and struck, their own format kept", look["five (5)"] == ("FF0000", True, False, True) and look[" calendar"] == ("FF0000", True, True, True), look)
check("added words are red, not struck and not underlined, a space before them", look[" ten (10) business"] == ("FF0000", False, False, True), look)
check("other words are as they were", look["Deliver the report within "] == ("", False, False, False), look)
check("the customer's file is not changed", [b["text"] for b in RD.Doc(SRC).blocks] == T and not RD.Doc(SRC).own_red())

# the customer's own red words
OWN = docx(os.path.join(d, "own.docx"), p("Keep ", r("this warning", '<w:color w:val="FF0000"/>'), " and ", r("not this", '<w:strike/><w:color w:val="FF0000"/>'), " here."))
T = [b["text"] for b in RD.Doc(OWN).blocks]
res = RW.plain(OWN, [mark("Replace", 0, "warning", "notice")], os.path.join(d, "own2.docx"))
check("the customer's own red and struck words are not taken for ours", res["differences"] == [], res)
res = RW.plain(OWN, [mark("Replace", 0, "warning", "notice")], os.path.join(d, "own3.docx"), color="0000FF")
check("another color for ours", res["differences"] == [] and b'w:val="0000FF"' in zipfile.ZipFile(os.path.join(d, "own3.docx")).read("word/document.xml"), res)

# a redline whose words are not there
bad = dict(mark("Strike", 0, "Keep"), words="Hold")
res = RW.tracked(OWN, [bad, mark("Strike", 0, " here")], os.path.join(d, "bad.docx"))
check("one whose words are not at its place is not made, and is listed", res["made"] == 1 and [m["words"] for m in res["not_placed"]] == ["Hold"] and not res["differences"], res)
# a difference is found, not hidden
with zipfile.ZipFile(pl) as z:
    data = {n: z.read(n) for n in z.namelist()}
data["word/document.xml"] = data["word/document.xml"].replace(b"Operators", b"Operator")
with zipfile.ZipFile(pl, "w") as z:
    for n, b in data.items():
        z.writestr(n, b)
diff = RW.check(SRC, M, pl, "FF0000")
check("a word changed in the copy is listed with its place", [(x["place"], x["was"], x["now"]) for x in diff] == [("H.4 Deliverables, table 1, row 1, column 1", "Operators", "Operator")], diff)

# a file that already has redlines: they are ours to write again, once
B = docx(os.path.join(d, "b.docx"), p("Deliver in ", dele("five"), ins(r("ten"), n=3), " days."))
D = RD.Doc(B)
res = RW.tracked(B, D.found, os.path.join(d, "b2.docx"))
back = RM.read_back(os.path.join(d, "b2.docx"))
check("redlines the file came with are written once", (back["rejected"], back["accepted"], len(back["deleted"])) == (["Deliver in five days."], ["Deliver in ten days."], 1), back)
# side by side redlines at one place, and one that ends where another starts
S = docx(os.path.join(d, "s.docx"), p("one two three four"))
T = ["one two three four"]
MS = [mark("Strike", 0, "one "), mark("Replace", 0, "two", "2"), mark("Insert", 0, "", " extra", at=7), mark("Comment", 0, "one two three", note="all of it"),
      mark("Strike", 0, " three four")]
for fn in (RW.tracked, RW.plain):
    res = fn(S, MS, os.path.join(d, "s2.docx"))
    check(f"redlines side by side hold ({fn.__name__})", res["differences"] == [] and res["made"] == 4, res)

ok = all(checks)
print(f"REDLINEWRITE4354 {'OK' if ok else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if ok else 1)
