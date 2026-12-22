"""4.278.0: a word read from a picture keeps its small letters (Nicholas 2026-12-21: "Finds need to be case sensitive.
TWAs was found but the panel says TWAS"). A small c, o, s, v, w, x or z has the same shape as its capital and differs only
in height, so the picture reader can read TWAs as TWAS. After a word is read, each such capital is measured against the
word's other capitals; one clearly shorter is put back small. A word of capitals stays as read. Fictional."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ.setdefault("SK_DATA_DIR", os.path.join(tempfile.mkdtemp(), "data"))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import app_gui as A
import ocrcase as OC

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


FONTS = [p for p in ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/calibri.ttf", "C:/Windows/Fonts/segoeui.ttf",
                     "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                     "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
                     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf") if os.path.isfile(p)]


def word_img(word, font, size):
    """The word in black on white, cropped to its ink like a reader's word box (gray, uint8)."""
    f = ImageFont.truetype(font, size) if font else ImageFont.load_default()
    img = Image.new("L", (size * len(word) + 40, size * 3), 255)
    ImageDraw.Draw(img).text((20, size), word, fill=0, font=f)
    a = np.array(img)
    ys, xs = np.nonzero(a < 128)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


check("a font to draw with is on this PC", FONTS, FONTS)
for font in FONTS:
    name = os.path.basename(font)
    for size in (16, 24, 40):
        got = OC.fix(word_img("TWAs", font, size), "TWAS")
        check(f"{name} {size}: TWAs read as TWAS is put back to TWAs", got == "TWAs", got)
        got = OC.fix(word_img("TWAS", font, size), "TWAS")
        check(f"{name} {size}: TWAS written in capitals stays TWAS", got == "TWAS", got)
        got = OC.fix(word_img("POCs,", font, size), "POCS,")
        check(f"{name} {size}: POCs, (a comma after it) is put back to POCs,", got == "POCs,", got)
        got = OC.fix(word_img("CONOPs", font, size), "CONOPS")
        check(f"{name} {size}: CONOPs is put back, its capital C and O kept", got == "CONOPs", got)
        got = OC.fix(word_img("SOW", font, size), "SOW")
        check(f"{name} {size}: SOW (no letter to measure against) stays as read", got == "SOW", got)
        got = OC.fix(word_img("ICS", font, size), "Ics")
        check(f"{name} {size}: ICS read as Ics is put back to ICS", got == "ICS", got)
        for w in ("Box", "Is", "Cows", "SDS"):
            got = OC.fix(word_img(w, font, size), w)
            check(f"{name} {size}: {w} read right stays {w}", got == w, got)
        got = OC.fix(word_img("Limits", font, size), "Limits")
        check(f"{name} {size}: an ordinary word stays as read", got == "Limits", got)

check("a word box too small to measure stays as read", OC.fix(np.full((5, 20), 255, np.uint8), "TWAS") == "TWAS")
check("an empty box stays as read", OC.fix(np.zeros((0, 0), np.uint8), "TWAS") == "TWAS")

# The reader: Tesseract's word "TWAS" over a picture of TWAs comes back as TWAs.
if FONTS:
    pic = np.full((120, 400), 255, np.uint8)
    w = word_img("TWAs", FONTS[0], 40)
    pic[40:40 + w.shape[0], 50:50 + w.shape[1]] = w
    tsv = ("level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
           f"5\t1\t1\t1\t1\t1\t{50 + 12}\t{40 + 12}\t{w.shape[1]}\t{w.shape[0]}\t96\tTWAS\n").encode()
    old, old_dir = A.run_tesseract_tool, A.TESS_DIR
    A.run_tesseract_tool = lambda *a, **k: (0, tsv, b"")
    A.TESS_DIR = A.TESS_DIR or tempfile.mkdtemp()
    try:
        eng = A.TesseractEngine(tempfile.mkdtemp())
        lines, _ = eng(pic, text_score=0)
    finally:
        A.run_tesseract_tool, A.TESS_DIR = old, old_dir
    check("the picture reader gives TWAs, not TWAS", [t[1] for t in lines] == ["TWAs"], lines)

# The scan: TWAs is found as TWA (its plural tied, his C5 answer of 2026-12-19), never as a term of its own TWAS.
m = A.build_matcher()
findings = {}
A.match_chunks(findings, [("Picture, Body, image 'Picture 30'", "Exposure Limits - TWAs")], m)
check("the scan finds TWA, the term of TWAs", "TWA" in findings, sorted(findings))
check("... and no term TWAS", "TWAS" not in findings, sorted(findings))

print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
