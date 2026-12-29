"""4.373.0 (PR-1, D98): a picture read badly is looked at the other three ways round, on a small copy, and read again the
way that is clearly better, whatever its size; its boxes are put back on the picture as it is stored. An upright picture is
read once. The readers are stand-ins (the real ones are scored by tools/pictures.py). Fictional."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ.setdefault("SK_DATA_DIR", os.path.join(tempfile.mkdtemp(), "data"))
import numpy as np
import app_gui as A
import doctr_engine as DE
import picturn as PT
A.OCR_BACKEND = "tesseract"                                 # as in the shipped editions (the cloud has no engine here)

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


# ---- the boxes go back to the stored picture
W, H = 300, 200                                             # the stored picture; a mark at x 40 to 60, y 150 to 180
pic = np.full((H, W, 3), 255, np.uint8); pic[150:180, 40:60] = 0
for k in range(4):
    t = np.rot90(pic, k)
    ys, xs = np.nonzero(t[:, :, 0] < 128)
    got = PT.back((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1), k, W, H)
    check(f"turned {90 * k} degrees: a box goes back to its place", tuple(got) == (40, 150, 60, 180), got)

# ---- how sure
check("too few words to judge", PT.sure([("A", .1)] * 3) is None)
check("the mean of the words' confidence", abs(PT.sure([("A", .5), ("B", .7), ("C", .5), ("D", .7)]) - .6) < 1e-9)


class Reader:
    """Reads well only the way round where the dark band is at the top."""
    def __init__(self, good=.95, bad=.4):
        self.n, self.sizes, self.good, self.bad = 0, [], good, bad

    def read(self, rgb, extra_passes=True, **_k):
        self.n += 1; self.sizes.append(max(rgb.shape))
        h, w = rgb.shape[:2]
        up = rgb[:h // 10].mean() < 100
        ws = [(x, self.good) for x in ("BRACKET", "CARGO", "LATCH", "NOTES")] if up else [(x, self.bad) for x in ("(", "3", "~I", "P")]
        return [([[10, 40], [110, 40], [110, 60], [10, 60]], " ".join(x for x, _c in ws), min(c for _x, c in ws), ws)]
    _pass = lambda self, rgb, **k: self.read(rgb)


def page(k, w=3000, h=2000):
    p = np.full((h, w, 3), 255, np.uint8); p[:h // 10] = 0
    return np.ascontiguousarray(np.rot90(p, k))


for k in range(4):
    r = Reader(); got = PT.best(r, page(k))
    check(f"a page turned {90 * k} degrees is found (turn back by {(4 - k) % 4})", got == (4 - k) % 4, got)
    check("... on a copy no larger than 1,400 pixels", max(r.sizes) <= 1400, r.sizes)
check("no way round clearly better: left as it is", PT.best(Reader(good=.4), page(1)) == 0)

# ---- the whole read
real = (A.get_doctr, A.doctr_active, A._ocr_lines)
seen = []


def run(img, reader):
    seen.clear()
    A.get_doctr, A.doctr_active = (lambda: reader), (lambda: True)

    def lines(gray, *_a):
        seen.append(gray.shape); h = gray.shape[0]
        return [(10, 40, 110, 60, "BRACKET CARGO", .9)] if gray[:h // 10].mean() < 100 else [(10, 40, 30, 60, "~I", .7)]
    A._ocr_lines = lines
    A._POOR.clear()
    return A._ocr_detail(A.IO.imencode_png(img))


try:
    r = Reader(); text, rd = run(page(0), r)
    check("an upright picture is read once by the second reader", r.n == 1, r.n)
    check("... and is not named", not A._POOR)
    r = Reader(); text, rd = run(page(1), r)
    check("a large picture on its side is read the right way round by both readers", "BRACKET" in text and "~I" not in text, text)
    box = next(b for b, t, _c, _h in rd if "BRACKET CARGO" in t)
    check("... its boxes stand on the stored picture", tuple(round(v) for v in box) == PT.back((10, 40, 110, 60), 3, 2000, 3000), box)
    check("... and it is not named as badly read", not A._POOR)
    r = Reader(good=.4); text, rd = run(page(1), r)
    check("a picture no way round helps keeps its first reading", "~I" in text and len(seen) <= 2, (text, seen))
    check("... and is named", len(A._POOR) == 1)
    r = Reader(); A.doctr_active = lambda: False
    A._POOR.clear(); A._ocr_detail(A.IO.imencode_png(page(1)))
    check("without the second reader nothing is turned or named", r.n == 0 and not A._POOR)
finally:
    A.get_doctr, A.doctr_active, A._ocr_lines = real


# ---- sideways labels on a large picture, in a tile
class Tile(DE.DocTREngine):
    def __init__(self):
        self.keeps = 0

    def _pass(self, rgb, boxes=None, keep=None):
        if keep is not None:
            self.keeps += 1
            return [([[100, 100], [300, 100], [300, 130], [100, 130]], "PRESSURE", .9, [("PRESSURE", .9)])]
        if rgb[0, 0, 0] == 9:                              # the first tile holds the label
            return [([[5, y], [15, y], [15, y + 9], [5, y + 9]], c, .5, [(c, .5)]) for y, c in ((10, "("), (30, "3"), (50, "P"))]
        return [([[0, 0], [90, 0], [90, 20], [0, 20]], "plain words", .9, [("plain", .9), ("words", .9)])]


big = np.full((2000, 3000, 3), 255, np.uint8); big[0, 0] = 9
e = Tile(); got = e.read(big)
check("a sideways label on a large picture is read turned, in its tile only", e.keeps == 2 and any(g[1] == "PRESSURE" for g in got), (e.keeps, [g[1] for g in got]))
check("... and its lone characters are left out", not any(len(g[1]) == 1 for g in got), [g[1] for g in got])
e = Tile(); e.read(np.full((2000, 3000, 3), 255, np.uint8))
check("a large picture with no such label takes no extra pass", e.keeps == 0)

# ---- a line on its side, previewed: its box is tall, so a find in it is shown by the whole line, not by a slice across it
import acrpages as AG, inkbox as IB, picsize as PZ          # noqa: E402
tall = (100, 200, 124, 460)
f = AG.line_finds([(tall, "FEED LINE BRACKET", .9)], ["LINE"], np.full((600, 600), 255, np.uint8))
check("a find in a line on its side is boxed by the whole line", [x["box"] for x in f] == [tall], f)
check("a short upright word is not taken for one", not IB.on_side((0, 0, 14, 20), "II") and not IB.on_side((0, 0, 30, 22), "LINE"))
from PySide6.QtGui import QImage                          # noqa: E402
qi = QImage(600, 600, QImage.Format_RGB32); qi.fill(0xffffffff)
m = PZ.measure(qi, [(tall, "FEED LINE BRACKET", .9, "")])
check("... and its type size is measured across it", m and 20 <= m[0]["em"] <= 30, m)

print(f"PICTURN {sum(checks)} of {len(checks)} passed" if all(checks) else f"PICTURN FAIL {sum(checks)} of {len(checks)}")
sys.exit(0 if all(checks) else 1)
