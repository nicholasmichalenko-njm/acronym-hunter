"""A fixed find keeps its box (his words 2026-12-21 16:29 MT: "And sometimes fixing and adding to the effort list the word
no longer has a box around it for me to select."). Edit the find on a decision card (a misread fixed, TWAS read as written
TWAs, or a find edited to a longer term, SDS to 18 SDS) lists the fixed term at that page, but the page's boxes come from
what the reading says (TWAS, or 18 and SDS on two readings), so no reading boxes the fixed term and the find's box was gone.
Now the find's own box (a picture) or its words (typed text) are kept with the effort as the fixed term, unless a reading
already boxes it there; Undo takes them away. Pictures use SF18's drawn boxes (acrpages.DRAWN); typed text keeps the span
and the words read there, and draws it only while the text still says them. Rules only (No AI); nothing leaves the PC."""
import acrpages as AG

SPANS = "acr_fixed_spans"        # page key -> [[term, start, end, words read]] for a find fixed in typed text


def _overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def keep(op, right, x, there=_overlaps):
    """Keeps the selected find x's box (or span) as the fixed term `right` on this page, unless one is `there` already.
    Returns the undo, or None."""
    s = op.session
    ws = getattr(s, "ws", None)
    if ws is None or not right or not x:
        return None
    key = op.key                                     # the page now: the card moves on before an Undo
    here = sorted(set(op.terms_here()) | {right})
    from skqt import acrpdfview as PD
    if PD.pictured(op) and x.get("box"):
        box = tuple(float(c) for c in PD.to_px(op, x["box"]))
        if any(f["term"] == right and there(f["box"], box)
               for f in AG.line_finds(PD.lines_px(op), here, getattr(op, "gray", None))):
            return None                              # a reading boxes it there already
        if any(d["term"] == right and there(d["box"], box) for d in AG.drawn(ws, key)):
            return None
        AG.add_drawn(ws, key, right, box)
        row = [right, list(box)]
        return lambda: _drop(ws, AG.DRAWN, key, row)
    if op.state == "text" and x.get("span"):
        a, b = x["span"]
        text = getattr(op, "src_text", "") or ""
        if any(f["term"] == right and f["span"][0] < b and a < f["span"][1] for f in AG.all_spans(text, here)):
            return None
        row = [right, int(a), int(b), text[a:b]]
        got = dict(ws.get(SPANS) or {})
        if row in got.get(key, []):
            return None
        got[key] = list(got.get(key, [])) + [row]
        ws.set(SPANS, got)
        return lambda: _drop(ws, SPANS, key, row)
    return None


# ------------------------------------------------------------------ 4.316.0: a box resized or drawn again
MOVED = "acr_redrawn_boxes"      # page key -> [[term, the box it had, the box drawn, page]]; pixels of the page's picture,
                                 # or on a Word file points on page `page` (else 0). With a fifth, the letters the find was
                                 # set to: the reading's box is off the page while those letters are boxed where he drew


def _over(a, b):
    """How much of the smaller of two boxes the other covers (0 to 1)."""
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    small = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))
    return w * h / small if w > 0 and h > 0 and small > 0 else 0.0


def _same(a, b):
    """How alike two boxes are (0 to 1): what they share, of all they cover."""
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    both = w * h if w > 0 and h > 0 else 0.0
    return both / max((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - both, 1e-9)


def redrawn(finds, ws, key, page=0):
    """The finds of a page, each one he drew again in the box he drew. In order, so a box drawn twice follows both; a find
    that is no longer where its old box was keeps its own."""
    try:
        rows = (ws.get(MOVED) or {}).get(key, []) if ws is not None else []
    except Exception:  # noqa: BLE001
        rows = []
    out = list(finds)
    for t, old, new, pg, *right in rows:
        if pg != page or (right and not any(f.get("term") == right[0] and f.get("box") and _over(f["box"], new) >= 0.5 for f in out)):
            continue
        at = [(_same(f["box"], old), k) for k, f in enumerate(out)
              if f.get("term") == t and f.get("box") and _over(f["box"], old) >= 0.5]
        if not at:
            continue
        k = max(at)[1]
        if right:
            del out[k]
        else:
            out[k] = dict(out[k], box=tuple(new))
    return out


def keep_new(op, term, x, box):
    """Keeps the box drawn (or resized) for the find x, now `term`, with the effort. Returns the undo, or None."""
    ws = getattr(op.session, "ws", None)
    if ws is None or not x or not x.get("box") or not box:
        return None
    if x["term"] == term:
        return _move(op, x, [term, x["box"], box])
    got = keep(op, term, dict(x, box=box), lambda a, b: _over(a, b) >= 0.5)           # set to other letters: a box of its own, or the reading's there
    if got is None:
        got = _move(op, x, [term, box, box])
    off = _move(op, x, [x["term"], x["box"], box], term)
    return lambda: [fn() for fn in (off, got) if fn]


def _move(op, x, row, *right):
    """Keeps one line of MOVED (term, old box, new box) for the page of the find x. Returns the undo, or None."""
    from skqt import acrpdfview as PD
    if PD.pictured(op):
        put, page = (lambda b: PD.to_px(op, b)), 0
    elif op.state == "pages" and x.get("page") is not None:
        page = x["page"]
        put = lambda b: op.doc_view.on_page(page, b)  # noqa: E731
    else:
        return None
    ws, key = op.session.ws, op.key
    row = [row[0]] + [[float(c) for c in put(b)] for b in row[1:]] + [page, *right]
    got = dict(ws.get(MOVED) or {})
    got[key] = list(got.get(key, [])) + [row]
    ws.set(MOVED, got)
    return lambda: _drop(ws, MOVED, key, row)


def _drop(ws, name, key, row):
    got = dict(ws.get(name) or {})
    rows = list(got.get(key, []))
    if row in rows:                                  # the last one: the same box may have been drawn before
        del rows[len(rows) - 1 - rows[::-1].index(row)]
    if rows:
        got[key] = rows
    else:
        got.pop(key, None)
    ws.set(name, got)


def with_spans(finds, ws, key, text, here):
    """The finds in typed text, and the span of each term fixed there that no find of the term covers, while the text
    there still reads as it did."""
    out = list(finds)
    try:
        rows = (ws.get(SPANS) or {}).get(key, []) if ws is not None else []
    except Exception:  # noqa: BLE001
        rows = []
    for t, a, b, read in rows:
        if t not in here or text[a:b] != read:
            continue
        if any(f["term"] == t and f["span"][0] < b and a < f["span"][1] for f in finds):
            continue
        out.append({"term": t, "span": (a, b), "conf": None, "line": read, "drawn": True})
    return sorted(out, key=lambda x: (x["span"][0], -x["span"][1]))


def spans_of(view, text):
    """The finds a page view of typed text shows: every term's places and the fixed ones kept there."""
    here = view.terms_here()
    return with_spans(AG.all_spans(text, here), view.session.ws, view.key, text, here)
