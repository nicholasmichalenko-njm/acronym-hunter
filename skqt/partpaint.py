"""Draws a Quick Part from partpicture's reading: white paper, its table with fills, merged cells and lines, its text at
its sizes, all to one scale so a small picture still shows the design. QP-3 (open item 269)."""
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPixmap, QTextCharFormat, QTextCursor, QTextDocument, QTextOption

import partpicture as PP

PAGE = 9360.0                   # twips across: 6.5 inches of text
PAD = 80.0
ALIGN = {"center": Qt.AlignHCenter, "right": Qt.AlignRight, "left": Qt.AlignLeft}


def _text(b, width):
    """One paragraph laid out at width points."""
    d = QTextDocument(); d.setDocumentMargin(0)
    o = QTextOption(ALIGN[b["align"]]); o.setWrapMode(QTextOption.WordWrap); d.setDefaultTextOption(o)
    d.setTextWidth(max(4.0, width))
    c = QTextCursor(d)
    base = QFont("Calibri"); base.setPixelSize(max(1, round(b["size"]))); d.setDefaultFont(base)
    for text, lk in ([("\u2022 ", {"size": b["size"]})] if b["list"] else []) + b["runs"]:
        f = QFont(lk.get("font") or "Calibri"); f.setPixelSize(max(1, round(lk.get("size") or 10)))
        f.setBold(bool(lk.get("bold"))); f.setItalic(bool(lk.get("italic")))
        cf = QTextCharFormat(); cf.setFont(f); cf.setForeground(QColor("#" + (lk.get("color") or "111111")))
        c.insertText(text, cf)
    return d


def _paint(p, blocks, x, y, width, floor):
    """The blocks from (x, y), in points; returns the y under them. p None measures only."""
    for b in blocks:
        if y > floor:
            break
        if b["kind"] == "p":
            d = _text(b, width)
            h = d.size().height()
            if b["picture"]:
                h = max(h, 36.0)
            if p is not None:
                if b["fill"]:
                    p.fillRect(QRectF(x, y, width, h), QColor("#" + b["fill"]))
                if b["picture"]:
                    p.setPen(QPen(QColor("#9aa3b2"), 1)); p.drawRect(QRectF(x, y, min(width, 90), h - 2))
                p.save(); p.translate(x, y); d.drawContents(p); p.restore()
            y += h + 2
            continue
        total = sum(b["cols"])
        k = min(width, total / 20.0) / total
        edge = [0.0]
        for c in b["cols"]:
            edge.append(edge[-1] + c * k)
        tops, pad = [y], PAD / 20.0
        for row in b["rows"]:
            h = 10.0
            for c in row:
                if not c["under"]:
                    w = edge[min(c["at"] + c["span"], len(edge) - 1)] - edge[c["at"]] - 2 * pad
                    h = max(h, _paint(None, c["blocks"], 0, 0, w, 1e9) + 2)
            tops.append(tops[-1] + h)
            if tops[-1] > floor:
                break
        for i, row in enumerate(b["rows"][:len(tops) - 1]):
            for c in row:
                if p is None or c["under"]:
                    continue
                last = i
                while last + 1 < len(tops) - 1 and any(o["under"] and o["at"] == c["at"] for o in b["rows"][last + 1]):
                    last += 1
                r = QRectF(x + edge[c["at"]], tops[i], edge[min(c["at"] + c["span"], len(edge) - 1)] - edge[c["at"]], tops[last + 1] - tops[i])
                if c["fill"]:
                    p.fillRect(r, QColor("#" + c["fill"]))
                p.setPen(QPen(QColor("#4b5563" if c["lines"] else "#d5dae1"), 0.7)); p.drawRect(r)
                _paint(p, c["blocks"], r.left() + pad, r.top() + 1, r.width() - 2 * pad, floor)
        y = tops[-1] + 4
    return y


def width_of(blocks):
    """How wide to look, in points: a narrow table fills the picture; anything else is a page's text width."""
    t = [sum(b["cols"]) for b in blocks if b["kind"] == "table"]
    only = t and all(b["kind"] == "table" or not b["runs"] for b in blocks)
    return max(1800.0, min(PAGE * 1.6, max(t))) / 20.0 if only else max([PAGE] + [min(PAGE * 1.6, x) for x in t]) / 20.0


def pixmap(blocks, width, height, ratio=1.0):
    """The picture, or None when there is nothing to draw."""
    if not blocks:
        return None
    pm = QPixmap(int(width * ratio), int(height * ratio)); pm.setDevicePixelRatio(ratio); pm.fill(QColor("#ffffff"))
    s = (width - 8) / width_of(blocks)
    p = QPainter(pm); p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
    p.translate(4, 4); p.scale(s, s)
    _paint(p, blocks, 0, 0, width_of(blocks), (height - 8) / s)
    p.end()
    return pm


def of_item(lib, item, width, height, ratio=1.0):
    """(picture, "word" or "sketch" or ""): Word's own when it has drawn this part, else drawn from the part's file."""
    import libpreview as LP
    png = LP.cached(lib, item)
    if png:
        pm = QPixmap(png)
        if not pm.isNull():
            pm = pm.scaled(int(width * ratio), int(height * ratio), Qt.KeepAspectRatio, Qt.SmoothTransformation); pm.setDevicePixelRatio(ratio)
            return pm, "word"
    try:
        pm = pixmap(PP.of_item(lib, item), width, height, ratio)
    except Exception:  # noqa: BLE001  a part that cannot be drawn shows its words
        import diag
        diag.swallowed()
        pm = None
    return pm, "sketch" if pm is not None else ""
