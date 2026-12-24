"""4.344.0: faults a review of the Quick Parts files found. A failed link leaves no half file; a style the file does not
hold is not a caption; words in a table inside a dark cell stay white; the picture's limit holds; "Table of contents" is
not a caption. Fictional content."""
import os, re, shutil, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ.setdefault("AH_TEST", "1")
from lxml import etree
import partfields as PF, partpicture as PP, prodtemplate as PT, tabledesign as TD, templatelink as TL
from _qpfixture import W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  [{info}]"))


def el(xml):
    return etree.fromstring(f'<w:root xmlns:w="{W}">{xml}</w:root>')


# a link that stops part-way
d = tempfile.mkdtemp()
doc, tpl = os.path.join(d, "Kestrel.docx"), os.path.join(d, "Kestrel.dotx")
with zipfile.ZipFile(doc, "w") as z:
    z.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
    z.writestr("word/settings.xml", f'<w:settings xmlns:w="{W}"/>')
    z.writestr("word/document.xml", f'<w:document xmlns:w="{W}"><w:body/></w:document>')
shutil.copyfile(doc, tpl)
keep, real = open(doc, "rb").read(), PT.with_properties


def stop(*_a, **_k):
    raise OSError("the disk is full")


PT.with_properties = stop
try:
    TL.link(doc, tpl); said = False
except OSError:
    said = True
PT.with_properties = real
check("a link that fails says so, leaves the document as it was and no half file", said and open(doc, "rb").read() == keep
      and sorted(os.listdir(d)) == ["Kestrel.docx", "Kestrel.dotx"], os.listdir(d))

# the same for the other three that write a Word file: the last step refused, as when the file is open in Word
import partedit as PE, partmark as PM, partvariant as PV
twice = "".join(f'<w:bookmarkStart w:id="{n}" w:name="_SKP_0a1b2c3d_0a1b2c3d"/><w:bookmarkEnd w:id="{n}"/>' for n in (1, 2))
with zipfile.ZipFile(doc, "w") as z:
    z.writestr("word/document.xml", f'<w:document xmlns:w="{W}"><w:body><w:p>{twice}</w:p></w:body></w:document>')
move, os.replace = os.replace, stop
left = []
try:
    for nm, do in (("partmark", lambda: PM.tidy(doc)), ("partedit", lambda: PE._write(os.path.join(d, "a.docx"), {}, {})),
                   ("partvariant", lambda: PV._write([], {}, os.path.join(d, "b.docx")))):
        try:
            do(); left.append(nm + " did not say so")
        except OSError:
            left += [nm + ": " + f for f in os.listdir(d) if f.endswith(".part")]
finally:
    os.replace = move
check("... nor do the others that write a Word file", not left, left)
check("... and the bookmarks are told apart when it can be written", PM.tidy(doc) == 1 and not [f for f in os.listdir(d) if f.endswith(".part")])

# which paragraphs are captions by their style
p = el('<w:p><w:pPr><w:pStyle w:val="Gone1"/></w:pPr></w:p>')[0]
c = el('<w:p><w:pPr><w:pStyle w:val="Cap7"/></w:pPr></w:p>')[0]
styles = PF._caption_styles([{"label": "Table", "style": ""}, {"label": "Figure"}, {"label": "Exhibit", "style": "Kestrel Caption"}])
check("a style the file does not hold is not a caption", not PF._in_caption(p, {"Cap7": "Caption"}, styles), styles)
check("... Word's caption style and a rule's own style are", PF._in_caption(c, {"Cap7": "Caption"}, styles) and PF._in_caption(c, {"Cap7": "Kestrel Caption"}, styles))

# the picture
one = '<w:tbl><w:tr><w:tc>%s<w:p><w:r><w:t>words</w:t></w:r></w:p></w:tc></w:tr></w:tbl>'
dark = '<w:tbl><w:tr><w:tc><w:tcPr><w:shd w:val="clear" w:fill="1F3864"/></w:tcPr>%s</w:tc></w:tr></w:tbl>'


def color(xml):
    inner = PP._blocks(el(xml), PP._Styles(None))[0]["rows"][0][0]["blocks"][0]["rows"][0][0]["blocks"][0]
    return inner["runs"][0][1].get("color")


check("words in a table inside a dark cell are white", color(dark % (one % "")) == "FFFFFF", color(dark % (one % "")))
check("... on a light cell of that table they are not", color(dark % (one % '<w:tcPr><w:shd w:val="clear" w:fill="F2F2F2"/></w:tcPr>')) != "FFFFFF")
many = "<w:p/>" * (PP.MOST - 1) + "<w:sdt><w:sdtContent>" + "<w:p/>" * PP.MOST + "</w:sdtContent></w:sdt>"
check("the picture's limit holds after a fill-in box too", len(PP._blocks(el(many), PP._Styles(None))) == PP.MOST)

# a caption typed in the first row
yes = ("Table 1. Labor by site", "TABLE 3-2", "Figure A-1", "Table A1. Sites", "Exhibit IV", "Table\u00a02-1", "table 4")
no = ("Table of contents", "Table of Contents", "TABLE OF CONTENTS", "Table Notes", "Figures", "Exhibit list", "Table a is new")
check("a typed caption is known by its number or letter", all(TD.CAPTION.match(x) for x in yes), [x for x in yes if not TD.CAPTION.match(x)])
check("... words that only start with Table or Exhibit are not one", not any(TD.CAPTION.match(x) for x in no), [x for x in no if TD.CAPTION.match(x)])

shutil.rmtree(d)
print(f"{sum(checks)}/{len(checks)} passed"); sys.exit(0 if all(checks) else 1)
