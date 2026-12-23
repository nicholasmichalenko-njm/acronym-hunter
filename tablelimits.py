"""Page limits the customer gives in a table (4.312.0; UF-1, G2 of claude/stationkeeper-user-flows.md): Table L-1 with
Volume, Title, Page limit, Copies, one row for each volume. The reader hands a table on as its cells in reading order
(each with "table" in its place), so the rows are put back together here from the Page limit heading.

find(sentences) -> [("Page limit", "Volume I", "40 pages", "Volume: I; Title: Technical; Page limit: 40 pages", loc)]
"No limit" sets none. Where an empty cell has moved the columns, only a cell that says pages is taken, for the volume
named before it. Rules only (No AI); standard library only; nothing leaves the PC."""
import re

import subreq as SR

_HEAD = re.compile(r"^(?:(?:maximum|max\.?|total)\s+(?:number\s+of\s+)?pages?|page\s+(?:limits?|limitations?|maximums?|counts?\s+limits?)|"
                   r"(?:maximum|max\.?)\s+page\s+(?:limits?|counts?))(?:\s*\([^)]*\))?\s*\*?$", re.I)
_WHO = re.compile(r"\b(?:volumes?|vol\.?|sections?|parts?|tabs?|factors?|documents?|titles?|elements?)\b", re.I)
_LIMIT = re.compile(r"^(?:(?:not\s+(?:to\s+)?exceed|no\s+more\s+than|up\s+to|maximum(?:\s+of)?|max\.?)\s+)?(\d{1,3})(?:\s*(?:typed\s+|total\s+|"
                    r"single-sided\s+|double-sided\s+)?(pages?|pgs?\.?))?(?:\s*(?:max(?:imum)?|or\s+(?:less|fewer)))?\s*\*?(?:\s*\([^)]*\))?$", re.I)
_NONE = re.compile(r"^(?:no(?:ne|t\s+limited|t\s+applicable|\s+(?:page\s+)?limit(?:ation)?)\b.*|unlimited|n/?a|as\s+(?:needed|required)|-|\u2013|\u2014)$", re.I)
_ROMAN = re.compile(r"^(?:vol(?:ume)?\.?\s*)?(viii|vii|vi|iv|v|iii|ii|i|[1-8])\b\s*[-\u2013\u2014:.]?\s*(.*)$", re.I)
MOST = 8                                         # columns looked for after the Page limit one


def _tables(sents):
    """Each table's cells, in reading order: [[{"x", "l"}...]]. Two tables one after the other have different places."""
    out, at = [], None
    for s in sents or ():
        loc = s.get("l", "") or ""
        if ", table," not in loc:
            at = None
            continue
        if loc != at:
            out.append([]); at = loc
        out[-1].append(s)
    return out


def _volume(cell, vols):
    """'Volume I' of a cell that names a volume: 'Volume I', 'Vol 2 Management', or a bare 'I' under a Volume heading."""
    k = SR.volume_key(cell)
    if k:
        return k
    m = _ROMAN.match(cell.strip())
    if m and (vols and not m.group(2) or re.match(r"vol", cell.strip(), re.I)):
        return SR.volume_key("Volume " + m.group(1))
    return ""


def _pages(cell, bare=True):
    m = _LIMIT.match(cell.strip())
    n = int(m.group(1)) if m and (bare or m.group(2)) else 0
    return f"{n} page{'s' if n != 1 else ''}" if n else ""


def _rows(cells, h):
    """(heads, rows) when every row after the heads lines up with the Page limit column at h, else None."""
    for n in range(h + 1, min(h + 1 + MOST, len(cells)) + 1):
        body = cells[n:]
        if not body or len(body) % n:
            continue
        rows = [body[i:i + n] for i in range(0, len(body), n)]
        if all(_pages(r[h]) or _NONE.match(r[h].strip()) for r in rows) and not any(_pages(x, False) for x in cells[:n]):
            return cells[:n], rows
    return None


def _one(table):
    cells = [" ".join((s.get("x") or "").split()) for s in table]
    h = next((i for i, c in enumerate(cells) if _HEAD.match(c)), None)
    who = next((i for i, c in enumerate(cells[:h or 0]) if _WHO.search(c)), None)
    if h is None or who is None:
        return []
    vols, loc = bool(re.search(r"\bvol", cells[who], re.I)), table[0].get("l", "")
    got, lined = [], _rows(cells, h)
    if lined:
        for r in lined[1]:
            pages, subj = _pages(r[h]), _volume(r[who], vols) or r[who]
            if pages and subj and len(subj) <= 60:
                got.append((subj, pages, "; ".join(f"{a}: {b}" for a, b in zip(lined[0], r))))
    else:
        name = ""
        for c in cells[h + 1:]:
            v = _volume(c, vols)
            pages = _pages(c, False)
            if v:
                name = v
            elif pages and name:
                got.append((name, pages, f"{name}; {cells[h]}: {pages}")); name = ""
            elif _NONE.match(c):
                name = ""
    return [("Page limit", s, p, x, loc) for s, p, x in got]


def find(sents):
    return [x for t in _tables(sents) for x in _one(t)]
