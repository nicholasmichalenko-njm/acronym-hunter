"""A picture on its side, or upside down, turned before it is read (4.373.0, PR-1 of open item 304, fault D98).

Both readers fail on a page that is not upright: on the sideways test drawing they read 4 of 129 words. When the second
reader's own words come out unsure (their mean confidence under LINE), a copy shrunk to LOOK pixels is read the four ways
round; the way with clearly more sure letters (BETTER times) wins, and both readers read the picture again that way. Each
box is put back on the picture as it is stored. A picture still under the line is named after the read (app_gui._POOR).
Tesseract's own direction finder is not used: it called an upright drawing upside down.

sure(words) -> mean confidence of [(word, confidence)], None under ENOUGH words
poor(words) -> True when sure() is under LINE
best(reader, rgb) -> quarter turns (numpy rot90, counterclockwise) that make the picture upright; 0 to leave it
back(box, k, w, h) -> a box on the turned picture, on the stored one (w by h)
Rules only (No AI); nothing leaves the PC."""
import numpy as np

import imgops as IO

LINE = 0.75          # the trial's failed picture was 0.68 and every other 0.86 to 0.96
LOOK = 1400          # pixels, the copy the four ways round are tried on
BETTER = 1.3         # how much better a way round must be than the way it is stored
ENOUGH = 4           # words before a mean says anything (a photo with a stray mark is not a badly read page)


def sure(words):
    cs = [c for _w, c in words or ()]
    return sum(cs) / len(cs) if len(cs) >= ENOUGH else None


def poor(words):
    s = sure(words)
    return s is not None and s < LINE


def _letters(lines):
    return sum(len(w) for ln in lines for w, c in ln[3] if c > 0.9 and len(w) > 2)


def best(reader, rgb):
    h, w = rgb.shape[:2]
    s = LOOK / max(h, w)
    small = IO.resize(rgb, size=(max(1, round(w * s)), max(1, round(h * s)))) if s < 1 else rgb
    got = [_letters(reader._pass(np.ascontiguousarray(np.rot90(small, k)))) for k in range(4)]
    k = max(range(4), key=lambda i: got[i])
    return k if got[k] and got[k] >= BETTER * got[0] else 0


def back(box, k, w, h):
    x0, y0, x1, y1 = box
    for i in range(k % 4, 0, -1):                    # undo one quarter turn at a time; tw: the width before this turn
        tw = w if i % 2 else h
        x0, y0, x1, y1 = tw - y1, x0, tw - y0, x1
    return (x0, y0, x1, y1)
