"""How large a picture's text is when printed (4.323.0, GV-1; graphics direction page, "Graphics Review, a round you can
trust: the design", 4). Stationkeeper only: Check Picture in Graphics Review (skqt/inappcheck.py) outlines the lines
smaller than the effort's smallest graphic text.

An estimate, always shown as one: the reader's box is only near the letters, so the height of the line's ink is
measured, and how much of the type size that is depends on the letters (capitals, a tail as in g, neither). Within 1 pt
of the limit it says to check by eye. Rules only; nothing is saved."""
import math

import inkbox
import prodrules as PRL

WIDTHS = (("full", "Full Width"), ("half", "Half Width"), ("turned", "Sideways Page"))
CAP, LOW, TAIL = 0.73, 0.54, 0.21                        # of the type size: capitals and digits, small letters, a tail
TALL = set("bdfhklt0123456789()[]{}|/\\!?&%$#@'\"")
TAILS = set("gjpqyQ()[]{}|/\\,;$@")
SURE = 0.5                                               # a reading less sure than this is not measured


def _num(v, d):
    try:
        return float(v)
    except (TypeError, ValueError):
        return d


def page(std):
    """(text width, text height) of the effort's page, inches."""
    v = (std or {}).get("variables") or {}
    w, h = PRL.PAGE_SIZES.get(v.get("paper") or "Letter", PRL.PAGE_SIZES["Letter"])
    m = {s: _num(v.get("margin_" + s), 1.0) for s in ("left", "right", "top", "bottom")}
    return max(1.0, w - m["left"] - m["right"]), max(1.0, h - m["top"] - m["bottom"])


def widths(std):
    """{key: (width in inches, the most height)}: across the page, half of it, or on a page turned sideways."""
    w, h = page(std)
    return {"full": (w, h), "half": (w / 2, h), "turned": (h, w)}


def printed_width(std, key, pw, ph):
    """How wide a picture of pw by ph pixels prints: the width picked, less when it would run off the page's height."""
    ways = widths(std)
    w, h = ways.get(key) or ways["full"]
    return min(w, h * pw / ph) if pw and ph else w


def _share(text):
    """How much of the type size the ink of these letters stands."""
    top = CAP if any(c.isupper() or c in TALL for c in text) else LOW
    return top + (TAIL if any(c in TAILS for c in text) else 0)


def _same(p, q):
    """The same line, read by two passes."""
    w, h = min(p[2], q[2]) - max(p[0], q[0]), min(p[3], q[3]) - max(p[1], q[1])
    return w > 0 and h > 0 and w * h > 0.5 * min((p[2] - p[0]) * (p[3] - p[1]), (q[2] - q[0]) * (q[3] - q[1]))


def measure(qimg, readings):
    """[{"box", "text", "em"}]: each line read on the picture, with its type size in the picture's pixels. readings:
    [(box, text, confidence, how)] in the same pixels (app_gui.scan_readings)."""
    gray = inkbox.gray_of(qimg)
    out = []
    for box, text, conf, _how in readings or []:
        text = str(text).strip()
        if conf < SURE or sum(c.isalnum() for c in text) < 2 or any(_same(o["box"], box) for o in out):
            continue
        if inkbox.on_side(box, text):                    # 4.373.0: a line on its side is as tall as its box is wide
            if box[2] - box[0] >= 3:
                out.append({"box": tuple(box), "text": text, "em": (box[2] - box[0]) / 0.9})
            continue
        x0, y0, x1, y1 = inkbox.tighten(gray, box, text, 0, len(text))
        if y1 - y0 < 3:
            continue
        loose = (y0, y1) == (box[1], box[3])             # the ink could not be told: a line box is about nine tenths
        out.append({"box": (x0, y0, x1, y1), "text": text, "em": (y1 - y0) / (0.9 if loose else _share(text))})
    return out


def points(line, ppi):
    return line["em"] / float(ppi) * 72.0


def small(lines, ppi, limit):
    """The lines that look smaller than limit points: [{"box", "text", "pt", "eye"}]; eye: too near the limit to say."""
    limit = _num(limit, 0)
    out = []
    for ln in lines if limit and ppi else []:
        pt = points(ln, ppi)
        if pt < limit - 0.1:
            out.append({"box": ln["box"], "text": ln["text"], "pt": pt, "eye": limit - pt <= 1})
    return out


def _say(pt):
    return "%g" % (math.floor(pt * 2 + 1e-6) / 2)         # to the half point below, so it never reads as the limit


def tip(s, width, limit):
    return "About %s pt when printed %s in wide; the smallest allowed is %g pt%s" % (
        _say(s["pt"]), "%g" % round(width, 2), _num(limit, 0), ". Check by eye." if s["eye"] else "")
