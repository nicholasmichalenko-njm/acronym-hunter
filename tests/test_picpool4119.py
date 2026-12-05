"""4.119.0 A large document with pictures in one pass (his words, 2026-12-05: "fast and seemless"): pictures are read
several at a time with the same results as one at a time; each picture's text is kept with the effort and not read again
at the next check; another reader reads them all again; a PDF's pages keep their order; Check the drafts reads a draft's
figures (captions name them; a term not in the list; a term used only in a figure). The picture reader is a stand-in
(a short wait and a fixed text per picture), so no OCR engine is needed. Fictional content only (Kestrel)."""
import hashlib, io, json, os, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["AH_PICTURE_WORKERS"] = "4"
import app_gui as A, picpool as PP, pictext as PT, picreadings as PR, draftfigs as FG, acrfix as F
from PIL import Image, ImageDraw
from docx import Document
from docx.shared import Inches

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


# ---- a stand-in reader: each picture's text is the label drawn into it, found by its bytes
LABELS, calls, live, most = {}, [], [0], [0]
_lk = threading.Lock()


def fake_detail(image_bytes):
    with _lk:
        live[0] += 1; most[0] = max(most[0], live[0])
    time.sleep(0.05)
    with _lk:
        live[0] -= 1
        calls.append(hashlib.sha1(image_bytes).hexdigest())
    return LABELS.get(hashlib.sha1(image_bytes).hexdigest(), ""), [((0, 0, 10, 10), "x", 0.9, "read")]


A._ocr_detail = fake_detail
A._ocr_raw = lambda b: fake_detail(b)[0]
A.ocr_signature = lambda: "reader-1"


def picture(text, n):
    im = Image.new("RGB", (220, 60 + n), "white"); ImageDraw.Draw(im).text((5, 5), text, fill="black")
    b = io.BytesIO(); im.save(b, "PNG")
    LABELS[hashlib.sha1(b.getvalue()).hexdigest()] = text
    return b.getvalue()


tmp = tempfile.mkdtemp()
TEXTS = [f"KGS Unit {n}\nFDIR path {n}" for n in range(12)] + ["KTV ground link", "only here: KXQ"]


def make_doc(path, texts, captions=True):
    d = Document()
    d.add_paragraph("The Kestrel Ground Segment (KGS) runs the Mission Operations Center (MOC). The KGS is new.")
    for n, t in enumerate(texts):
        d.add_paragraph(f"Section {n} text about the MOC.")
        d.add_picture(io.BytesIO(picture(t, n)), width=Inches(2))
        if captions:
            d.add_paragraph(f"Figure 3-{n + 1}. Kestrel block {n}")
    d.save(path)


doc1 = os.path.join(tmp, "Kestrel Volume 2 draft 1.docx")
make_doc(doc1, TEXTS)

# 1. several at a time, the same results as one at a time
os.environ["AH_PICTURE_WORKERS"] = "1"
A._OCR_CACHE.clear(); PP.reset(); calls.clear(); most[0] = 0
t = time.time(); one, _s, _e = A.scan_file(doc1, lambda m: None, 1, 1); t_one = time.time() - t
os.environ["AH_PICTURE_WORKERS"] = "4"
A._OCR_CACHE.clear(); PP.reset(); calls.clear(); most[0] = 0
said = []
t = time.time(); many, _s, _e = A.scan_file(doc1, said.append, 1, 1); t_many = time.time() - t
check("the same passages, labels and order when pictures are read several at a time", one == many)
check("several pictures were read at once", most[0] >= 2, most[0])
check("each picture is read once", len(calls) == len(set(calls)) == len(TEXTS), (len(calls), len(set(calls))))
check("faster than one at a time", t_many < t_one, (round(t_one, 2), round(t_many, 2)))
check("the bar says the pictures as they are read", any("Reading pictures, 14/14" in s for s in said), said[-3:])
check("a picture's text is in the passages", any("KXQ" in tx for _l, tx in many))

# 2. kept with the effort: the next check reads only new or changed pictures
eff = os.path.join(tmp, "effort"); os.makedirs(eff)
PR.use(eff); PT.forget()
A._OCR_CACHE.clear(); PP.reset(); calls.clear()
A.scan_file(doc1, lambda m: None, 1, 1)
check("each picture's text is kept with the effort", os.path.isfile(os.path.join(eff, PT.FILE)))
kept = json.load(open(os.path.join(eff, PT.FILE), encoding="utf-8"))
check("the kept file says its format and its reader", kept["format"] == PT.FORMAT and kept["reader"] == "reader-1")
doc2 = os.path.join(tmp, "Kestrel Volume 2 draft 2.docx")
make_doc(doc2, TEXTS[:-1] + ["now reads: KZZ"])
PT.forget(); A._OCR_CACHE.clear(); PP.reset(); calls.clear()
again, _s, _e = A.scan_file(doc2, lambda m: None, 1, 1)
check("the next draft reads only its changed picture", len(calls) == 1, len(calls))
check("... and takes the rest as kept", PP.stats()["kept"] == len(TEXTS) - 1, PP.stats())
check("... with the same text", any("KZZ" in tx for _l, tx in again) and any("KTV" in tx for _l, tx in again))
A.ocr_signature = lambda: "reader-2"
PT.forget(); A._OCR_CACHE.clear(); PP.reset(); calls.clear()
A.scan_file(doc2, lambda m: None, 1, 1)
check("another reader reads every picture again", len(calls) == len(TEXTS), len(calls))
fail_once = os.path.join(tmp, "Kestrel failed picture.docx"); make_doc(fail_once, ["KFP once"])
good = A._ocr_detail
A._ocr_detail = lambda b: (_ for _ in ()).throw(RuntimeError("reader stopped"))
PT.forget(); A._OCR_CACHE.clear(); PP.reset(); calls.clear()
A.scan_file(fail_once, lambda m: None, 1, 1)
A._ocr_detail = good
PT.forget(); A._OCR_CACHE.clear(); PP.reset(); calls.clear()
back, _s, _e = A.scan_file(fail_once, lambda m: None, 1, 1)
check("a picture whose read failed is read again at the next check", len(calls) == 1 and any("KFP" in tx for _l, tx in back), len(calls))
PR.use(None); PT.forget()
A._OCR_CACHE.clear(); PP.reset(); calls.clear()
A.scan_file(doc2, lambda m: None, 1, 1)
check("with no effort open nothing is kept or reused", len(calls) == len(TEXTS))

# 3. a PDF's pages keep their order with their pictures
import pypdfium2 as pdfium
pdf = os.path.join(tmp, "Kestrel scanned.pdf")
ims = [Image.open(io.BytesIO(picture(f"PAGE {k} KGS", 100 + k))).convert("RGB") for k in range(6)]
ims[0].save(pdf, save_all=True, append_images=ims[1:])
seen_order = []
A._pil_png_was = A._pil_png


def png_and_label(pil):
    data = A._pil_png_was(pil)
    LABELS[hashlib.sha1(data).hexdigest()] = f"read page {len(seen_order) + 1}"
    seen_order.append(1)
    return data


A._pil_png = png_and_label
A._OCR_CACHE.clear(); PP.reset(); calls.clear()
chunks, _s, _e = A.scan_file(pdf, lambda m: None, 1, 1)
A._pil_png = A._pil_png_was
labels = [l for l, _t in chunks if "(p." in l]
check("each PDF page is a passage, in page order", labels == [f"Kestrel scanned.pdf (p.{k})" for k in range(1, 7)], labels)
check("... each with its own page's picture text", all(f"read page {k}" in tx for k, (_l, tx) in enumerate(chunks[:6], 1)),
      [tx[-15:] for _l, tx in chunks[:6]])

# 4. Check the drafts reads the figures in the same check
A.ocr_signature = lambda: "reader-1"
listed = {"KGS": "Kestrel Ground Segment", "MOC": "Mission Operations Center", "KTV": "Kestrel Test Vehicle"}
rep = F.check(doc1, list(listed.items()))
said = []
rep = FG.add_to(rep, doc1, set(listed), None, said.append)
fig = rep["figures"]
check("the draft's pictures are counted", fig["pictures"] == len(TEXTS), fig)
check("a listed term in a figure is a use", fig["use"].get("KGS", 0) >= 12 and fig["use"].get("KTV") == 1, fig["use"])
un = {u["term"]: u["where"] for u in fig["unlisted"]}
check("a term in a figure that is not in the list is said, with its figure from the caption",
      un.get("KXQ") == "In Figure 3-14 (read from the picture)", un)
check("... and FDIR too, once", list(un).count("FDIR") == 1 and "FDIR" in un, un)
check("a common word in capitals is not a term", "UNIT" not in un and "PATH" not in un)
check("a term used only in a figure is named", rep["only_in_figure"] == ["KTV"], rep["only_in_figure"])
check("first use is still judged in the text only", all(f["kind"] != "before" or f["term"] != "KTV" for f in rep["findings"]))
nocap = os.path.join(tmp, "Kestrel no captions.docx"); make_doc(nocap, TEXTS[:2], captions=False)
names = [f["label"] for f in FG.read(nocap) if f["how"] == "picture"]
check("a picture with no caption is named as Word names it", all(n.startswith("Picture") for n in names) and len(names) == 2, names)
import draftvols as DV
n = DV.acr_counts(rep)
check("the Not in the list count holds the figures' terms", n["unlisted"] >= 2, n)

print(f"PICPOOL 4119 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
