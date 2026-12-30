"""4.373.0 (PR-3): the second top on docTR's reader that knows the signs its alphabet has none for (plus-minus, diameter,
delta, micro, ohm and the rest). Its reading takes the place of a word only where it sees a sign, only that word, and only
where the rest of the word agrees; every other word stays as read. It belongs to one docTR reader: a reader taught in the
trainer is used without it. Fictional."""
import shutil
import hashlib, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.environ["AH_TEST"] = "1"
os.environ.setdefault("SK_DATA_DIR", os.path.join(tempfile.mkdtemp(), "data"))
import numpy as np
import symbolread as SR

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


LINE = (0, 0, 300, 20)


def place(text, *signs, box=LINE):
    rows = [(box, text, .9, "read")]
    return SR.place(rows, [(b, t, c) for b, t, c in signs])


# ---- a word with a sign takes the place of the same word read without it
for said, box, sign, want in (("BORE +0.010 TYP", (110, 0, 190, 20), "±0.010", "BORE ±0.010 TYP"),
                              ("FLUX 45 W/m2 MAX", (150, 0, 200, 20), "W/m²", "FLUX 45 W/m² MAX"),
                              ("GAP 12 um WIDE", (130, 0, 170, 20), "µm", "GAP 12 µm WIDE"),
                              ("HOLE O0.250 THRU", (90, 0, 180, 20), "Ø0.250", "HOLE Ø0.250 THRU"),
                              ("HOLE 0.250 THRU", (90, 0, 180, 20), "Ø0.250", "HOLE Ø0.250 THRU"),
                              ("(AV = 3)", (0, 0, 80, 20), "ΔV", "(ΔV = 3)")):
    got = place(said, (box, sign, .97))
    check(f"{said} with {sign} seen", [r[1] for r in got] == [want], got)
check("only the word at that place: +0.010 written twice", [r[1] for r in place("+0.010 AND THEN +0.010", ((230, 0, 300, 20), "±0.010", .97))]
      == ["+0.010 AND THEN ±0.010"], place("+0.010 AND THEN +0.010", ((230, 0, 300, 20), "±0.010", .97)))
check("a word already read with its sign stays, once", [r[1] for r in place("BORE ±0.010 TYP", ((110, 0, 190, 20), "±0.010", .97))] == ["BORE ±0.010 TYP"])

# ---- nothing is lost
got = place("BORE KEEP TYP", ((110, 0, 190, 20), "±0.010", .97))
check("a word that does not agree is kept, and the sign's word is added beside it", [r[1] for r in got] == ["BORE KEEP TYP", "±0.010"], got)
check("... with its own place, as the second reader's", got[1][0] == (110, 0, 190, 20) and got[1][3] == "second reader")
got = place("BORE KEEP TYP", ((400, 200, 430, 220), "Ø", .97))
check("a sign standing alone is added where it is", [r[1] for r in got] == ["BORE KEEP TYP", "Ø"], got)
got = place("A 0.250", ((0, 0, 20, 20), "Δ", .97))
check("a sign standing alone never takes the place of a letter", got[0][1] == "A 0.250", got)
check("an unsure reading is not used", [r[1] for r in place("BORE +0.010 TYP", ((110, 0, 190, 20), "±0.010", SR.LINE - .01))] == ["BORE +0.010 TYP"])
check("a reading with no sign is never used", [r[1] for r in place("BORE +0.010 TYP", ((110, 0, 190, 20), "+0.010", .99))] == ["BORE +0.010 TYP"])
check("a dash, a bullet or a trade mark is not a sign to take", not [c for c in "–—•™−" if c in SR.SIGNS])
rows = [(LINE, "BORE +0.010 TYP", .9, "read"), ((110, 0, 190, 20), "+0.010", .8, "lines removed")]
check("the same word in another pass is not added again", [r[1] for r in SR.place(rows, [((110, 0, 190, 20), "±0.010", .97)])] == ["BORE ±0.010 TYP", "±0.010"],
      SR.place(rows, [((110, 0, 190, 20), "±0.010", .97)]))

# ---- the committed model
D = os.path.join(ROOT, "assets", "reader")
info = json.load(open(os.path.join(D, SR.INFO), encoding="utf-8"))
raw = open(os.path.join(D, info["onnx"]), "rb").read()
check("the model is the one its record names", hashlib.sha256(raw).hexdigest().upper() == info["onnx_sha256"])
check("it is small", len(raw) < 6_000_000, len(raw))
check("its alphabet has every sign, and docTR's own first", all(c in info["vocab"] for c in SR.SIGNS) and info["vocab"][:10] == "0123456789", info["vocab"])
check("made by the script in tools, of made-up words", info["made_by"].startswith("tools/teach_symbols.py"))
own = os.path.join(ROOT, "assets", "reader")
h = SR.load(own, info["for_reader_sha256"], 1)
check("it opens for the reader it belongs to", h is not None)
check("... and gives a word and how sure for each picture", len(h.read(np.zeros((32, 3, 512), np.float32))) == 3)
check("another reader (one taught in the trainer) goes without it", SR.load(own, "0" * 64, 1) is None)
check("no model there: nothing fails", SR.load(None, info["for_reader_sha256"], 1, folders=[tempfile.mkdtemp()]) is None)
bad = tempfile.mkdtemp()
shutil.copy(os.path.join(own, SR.INFO), bad); open(os.path.join(bad, info["onnx"]), "wb").write(raw[:-1] + b"x")
check("a file that is not the one in the record is not used", SR.load(None, info["for_reader_sha256"], 1, folders=[bad]) is None)
check("the kept readings are read again when this reader changes", info["onnx_sha256"] and SR.signature().startswith("4.373 "))

R = [((0, 0, 200, 20), "BORE +0.010 TYP", .9, "tesseract")]
at = (60, 2, 120, 18)
check("fairly sure: enough where the rest of the word agrees", SR.place(R, [(at, "±0.010", .85)])[0][1] == "BORE ±0.010 TYP")
check("... not enough to add a word nothing agrees with (a speck read as a sign)", len(SR.place(R, [((300, 200, 310, 210), "≥", .85)])) == 1)
check("... but a diameter sign stands by itself on a drawing", len(SR.place(R, [((300, 200, 310, 210), "Ø", .85)])) == 2)
check("sure: added", len(SR.place(R, [((300, 200, 310, 210), "≥", .95)])) == 2)
# ---- in the scan: the readings and the text both carry it
import app_gui as A
import doctr_engine as DE
from PIL import Image
import io


class Eng:
    plain, signs = [("BORE", .99)] * 5, [((110, 10, 190, 30), "±0.010", .97)]

    def read(self, rgb, extra_passes=True):
        return []


A.OCR_BACKEND = "tesseract"
A.doctr_active = lambda: True
A.get_doctr = lambda: Eng()
f = {}


def lines(img, *a):
    f["s"] = img.shape[1] / 700
    return [tuple(v * f["s"] for v in (0, 10, 300, 30)) + ("BORE +0.010 TYP", .9)]


A._ocr_lines = lines
b = io.BytesIO(); Image.new("RGB", (700, 400), "white").save(b, "PNG")
text, readings = A._ocr_detail(b.getvalue())
check("the text kept has the sign", text.splitlines()[0] == "BORE ±0.010 TYP", text)
check("the preview's reading has it too, at its place", readings[0][1] == "BORE ±0.010 TYP" and abs(readings[0][0][2] - 300) < 2, readings)
Eng.signs = []
check("no sign seen: read as today", A._ocr_detail(b.getvalue())[0].splitlines()[0] == "BORE +0.010 TYP")
print(f"SYMBOLREAD {sum(checks)} of {len(checks)} passed"); sys.exit(0 if all(checks) else 1)
