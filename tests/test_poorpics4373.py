"""4.373.0 (PR-2): the pictures neither reader could read well are named after the read, each with its place: from a
picture file, a Word file, a deck, a workbook and a scanned PDF page, on a first read and when the words come from what
was kept with the effort; in a draft's figures too. They are never called not scanned, and one looked at leaves the line
until the next read. The readers are stand-ins. Fictional."""
import io, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ.setdefault("SK_DATA_DIR", os.path.join(tmp, "data"))
import docx, openpyxl, pptx
from PIL import Image
import app_gui as A
import picreadings as PR, pictext, picpool
import picturn as PT
import poorpics as PP

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


# ---- stand-in readers: a gray picture reads badly whichever way round; a white one reads well
A.OCR_BACKEND = "tesseract"
A.ocr_signature = lambda: "stand-in"
reads = []


def once(data):
    dark = Image.open(io.BytesIO(data)).convert("L").getpixel((5, 5)) < 200
    reads.append(dark)
    A._DOCTR_BOXES.words = [("KDL", .4 if dark else .95)] * 6
    return "KDL panel", []


A._ocr_once = once
A.get_doctr = lambda: None
PT.best = lambda *_a: 0


def png(name, gray, w=300):
    p = os.path.join(tmp, name)
    Image.new("RGB", (w, 200), (gray,) * 3).save(p)
    return p


bad, good, bad2 = png("bad.png", 90), png("good.png", 255), png("bad2.png", 120, 310)
work = os.path.join(tmp, "work"); os.makedirs(work); PR.use(work)
doc = docx.Document(); doc.add_heading("Scope", 1)
for i in range(3):
    doc.add_paragraph(f"The panel is held {i}.")
doc.add_picture(bad); doc.add_paragraph("Figure 1-1. Latch panel")
doc.add_picture(good); doc.add_paragraph("Figure 1-2. Cargo rail")
wp = os.path.join(tmp, "Kestrel Volume.docx"); doc.save(wp)
deck = pptx.Presentation(); s = deck.slides.add_slide(deck.slide_layouts[6]); s.shapes.add_picture(bad, 0, 0); s.shapes.add_picture(good, 0, 0)
dp = os.path.join(tmp, "Kestrel Deck.pptx"); deck.save(dp)
wb = openpyxl.Workbook(); wb.active.add_image(openpyxl.drawing.image.Image(bad2)); xp = os.path.join(tmp, "Kestrel Rates.xlsx"); wb.save(xp)
pdf = os.path.join(tmp, "Kestrel Scan.pdf"); Image.open(good).save(pdf, save_all=True, append_images=[Image.open(bad)])
files = [bad, good, wp, dp, xp, pdf]


def scan():
    cap = {}
    res = A.analyze_batch(files, lambda _m: None, capture=cap)
    return res, PP.of_capture(cap)


def said(res, got):
    names = sorted(got)
    check("... the picture file, the Word file's, the deck's, the workbook's and the scanned page, and no other", len(names) == 5
          and [sum(n.startswith(os.path.basename(f)) for n in names) for f in files] == [1, 0, 1, 1, 1, 1], names)
    check("... each by its place", any(n == "Kestrel Scan.pdf (p.2)" for n in names) and any("(Slide 1, image" in n for n in names), names)
    check("... none is called not scanned", not [t for t in res if t.startswith("[Not scanned]")], [t for t in res if t.startswith("[")])


res, got = scan()
check("a first read names the pictures it could not read well", len(got) > 0); said(res, got)
n = len(reads)
A._POOR.clear(); pictext.flush(); pictext.forget()
res, got = scan()
check("read again from what was kept with the effort, no picture is read", len(reads) == n, len(reads) - n); said(res, got)
import json
d = json.load(open(os.path.join(work, pictext.FILE), encoding="utf-8"))
check("... the kept text's file has the same number", d["format"] == pictext.FORMAT == 1)
A.ocr_signature = lambda: "another reader"; A._ocr_once = lambda data: (setattr(A._DOCTR_BOXES, "words", [("KDL", .95)] * 6), ("KDL", []))[1]
check("a reader that reads them well names none", scan()[1] == [])
A.ocr_signature = lambda: "stand-in"; A._ocr_once = once; picpool.reset(); A._OCR_CACHE.clear()

# ---- a draft's figures
import draftfigs as FG
rep = FG.terms(FG.read(wp), {"KDL"})
check("a draft's figure is named by its caption, with its paragraph", [p[0] for p in rep["poor"]] == ["Figure 1-1"] and rep["poor"][0][1] is not None, rep["poor"])
check("... and still counts the words that were read", rep["use"].get("KDL") == 2, rep["use"])

# ---- the line
class Ws(dict):
    root = work

    def set(self, k, v):
        self[k] = v


ws = Ws()
PP.scanned(ws, ["Kestrel Deck.pptx (Slide 1, image image1.png)", "Kestrel Scan.pdf (p.2)"])
check("two pictures, in plain words", PP.words(PP.left(ws)) == "2 pictures could not be read well. Check them by eye.", PP.words(PP.left(ws)))
PP.looked(ws, "Kestrel Scan.pdf (p.2)")
check("one looked at leaves the line", PP.words(PP.left(ws)) == "1 picture could not be read well. Check it by eye.", PP.words(PP.left(ws)))
PP.drafted(ws, "Volume I", wp, rep)
rows = PP.left(ws)
check("a draft's figure joins it, at its section, by its caption", len(rows) == 2 and rows[1]["place"].startswith("From our drafts: Volume I · section 'Scope'")
      or len(rows) == 2 and "section 'Scope'" in rows[1]["place"] and rows[1]["name"] == "Volume I, Figure 1-1", rows)
PP.scanned(ws, ["Kestrel Scan.pdf (p.2)"])
check("the next read says them again, and keeps the draft's", [r["place"] for r in PP.left(ws)][0] == "Kestrel Scan.pdf (p.2)" and len(PP.left(ws)) == 2, PP.left(ws))
PP.drafted(ws, "Volume I", wp, dict(rep, poor=[]))
check("a draft read well leaves it", len(PP.left(ws)) == 1)
check("a file no longer here is not named", PP.left(ws, lambda name: "") == [])
PP.scanned(ws, [])
check("none left: nothing is said", PP.words(PP.left(ws)) == "")
check("no effort: nothing is kept, nothing fails", PP.left(None) == [] and PP.scanned(None, ["a"]) is None)

print(f"POORPICS {sum(checks)} of {len(checks)} passed"); sys.exit(0 if all(checks) else 1)
