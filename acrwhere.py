"""Where a term is found, said by file, section and page (4.168.3, NU1).

His words, 2026-12-09 11:29 MT: "I really just want to see where the item I'm reviewing is used throughout the
document(s)"; and 12:58 MT: "knowing where it was found section wise and page wise could be helpful".

parts(loc, page_of=None) -> {"file", "section", "page", "in"}   page_of(loc) gives a Word place's page in words
    ("page 14", from Word's page copy; wordpages.page_label) or ""; a page that is not known is left out, never guessed
line(loc, page_of=None) -> "file, 3.1.4 Ground Segment, p. 17" (", in a picture" or ", in a table" where it is)
step(k, n, loc, page_of=None, one_file=False) -> "3 of 12: file, section, p. 17"
ordered(locs) -> each place once, file by file in reading order; lines(locs, page_of) -> their lines
in_order(locs) -> the same order, the places kept as written
Rules only (No AI); the files are not opened here."""
import re

_SEC = re.compile(r"\(section '(.+?)'(?:, |\))")
_PAGE = re.compile(r"(?:\(|\s)p\.\s*(\d+)")
_SLIDE = re.compile(r"\((slide|sheet)\s+(\d+)", re.I)
_PARA = re.compile(r"para (\d+)")
_NUM = re.compile(r"(\d+)")


def _clean(loc):
    return str(loc or "").split(" [OCR fix", 1)[0].strip()


def _file(loc):
    m = re.match(r"^(.*?\.[A-Za-z0-9]{2,5})(?=\s|$)", loc)
    return m.group(1) if m else loc.split(" (", 1)[0]


def parts(loc, page_of=None):
    loc = _clean(loc)
    import app_gui as A
    kind = A.loc_kind(loc)
    sec = _SEC.search(loc)
    page = ""
    m = _PAGE.search(loc[len(_file(loc)):])
    if m:
        page = f"p. {m.group(1)}"
    else:
        m = _SLIDE.search(loc)
        if m:
            page = f"{m.group(1).lower()} {m.group(2)}"
        elif page_of is not None:
            n = re.search(r"page (\d+)", str(page_of(loc) or ""))
            page = f"p. {n.group(1)}" if n else ""
    return {"file": _file(loc), "section": sec.group(1) if sec else "", "page": page,
            "in": {"figure": "in a picture", "table": "in a table"}.get(kind, "")}


def line(loc, page_of=None, one_file=False):
    p = parts(loc, page_of)
    return ", ".join(x for x in ("" if one_file else p["file"], p["section"], p["page"], p["in"]) if x) or p["file"]


def step(k, n, loc, page_of=None, one_file=False):
    return f"{k} of {n}: {line(loc, page_of, one_file)}"


def _key(loc):
    f = _file(loc)
    rest = loc[len(f):]
    m = _PAGE.search(rest) or _SLIDE.search(rest)
    pg = int(m.group(m.lastindex)) if m else 0
    pa = _PARA.search(rest)
    return (f.casefold(), pg, int(pa.group(1)) if pa else 0)


def ordered(locs):
    return sorted(dict.fromkeys(_clean(x) for x in locs if x), key=_key)


def in_order(locs):
    """The places as they are written (the preview opens them so), sorted file by file in reading order."""
    return sorted((x for x in locs if x), key=lambda x: _key(_clean(x)))


def lines(locs, page_of=None):
    return [line(x, page_of) for x in ordered(locs)]
