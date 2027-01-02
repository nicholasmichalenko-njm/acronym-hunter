"""The holes on a drawing (4.383.0, open item D118 (2)). A hole is a circle with its two center lines crossing in the middle.
The readers see its arcs as letters (NY, CIN, SP), on their first look at the picture too, so 4.379.0's rule on the picture
without its lines (ocrjoin.without_holes) caught only some.

holes(gray): where the holes are: [(x, y, radius)].
without(readings, gray): the readings, without those of nothing but holes: once the circles and their center lines are left
out, no ink is left where the reading is. A circle with words in it, a balloon with a number and a word beside a hole all
have ink of their own and stay. Rules only (numpy); nothing leaves the PC."""
import numpy as np

import imgops as IO

ARM = 13                 # pixels: a center line is at least this long each way it crosses
SMALL = 8                # pixels: a radius under this is a letter's size, not a hole's
ROUND = 0.86             # the share of the way round that must be drawn
MOST = 4000              # crossings looked at in one picture
_A = np.deg2rad([a for a in range(0, 360, 4) if min(a % 90, 90 - a % 90) > 9])      # not where the center lines are


def _ink(gray):
    return IO.adaptive_mean_inv(gray, 15, 10) > 0


def _crossings(ink):
    """Where a level stroke and an upright one cross: one point for each place."""
    bw = ink.astype(np.uint8) * 255
    both = (IO.open_(bw, ARM, 1) > 0) & (IO.open_(bw, 1, ARM) > 0)
    ys, xs = np.nonzero(both)
    out = {}
    for y, x in zip(ys.tolist(), xs.tolist()):
        for k in ((y // 6, x // 6), (y // 6 - 1, x // 6), (y // 6, x // 6 - 1), (y // 6 - 1, x // 6 - 1), (y // 6 - 1, x // 6 + 1)):
            if k in out:
                break
        else:
            k = (y // 6, x // 6)
        a = out.setdefault(k, [0, 0, 0]); a[0] += x; a[1] += y; a[2] += 1
        if len(out) > MOST:
            return []
    return [(a[0] / a[2], a[1] / a[2]) for a in out.values()]


def _ring(near, x, y, far):
    """The radius of the circle drawn round a point, or 0."""
    h, w = near.shape
    far = int(min(far, max(x, w - x, y, h - y)))
    if far <= SMALL:
        return 0
    r = np.arange(SMALL, far)
    px = np.rint(x + np.outer(np.cos(_A), r)).astype(int); py = np.rint(y + np.outer(np.sin(_A), r)).astype(int)
    ok = (px >= 0) & (px < w) & (py >= 0) & (py < h)
    hit = np.zeros(ok.shape, bool); hit[ok] = near[py[ok], px[ok]]
    share = hit.mean(axis=0)
    good = np.nonzero(share >= ROUND)[0]
    if not len(good):
        return 0
    end = good[0]                                # the first circle out from the middle, at the middle of its stroke
    while end + 1 < len(share) and share[end + 1] >= ROUND:
        end += 1
    return int(r[(good[0] + end) // 2]) if end - good[0] <= 14 else 0      # a dark patch is not a circle


def holes(gray):
    ink = _ink(gray)
    spots = _crossings(ink)
    if not spots:
        return []
    near = IO.dilate(ink.astype(np.uint8) * 255, 3, 3) > 0
    far, out = min(gray.shape[:2]) // 2, []
    for x, y in spots:
        r = _ring(near, x, y, far)
        if r and not any(abs(x - a) + abs(y - b) < 8 and abs(r - c) < 8 for a, b, c in out):
            out.append((x, y, r))
    return out


def _rest(gray, found):
    """The picture's ink without the holes: their circles and their center lines, as far as those usually run."""
    ink = _ink(gray)
    h, w = ink.shape
    for x, y, r in found:
        x0, x1, y0, y1 = max(0, int(x - r - 6)), min(w, int(x + r + 7)), max(0, int(y - r - 6)), min(h, int(y + r + 7))
        yy, xx = np.ogrid[y0:y1, x0:x1]
        d = np.hypot(yy - y, xx - x)
        ink[y0:y1, x0:x1][abs(d - r) <= 5] = False
        out, mid = int(r * 1.3 + 25), 4
        ink[max(0, int(y - mid)):int(y + mid + 1), max(0, int(x - out)):int(x + out + 1)] = False
        ink[max(0, int(y - out)):int(y + out + 1), max(0, int(x - mid)):int(x + mid + 1)] = False
    return ink


def without(readings, gray):
    """readings: [(x0, y0, x1, y1, ...)] in the picture's own pixels."""
    readings = list(readings)
    if not readings:
        return readings
    found = holes(gray)
    if not found:
        return readings
    ink, out = _rest(gray, found), []
    for ln in readings:
        x0, y0, x1, y1 = max(0, int(ln[0])), max(0, int(ln[1])), int(ln[2]) + 1, int(ln[3]) + 1
        on = any(x0 < x + r and x1 > x - r and y0 < y + r and y1 > y - r for x, y, r in found)
        left = int(np.count_nonzero(ink[y0:y1, x0:x1])) if on else 0
        if not on or left > max(6, 0.002 * (x1 - x0) * (y1 - y0)):
            out.append(ln)
    return out
