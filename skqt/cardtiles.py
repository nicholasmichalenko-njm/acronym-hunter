"""CS-A (4.282.0; claude/stationkeeper-acronyms-direction.md, "The decision card built for speed"): the acronym decision
card's choices as small tiles, a line icon over a short word, one row per kind of choice with its heading on its own
line and a colored edge down the left. His words, 2026-12-21 17:21 MT: "I kind of like having all the buttons in a row for
each thing that they're doing, each category that they're in. Maybe they can be smaller. [...] icons in the buttons, so
people can associate with the icon quickly and the color quickly"; his card CS-Q1: "A: a row per kind, icons, color".

4.318.0 (his words 2026-12-23 11:46 MT: "Still relies alone on reading. I think some contrast for different tool categories
or maybe more prominent button designs with the text"; his card 11:51 MT: "B. Big four, then the rest"): a tile has a look.
BIG: the four used most, large, solid in their kind's color, white icon and words. LINE: the rest, smaller, the icon beside
one line of words on the kind's tint. TILE: as before (Author review, Edit the find's own choices). Never a term is red
(crit), not amber: amber sat too close to Add's orange.

Kinds and their colors (Blue and signal tokens, light and dark): Not a term here slate (head), Never a term red (crit),
Change the term blue (accent), Author review purple (cust, the page's author-review color); Add to effort list stays the
card's one orange (the primary button). Each tile's full name and what it does are in its hover; a choice that does not
apply to this find is greyed in its place, its hover saying why, never removed, so nothing moves from find to find.
Every color sits beside its words. Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QSizePolicy, QStyle, QStyleOptionButton, QVBoxLayout

from . import cardicons as CI, design as D

KINDS = {"here": ("head", "head_soft"), "never": ("crit", "crit_soft"), "change": ("accent", "accent_soft"),
         "review": ("cust", "cust_soft")}
SOLID = {"here": "#475569", "never": "#B91C1C", "change": "#1F5FAD", "review": "#7E22CE"}   # 4.318.0: under white, light and dark
ON_SOLID = "#FFFFFF"
COLS = 3                 # LINE tiles to a row at the default 410 px width (4.318.0; six TILEs before)
TILE_W, TILE_H = 56, 54  # 4.296.0 (his words 2026-12-22 14:09 MT: "Buttons are also cramped and crowded"): 50 by 50, 3 apart, before
TILE_GAP = 6
TILE_PT = 7.5
# look: (width, height, icon size, type size). BIG: four on one line; LINE: three; both with a scroll bar beside them too
TILE, BIG, LINE = "tile", "big", "line"
LOOKS = {TILE: (TILE_W, TILE_H, 18, TILE_PT), BIG: (90, 70, 24, 9.5), LINE: (121, 26, 15, 8)}
LINE_X = 7               # LINE: the icon's left edge, and the room between it and the words
ICON_Y, WORDS_Y = 5, 25    # the words get 28 px: two lines of the Windows type are 26 (the first PC build found 25 cut them off)


def colors(kind):
    t = D.tokens()
    fg, bg = KINDS[kind]
    return t[fg], t[bg]


def _style(kind, look=TILE):
    t = D.tokens()
    off = f"QPushButton:disabled{{background:{t['surface2']};color:{t['muted']};border:1px dashed {t['border']}}}"
    if look == BIG:
        c = SOLID[kind]
        return (f"QPushButton{{background:{c};color:{ON_SOLID};border:1px solid {c};border-radius:6px;padding:0}}"
                f"QPushButton:hover{{border:2px solid {t['text']}}}"
                f"QPushButton:pressed{{background:{QColor(c).darker(125).name()}}}" + off)
    fg, bg = colors(kind)
    c = fg.lstrip("#")
    edge = f"rgba({int(c[0:2], 16)},{int(c[2:4], 16)},{int(c[4:6], 16)},110)"   # a solid edge in its kind's color: it reads as a button
    return (f"QPushButton{{background:{bg};color:{fg};border:1px solid {edge};border-radius:5px;padding:0}}"
            f"QPushButton:hover{{border:1px solid {fg}}}"
            f"QPushButton:pressed{{background:{t['surface']}}}"
            + off)


class Tile(QPushButton):
    """One choice: its icon over its short word (words). Its text() is its full name (name), so a screen reader, a
    test and the hover read the whole name; only the tile shows the short word (call b)."""

    def __init__(self, kind, icon, words, name, says, on_click=None, look=TILE):
        super().__init__(name)
        self.look = look
        self.kind, self.icon_key, self.words, self.name, self.says = kind, icon, words, name, says
        self.now, self.heard = False, None                # heard: a longer name for a screen reader (the big ones, away from their heading)
        self.setFixedSize(*LOOKS[look][:2])
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet(_style(kind, look))
        self.setToolTip(tip(name, says))
        self.setAccessibleName(name)
        if on_click is not None:
            self.clicked.connect(lambda _c=False: on_click())

    def set_now(self, on):
        """4.317.0: this choice is the find's label now: a thicker outline and a check in the corner."""
        self.now = bool(on)
        self._say_name()
        self.update()

    def _say_name(self):
        self.setAccessibleName((self.heard or self.name) + (", its label now" if self.now else ""))

    def _paint_now(self, p, ink):
        p.setRenderHint(QPainter.Antialiasing)
        big = self.look == BIG and self.isEnabled()        # its white ring sits inside the color: at the edge it would melt into a white card
        p.setPen(QPen(QColor(ink), 2 if big else 3)); p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(self.rect().adjusted(3, 3, -4, -4) if big else self.rect().adjusted(1, 1, -2, -2), 5, 5)
        p.setPen(Qt.NoPen); p.setBrush(QColor(ink))
        x, y = (LINE_X, (self.height() - 14) // 2) if self.look == LINE else (self.width() - (19 if big else 17), 5 if big else 3)   # LINE: over its icon, clear of its words
        p.drawEllipse(x, y, 14, 14)
        mark = SOLID[self.kind] if big else D.tokens()["surface"]
        p.setPen(QPen(QColor(mark), 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPolyline([QPoint(x + 4, y + 7), QPoint(x + 6, y + 10), QPoint(x + 10, y + 4)])

    def setText(self, text):                               # the full name; the hover follows it
        super().setText(text)
        self.name, self.heard = text, None                # renamed: the new name is what is heard
        if hasattr(self, "says"):
            self.setToolTip(tip(text, self.says))
            self._say_name()

    def sizeHint(self):
        return QSize(*LOOKS[self.look][:2])

    def minimumSizeHint(self):
        return self.sizeHint()

    def fits(self):
        """Whether its words, as drawn, fit it."""
        return fits(self.words, self.font(), self.look)

    def paintEvent(self, _e):
        from . import cardicons as CI
        t = D.tokens()
        p = QPainter(self)
        opt = QStyleOptionButton(); self.initStyleOption(opt)
        opt.text = ""; opt.icon = __import__("PySide6.QtGui", fromlist=["x"]).QIcon()
        self.style().drawControl(QStyle.CE_PushButton, opt, p, self)     # the tile's face, from its style sheet
        ink = t["muted"] if not self.isEnabled() else ON_SOLID if self.look == BIG else colors(self.kind)[0]
        size = LOOKS[self.look][2]
        from .titlecase import tc                         # 4.290.0: the tile's words in title case, as every button
        words = tc(self.words)
        p.setFont(tile_font(self.font(), words, self.look))
        p.setPen(QColor(ink))
        icon = CI.pixmap(self.icon_key, ink, size)
        if self.look == LINE:
            if not self.now:
                p.drawPixmap(QRect(LINE_X, (self.height() - size) // 2, size, size), icon)
            p.drawText(QRect(size + 2 * LINE_X - 1, 0, words_w(LINE), self.height()), Qt.AlignVCenter | Qt.AlignLeft, words)
        elif self.look == BIG:                            # the icon and its words centered together
            words_h = (words.count("\n") + 1) * p.fontMetrics().lineSpacing()
            top = max(3, (self.height() - size - 3 - words_h) // 2)
            p.drawPixmap(QRect((self.width() - size) // 2, top, size, size), icon)
            p.drawText(QRect(1, top + size + 3, self.width() - 2, words_h), Qt.AlignHCenter | Qt.AlignTop, words)
        else:
            p.drawPixmap(QRect((self.width() - size) // 2, ICON_Y, size, size), icon)
            p.drawText(QRect(1, WORDS_Y, self.width() - 2, self.height() - WORDS_Y),
                       Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap, words)
        if self.now:
            self._paint_now(p, ink)
        p.end()


TIGHTEST = 90            # 4.290.0: a line in title case may be drawn with its letters up to 10% closer to fit the tile


def words_w(look):
    """The width a look has for its words."""
    w, _h, size, _pt = LOOKS[look]
    return w - size - 2 * LINE_X - 2 if look == LINE else w - 2


def tile_font(font, words, look=TILE):
    """The tile's type, its letters drawn a little closer when a line of its words (in title case) is wider than the
    tile, so a capital never pushes a word past the edge."""
    from PySide6.QtGui import QFontMetrics
    f = QFont(font) if font is not None else QFont(); f.setPointSizeF(LOOKS[look][3])
    if look == BIG:
        f.setWeight(QFont.DemiBold)
    for pct in range(100, TIGHTEST - 1, -2):
        f.setLetterSpacing(QFont.PercentageSpacing, pct)
        if all(QFontMetrics(f).horizontalAdvance(line) <= words_w(look) for line in str(words).split("\n")):
            return f
    return f


def fits(words, font=None, look=TILE):
    """Whether each line of a tile's words fits the tile at its type size (in title case, as drawn)."""
    from PySide6.QtGui import QFontMetrics
    from .titlecase import tc
    words = tc(str(words))
    f = tile_font(font, words, look)
    fm = QFontMetrics(f)
    lines = words.split("\n")
    _w, h, size, _pt = LOOKS[look]
    room = {TILE: TILE_H - WORDS_Y, BIG: h - size - 6, LINE: h - 2}[look]
    return all(fm.horizontalAdvance(line) <= words_w(look) for line in lines) and len(lines) * fm.lineSpacing() <= room


def tip(name, says):
    return f"{name}: {says}" if says else name


def grey(b, why):
    """Greyed in its place, its hover saying why (a choice that does not apply to this find)."""
    if b is None:
        return None
    try:
        b.setEnabled(False)
        b.setToolTip(f"{getattr(b, 'name', b.text())}: {why}")
    except RuntimeError:
        pass
    return b


def ungrey(b, says=None):
    if b is None:
        return None
    try:
        b.setEnabled(True)
        b.setToolTip(tip(getattr(b, "name", b.text()), getattr(b, "says", "") if says is None else says))
    except RuntimeError:
        pass
    return b


def row(col, kind, head, tiles):
    """A row of tiles under its heading; TILEs have a colored edge down the left, BIG and LINE tiles carry their kind's
    color themselves and take the full width. A narrower card wraps them, never cuts them off. Returns the row's frame."""
    from .adaptive import FlowLayout
    fg, _bg = colors(kind)
    w = QFrame(); w.setObjectName("tileRow")
    edge = all(b.look == TILE for b in tiles)
    w.setStyleSheet(f"QFrame#tileRow{{border:0;{f'border-left:3px solid {fg};' if edge else ''}background:transparent}}")
    v = QVBoxLayout(w); v.setContentsMargins(6 if edge else 0, 0, 0, 0); v.setSpacing(4)
    if head:
        h = QLabel(head); h.setObjectName("tileHead")
        h.setToolTip(__import__("skqt.partnames", fromlist=["x"]).choice_row(head))   # PN-A (4.291.0): a Choice Row names itself
        h.setStyleSheet(f"color:{fg};font-weight:600;font-size:8pt;border:0")
        v.addWidget(h)
    g = FlowLayout(); g.setSpacing(TILE_GAP)
    for b in tiles:
        g.addWidget(b)
    v.addLayout(g)
    w.head, w.flow = head, g
    w.tiles = list(tiles)
    col.addWidget(w)
    return w
