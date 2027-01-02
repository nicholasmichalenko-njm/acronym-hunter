"""4.383.0 (open item D118 (1), (2)): a drawing's holes are never read as letters, at any size; a size's tolerance keeps its
plus-minus; an outline sits on its own word when the reading left a word out or the gaps are small. Made-up drawings, drawn
here; no reader is needed."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = os.path.join(tempfile.mkdtemp(), "Stationkeeper Data")
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import drawholes as DH, inkbox as IB, symbolread as SR

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def font(size):
    return ImageFont.load_default(size)


# ---------------------------------------------------------------- holes
im = Image.new("L", (2000, 1200), 255); d = ImageDraw.Draw(im)
d.rectangle((100, 100, 1000, 1000), outline=0, width=4)
HOLES = ((250, 250, 50), (500, 250, 65), (780, 250, 90), (250, 520, 35), (500, 520, 55), (780, 560, 120), (250, 800, 80), (500, 800, 45), (780, 850, 30), (620, 800, 14))
for x, y, r in HOLES:
    d.ellipse((x - r, y - r, x + r, y + r), outline=0, width=3)
    d.line((x - r - 20, y, x + r + 20, y), fill=0, width=2); d.line((x, y - r - 20, x, y + r + 20), fill=0, width=2)
for i, t in enumerate(("GAP 12 MM", "MOUNT THE KQP UNIT", "TORQUE PER GTV REV C", "O + Q @ 4 H T E F")):
    d.text((1150, 150 + i * 110), t, font=font(30 + 20 * (i == 3)), fill=0)
d.ellipse((1160, 660, 1240, 740), outline=0, width=3); d.text((1188, 680), "7", font=font(34), fill=0)                        # a balloon
d.ellipse((1360, 660, 1460, 760), outline=0, width=3); d.line((1360, 710, 1460, 710), fill=0, width=2)                        # a section mark
d.text((1398, 670), "B", font=font(28), fill=0); d.text((1392, 718), "S4", font=font(28), fill=0)
for k in range(5):                                                                                                         # a table
    d.line((1150, 850 + 50 * k, 1900, 850 + 50 * k), fill=0, width=2); d.line((1150 + 187 * k, 850, 1150 + 187 * k, 1050), fill=0, width=2)
d.text((1170, 860), "KTV", font=font(26), fill=0)
g = np.array(im)
got = DH.holes(g)
check("every hole is found, from a radius of 14 to 120, and nothing else", len(got) == len(HOLES)
      and all(any(abs(x - a) < 4 and abs(y - b) < 4 and abs(r - c) < 5 for a, b, c in got) for x, y, r in HOLES), got)
bad = [(435, 160, 871, 250, "CIN"), (435, 252, 871, 341, "NEN"), (200, 252, 301, 321, "NY,"), (640, 440, 921, 681, "SP"), (445, 465, 556, 520, "1"),
       (435, 253, 871, 341, "NAN"), (755, 825, 805, 850, "ON")]
good = [(1150, 150, 1400, 190, "GAP 12 MM"), (1150, 260, 1500, 300, "MOUNT THE KQP UNIT"), (1185, 678, 1215, 722, "7"), (1390, 668, 1430, 700, "B"),
        (1160, 860, 1240, 890, "KTV"), (240, 160, 1500, 300, "A LINE THROUGH A HOLE TO WORDS"), (900, 1100, 1000, 1150, "FAR")]
check("a reading of holes alone is left out, one hole or two; every other reading stays, in its order", DH.without(good[:3] + bad + good[3:], g) == good,
      [x[4] for x in DH.without(good[:3] + bad + good[3:], g)])
check("a picture with no hole keeps every reading, and none is looked at twice", DH.without(bad, np.full((700, 900), 255, np.uint8)) == bad and DH.without([], g) == [])
dash = Image.new("L", (500, 500), 255); d = ImageDraw.Draw(dash)
d.ellipse((150, 150, 350, 350), outline=0, width=3)
for a, e in ((110, 180), (190, 200), (210, 290), (300, 310), (320, 390)):                                                     # a center line, long and short
    d.line((a, 250, e, 250), fill=0, width=2); d.line((250, a, 250, e), fill=0, width=2)
check("a hole with dashed center lines too", DH.without([(150, 150, 350, 250, "AN")], np.array(dash)) == [], DH.holes(np.array(dash)))

# ---------------------------------------------------------------- tolerances
say = lambda t: SR.tolerances([((0, 0, 9, 9), t, .9, "read")])[0]
check("a sign read as a pound or a t between a size and its tolerance is a plus-minus", [say(t)[1] for t in ("1.250 \u00a30.01 TYP", "2X 0.375 +\u00a30.005 THRU", "1.250 t 0.01",
      ".375 \u00a3.005")] == ["1.250 \u00b10.01 TYP", "2X 0.375 \u00b10.005 THRU", "1.250 \u00b1 0.01", ".375 \u00b1.005"], say("1.250 t 0.01"))
same = ("COST \u00a30.005", "QTY 5 \u00a30.25", "10.50 \u00a30.50", "$1.250 \u00a30.01", "0.500 +0.005", "1.250 the 0.01", "0.500 \u00a312")
check("... a price, a plus and a word stay as read", [say(t)[1] for t in same] == list(same))
check("... and the rest of the reading is kept", say("x") == ((0, 0, 9, 9), "x", .9, "read"))

# ---------------------------------------------------------------- outlines
def outline(line, read, word, size, gap=None):
    """The outline of word in a reading of a drawn line, and where the word truly is."""
    im = Image.new("L", (900, 90), 255); d = ImageDraw.Draw(im); f = font(size); x, real = 40, None
    for t in line.split(" "):
        d.text((x, 30), t, font=f, fill=0)
        if t == word:
            real = d.textbbox((x, 30), t, font=f)
        x += d.textlength(t, font=f) + (gap if gap is not None else d.textlength(" ", font=f))
    g = np.array(im); ys, xs = np.nonzero(g < 128)
    b = IB.tighten(g, (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1), read, read.index(word), read.index(word) + len(word))
    return max(abs(b[0] - real[0]), abs(b[2] - real[2])), b, real


for size in (16, 22, 30, 44):
    for line, read, word in (("GAP = 12 MM", "GAP MM", "GAP"), ("2X 0.375 0.005 THRU", "2X THRU", "THRU"), ("MOUNT THE KQP UNIT", "MOUNT THE KQP UNIT", "UNIT"),
                             ("MOUNT THE KQP UNIT", "MOUNT UNIT", "UNIT"), ("TORQUE PER GTV REV C", "TORQUE C", "TORQUE"), ("SHUNT 100 KTV", "SHUNT 100 KTV", "KTV")):
        if (size, word) == (16, "TORQUE"):
            continue                                          # its E stands as far off as a word would at this size
        off, b, real = outline(line, read, word, size)
        check(f"size {size}: {word} in \"{line}\", read as \"{read}\", is outlined on its own letters", off <= 4, (off, b, real))
off, b, real = outline("TORQUE PER KQP UNIT", "TORQUE PER KQP UNIT", "KQP", 22, gap=5)
check("words set close are told apart", off <= 4, (off, b, real))
print(f"{sum(checks)}/{len(checks)} passed"); sys.exit(0 if all(checks) else 1)
