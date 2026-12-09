"""4.168.2 (FT1; Nicholas 2026-12-09 12:38 MT: "I want to add that first use only matters in the text of the doc. It
does not include any images or graphics."). First use is judged in the running text only: a term that appears in a
picture, a drawing or a text box before the text spells it out is not a first use, in the first-use report, in the
drafts' first-use review that writes the macros' fixes, or as a place set by hand. Found: a text box before the first
heading of a Word file was read as text (its place is written "(text box, para N)"). Fictional content (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = os.path.join(tempfile.mkdtemp(), "Stationkeeper Data")
import app_gui as A
import acrfix, firstuse
from docx import Document
from docx.oxml import parse_xml

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


k = A.loc_kind
check("a text box under a heading is a figure", k("K.docx (section '2. X', text box, para 5-5)") == "figure")
check("a text box before the first heading is a figure too", k("K.docx (text box, para 2-2)") == "figure", k("K.docx (text box, para 2-2)"))
check("a picture read by the reader is a figure", k("K.pdf p.2 (Image)") == "figure" and k("K.docx (section '2. X', image 3)") == "figure")
check("running text is text", k("K.docx (para 3-4)") == "text" and k("K.docx (section '2. X', para 5-5)") == "text")

BOX = ('<w:r xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
       'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
       'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
       'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
       'xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" '
       'xmlns:v="urn:schemas-microsoft-com:vml">'
       '<mc:AlternateContent><mc:Choice Requires="wps"><w:drawing><wp:inline><wp:extent cx="914400" cy="914400"/>'
       '<wp:docPr id="7" name="Box 7" descr="The KGS mast"/><a:graphic><a:graphicData uri="http://schemas.microsoft.com/office/word/2010/wordprocessingShape">'
       '<wps:wsp><wps:spPr/><wps:txbx><w:txbxContent><w:p><w:r><w:t>KGS antenna</w:t></w:r></w:p></w:txbxContent></wps:txbx><wps:bodyPr/></wps:wsp>'
       '</a:graphicData></a:graphic></wp:inline></w:drawing></mc:Choice>'
       '<mc:Fallback><w:pict><v:textbox><w:txbxContent><w:p><w:r><w:t>KGS antenna</w:t></w:r></w:p></w:txbxContent></v:textbox></w:pict></mc:Fallback>'
       '</mc:AlternateContent></w:r>')
doc = os.path.join(tempfile.mkdtemp(), "Kestrel_firstuse.docx")
d = Document()
para = d.add_paragraph("The diagram shows the site. ")
para._p.append(parse_xml(BOX))
d.add_paragraph("The Kestrel Ground Station (KGS) is staffed all week.")
d.add_paragraph("The KGS reports daily.")
d.save(doc)
os.makedirs(A.DATA_DIR, exist_ok=True)
chunks = A.typed_chunks(doc)
BOXLOC = "Kestrel_firstuse.docx (text box, para 2-2)"
check("the draft's text box is read as its own passage", BOXLOC in [c[0] for c in chunks], [c[0] for c in chunks])
res = {}
A.match_chunks(res, chunks, A.build_matcher())
fu = (res.get("KGS") or {}).get("first_use", {}).get("Kestrel_firstuse.docx") or {}
check("the report's first use is where the text spells it out, not the text box before it",
      fu.get("loc") == "Kestrel_firstuse.docx (para 3-4)" and fu.get("defined") is True, fu)
check("... the text box is kept as where it is in a figure", ((res.get("KGS") or {}).get("first_fig") or {}).get("Kestrel_firstuse.docx", {}).get("loc") == BOXLOC,
      (res.get("KGS") or {}).get("first_fig"))
res = {}
A.match_chunks(res, [("Kestrel.pdf p.1 (Image)", "KGS mast"), ("Kestrel.pdf (p.2)", "The Kestrel Ground Station (KGS) is staffed.")], A.build_matcher())
fu = (res.get("KGS") or {}).get("first_use", {}).get("Kestrel.pdf") or {}
check("a picture's words before the text: the first use is still the text's", fu.get("loc") == "Kestrel.pdf (p.2)" and fu.get("defined") is True, fu)

r = acrfix.check(doc, [("KGS", "Kestrel Ground Station")])
check("the drafts' first-use review (the macros' fixes) finds nothing to fix: the text spells it out at its first use",
      r["findings"] == [] and r["first_at"]["KGS"]["para"] == 4, r)
check("... and its count of uses is the text's two, not the text box's", r["use"] == {"KGS": 2}, r["use"])

res = {}
A.match_chunks(res, chunks, A.build_matcher())
before = dict(res["KGS"]["first_use"]["Kestrel_firstuse.docx"])
n = firstuse.apply(res, {"KGS": {"Kestrel_firstuse.docx": BOXLOC}}, lambda f: doc)
check("a text box or picture set by hand as the first use is not taken", n == 0 and res["KGS"]["first_use"]["Kestrel_firstuse.docx"] == before,
      (n, res["KGS"]["first_use"]))
n = firstuse.apply(res, {"KGS": {"Kestrel_firstuse.docx": "Kestrel_firstuse.docx (para 3-4)"}}, lambda f: doc)
check("a place in the text set by hand still is", n == 1 and res["KGS"]["first_use"]["Kestrel_firstuse.docx"].get("chosen") is True, res["KGS"]["first_use"])
n = sum(checks)
print(f"FIRSTUSETEXT 41682 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
