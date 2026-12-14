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


def _in_word(word_ink, letters, wa, wb, nchars):
    """The columns of characters wa to wb of a word of nchars characters: by the letters' own ink when it has one run
    per character, else by their share of the word."""
    x0, x1 = word_ink
    if len(letters) == nchars:
        return letters[wa][0], letters[wb - 1][1]
    per = (x1 - x0) / max(1, nchars)
    return x0 + wa * per, x0 + wb * per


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


def tighten(gray, box, text, a, b):
    """The box of text[a:b] in a reading of one line at box (x0, y0, x1, y1), put on the ink; the share-of-letters box
    when the ink cannot be matched to the reading."""
    x0, y0, x1, y1 = box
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
        band = _band(ink, int(y0) - Y0, int(round(y1)) - Y0)
        if band is None:
            return rough
        ink = ink.copy(); ink[:band[0]] = False; ink[band[1]:] = False     # only the line the reading is about
        cols = ink.any(axis=0)
        runs = _runs(cols)
        words = [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]
        segs = _split(runs, len(words))
        if segs is None:                                  # 4.187.9: the words cannot be told apart: at least on the line's rows
            return (rough[0], Y0 + band[0], rough[2], Y0 + band[1])
        first = next(i for i, (s, e) in enumerate(words) if e > a)
        last = next(i for i, (s, e) in reversed(list(enumerate(words))) if s < b)
        if last < first:
            return rough

        def letters(i):
            s, e = segs[i]
            return [r for r in runs if r[0] >= s and r[1] <= e]

        ws, we = words[first]
        left = _in_word(segs[first], letters(first), max(0, a - ws), max(0, a - ws) + 1, we - ws)[0]
        ws, we = words[last]
        right = _in_word(segs[last], letters(last), min(b, we) - ws - 1, min(b, we) - ws, we - ws)[1]
        lx, rx = int(left), int(round(right))
        rows = ink[:, max(0, lx):max(lx + 1, rx)].any(axis=1)
        ys = np.nonzero(rows)[0]
        if not len(ys):
            return rough
        return (X0 + left, Y0 + int(ys[0]), X0 + right, Y0 + int(ys[-1]) + 1)
    except Exception:  # noqa: BLE001  a box that cannot be measured stays as it was
        return rough
