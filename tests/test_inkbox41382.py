"""4.138.2: a find's box sits on its own ink (inkbox), not on its share of the line's letters. Pictures drawn here with
the picture library's own font; fictional words (the Kestrel program)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import inkbox as IB
import acrpages as AG

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


FONT = ImageFont.load_default(size=28)


def picture(text, x=30, y=20):
    im = Image.new("L", (1400, 80), 255)
    d = ImageDraw.Draw(im)
    d.text((x, y), text, fill=0, font=FONT)
    g = np.array(im)
    ys, xs = np.nonzero(g < 128)
    return g, (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)


def truth(text, a, b, x=30, y=20):
    """The ink of text[a:b] where the whole line is drawn: the ink of the line minus the ink outside a..b."""
    im = Image.new("L", (1400, 80), 255)
    d = ImageDraw.Draw(im)
    d.text((x + d.textlength(text[:a], font=FONT), y), text[a:b], fill=0, font=FONT)
    ys, xs = np.nonzero(np.array(im) < 128)
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)


def near(got, want, tol):
    return all(abs(g - w) <= tol for g, w in zip(got, want))


def spill(got, want):
    """How far the box goes past the find's own ink, left and right (pixels)."""
    return max(0, want[0] - got[0]), max(0, got[2] - want[2])


line = "Wide letters MMMM then the TT&C link to the MOC within limits"
g, box = picture(line)
for term in ("TT&C", "MOC", "MMMM"):
    a = line.index(term); b = a + len(term)
    want = truth(line, a, b)
    got = IB.tighten(g, box, line, a, b)
    per = (box[2] - box[0]) / len(line)
    rough = (box[0] + a * per, box[1], box[0] + b * per, box[3])
    check(f"{term}: the box sits on its ink (within 3 px each side)", near(got, want, 3), (got, want))
    check(f"{term}: it spills less than the share-of-letters box did", max(spill(got, want)) <= max(spill(rough, want)) and max(spill(got, want)) <= 3,
          (spill(got, want), spill(rough, want)))
line2 = "approved by (NASA) and the SE&I team"
g2, box2 = picture(line2)
a = line2.index("NASA"); want = truth(line2, a, a + 4)
got = IB.tighten(g2, box2, line2, a, a + 4)
check("a term inside brackets: the brackets are left out", got[0] >= want[0] - 3 and got[2] <= want[2] + 3, (got, want))
f = AG.line_finds([(box, line, 0.95)], ["MOC"], g)
check("line_finds puts the box on the ink when it has the picture", f and near(f[0]["box"], truth(line, line.index("MOC"), line.index("MOC") + 3), 3), f)
f0 = AG.line_finds([(box, line, 0.95)], ["MOC"])
check("... and keeps the share of the line without it (as before)", f0 and f0[0]["box"][1] == box[1] and f0[0]["box"][3] == box[3])
blank = np.full((80, 1400), 255, np.uint8)
check("no ink there (a reading the picture does not show): the box is left as it was",
      IB.tighten(blank, box, line, 5, 9) == (box[0] + 5 * (box[2] - box[0]) / len(line), box[1], box[0] + 9 * (box[2] - box[0]) / len(line), box[3]))
more = IB.tighten(g, box, line + " and more words here", 0, 4)     # 4.226.0: on the line's rows about the find (Wide: W's top)
check("a reading with more words than the ink has: on its line's rows", abs(more[1] - box[1]) <= 2 and abs(more[3] - box[3]) <= 2, more)
from PySide6.QtGui import QImage
q = QImage(g.tobytes(), g.shape[1], g.shape[0], g.shape[1], QImage.Format_Grayscale8).copy()
check("gray_of reads a picture as grey levels", np.array_equal(IB.gray_of(q), g))
k = sum(checks)
print(f"{k}/{len(checks)} passed")
sys.exit(0 if k == len(checks) else 1)
