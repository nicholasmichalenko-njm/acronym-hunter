"""4.226.0: a find's box on a slightly turned page (a scan) sits on its own line. Nicholas 2026-12-18 17:38 MT: "The
selection boxes over the preview for acronyms are tall and appear wrong. They are not accurately over the text of the
candidate they are for". On a page turned by half a degree a long line rises across the page, so its reading's box is
taller than its letters and the lines above and below reach into it: the rows with ink ran together and a box took in
two lines. Pictures drawn here; fictional words (the Kestrel program)."""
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


def font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf"):
        if os.path.isfile(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size=size)


F = font(30)
LINES = ["DejaVu Sans: The Kestrel KMU sends telemetry to the MOC every orbit while the",
         "TT&C link (KDLA) stays up during the Gyro checks and the PDR closes before the CDR",
         "is held by the IPT. Each ICD names the KMU and the GSE on every page of it."]
W, H, X, Y0, STEP = 1700, 260, 30, 40, 40          # single spacing: the lines nearly touch
TURN = 0.6                                         # degrees, as a page fed a little crooked


def picture(parts):
    """parts: [(line index, start, end)] drawn black on white, then the whole page turned."""
    im = Image.new("L", (W, H), 255); d = ImageDraw.Draw(im)
    for i, a, b in parts:
        t = LINES[i]
        d.text((X + d.textlength(t[:a], font=F), Y0 + i * STEP), t[a:b], fill=0, font=F)
    return np.array(im.rotate(TURN, resample=Image.BICUBIC, fillcolor=255))


def ink_box(g):
    ys, xs = np.nonzero(g < 128)
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


page = picture([(i, 0, len(t)) for i, t in enumerate(LINES)])
readings = [(ink_box(picture([(i, 0, len(t))])), t, 0.95) for i, t in enumerate(LINES)]
check("the page is as meant: each reading's box reaches the next line",
      all(readings[i][0][3] >= readings[i + 1][0][1] - 4 for i in range(len(LINES) - 1)), [r[0] for r in readings])

for i, t in enumerate(LINES):
    for term in ("KMU", "MOC", "TT&C", "KDLA", "PDR", "CDR", "IPT", "ICD", "GSE"):
        k = t.find(term)
        if k < 0:
            continue
        want = ink_box(picture([(i, k, k + len(term))]))
        got = IB.tighten(page, readings[i][0], t, k, k + len(term))
        tall = got[3] - got[1]
        check(f"line {i + 1} {term}: one line tall", tall <= (want[3] - want[1]) + 6, (got, want))
        check(f"line {i + 1} {term}: on its own letters", all(abs(g - w) <= 6 for g, w in zip(got, want)), (got, want))

# His case was a graphic (2026-12-18 17:51 MT: "It was on a graphic"): a label sitting on a connector line, a line close
# under the words, and a reading whose box takes in the line. The box stays on the label's letters.
G = font(22)
label = "SEIT reviews IPT outputs"
gim = Image.new("L", (900, 120), 255); gd = ImageDraw.Draw(gim)
gd.text((120, 37), label, fill=0, font=G); gd.line((40, 60, 860, 60), fill=0, width=2)
gg = np.array(gim)
lb = gd.textbbox((120, 37), label, font=G)
gbox = (lb[0], lb[1] - 1, lb[2], 63)                 # the reader's box reaches the line
for term in ("SEIT", "IPT"):
    k = label.index(term)
    one = Image.new("L", (900, 120), 255); od = ImageDraw.Draw(one)
    od.text((120 + od.textlength(label[:k], font=G), 37), term, fill=0, font=G)
    want = ink_box(np.array(one))
    got = IB.tighten(gg, gbox, label, k, k + len(term))
    check(f"graphic, {term} on a connector line: the line is left out", got[3] <= want[3] + 2 and abs(got[1] - want[1]) <= 3, (got, want))
    check(f"graphic, {term}: on its own letters", all(abs(g - w) <= 4 for g, w in zip(got, want)), (got, want))

f = AG.line_finds(readings, ["KMU"], page)
check("line_finds puts each KMU on its own line", len(f) == 2 and all(x["box"][3] - x["box"][1] < 40 for x in f),
      [x["box"] for x in f])

print(f"TEST INKBOX 42260 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
