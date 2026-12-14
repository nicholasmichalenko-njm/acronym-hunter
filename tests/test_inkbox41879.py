"""4.187.9: a find's box sits on its own ink in pictures the first boxes missed (his photos of 2026-12-14 12:24 MT: the
boxes "don't cover the whole candidate"). A reading's line box that also takes in the line below, or sits lower than the
letters, and light letters on a dark band (a title bar). Pictures drawn here; fictional words (the Kestrel program)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import inkbox as IB

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


FONT = ImageFont.load_default(size=40)
W, H = 1600, 200


def draw(lines, fg=0, bg=255):
    """lines: [(text, x, y)]. The picture and each line's ink box."""
    im = Image.new("L", (W, H), bg); d = ImageDraw.Draw(im)
    for t, x, y in lines:
        d.text((x, y), t, fill=fg, font=FONT)
    return np.array(im)


def ink_of(text, a, b, x, y):
    im = Image.new("L", (W, H), 255); d = ImageDraw.Draw(im)
    d.text((x + d.textlength(text[:a], font=FONT), y), text[a:b], fill=0, font=FONT)
    ys, xs = np.nonzero(np.array(im) < 128)
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def near(got, want, tol=4):
    return all(abs(g - w) <= tol for g, w in zip(got, want))


main = "Bus checkout, KMU KDLA/KDLE Electronics"
below = "Kestrel subsystem Initialization steps and checks"
x, y = 30, 40
whole = ink_of(main, 0, len(main), x, y)
h = whole[3] - whole[1]
g = draw([(main, x, y), (below, x + 120, y + h + 12)])
# the reading's line box: lower than the letters by a third of their height, and into the next line
box = (whole[0], whole[1] + h // 3, whole[2], whole[3] + h // 2 + 14)
for term in ("KMU", "KDLA", "KDLE"):
    a = main.index(term); b = a + len(term)
    want = ink_of(main, a, b, x, y)
    got = IB.tighten(g, box, main, a, b)
    check(f"{term}: on its own letters when the reading's box is low and takes in the next line", near(got, want), (got, want))

title = "Initial Lunar Checkout"
whole = ink_of(title, 0, len(title), x, y)
g2 = draw([(title, x, y)], fg=235, bg=70)                 # light letters on a dark band
box2 = (whole[0] - 6, whole[1] - 10, whole[2] + 6, whole[3] + 10)
for term in ("Lunar", "Initial"):
    a = title.index(term); b = a + len(term)
    want = ink_of(title, a, b, x, y)
    got = IB.tighten(g2, box2, title, a, b)
    check(f"{term}: on its own letters, light on dark", near(got, want), (got, want))

flat = np.full((H, W), 200, np.uint8)
check("a picture with no letters keeps the reading's box", IB.tighten(flat, box, main, 0, 3)[1] == box[1])

print(f"TEST INKBOX 41879 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
