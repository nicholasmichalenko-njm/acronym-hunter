"""Goes to (4.304.0; step SF-2 of claude/stationkeeper-shred-one-menu-direction.md, "Shred feeds the matrix and the
formatting"; his card answers of 2026-12-22 19:36 and 19:37 MT, "Match the customer's heading once" and "Offer to add it
or match it"). A customer heading (L.4.1 Technical Approach) is matched to one section of our outline once; every piece
marked under it then goes there, and any one piece can be changed without moving the rest. A heading with no section
can be added to the outline with the customer's title, or matched to a section there is. The outline changes only when
he chooses.

- The match is kept where the outline already kept the customer sections it answers ("rfp_map" in the matrix's setup,
  2.69.0), so it is in the matrix workbook, follows a section renamed or renumbered, and goes when its section is
  deleted. No new saved format.
- A number that names its document's part (L.4.1, M.2) is the same heading in every document and amendment. A plain
  number (3.1 of a SOW) is matched for its own document only, because another document has a 3.1 of its own.
- A heading under a matched one (L.4.1.2) follows it unless it has a match of its own.

Rules only (No AI); nothing leaves the PC. Standard library only."""
import compliance as C
import custstruct as CS
import outline_ops as O
import setupdoc as SD

SEP = " | "                       # between a plain number and its document, in a match's key
FORMATTING = "f"                  # the Compliance pass's mark on a piece that only sets formatting: it goes to Formatting


def _map(M):
    return SD.setup_of(M).setdefault("rfp_map", {})


def _pair(it):
    return (it.get("section") or "").strip(), (it.get("section_title") or "").strip()


def heading(M, it):
    """(number, title) of the customer heading a piece is under: the one marked above it, else the one the reader found."""
    h = CS.above(M, it)
    if h:
        return (h.get("num") or "").strip(), (h.get("title") or "").strip()
    return _pair(it)


def headings(M, file):
    """{piece id: (number, title)} for a whole document in one pass (heading() looks above for one piece at a time)."""
    hs = CS.heads(M)
    lines = CS._lines(M, file) if any(CS.is_line(k) for k in hs) else {}
    out, best = {}, None
    for it in M.items:
        if it.get("file") != file:
            continue
        iid = it.get("id")
        if iid in lines:
            best = lines[iid][-1][1]
        if iid in hs:
            best = hs[iid]
        out[iid] = ((best.get("num") or "").strip(), (best.get("title") or "").strip()) if best else _pair(it)
    return out


def name(num, title):
    return " ".join(x for x in (num, title) if x)


def _plain(num):
    return not num[:1].isalpha()


def _key(num, title, file):
    """What a match is kept under: L.4.1 as it is; a plain number, or a heading with only a title, with its document."""
    if num and not _plain(num):
        return num
    return f"{num or title}{SEP}{file}" if (num or title) else ""


def _ups(num):
    """The headings above a number, nearest first: L.4.1.2 is under L.4.1, then L.4."""
    parts = num.split(".")
    return [".".join(parts[:k]) for k in range(len(parts) - 1, 1 if parts and parts[0].isalpha() else 0, -1)]


def _match_of(M, num, title, file, labels=None):
    """(label, the number it is matched by), or ("", "")."""
    m = _map(M)
    labels = set(O.labels(M)) if labels is None else labels
    for n in ([num] + _ups(num)) if num else [""]:
        for k in (_key(n, title, file), n):          # a plain number set on the RFP outline is kept without its document
            if k and m.get(k) in labels:
                return m[k], n
    return "", ""


def matched(M, it):
    """The section the piece's customer heading (or a heading above that one) is matched to, or ""."""
    if not M.outline or not _map(M):
        return ""
    num, title = heading(M, it)
    return _match_of(M, num, title, it.get("file", ""))[0]


def _words(t):
    import homesuggest as HS
    return HS._words(t)


def by_title(M, it):
    """The section with the customer heading's own title, or ""."""
    import homesuggest as HS
    want = _words(heading(M, it)[1])
    best, score = "", 0.0
    for lab in O.labels(M) if want else ():
        have = _words(HS._title_of(lab))
        s = len(want & have) / len(want | have) if have else 0.0
        if s > score:
            best, score = lab, s
    return best if score >= 0.6 else ""


def under(M, it):
    """The pieces of the document under the same customer heading, headings out: "Everything under L.4.1 (N)". A
    heading under it counts, unless it is matched to a section of its own."""
    num, title = heading(M, it)
    file = it.get("file", "")
    if not (num or title):
        return []
    m, hs = _map(M), headings(M, file)
    out = []
    for x in M.items:
        if x.get("file") != file or x.get("type") == "Heading" or CS.is_head(M, x):
            continue
        n, t = hs[x["id"]]
        if (n == num and (num or t == title)) or (num and n.startswith(num + ".")
                                                  and not any(m.get(_key(k, t, file)) for k in [n] + _ups(n) if k.startswith(num + "."))):
            out.append(x)
    return out


def _put(M, rows, label):
    import assignlinks as AL
    import goeswith as GW
    ids = [x["id"] for x in rows]
    n = AL.assign(M, ids, label)
    GW.follow(M, ids, label)
    return n


def _lead(it):
    return it.get("decision") == "Keep" and it.get("type") != "Heading"


def match(M, it, label):
    """The piece's customer heading goes to label: the pieces marked under it with no section, and those the old match
    had put in its section, go there. A piece put somewhere else on purpose stays. Returns the pieces moved."""
    num, title = heading(M, it)
    k = _key(num, title, it.get("file", ""))
    if not k or O.index_of(M, label) < 0:
        return []
    was = _match_of(M, num, title, it.get("file", ""))[0]
    rows = [x for x in under(M, it) if _lead(x)]
    _map(M)[k] = label
    go = [x for x in rows if not SD.item_sections(M, x) or (was and was != label and SD.item_sections(M, x) == [was])]
    if it not in go and _lead(it) and it.get("map") != label:
        go.append(it)
    _put(M, go, label)
    M.log("outline", f"{name(num, title)} goes to {label}")
    M.pending = True
    return go


def put(M, it, label):
    """This one piece goes to label; the heading's match and the rest stay as they are."""
    return _put(M, [it], label) if _lead(it) and O.index_of(M, label) >= 0 else 0


def follow(M, rows):
    """Pieces just marked, with no section yet, go where their heading is matched. Returns {section: [ids]}."""
    out = {}
    for it in rows:
        if _lead(it) and not SD.item_sections(M, it):
            lab = matched(M, it)
            if lab:
                _put(M, [it], lab)
                out.setdefault(lab, []).append(it["id"])
    return out


def spot(M, it):
    """Where a new section for the piece's heading goes: ("after" or "under", label), or ("end", ""). After the section
    of the customer heading before it at the same level, else under the section of the heading above it, else in the
    volume most of this document's pieces are in (the first one when none are)."""
    num, _t = heading(M, it)
    file = it.get("file", "")
    labs = O.labels(M)
    up = num.rsplit(".", 1)[0] if "." in num else ""
    if up:
        end = "" if not _plain(num) else SEP + file
        sibs = [v for k, v in _map(M).items() if v in labs and k != num + end and k.endswith(end)
                and k[:len(k) - len(end)].rsplit(".", 1)[0] == up and "." in k[:len(k) - len(end)]]
        if sibs:
            return "after", max(sibs, key=labs.index)
        lab = _match_of(M, up, "", file)[0]
        if lab:
            return "under", lab
    vols = [x for x in labs if x in O.volume_heads(M)]
    if not vols:                                          # one volume is the outline's one top heading
        tops = [o for o in M.outline if o.get("level", 1) == 1]
        vols = [C.outline_label(tops[0])] if len(tops) == 1 and (tops[0].get("num") or tops[0].get("title", "")).lower().startswith("volume") else []
    if vols:
        n = {}
        for x in M.items:
            if x.get("file") == file and x.get("map"):
                i = O.index_of(M, x["map"])
                while i is not None and i >= 0:
                    if labs[i] in vols:
                        n[labs[i]] = n.get(labs[i], 0) + 1
                        break
                    i = O.parent_of(M, i)
        return "under", max(vols, key=lambda v: (n.get(v, 0), -vols.index(v)))
    return "end", ""


def add(M, it):
    """Add as a New Section: the customer's title, where spot() says, and the heading is matched to it. Returns its
    label ("" when the heading has no title to give it)."""
    num, title = heading(M, it)
    if not (title or num):
        return ""
    how, lab = spot(M, it)
    new = O.add(M, title or num, parent=lab if how == "under" else None, after=lab if how == "after" else None)
    if new:
        match(M, it, new)
    return new or ""
