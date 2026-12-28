"""How a paragraph or a cell with redlines is drawn, and where each letter shown comes from (4.354.0, RL-A, open item 275).

Line(text, marks, label)   the pieces to draw, in order: the customer's words, struck where a redline takes them out, our
                           words after them, and a comment's words highlighted. A mark may say how it looks: "tint" (what its words
                           are lit in; on no words, a small arrow stands at its place) and "ink" (another color of words)
  .source(at)              the letter of the customer's text at a place on the screen
  .shown(at)               the other way round
  .mark_at(at)             the redline at a place on the screen, or ""
Qt counts a letter outside the usual set as two, so places are counted its way. Paper is white in light and dark."""
from PySide6.QtGui import QColor, QFont, QTextCharFormat

import redlinedoc as RD
import redlinewrite as RW

INK, NOTE, LIT, PAPER = "#111111", "#FFE9A8", "#9CC4F5", "#FFFFFF"
HERE = "\u25be"                                  # a comment's place where it is on no words
COLORS = (("Red", "FF0000"), ("Blue", "1F4FD8"), ("Green", "0B7A3B"), ("Purple", "7E22CE"))   # for a customer's file with red of its own
ON_PAGE = {"FF0000": "#C00000"}                  # a red that reads on white


def width(t):
    return len(t) + sum(1 for c in t if c > "\uffff")


def _letters(t, units):
    """How many letters of t the first so many units are."""
    n = 0
    for c in t:
        units -= 2 if c > "\uffff" else 1
        if units < 0:
            break
        n += 1
    return n


class Piece:
    __slots__ = ("text", "at", "struck", "ours", "note", "on", "tint", "ink", "a", "b")

    def __init__(self, text, at=None, struck="", ours="", note="", on=(), tint="", ink=""):
        self.text, self.at, self.struck, self.ours, self.note = text, at, struck, ours, note
        self.on, self.tint, self.ink = tuple(on), tint, ink          # on: every mark here, one over another
        self.a = self.b = 0


class Line:
    def __init__(self, text, marks=(), label=""):
        self.text, self.pieces = text, []
        if label:
            self.pieces.append(Piece(label + "\u2002"))
        cuts = sorted({0, len(text)} | {x for m in marks for x in (m["s"], m["e"])})
        late = {}
        for m in marks:
            if m["kind"] in ("Insert", "Replace") or m.get("tint") and m["s"] == m["e"]:
                late.setdefault(m["e"], []).append(m)
        for i, a in enumerate(cuts):
            for m in late.get(a, ()):
                if m["kind"] == "Comment":
                    self.pieces.append(Piece(HERE, None, note=m["id"], on=(m["id"],), tint=m["tint"]))
                    continue
                sp = RW.gap(text, m) if m["kind"] == "Replace" else ""
                if sp:
                    self.pieces.append(Piece(sp))              # the space between the struck words and ours is no redline
                self.pieces.append(Piece(m["new"], None, ours=m["id"], on=(m["id"],), ink=m.get("ink", "")))
            b = cuts[i + 1] if i + 1 < len(cuts) else a
            if b > a:
                on = [m for m in marks if m["s"] <= a and b <= m["e"]]
                out, note = next((m for m in on if m["kind"] in ("Strike", "Replace")), {}), next((m for m in on if m["kind"] == "Comment"), {})
                self.pieces.append(Piece(text[a:b], a, struck=out.get("id", ""), note=note.get("id", ""), on=[m["id"] for m in on],
                                         tint=note.get("tint", ""), ink=out.get("ink", "")))
        pos = 0
        for p in self.pieces:
            p.a, p.b = pos, pos + width(p.text)
            pos = p.b
        self.spots = {m["id"]: m["s"] for m in marks}      # a comment on no words has no piece of its own

    def source(self, at):
        last = 0
        for p in self.pieces:
            if p.at is None:
                if at < p.b:
                    return last
                continue
            if at <= p.b:
                return p.at + _letters(p.text, max(0, at - p.a))
            last = p.at + len(p.text)
        return last

    def shown(self, at):
        end = 0
        for p in self.pieces:
            if p.at is not None and p.at <= at < p.at + len(p.text):
                return p.a + width(p.text[:at - p.at])
            end = p.b
        return end

    def mark_at(self, at):
        for p in self.pieces:
            if p.a < at < p.b or at == p.a and p.a < p.b:
                return p.struck or p.ours or p.note
        return ""

    def spans(self, mid):
        """[(start, end)] on the screen of one redline."""
        got = [(p.a, p.b) for p in self.pieces if mid in p.on]
        return got or ([(self.shown(self.spots[mid]),) * 2] if mid in self.spots else [])


def look(piece, color=RW.RED, lit="", base=None):
    """The format one piece is drawn in."""
    f = QTextCharFormat(base) if base is not None else QTextCharFormat()
    f.setForeground(QColor(INK))
    ink = QColor(piece.ink or ON_PAGE.get(color, "#" + color))
    if piece.struck:
        f.setForeground(ink); f.setFontStrikeOut(True)
    if piece.ours:
        f.setForeground(ink); f.setFontUnderline(True)
    if piece.note:
        f.setBackground(QColor(piece.tint or NOTE))
    if lit and lit in piece.on:
        f.setBackground(QColor(LIT))
    return f


def snap(text, at):
    """A place between two words: a click inside a word goes to its nearer end."""
    a = b = at
    word = lambda i: 0 <= i < len(text) and (text[i].isalnum() or text[i] in "_'\u2019")   # noqa: E731
    if not (word(at - 1) and word(at)):
        return at
    while word(a - 1):
        a -= 1
    while word(b):
        b += 1
    return a if at - a < b - at else b


def _one(t):
    """Text that stays in the paragraph it is in: Qt starts another one at each of these (4.359.0)."""
    return t.replace("\r", " ").replace("\n", "\u2028").replace("\u2029", "\u2028")


def write(cur, line, color, lit="", base=None, picture=None):
    """Draws a line at a cursor. picture(letter's place) gives the image format of a picture."""
    for p in line.pieces:
        f = look(p, color, lit, base)
        if RD.OBJ not in p.text or picture is None or p.at is None:
            cur.insertText(_one(p.text).replace(RD.OBJ, "\u25a3"), f)     # a letter stays one place in Qt
            continue
        run = ""
        for i, c in enumerate(p.text):
            if c != RD.OBJ:
                run += c
                continue
            if run:
                cur.insertText(_one(run), f)
            run = ""
            im = picture(p.at + i)
            if p.note:
                im.setBackground(f.background())
            cur.insertImage(im)
        if run:
            cur.insertText(_one(run), f)


def bold(size):
    f = QTextCharFormat()
    f.setFontWeight(QFont.Bold); f.setFontPointSize(size)
    return f
