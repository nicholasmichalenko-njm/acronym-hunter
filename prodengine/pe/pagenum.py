"""How a page number reads (4.349.0, XP-1 of open item 272): one reader for the samples the app draws and for the drafts it
checks.

  text(n, fmt)                 a number as Word writes it: 4, iv, IV, d, D
  heads(std)                   how the standard numbers the headings a section number comes from: {level: (format, start)}
  doc_heads(pkg)               the same, read from a Word file; a heading with no number is not in it
  read(numbers, n, ch, heads)  page n of a part: "ii", "4-39", "I-4", "A-1"
  hand(p)                      a section number put in beside the page number by hand, in one paragraph of a footer

The section part of a page number is always the heading's own number (Word gives it no format of its own), so I-4 needs
headings numbered I, II, III. Rules only; nothing leaves the PC."""
import re

from prodengine.engine.ops import word_ops as WO
from prodengine.engine.ordered import q
from prodengine.engine.pkg import NS
from prodengine.pe import rules as R

_ROMAN = ((1000, "m"), (900, "cm"), (500, "d"), (400, "cd"), (100, "c"), (90, "xc"), (50, "l"), (40, "xl"), (10, "x"),
          (9, "ix"), (5, "v"), (4, "iv"), (1, "i"))
DEFAULT = {int(s[-1]): (f, 1) for s, f, *_x in WO.HEADING_LEVELS}


def text(n, fmt="decimal"):
    n = int(n)
    if fmt in ("lowerRoman", "upperRoman"):
        s = ""
        for v, r in _ROMAN:
            while n >= v:
                s += r; n -= v
        return s.upper() if fmt == "upperRoman" else s
    if fmt in ("lowerLetter", "upperLetter") and n > 0:
        s = chr(97 + (n - 1) % 26) * ((n - 1) // 26 + 1)
        return s.upper() if fmt == "upperLetter" else s
    return str(n)


def heads(std):
    out = dict(DEFAULT)
    hn = (std or {}).get("heading_numbering") or {}
    if hn.get("on"):
        for lv in hn.get("levels") or []:
            m = re.fullmatch(r"Heading (\d)", str(lv.get("style") or ""))
            if m:
                out[int(m.group(1))] = (lv.get("fmt") or "decimal", int(lv.get("start") or 1))
    return out


def doc_heads(pkg):
    sp, np = pkg.word_part("/styles"), pkg.word_part("/numbering")
    if not sp or not np:
        return {}
    sroot, nroot, out = pkg.tree(sp), pkg.tree(np), {}
    nums = {n.get(q("numId")): n for n in nroot.findall("w:num", NS)}
    absn = {a.get(q("abstractNumId")): a for a in nroot.findall("w:abstractNum", NS)}
    for k in range(1, 10):
        st = WO.find_style(sroot, f"Heading {k}")
        pr = st.find("w:pPr/w:numPr", NS) if st is not None else None
        nid = pr.find("w:numId", NS) if pr is not None else None
        num = nums.get(nid.get(q("val"))) if nid is not None else None
        a = absn.get(num.find("w:abstractNumId", NS).get(q("val"))) if num is not None else None
        if a is None:
            continue
        il = pr.find("w:ilvl", NS)
        want = il.get(q("val")) if il is not None else "0"
        lvl = next((x for x in a.findall("w:lvl", NS) if x.find("w:pStyle", NS) is not None and x.find("w:pStyle", NS).get(q("val")) == st.get(q("styleId"))),
                   next((x for x in a.findall("w:lvl", NS) if x.get(q("ilvl")) == want), None))
        if lvl is None:
            continue
        f, s = lvl.find("w:numFmt", NS), lvl.find("w:start", NS)
        out[k] = (f.get(q("val")) if f is not None else "decimal", int(s.get(q("val"))) if s is not None else 1)
    return out


def section(level, n, hd=None):
    """The number of the nth heading of a level."""
    fmt, start = (hd or DEFAULT).get(int(level)) or DEFAULT.get(int(level), ("decimal", 1))
    return text(n + start - 1, fmt)


def read(numbers, n, chapter=1, hd=None):
    if not numbers or not numbers.get("fmt"):
        return ""
    s = text(n + int(numbers.get("start_at") or 1) - 1, numbers["fmt"])
    if numbers.get("chapter_level"):
        s = section(numbers["chapter_level"], max(1, chapter), hd) + R.SEPARATORS.get(numbers.get("separator") or "hyphen", "-") + s
    return s


# ------------------------------------------------------------------ built by hand
MARKS = "[.\\-\u2010\u2011\u2012\u2013\u2014:]"
_BY_FIELD = re.compile(rf"(\ufffc)( ?{MARKS} ?)(\ufffc)")
_NAMED = re.compile(r"\b(?:Volume|Vol\.?|Book|Part|Tab)\s+$", re.I)      # "Volume II-39" numbers a volume, not a section
_BY_TYPING = re.compile(rf"(?:^|(?<=[\s\ufffd]))(\d{{1,3}}|[IVXLC]{{1,7}}|[A-Z])({MARKS})(\ufffc)")


def _is_number_ref(instr):
    """STYLEREF to a heading that shows its number, not its words."""
    return bool(re.match(r'STYLEREF\s+(\d|"?heading \d"?)(\s|$)', instr, re.I) and re.search(r"\\[nrsw]\b", instr, re.I))


def hand(p):
    """(start, end, "field" or "typed", what it shows with its mark, the instruction) of a section number beside PAGE, or
    None; start and end count the characters of partfields._Text(p)."""
    import partfields as PF
    tx = PF._Text(p)
    if "PAGE" not in [tx.word(i) for i in range(len(tx.s))]:
        return None
    for m in _BY_FIELD.finditer(tx.s):
        f = tx.field(m.start(1))
        if tx.word(m.start(3)) == "PAGE" and _is_number_ref(f["instr"]):
            return m.start(1), m.start(3), "field", f["shown"] + m.group(2), f["instr"]
    for m in _BY_TYPING.finditer(tx.s):
        if tx.word(m.start(3)) == "PAGE" and not _NAMED.search(tx.s[:m.start(1)]):
            return m.start(1), m.start(3), "typed", m.group(1) + m.group(2), ""
    return None


def take_out(p):
    """The section number put in by hand out of the paragraph. Returns its instruction ("" when it was typed), or None."""
    import partfields as PF
    h = hand(p)
    if h is None:
        return None
    for x in PF._cut(PF._Text(p), h[0], h[1]):
        x.getparent().remove(x)
    return h[4]
