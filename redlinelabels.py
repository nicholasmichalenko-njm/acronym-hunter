"""What Word shows but a paragraph's words do not hold (4.354.0, RL-A): the number before a numbered paragraph, a
heading's level from its style, and whether a run is red or struck through by its own format or its style's.
labels(paragraphs, styles, numbering) counts as Word does: one count for each list, a level starting over after a higher
one. Rules only (No AI); nothing leaves the PC."""
import re

from redlinemarks import W


def _val(el, tag, default=None):
    x = el.find(W + tag) if el is not None else None
    return default if x is None else x.get(W + "val", default)


def _styles(root):
    return {s.get(W + "styleId"): s for s in root.iter(W + "style")} if root is not None else {}


def _up(by, sid):
    """A style and those it is based on, nearest first."""
    seen = set()
    while sid in by and sid not in seen:
        seen.add(sid)
        yield by[sid]
        sid = _val(by[sid], "basedOn")


def heading_levels(root):
    """{style id: 1 to 9} for the heading styles, by Word's name for them or their outline level."""
    by, out = _styles(root), {}
    for sid in by:
        for s in _up(by, sid):
            m = re.match(r"(?i)heading ([1-9])$", _val(s, "name", "") or "")
            o = _val(s.find(W + "pPr"), "outlineLvl")
            if m or (o is not None and o.isdigit() and int(o) < 9):
                out[sid] = int(m.group(1)) if m else int(o) + 1
                break
    return out


def _roman(n):
    out = ""
    for v, r in ((1000, "m"), (900, "cm"), (500, "d"), (400, "cd"), (100, "c"), (90, "xc"), (50, "l"), (40, "xl"), (10, "x"),
                 (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
        while n >= v:
            out += r; n -= v
    return out


def shown(n, fmt):
    if fmt in ("lowerLetter", "upperLetter") and n > 0:
        s = chr(97 + (n - 1) % 26) * ((n - 1) // 26 + 1)
        return s.upper() if fmt == "upperLetter" else s
    if fmt in ("lowerRoman", "upperRoman") and n > 0:
        return _roman(n).upper() if fmt == "upperRoman" else _roman(n)
    if fmt == "decimalZero":
        return f"{n:02d}"
    return "" if fmt == "none" else str(n)


class _Lists:
    def __init__(self, root, styles):
        self.by = styles
        self.abs = {a.get(W + "abstractNumId"): a for a in root.iter(W + "abstractNum")}
        self.nums = {n.get(W + "numId"): n for n in root.iter(W + "num")}

    def base(self, num, hops=0):
        n = self.nums.get(num)
        aid = _val(n, "abstractNumId")
        a = self.abs.get(aid)
        link = _val(a, "numStyleLink")
        if link and hops < 5:                         # a list style: its own list defines the levels
            np = self.by[link].find(f"{W}pPr/{W}numPr") if link in self.by else None
            if _val(np, "numId") in self.nums and _val(np, "numId") != num:
                return self.base(_val(np, "numId"), hops + 1)
        return aid

    def level(self, num, il):
        """(format, text, start, start over at this number for this list or None)."""
        n, a = self.nums[num], self.abs.get(self.base(num))
        ov = next((o for o in n.iter(W + "lvlOverride") if o.get(W + "ilvl") == str(il)), None)
        lvl = ov.find(W + "lvl") if ov is not None else None
        if lvl is None and a is not None:
            lvl = next((x for x in a.iter(W + "lvl") if x.get(W + "ilvl") == str(il)), None)
        if lvl is None:
            return None
        so = _val(ov, "startOverride")
        return (_val(lvl, "numFmt", "decimal"), _val(lvl, "lvlText", "") or "", int(_val(lvl, "start", "1") or 1),
                int(so) if so is not None else None, lvl.find(W + "isLgl") is not None)

    def over(self, num, il):
        """The level starts over after one above this (0: never), Word's "Restart list after"; else after any level above it."""
        a = self.abs.get(self.base(num))
        r = next((_val(x, "lvlRestart") for x in a.iter(W + "lvl") if x.get(W + "ilvl") == str(il)), None) if a is not None else None
        return int(r) if r is not None and r.isdigit() else il

    def by_style(self, num, sid):
        """The level a style is tied to in its list."""
        a = self.abs.get(self.base(num))
        lv = next((x for x in a.iter(W + "lvl") if _val(x, "pStyle") == sid), None) if a is not None else None
        return int(lv.get(W + "ilvl")) if lv is not None else None


def _number_of(p, lists, by):
    ppr = p.find(W + "pPr")
    np = ppr.find(W + "numPr") if ppr is not None else None
    num, il = _val(np, "numId"), _val(np, "ilvl")
    sid = _val(ppr, "pStyle")
    if num is None:
        for s in _up(by, sid):
            np2 = s.find(f"{W}pPr/{W}numPr")
            if _val(np2, "numId") is not None:
                num = _val(np2, "numId")
                tied = lists.by_style(num, s.get(W + "styleId")) if num in lists.nums else None
                il = il if il is not None else (str(tied) if tied is not None else _val(np2, "ilvl", "0"))
                break
    return (num, int(il or 0)) if num and num != "0" and num in lists.nums else None


def labels(paras, styles, numbering):
    """{paragraph number: "3.2(a)"}, a bullet as a dot. Paragraphs with no number are left out."""
    if numbering is None:
        return {}
    by = _styles(styles)
    lists, counts, begun, out = _Lists(numbering, by), {}, set(), {}
    for n, p in enumerate(paras):
        got = _number_of(p, lists, by)
        lv = lists.level(*got) if got else None
        if lv is None:
            continue
        num, il = got
        fmt, text, start, over, legal = lv
        c = counts.setdefault(lists.base(num), {})
        if over is not None and (num, il) not in begun:
            c[il] = over
        else:
            c[il] = c[il] + 1 if il in c else start
        begun.add((num, il))
        for k in [k for k in c if k > il and il < lists.over(num, k)]:
            del c[k]
        if fmt == "bullet":
            out[n] = "\u2022"
            continue

        def one(m, num=num, c=c, legal=legal):
            k = int(m.group(1)) - 1
            f = lists.level(num, k)
            if f is None:
                return ""
            return shown(c.get(k, f[2]), "decimal" if legal and f[0] != "none" else f[0])
        got = re.sub(r"%([1-9])", one, text).strip()
        if got:
            out[n] = got
    return out


_ON = lambda el: el is not None and (el.get(W + "val") or "1").lower() not in ("0", "false", "off")   # noqa: E731


def is_red(hexcolor):
    if not re.fullmatch(r"[0-9A-Fa-f]{6}", hexcolor or ""):
        return False
    r, g, b = (int(hexcolor[i:i + 2], 16) for i in (0, 2, 4))
    return r >= 0xB0 and g <= 0x60 and b <= 0x60


class Look:
    """How a run looks: "red", "struck", "red and struck" or "", from its own format, else its styles'."""
    def __init__(self, styles):
        self.by, self.kept = _styles(styles), {}

    def _style(self, sid):
        if sid not in self.kept:
            color = strike = None
            for s in _up(self.by, sid):
                r = s.find(W + "rPr")
                color, strike = self._of(r, color, strike)
            self.kept[sid] = (color, strike)
        return self.kept[sid]

    @staticmethod
    def _of(rpr, color, strike):
        if rpr is not None:
            color = color if color is not None else _val(rpr, "color")
            s = [rpr.find(W + t) for t in ("strike", "dstrike")]
            if strike is None and any(x is not None for x in s):
                strike = any(_ON(x) for x in s)
        return color, strike

    def raw(self, p, r):
        """(the run's color or None, struck or not), from its own format, else its styles'."""
        rpr = r.find(W + "rPr")
        color, strike = self._of(rpr, None, None)
        for sid in (_val(rpr, "rStyle"), _val(p.find(W + "pPr"), "pStyle")):
            if sid:
                c, s = self._style(sid)
                color, strike = (c if color is None else color), (s if strike is None else strike)
        return color, bool(strike)

    def how(self, p, r):
        color, strike = self.raw(p, r)
        return " and ".join(w for w, on in (("red", is_red(color)), ("struck", strike)) if on)
