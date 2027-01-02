"""Boxes that sit on the find (4.138.2; Nicholas 2026-12-07: "The boxes need to be accurately over what the scan found
and not extend over other text not part of the candidate").

The picture reader gives one box per line of text. A term inside a line was boxed by its share of the line's letters
(a line of 40 letters, the term letters 10 to 14: the box from a quarter of the way along), which drifts in a
proportional font and spills onto the words beside it. Here the box is put on the ink itself: the line's columns with
ink are grouped into words at the widest gaps (as many words as the reading has), the term's words are taken, a term
inside a word (the NASA of "(NASA)") is cut from that word by its letters' ink where they stand apart, else by its
share of that word, and the box is trimmed to the ink's top and bottom. When the ink does not split into the reading's
words, the box is left as it was. Rules only (No AI); nothing leaves the PC."""
import re

import numpy as np

import inkwords


def gray_of(qimg):
    """A QImage as a 2-D array of grey levels (0 dark, 255 light), or None."""
    try:
        from PySide6.QtGui import QImage
        g = qimg.convertToFormat(QImage.Format_Grayscale8)
        w, h, bpl = g.width(), g.height(), g.bytesPerLine()
        if not w or not h:
            return None
        return np.frombuffer(bytes(g.constBits()), np.uint8).reshape(h, bpl)[:, :w].copy()
    except Exception:  # noqa: BLE001  no picture to measure: the boxes stay as they were
        return None


def _runs(cols):
    """(start, end) of each run of True in a 1-D array, end exclusive."""
    out, k, n = [], 0, len(cols)
    while k < n:
        if cols[k]:
            a = k
            while k < n and cols[k]:
                k += 1
            out.append((a, k))
        else:
            k += 1
    return out


def _split(runs, n):
    """The ink runs grouped into n words at the n - 1 widest gaps, or None when there are fewer runs than words or those
    gaps do not stand out from the gaps between letters (the reading and the ink do not match)."""
    if n < 1 or len(runs) < n:
        return None
    width = [runs[i + 1][0] - runs[i][1] for i in range(len(runs) - 1)]
    order = sorted(range(len(width)), key=lambda i: -width[i])
    gaps, rest = order[:n - 1], order[n - 1:]
    if gaps and rest and width[gaps[-1]] < width[rest[0]] + 2:
        return None                                       # the widest gaps are no wider than gaps between letters
    cut, out, a = sorted(gaps), [], 0
    for i in cut:
        out.append((runs[a][0], runs[i][1])); a = i + 1
    out.append((runs[a][0], runs[-1][1]))
    return out


_WIDTH = {c: 0.45 for c in ".,;:'\"!|()[]{}iljI\u2019"}
_WIDTH.update({c: 0.55 for c in "ftr-/"})


def _in_word(word_ink, letters, wa, wb, nchars, word=None):
    """The columns of characters wa to wb of a word of nchars characters: by the letters' own ink when it has one run
    per character, else by their share of the word."""
    x0, x1 = word_ink
    if len(letters) == nchars:
        return letters[wa][0], letters[wb - 1][1]
    if word is None or len(word) != nchars:
        per = (x1 - x0) / max(1, nchars)
        return x0 + wa * per, x0 + wb * per
    wt = [_WIDTH.get(ch, 1.25 if ch in "MWmw" else 0.85 if ch.islower() else 1.0) for ch in word]
    per = (x1 - x0) / max(1e-6, sum(wt))      # 4.226.0: ( and . are narrow, so (KDLA) and IPT. are cut by letter widths
    return x0 + sum(wt[:wa]) * per, x0 + sum(wt[:wb]) * per


def _band(ink, top, bottom):
    """The rows of the one line of letters the reading is about: the run of rows with ink (gaps of a row or two
    closed) holding the most ink between top and bottom, the reading's own box (4.187.9: a box lower than the letters,
    or one that takes in the line below, put the find's box between the lines)."""
    rows = ink.sum(axis=1)
    has = rows > max(1, ink.shape[1] // 400)
    gap = max(1, (bottom - top) // 12)
    runs, k = [], 0
    for a, e in _runs(has):
        if runs and a - runs[-1][1] <= gap:
            runs[-1] = (runs[-1][0], e)
        else:
            runs.append((a, e))
    if not runs:
        return None

    def mine(r):
        return int(rows[max(r[0], top):min(r[1], bottom)].sum())
    best = max(runs, key=mine)
    return best if mine(best) > 0 else None


def _line_only(ink, top, bottom):
    """The ink of the one line the reading is about, found strip by strip across the line (4.226.0; his words
    2026-12-18 17:38 MT: the boxes "are tall and appear wrong. They are not accurately over the text of the candidate").
    On a page turned a little (a scan) a long line rises across the page, so the reading's box is taller than its
    letters and the lines above and below reach into it: across the whole line the rows with ink run together, and a
    box took in two lines. In a strip a few letters wide the lines stand apart again. Each strip's line is taken where
    the line runs (a straight line through the strips' own choices), so a strip holding only the next line's letters
    gives nothing. None when there is no ink."""
    h, w = ink.shape
    sw = max(24, int(1.5 * max(1, bottom - top)))
    strips = []
    for x in range(0, w, sw):
        s = ink[:, x:x + sw]
        band = _band(s, top, bottom)
        rows = s.sum(axis=1)
        runs = [r for r in _closed(s, top, bottom)]
        strips.append((x, s, runs, band, int(rows[max(band[0], top):min(band[1], bottom)].sum()) if band else 0))
    pts = [((x + sw / 2), (b[0] + b[1]) / 2, m) for x, _s, _r, b, m in strips if b and m > 0]
    if not pts:
        return None
    xs, ys, ws = (np.array(v, float) for v in zip(*pts))
    k, c = 0.0, float(np.average(ys, weights=ws))
    for _ in range(3):                                    # a straight line through the strips, the stray ones left out
        if len(xs) >= 2 and np.ptp(xs) > 0:
            k, c = np.polyfit(xs, ys, 1, w=np.sqrt(ws))
        keep = np.abs(ys - (k * xs + c)) <= max(2, (bottom - top) / 4)
        if keep.all() or keep.sum() < 2:
            break
        xs, ys, ws = xs[keep], ys[keep], ws[keep]
    half = max(2, (bottom - top) / 2)
    out = np.zeros_like(ink)
    for x, s, runs, _b, _m in strips:
        mid = k * (x + sw / 2) + c
        near = [r for r in runs if abs((r[0] + r[1]) / 2 - mid) <= half]
        if near:
            r = min(near, key=lambda r: abs((r[0] + r[1]) / 2 - mid))
            r0, r1 = max(0, r[0] - 1), min(h, r[1] + 1)      # a row's thin edge of ink (a serif) stays
            out[r0:r1, x:x + sw] = s[r0:r1]
    return out if out.any() else None


def _closed(ink, top, bottom):
    """The runs of rows with ink, gaps of a row or two closed (as _band takes them)."""
    rows = ink.sum(axis=1)
    has = rows > max(1, ink.shape[1] // 400)
    gap = max(1, (bottom - top) // 12)
    runs = []
    for a, e in _runs(has):
        if runs and a - runs[-1][1] <= gap:
            runs[-1] = (runs[-1][0], e)
        else:
            runs.append((a, e))
    return runs


def on_side(box, text):
    """4.373.0: a line that runs up or down the picture (a sideways drawing, a label along a side)."""
    return len(text.strip()) >= 3 and box[3] - box[1] > 1.5 * (box[2] - box[0])


def _tall(ink, runs):
    """How tall the line's letters are: a Q's tail or a comma does not count."""
    got = [int(np.ptp(np.nonzero(ink[:, a:e].any(axis=1))[0])) + 1 for a, e in runs]
    return float(np.percentile(got, 60))


def tighten(gray, box, text, a, b):
    """The box of text[a:b] in a reading of one line at box (x0, y0, x1, y1), put on the ink; the share-of-letters box
    when the ink cannot be matched to the reading."""
    x0, y0, x1, y1 = box
    if on_side(box, text):                                # the words run along its height, either way: the whole line
        return tuple(box)
    per = (x1 - x0) / max(1, len(text))
    rough = (x0 + a * per, y0, x0 + b * per, y1)
    if gray is None or b <= a:
        return rough
    try:
        H, W = gray.shape
        pad = int((y1 - y0) * 0.6)                         # 4.187.9: room to find letters the reading's box cut through
        X0, Y0, X1, Y1 = max(0, int(x0)), max(0, int(y0) - pad), min(W, int(round(x1))), min(H, int(round(y1)) + pad)
        if X1 - X0 < 4 or Y1 - Y0 < 3:
            return rough
        crop = gray[Y0:Y1, X0:X1]
        lo, hi = int(crop.min()), int(crop.max())
        if hi - lo < 40:                                  # no contrast: nothing to measure
            return rough
        ink = crop < (lo + hi) / 2
        if ink.mean() > 0.5:                              # 4.187.9: light letters on a dark band (a title bar)
            ink = ~ink
        ink = _line_only(ink, int(y0) - Y0, int(round(y1)) - Y0)   # 4.226.0: only the line the reading is about
        if ink is None:
            return rough
        cols = ink.any(axis=0)
        runs = _runs(cols)
        words = [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]
        segs, said = _split(runs, len(words)), [text[p:q] for p, q in words]
        first = next(i for i, (s, e) in enumerate(words) if e > a)
        last = next(i for i, (s, e) in reversed(list(enumerate(words))) if s < b)
        if last < first:
            return rough
        segs = inkwords.fit(runs, said, _tall(ink, runs), first, last, segs) or segs     # 4.383.0 (D118): a word left out, or close gaps
        if segs is None:                                  # 4.187.9: the words cannot be told apart: at least on the line's rows
            wide = max(24, int(1.5 * (y1 - y0)))          # 4.226.0: the line's rows about the find, not across the page
            ys = np.nonzero(ink[:, max(0, int(rough[0]) - X0 - wide):max(1, int(round(rough[2])) - X0 + wide)].any(axis=1))[0]
            if not len(ys):
                ys = np.nonzero(ink.any(axis=1))[0]
            return (rough[0], Y0 + int(ys[0]), rough[2], Y0 + int(ys[-1]) + 1)

        def letters(i):
            s, e = segs[i]
            return [r for r in runs if r[0] >= s and r[1] <= e]

        ws, we = words[first]
        left = _in_word(segs[first], letters(first), max(0, a - ws), max(0, a - ws) + 1, we - ws, text[ws:we])[0]
        ws, we = words[last]
        right = _in_word(segs[last], letters(last), min(b, we) - ws - 1, min(b, we) - ws, we - ws, text[ws:we])[1]
        lx, rx = int(left), int(round(right))
        rows = ink[:, max(0, lx):max(lx + 1, rx)].any(axis=1)
        ys = np.nonzero(rows)[0]
        if not len(ys):
            return rough
        return (X0 + left, Y0 + int(ys[0]), X0 + right, Y0 + int(ys[-1]) + 1)
    except Exception:  # noqa: BLE001  a box that cannot be measured stays as it was
        return rough
