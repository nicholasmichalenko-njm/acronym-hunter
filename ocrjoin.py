"""A single letter read apart in the middle of a word (4.26.1; Nicholas's recording 2026-11-12 02:55: the S of DEFENSE
found as a term on large title type). On letter-spaced or very large type the reader can return one word as several
readings side by side: DEFEN, S, E. A lone letter then looks like a term. This joins a one-letter reading to the
readings it sits between, when all three are letters on one line and the gaps are smaller than a space between words.
Nothing else is joined: a letter after a number (5 A), a letter with a word space before it (Volume I, Section L) and a
letter at the end of a line stay as read. Rules only; standard library only.

without_holes(lines, before, bare): 4.379.0 (D108, 2). On a drawing, a hole's center lines are straight lines too: with them
taken out (app_gui.remove_lines), what is left of the circle is arcs, read as NI, NY or ON. Such a reading is left out."""

GAP = 0.35            # a gap under this share of the letter's height is inside a word


def _same_row(a, b):
    ha, hb = a[3] - a[1], b[3] - b[1]
    if ha <= 0 or hb <= 0 or not (0.6 <= ha / hb <= 1.7):
        return False
    over = min(a[3], b[3]) - max(a[1], b[1])
    return over >= 0.5 * min(ha, hb)


def _letters(s, last):
    s = str(s).strip()
    return bool(s) and (s[-1] if last else s[0]).isalpha()


def join_split_letters(lines):
    """lines: [(x0, y0, x1, y1, text, conf)]. Returns the same list with each one-letter reading that sits tight between
    two letter readings joined to them (box united, the lower confidence kept). The order of the rest is unchanged."""
    lines = list(lines)
    changed = True
    while changed:
        changed = False
        for i, ln in enumerate(lines):
            t = str(ln[4]).strip()
            if len(t) != 1 or not t.isalpha():
                continue
            h = ln[3] - ln[1]
            left = right = None
            for j, o in enumerate(lines):
                if j == i or not _same_row(ln, o):
                    continue
                if o[2] <= ln[0] + 0.1 * h and ln[0] - o[2] < GAP * h and _letters(o[4], True):
                    if left is None or o[2] > lines[left][2]:
                        left = j
                elif o[0] >= ln[2] - 0.1 * h and o[0] - ln[2] < GAP * h and _letters(o[4], False):
                    if right is None or o[0] < lines[right][0]:
                        right = j
            if left is None or right is None:
                continue
            a, b = lines[left], lines[right]
            joined = (min(a[0], ln[0]), min(a[1], ln[1], b[1]), max(b[2], ln[2]), max(a[3], ln[3], b[3]),
                      str(a[4]).rstrip() + t + str(b[4]).lstrip(), min(float(a[5]), float(ln[5]), float(b[5])))
            keep = [x for k, x in enumerate(lines) if k not in (i, left, right)]
            keep.insert(min(left, right, i), joined)
            lines = keep
            changed = True
            break
    return lines


def _through(gone, lo, hi):
    """Whether a line taken out runs the whole way across, in one of the columns lo to hi."""
    lo, hi = max(0, int(lo)), min(gone.shape[1], int(hi) + 1)
    return hi > lo and gone.shape[0] > 0 and bool((gone[:, lo:hi].mean(axis=0) > 0.9).any())


def without_holes(lines, before, bare, near=6):
    """The readings of the picture with its lines taken out, without those of a shape two lines crossed in: one line runs through
    the middle of the reading from edge to edge, and another crosses it there or at the reading's edge. No text is like that:
    a table's lines run around the words."""
    gone, out = before != bare, []
    for ln in lines:
        x0, y0, x1, y1 = (int(round(v)) for v in ln[:4])
        w, h = x1 - x0, y1 - y0
        box = gone[max(0, y0):y1, max(0, x0):x1]
        down = _through(box, w * 0.25, w * 0.75) and _through(gone[max(0, y0 - near):y1 + near, max(0, x0):x1].T, 0, h + 2 * near)
        across = _through(box.T, h * 0.25, h * 0.75) and _through(gone[max(0, y0):y1, max(0, x0 - near):x1 + near], 0, w + 2 * near)
        if not (down or across):
            out.append(ln)
    return out
