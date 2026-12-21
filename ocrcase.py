"""4.278.0: a word read from a picture keeps its small letters (Nicholas 2026-12-21: "Finds need to be case sensitive.
TWAs was found but the panel says TWAS").

A small c, o, s, v, w, x or z has the same shape as its capital; only its height tells them apart, and the picture
reader can read TWAs as TWAS. fix(gray, text) measures the word's letters in the reader's word box: each such capital
that stands clearly shorter than the word's other capitals is put back small. A word with no other capital or digit to
measure against (SOW, CO) stays as read, and so does a word whose letters cannot be told apart in the box. The other
way too: a small c read where the picture shows a full capital (Ics over ICS) is put back to its capital. Rules only."""
import numpy as np

SAME_SHAPE = set("COSVWXZ")
SHORT = 0.86          # a small s is about 0.7 to 0.78 of a capital's height in common fonts; a capital S is 1.0 or more
MIN_CAP_PX = 8        # below this a capital and a small letter differ by a pixel or two: leave the reading alone


def _ink(gray):
    g = np.asarray(gray)
    if g.ndim == 3:
        g = g.mean(axis=2)
    lo, hi = float(g.min()), float(g.max())
    if hi - lo < 40:
        return None
    ink = g < (lo + hi) / 2
    if ink.mean() > 0.5:                 # light letters on a dark fill
        ink = ~ink
    return ink


def _runs(ink):
    """[(x0, x1, top, bottom)] for each run of columns with ink, left to right."""
    cols = ink.any(axis=0)
    out, x = [], 0
    n = len(cols)
    while x < n:
        if not cols[x]:
            x += 1
            continue
        x0 = x
        while x < n and cols[x]:
            x += 1
        rows = np.nonzero(ink[:, x0:x].any(axis=1))[0]
        out.append((x0, x, int(rows[0]), int(rows[-1])))
    return out


def word(img, box, text):
    """text of one word the reader boxed at (left, top, width, height) in img (gray or color), its letters measured."""
    x, y, w, h = (int(v) for v in box)
    return fix(img[max(0, y):y + h, max(0, x):x + w], text)


def fix(gray, text):
    """text with each same-shape capital put back small where the picture shows it short. Never raises."""
    try:
        return _fix(gray, text)
    except Exception:  # noqa: BLE001 - a reading is never lost to a measuring slip
        return text


def _is_ref(c):
    return (c.isupper() and c not in SAME_SHAPE) or c.isdigit()


def _fix(gray, text):
    chars = [c for c in text if not c.isspace()]
    if not any(c.upper() in SAME_SHAPE for c in chars) or not any(_is_ref(c) for c in chars) or np.asarray(gray).size == 0:
        return text
    ink = _ink(gray)
    if ink is None:
        return text
    runs = _runs(ink)
    whole = len(runs) == len(chars)
    if whole:
        refs = [r for c, r in zip(chars, runs) if _is_ref(c)]
        places = {i: runs[i] for i, c in enumerate(chars) if c.upper() in SAME_SHAPE}
    elif len(runs) >= 2 and chars[-1].upper() in SAME_SHAPE and chars[-2].isalnum() and any(_is_ref(c) for c in chars[:-1]):
        # letters touch somewhere: the last letter alone is still its own run (the plural s of TWAs, POCs)
        refs = runs[:-1]
        places = {len(chars) - 1: runs[-1]}
    else:
        return text
    if not refs:
        return text
    ref = max(r[3] - r[2] + 1 for r in refs)
    top, bottom = min(r[2] for r in refs), max(r[3] for r in refs)
    if ref < MIN_CAP_PX:
        return text
    flip = set()
    for i, r in places.items():
        h, c = r[3] - r[2] + 1, chars[i]
        if abs(r[3] - bottom) > 0.15 * ref:
            continue                                  # not standing on the word's line
        if c.isupper() and h < SHORT * ref and r[2] > top + 0.12 * ref:
            flip.add(i)                               # TWAS over a short s: TWAs
        elif c.islower() and h >= 0.95 * ref and r[2] <= top + 0.06 * ref and whole:
            flip.add(i)                               # Ics over a tall c: ICS (only where every letter is measured)
    if not flip:
        return text
    out, k = [], 0
    for ch in text:
        if ch.isspace():
            out.append(ch)
            continue
        out.append(ch.swapcase() if k in flip else ch)
        k += 1
    return "".join(out)
