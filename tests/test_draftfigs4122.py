"""4.122.0 (AC2 of claude/stationkeeper-acronyms-direction.md): the figures inside a draft read in the same check as its
text. A text box (and Word's second copy of it for older readers) is a figure's words, never running text, so it is
neither a use nor a first use in the text; it is read exactly and named by its caption with its Graphic ID ("SK G012"
in its alt text). An embedded PowerPoint file's words are read exactly, named by its caption. A figure whose words
cannot be read is said (Could not read). Fictional content (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import io, os, sys, zipfile, re
import docxw
from pptx import Presentation
from pptx.util import Inches

def make(path):
    d = docxw.Doc(); d.heading("Volume I Technical", 1)
    d.rich([("The KPO reviews each design.", None)])
    d.rich([("BOXHERE", None)])
    d.rich([("Figure 1-2 Ground segment", None)])
    d.rich([("OLEHERE", None)])
    d.rich([("Figure 1-3 Data flow", None)])
    d.save(path)
    pr = Presentation(); sl = pr.slides.add_slide(pr.slide_layouts[5]); sl.shapes.title.text = "The KDL carries telemetry"
    b = io.BytesIO(); pr.save(b)
    zin = zipfile.ZipFile(path); files = {n: zin.read(n) for n in zin.namelist()}; zin.close()
    doc = files["word/document.xml"].decode()
    W = 'xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
    box = ('<w:r><mc:AlternateContent %s><mc:Choice Requires="wps"><w:drawing><wp:anchor><wp:docPr id="7" name="Text Box 7" descr="SK G012"/>'
           '<a:graphic><a:graphicData><wps:wsp><wps:txbx><w:txbxContent><w:p><w:r><w:t>The KGS links each KPO site</w:t></w:r></w:p></w:txbxContent></wps:txbx></wps:wsp></a:graphicData></a:graphic></wp:anchor></w:drawing></mc:Choice>'
           '<mc:Fallback><w:pict><v:shape><v:textbox><w:txbxContent><w:p><w:r><w:t>The KGS links each KPO site</w:t></w:r></w:p></w:txbxContent></v:textbox></v:shape></w:pict></mc:Fallback></mc:AlternateContent></w:r>') % W
    ole = ('<w:r><w:object %s><v:shape id="s1"><v:imagedata r:id="rIdPrev"/></v:shape><o:OLEObject Type="Embed" ProgID="PowerPoint.Show.12" ShapeID="s1" r:id="rIdOle"/></w:object></w:r>') % W
    doc = re.sub(r"<w:r>(?:(?!<w:r>).)*?BOXHERE.*?</w:r>", box, doc, count=1, flags=re.S)
    doc = re.sub(r"<w:r>(?:(?!<w:r>).)*?OLEHERE.*?</w:r>", ole, doc, count=1, flags=re.S)
    files["word/document.xml"] = doc.encode()
    rels = files["word/_rels/document.xml.rels"].decode()
    rels = rels.replace("</Relationships>", '<Relationship Id="rIdOle" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/package" Target="embeddings/Slides1.pptx"/></Relationships>')
    files["word/_rels/document.xml.rels"] = rels.encode()
    files["word/embeddings/Slides1.pptx"] = b.getvalue()
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n, data in files.items():
            z.writestr(n, data)
    return path


checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


import draftfigs as FG, acrfix as F
tmp = tempfile.mkdtemp()
p = make(os.path.join(tmp, "Tech.docx"))
figs = FG.read(p)
labels = {f["label"]: f for f in figs}
check("a text box is read exactly, named by its caption with its Graphic ID", labels.get("Figure 1-2 (G012)", {}).get("how") == "exact"
      and "KGS" in labels["Figure 1-2 (G012)"]["text"], figs)
check("... read once, not again from Word's copy for older readers", sum(1 for f in figs if "KGS" in f["text"]) == 1, figs)
check("an embedded PowerPoint file's words are read exactly, named by its caption", labels.get("Figure 1-3", {}).get("text") == "The KDL carries telemetry", figs)
got = FG.terms(figs, {"KPO", "KGS", "KDL"})
check("each figure's terms, with the figures they are in", got["where"] == {"KGS": ["Figure 1-2 (G012)"], "KPO": ["Figure 1-2 (G012)"],
      "KDL": ["Figure 1-3"]} and got["unread"] == [], got)
rep = F.check(p, [("KPO", "Kestrel Program Office"), ("KGS", "Kestrel Ground Segment"), ("KDL", "")])
check("the running text leaves the text box out: KPO once, KGS not at all", rep["use"] == {"KPO": 1}, rep["use"])
rep = FG.add_to(rep, p, {"KPO", "KGS", "KDL"})
check("KGS and KDL are used only in a figure", rep["only_in_figure"] == ["KDL", "KGS"], rep.get("only_in_figure"))
check("the text box's KGS is not a first use in the text", not any(f["term"] == "KGS" for f in rep["findings"]), rep["findings"])
# an embedded object with no stored words and no picture Word can show: Could not read
import zipfile
q = os.path.join(tmp, "Broken.docx")
with zipfile.ZipFile(p) as zin, zipfile.ZipFile(q, "w") as zout:
    for n in zin.namelist():
        if n != "word/embeddings/Slides1.pptx":
            zout.writestr(n, zin.read(n))
figs = FG.read(q)
check("an embedded object that cannot be read is said, by its caption", [f["label"] for f in figs if f["how"] == "unread"] == ["Figure 1-3"], figs)
check("... and counted as not read", FG.terms(figs, {"KPO"})["unread"] == ["Figure 1-3"])
n = sum(checks)
print(f"DRAFT FIGURES 4122 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
