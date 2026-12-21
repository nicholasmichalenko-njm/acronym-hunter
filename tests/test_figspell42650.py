"""GS1 (4.265.0, open item 211): the graphics spelling check on fictional Kestrel figures. A planted typo in a picture the
reader was sure of is a finding with a suggestion and a box; a word the reader was not sure of goes to Check by eye; a
planted misread on the reader's fixes list is not found; a word stored exactly in a text box (a figure's own words) is
always sure; capitals-only words of two to five letters and known words (word list, Style Sheet, acronym list) are left;
the finding sits on the figure's caption; the edited copy writes it as a comment alone on the caption ("Spelling in the
graphic: Telemtry > Telemetry"), nothing tracked; the rule is on Rules with its sure level. The picture reader is a
stand-in (fixed readings per picture), so no OCR engine is needed. Fictional content only (Kestrel)."""
import hashlib, io, os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "data")
os.environ["AH_TEST"] = "1"
import app_gui as A, picpool as PP
import figspell as FS
import techedit as T
import techeditdocx as TD
from PIL import Image, ImageDraw
from docx import Document
from docx.shared import Inches
from lxml import etree

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


# ---- the stand-in reader: each picture's readings by its bytes (box, text, confidence, how)
READ = {}


def fake_detail(data):
    r = READ.get(hashlib.sha1(data).hexdigest(), [])
    return "\n".join(t for _b, t, _c, _h in r), r


A._ocr_detail = fake_detail
A._ocr_raw = lambda b: fake_detail(b)[0]
A.ocr_signature = lambda: "reader-gs1"


def picture(n, readings):
    im = Image.new("RGB", (400, 120 + n), "white"); ImageDraw.Draw(im).text((10, 10), f"Kestrel figure {n}", fill="black")
    b = io.BytesIO(); im.save(b, "PNG")
    READ[hashlib.sha1(b.getvalue()).hexdigest()] = readings
    return b.getvalue()


P1 = picture(1, [((20, 30, 220, 50), "Telemtry Downlink", 0.95, "read"), ((20, 60, 200, 80), "KGS Ground Station", 0.93, "read")])
P2 = picture(2, [((20, 30, 260, 50), "Ranging Beacom Array", 0.94, "read")])        # a misread on the fixes list
P3 = picture(3, [((20, 30, 260, 50), "Grond Radiator Panel", 0.41, "read")])        # the reader was not sure

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
doc = os.path.join(tmp, "Kestrel Volume 2 draft.docx")
d = Document()
d.add_heading("2.1 Kestrel Ground Segment", 2)
d.add_paragraph("The Kestrel Ground Segment (KGS) carries telemetry to the operations center.")
for k, data in enumerate((P1, P2, P3), 1):
    d.add_picture(io.BytesIO(data), width=Inches(3))
    d.add_paragraph(f"Figure 2-{k}. Kestrel ground view {k}")
p = d.add_paragraph("")                                       # a text box: words stored in the file exactly
box = etree.fromstring(
    f'<w:r xmlns:w="{W}" xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape">'
    f'<w:pict><w:txbxContent><w:p><w:r><w:t>Pwoer Budget for SATCOM Links</w:t></w:r></w:p></w:txbxContent></w:pict></w:r>')
p._p.append(box)
d.add_paragraph("Figure 2-4. Kestrel power view")
d.save(doc)

A._OCR_CACHE.clear(); PP.reset()
figs = FS.figures(doc)
labels = [f["label"] for f in figs]
check("every figure is read: three pictures and a text box", len(figs) == 4, labels)
check("pictures keep their bytes for the cut-out", all(f.get("data") for f in figs if f["how"] == "picture"))
paras, _left = T.read(doc)
cap = {p["text"]: p["i"] for p in paras}
f1 = next(f for f in figs if f["label"].startswith("Figure 2-1"))
check("a figure's place is its caption's paragraph", f1["para"] == cap["Figure 2-1. Kestrel ground view 1"], (f1["para"], cap))

finds = FS.check(figs, known={"KGS"}, sure=0.80, fixes={"Beacom": "Beacon"})
by = {f["word"]: f for f in finds}
check("the planted typo is found", "Telemtry" in by, sorted(by))
check("... sure, with a suggestion one letter away", by.get("Telemtry", {}).get("sure") and by["Telemtry"]["suggest"] == "Telemetry",
      by.get("Telemtry"))
b = (by.get("Telemtry") or {}).get("boxes") or [[0, 0, 0, 0]]
check("... boxed inside its line, on its own letters", 20 <= b[0][0] < 120 and b[0][2] <= 130 and b[0][1] == 30, b)
check("the misread on the reader's fixes list is not found", "Beacom" not in by and "Beacon" not in by, sorted(by))
check("a word the reader was not sure of is kept, in Check by eye", "Grond" in by and not by["Grond"]["sure"], by.get("Grond"))
check("a word stored exactly is always sure", "Pwoer" in by and by["Pwoer"]["sure"] and by["Pwoer"]["how"] == "exact")
check("capitals-only words of two to five letters are left to the acronym tools", "SATCOM" not in by and "KGS" not in by)
check("known words are left (word list)", not any(w in by for w in ("Downlink", "Ground", "Station", "Radiator", "Panel", "Budget")),
      sorted(by))
check("a word known from the Style Sheet is left", "Grond" not in {f["word"] for f in FS.check(figs, known={"grond"}, fixes={})})
check("one find per figure and word", len(finds) == len({(f["figure"], f["word"]) for f in finds}))

# ---- the sure level on Rules
import ruleset as RS
check("the sure level reads from Rules", FS.sure_level({"fig_sure": "90%"}) == 0.9 and FS.sure_level({}) == FS.SURE)
check("the rule is a starter rule (Mechanics, Check)", T.RULE["fig_spelling"]["group"] == "Mechanics" and T.RULE["fig_spelling"]["level"] == T.CHECK)
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
rows = {r["id"]: r for r in RS.writing(cfg)}
check("Rules shows the rule as a switch and the sure level as a value", rows["fig_spelling"]["kind"] == RS.SWITCH and
      rows["fig_sure"]["kind"] == RS.CHOICE and rows["fig_sure"]["value"] == "80%", rows.get("fig_sure"))
check("Copy Review reads the sure level from Rules", RS.writing_values(cfg).get("fig_sure") == "80%")
check("the rule runs at Full copy review and not at Last look", T.rule_on("fig_spelling", "full") and not T.rule_on("fig_spelling", "last"))
check("... and not when it is off", not T.rule_on("fig_spelling", "full", {"off": ["fig_spelling"]}))

# ---- Copy Review findings and the edited copy
fs = FS.findings(finds)
f_typo = next(f for f in fs if f["hit"] == "Telemtry")
check("a finding names its figure and its suggestion", f_typo["section"].startswith("Figure 2-1") and f_typo["fix"] == "Telemetry")
check("Check by eye is its own group", next(f for f in fs if f["hit"] == "Grond")["group"] == FS.BY_EYE)
check("the cut-out boxes the word", FS.cutout(f_typo["data"], f_typo["boxes"])[:8] == b"\x89PNG\r\n\x1a\n")
check("a figure with no picture has no cut-out", FS.cutout(None, f_typo["boxes"]) == b"")
out = os.path.join(tmp, "edited.docx")
got = TD.write(doc, [f_typo, next(f for f in fs if f["hit"] == "Pwoer")], out)
check("the edited copy writes comments alone, nothing tracked", got["comments"] == 2 and got["changes"] == 0, got)
with zipfile.ZipFile(out) as z:
    com = z.read("word/comments.xml").decode("utf-8")
    body = etree.fromstring(z.read("word/document.xml"))
check("... saying the word and the fix", "Spelling in the graphic: Telemtry &gt; Telemetry. Fix it in the graphic's source file." in com, com[:300])
ps = list(body.iter(f"{{{W}}}p"))
cap_p = ps[cap["Figure 2-1. Kestrel ground view 1"]]
check("... on the figure's caption", cap_p.find(f".//{{{W}}}commentRangeStart") is not None)
check("the draft is unchanged", "comments.xml" not in " ".join(zipfile.ZipFile(doc).namelist()))

# ---- one graphic file (the Graphics tab's Check)
png = os.path.join(tmp, "Kestrel uplink.png")
with open(png, "wb") as fh:
    fh.write(P1)
one = FS.one_file(png)
check("one picture file is read as one figure", len(one) == 1 and one[0]["how"] == "picture" and one[0]["data"] == P1)
check("... and checked the same way", "Telemtry" in {f["word"] for f in FS.check(one, fixes={})})

check("suggest keeps the word's case", FS.suggest("TELEMTRY") == "TELEMETRY" and FS.suggest("telemtry") == "telemetry")
check("suggest gives nothing for a word far from any", FS.suggest("Qzxvbnq") == "")
print(f"FIGSPELL 4265 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
