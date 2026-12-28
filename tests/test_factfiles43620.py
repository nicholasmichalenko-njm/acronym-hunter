"""4.362.0 (FE-2, open item 294): an old name or value is looked for in our other files on Documents and in pictures. A resume
in Word and in PDF, a chart, a workbook and a picture inside a draft are read; a customer's file, a redline, a draft and an
earlier version are not. A number that only differs is not listed. A last name alone is one to look at. Stop keeps what was
read. The pictures are drawn and read by the app's own reader."""
import io, os, sys, tempfile, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["AH_TEST"] = "1"
import app_gui as A
import docxw, draftvols as DV, effortrec as R, factfiles as FF, picreadings as PR, walloftruth as WT, workspace as W
from PIL import Image, ImageDraw, ImageFont

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()


def at(name):
    return os.path.join(tmp, name)


def word(name, *paras):
    d = docxw.Doc(); d.heading("Approach", 2)
    for p in paras:
        d.para(p)
    d.save(at(name))
    return at(name)


def png(name, *lines):
    im = Image.new("RGB", (1100, 120 + 90 * len(lines)), "white")
    f = ImageFont.load_default(size=48)
    for i, x in enumerate(lines):
        ImageDraw.Draw(im).text((50, 50 + 90 * i), x, fill="black", font=f)
    im.save(at(name))
    return at(name)


def pdf(name, *lines):
    text = b"BT /F1 14 Tf 72 700 Td 18 TL " + b" ".join(b"(" + x.encode() + b") Tj T*" for x in lines) + b" ET"
    objs = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
            b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>",
            b"<</Length %d>>stream\n" % len(text) + text + b"\nendstream", b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    out, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out)); out += b"%d 0 obj" % i + o + b"endobj\n"
    x = len(out)
    out += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % o for o in offs) + b"trailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % x
    open(at(name), "wb").write(out)
    return at(name)


ws = W.Workspace(at("Kestrel data"), "Kestrel")
PR.use(ws.root)
rec = R.Record(at("rec")); os.makedirs(rec.folder)
pm = WT.add(rec, "Program manager", "Dana Whitfield", "Name"); WT.update(rec, pm, value="Robin Ames")
st = WT.add(rec, "Cleared staff", "138", "Number", ["cleared staff"]); WT.update(rec, st, value="142")
nm = WT.add(rec, "Program name", "Kestrel Thermal", "Name", [], ["Kestrel Heat"]); WT.update(rec, nm, value="Kestrel Thermal Subsystem")

# what counts as old, in one passage
uses = lambda tid, text: [(u["found"], u["look"]) for u in WT.old_uses(WT.get(rec, tid), text)]
check("the old name", uses(pm, "Dana Whitfield leads the program.") == [("Dana Whitfield", False)], uses(pm, "Dana Whitfield leads the program."))
check("... broken over two lines, or last name first", uses(pm, "led by Dana\nWhitfield") == [("Dana Whitfield", False)]
      and uses(pm, "Whitfield, Dana") == [("Dana Whitfield", False)], uses(pm, "Whitfield, Dana"))
check("the last name alone is one to look at", uses(pm, "Ms. Whitfield leads.") == [("Whitfield", True)], uses(pm, "Ms. Whitfield leads."))
check("the new name is fine", uses(pm, "Robin Ames leads the program.") == [])
check("the old number beside its words", uses(st, "We have 138 cleared staff.") == [("138", False)], uses(st, "We have 138 cleared staff."))
check("... with the new one beside it: one to look at", uses(st, "Cleared staff grew from 138 to 142.") == [("138", True)], uses(st, "Cleared staff grew from 138 to 142."))
check("a number that only differs is not listed", uses(st, "We had 90 cleared staff in 2019.") == [])
check("the old number beside other words is not listed", uses(st, "Room 138 holds the archive.") == [])
check("an old name inside the right one is not old", uses(nm, "The Kestrel Thermal Subsystem flies.") == []
      and uses(nm, "The Kestrel Thermal flies.") == [("Kestrel Thermal", False)], uses(nm, "The Kestrel Thermal Subsystem flies."))
check("a form never to write is listed", uses(nm, "Kestrel Heat flies.") == [("Kestrel Heat", False)])
check("... and a product's last word is not a person's last name", uses(nm, "The Thermal margin holds.") == [], uses(nm, "The Thermal margin holds."))
v = WT.checked(rec, [("Volume I", word("own.docx", "Ms. Whitfield leads the Kestrel Thermal Subsystem."))], pictures={})["findings"]
check("a draft's last name alone is under To Look At, the longer right name is fine", [(x["found"], x.get("look")) for x in v] == [("Whitfield", True)], v)

# Documents
S = [{"s": "1", "t": "Approach", "x": "Kestrel."}]
lib = DV._library(ws)


def put(path, name, category="ours", doc=None, **marks):
    d, _v = lib.add(path, S, doc_id=doc, doc_name=name, category=category)
    d.update(marks)
    return d


pic = png("org.png", "Program Manager", "Dana Whitfield")
draft = word("volume.docx", "Robin Ames leads 142 cleared staff.")
with zipfile.ZipFile(draft) as zi:                                    # a picture inside the draft, placed as Word places one
    parts = {n: zi.read(n) for n in zi.namelist()}
parts["word/media/image1.png"] = open(pic, "rb").read()
rels = parts.get("word/_rels/document.xml.rels", b'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"></Relationships>')
parts["word/_rels/document.xml.rels"] = rels.replace(b"</Relationships>", b'<Relationship Id="rIdPic" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image1.png"/></Relationships>')
blip = (b'<w:p><w:r><w:drawing><wp:inline xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"><wp:docPr id="9" name="Org chart"/>'
        b'<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData><a:blip xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        b'r:embed="rIdPic"/></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p></w:body>')
parts["word/document.xml"] = parts["word/document.xml"].replace(b"</w:body>", blip) if b"<w:sectPr" not in parts["word/document.xml"] else \
    parts["word/document.xml"].replace(b"<w:sectPr", blip.replace(b"</w:body>", b"") + b"<w:sectPr", 1)
with zipfile.ZipFile(draft, "w") as zo:
    for n_, b in parts.items():
        zo.writestr(n_, b)
put(draft, "Technical", draft=True, volume="Volume I")
put(word("old draft copy.docx", "Dana Whitfield."), "RFP answers", "customer")
put(word("library.docx", "Dana Whitfield."), "Customer standard", "bidders")
put(word("red.docx", "Dana Whitfield."), "A redline", returns=["redline"])
r1 = put(word("Resume.docx", "Dana Whitfield has led programs since 2009. Dana Whitfield holds a degree. She led 90 cleared staff."), "Resume")
r2 = put(pdf("Resume2.pdf", "Resume of Dana", "Whitfield, program manager"), "Resume in PDF")
r3 = put(png("chart.png", "Program Manager", "Dana Whitfield"), "Org chart", "graphics")
r4 = put(word("Whitfield_Dana_bio.docx", "She leads the work."), "Bio")
r5 = put(word("plan1.docx", "Dana Whitfield."), "Plan"); put(word("plan2.docx", "Robin Ames."), "Plan", doc=r5["id"])
import openpyxl
wb = openpyxl.Workbook(); wb.active.append(["What", "How many"]); wb.active.append(["Cleared staff", 138]); wb.active.append(["Rooms", 142]); wb.save(at("Staffing.xlsx"))
r6 = put(at("Staffing.xlsx"), "Staffing")
r7 = put(word("letter.docx", "Ms. Whitfield signed it."), "Letter")
open(at("broken.pdf"), "wb").write(b"not a PDF"); put(at("broken.pdf"), "Broken")
lib.save()
drafts = [("Volume I", draft)]
files = FF.ours(ws, drafts)
check("our files are read: not the customer's, a redline or the draft", sorted(f["name"] for f in files)
      == ["Bio", "Broken", "Letter", "Org chart", "Plan", "Resume", "Resume in PDF", "Staffing"], [f["name"] for f in files])
check("... each in its newest version", os.path.basename(next(f["path"] for f in files if f["name"] == "Plan")) == "plan2.docx")
said = []
got = FF.read(files, drafts, said.append)
rows, look = FF.found(rec, got)
by = {r["name"]: r for r in rows}
check("the old name is found in a Word resume, with how many places", by.get("Resume", {}).get("old") == "Dana Whitfield" and by["Resume"]["places"] == 2
      and "Dana Whitfield has led programs" in by["Resume"]["first"], by.get("Resume"))
check("... in a PDF, over a line break", by.get("Resume in PDF", {}).get("old") == "Dana Whitfield", by.get("Resume in PDF"))
check("... in a chart on Documents, said to be in a picture", "picture" in by.get("Org chart", {}).get("first", ""), by.get("Org chart"))
check("... in a file's own name", "name" in by.get("Bio", {}).get("first", ""), by.get("Bio"))
check("an old number in a workbook, beside its words", by.get("Staffing", {}).get("old") == "138", by.get("Staffing"))
check("nothing else is listed", sorted(by) == ["Bio", "Org chart", "Resume", "Resume in PDF", "Staffing"], sorted(by))
check("a last name alone in a file is one to look at", [(x["volume"], x["found"], x["look"]) for x in look] == [("Letter", "Whitfield", True)], look)
check("a file that could not be read is named", got["unread"] == ["Broken"], got["unread"])
check("how many files were read is said as it goes", any("Resume" in x for x in said), said[:3])
f = WT.checked(rec, drafts, pictures=got["pics"])["findings"]
check("a picture inside a draft is checked for the old name", [(x["volume"], x["found"], x.get("picture")) for x in f] == [("Volume I", "Dana Whitfield", True)], (f, got["pics"]))
n0 = A.__dict__["_ocr_detail"]
A._OCR_CACHE.clear()
A._ocr_detail = lambda b: (_ for _ in ()).throw(AssertionError("read again"))
again = FF.read(files, drafts)
A._ocr_detail = n0
check("the pictures' words are kept: the next check does not read them again", FF.found(rec, again)[0] == rows and not again["unread"][1:], again["unread"])
check("... and the kept words are found by the picture's own key", [x[0] for x in WT.picture_texts(draft)] == ["Picture 1"], WT.picture_texts(draft))

WT.ignore(rec, by["Resume"]["keys"][0]); left = {r["name"]: r for r in FF.found(rec, got)[0]}
check("Right as Written on one place leaves the others", left["Resume"]["places"] == 1, left.get("Resume"))
for k in by["Resume"]["keys"]:
    WT.ignore(rec, k)
check("... on them all takes the file off", "Resume" not in {r["name"] for r in FF.found(rec, got)[0]})

seen = [0]


def stop():
    seen[0] += 1
    return seen[0] > 6


part = FF.read(files, drafts, stop=stop)
check("Stop ends the reading and keeps what was read", part["stopped"] and len(part["files"]) < len(files), (part["stopped"], len(part["files"])))
check("nothing on Documents but the draft: nothing to read", FF.wanted([], [("V", word("plain.docx", "Text."))]) == 0 and FF.wanted(files, drafts) > 0)
t = {"id": "x", "label": "Staff", "value": "9", "kind": "Number", "context": ["staff"], "old": [{"value": "4"}]}
check("a reference with the old number is not the old number", WT.old_uses(t, "Section 4: staff roster") == [] and len(WT.old_uses(t, "We have 4 staff.")) == 1)
long = "\u00df" * 400 + " the old name Dana Whitfield stands here"
check("the words shown hold what was found, whatever letters come before", "Dana Whitfield" in FF._around(long + " x" * 300, "Dana Whitfield"))
n = sum(checks)
print(f"FACTS IN OTHER FILES {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
