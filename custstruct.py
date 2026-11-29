"""The Customer Doc Structure (4.74.0; Nicholas 2026-11-24, claude/stationkeeper-shred-structure-and-customer-facts-
direction-2026-11-24.md, step S2): the sections, headings and subheads of the customer's documents, marked by a person
while shredding, so everything captured says where it came from in the customer's own numbering. A Customer heading
never adds to our outline. A piece's customer reference is the nearest customer heading marked above it in its
document (the number as printed, else the title); with none marked, the section the reader found, as before.

Also here: the pieces sent to the Outline page from Shred (Send to Outline), which wait there to be marked.

4.90.0 (step S7): a heading line the reader found is not a piece, so it is marked by its own key, "@<file>|<place>",
with {"file", "at" (its place, "1:91-115"), "before" (the first piece after it)}: it sits among the pieces just before
that piece. Suggestions (suggest) are worked out from the heading lines and the PDF's bookmarks each time; nothing is
kept until one is accepted.

Kept in the matrix's setup, read only when there: "cust_heads" ({piece id or line key: {"num", "title", "level"}}) and
"to_outline" ([piece ids]). Rules only (No AI); nothing leaves the PC. Standard library only."""
import bisect
import re

import setupdoc as SD

LEVELS = ((1, "Section"), (2, "Heading"), (3, "Subhead"))
NAME = dict(LEVELS)
_NUM = re.compile(r"^\s*((?:Section|Attachment|Exhibit|Appendix|Annex|Factor|Subfactor|Volume|Part|Tab)\s+[A-Za-z0-9][\w.\-]*"
                  r"|[A-Z]\.\d+(?:\.\d+)*(?:\([a-z0-9]+\))*|\d+(?:\.\d+)+(?:\([a-z0-9]+\))*|\d+\.?(?=\s)|[A-Z]-\d+|[A-Z]\.(?=\s))"
                  r"[\s.:)\-–—]*(.*)$")


def heads(M):
    return SD.setup_of(M).setdefault("cust_heads", {})


def propose(it):
    """(number, title, level) read from a piece's own words: "L.3.2 Technical Approach" -> ("L.3.2", "Technical
    Approach", 2). The level goes by how deep the number is (one part a Section, two a Heading, more a Subhead); with
    no number it is a Heading. A section's own letter in front ("L.") does not count."""
    text = " ".join((it.get("text") or "").split())
    m = _NUM.match(text)
    num, title = (m.group(1).rstrip("."), m.group(2)) if m else ("", text)
    title = " ".join(title.strip(" .:;-").split()[:14])
    if num and not title and it.get("section_title"):
        title = it["section_title"]
    parts = [p for p in re.split(r"[.\-]", re.sub(r"^[A-Za-z]+\s+", "", num)) if p] if num else []
    if parts and parts[0].isalpha():                 # "L.3.2": the section's own letter is not a level
        parts = parts[1:] or parts
    level = 2 if not num else max(1, min(3, len(parts)))
    return num, title, level


def label(h):
    return " ".join(x for x in (h.get("num", ""), h.get("title", "")) if x)


def parse(text):
    """What a person typed on the bar, "L.3.2: Technical Approach", as (number, title)."""
    t = " ".join((text or "").split())
    if ":" in t:
        a, b = t.split(":", 1)
        return a.strip(), b.strip()
    m = _NUM.match(t)
    return (m.group(1).rstrip("."), m.group(2).strip()) if m and m.group(2).strip() else ("", t)


def mark(M, it, num, title, level=2):
    """Mark a piece as a section or heading of the customer's document. Returns its label."""
    h = {"num": " ".join((num or "").split()), "title": " ".join((title or "").split())[:160],
         "level": level if level in NAME else 2}
    if not (h["num"] or h["title"]):
        return ""
    heads(M)[it.get("id")] = h
    M.log(it.get("id", ""), f"Customer heading: {label(h)}")
    M.pending = True
    return label(h)


def unmark(M, it):
    if heads(M).pop(it.get("id"), None) is None:
        return False
    M.pending = True
    return True


def is_head(M, it):
    return it.get("id") in heads(M)


# ------------------------------------------------------------------ heading lines (4.90.0, step S7)
LINE = "@"


def is_line(iid):
    return str(iid or "").startswith(LINE)


def line_key(file, at):
    return f"{LINE}{file}|{at}"


def _pos(place):
    """(page, start) of a place ("1:91-115;2:0-30" -> (1, 91)), or None."""
    m = re.match(r"^\s*(\d+):(\d+)-(\d+)", str(place or ""))
    return (int(m.group(1)), int(m.group(2))) if m else None


def anchor(M, file, at):
    """The id of the first piece of the document that starts after a heading line, or "" (the line is at the end)."""
    p = _pos(at)
    if p is None:
        return ""
    for it in M.items:
        if it.get("file") == file:
            q = _pos(it.get("place"))
            if q is not None and q > p:
                return it.get("id", "")
    return ""


def _lines(M, file=None):
    """{piece id: [(key, heading)]} for the marked heading lines, each list in the customer's order; "" holds the
    lines after the last piece."""
    out = {}
    for k, h in heads(M).items():
        if is_line(k) and (file is None or h.get("file") == file):
            out.setdefault(h.get("before", ""), []).append((k, h))
    for v in out.values():
        v.sort(key=lambda kh: _pos(kh[1].get("at")) or (0, 0))
    return out


def _pseudo(key, h):
    """A heading line stands in for a piece where one is expected (the tree, the bar, a card)."""
    p = _pos(h.get("at"))
    return {"id": key, "file": h.get("file", ""), "text": label(h), "page": p[0] if p else "", "place": h.get("at", ""),
            "line": True}


def walk(M, file=None):
    """Every piece and every marked heading in the customer's order: (heading id or None, heading or None, piece).
    A heading line comes just before the piece that follows it; a line whose piece is gone comes last."""
    hs = heads(M)
    lines = _lines(M, file) if any(is_line(k) for k in hs) else {}
    seen = set()
    for it in M.items:
        if file is not None and it.get("file") != file:
            continue
        for k, h in lines.get(it.get("id"), ()):
            if h.get("file") == it.get("file"):
                seen.add(k)
                yield k, h, _pseudo(k, h)
        h = hs.get(it.get("id"))
        yield (it.get("id") if h is not None else None), h, it
    rest = [(k, h) for v in lines.values() for k, h in v if k not in seen]
    for k, h in sorted(rest, key=lambda kh: (kh[1].get("file", ""), _pos(kh[1].get("at")) or (0, 0))):
        yield k, h, _pseudo(k, h)


def mark_line(M, file, at, num, title, level=2):
    """Mark a heading line of the customer's document (not a piece). Returns its key, or ""."""
    h = {"num": " ".join((num or "").split()), "title": " ".join((title or "").split())[:160],
         "level": level if level in NAME else 2, "file": file, "at": at, "before": anchor(M, file, at)}
    if not (h["num"] or h["title"]) or _pos(at) is None:
        return ""
    heads(M)[line_key(file, at)] = h
    M.log(h["before"], f"Customer heading: {label(h)}")
    M.pending = True
    return line_key(file, at)


def reanchor(M):
    """After pieces were split, combined or removed: each heading line again sits before the first piece after it.
    Returns how many moved."""
    ids = None
    n = 0
    for k, h in heads(M).items():
        if not is_line(k):
            continue
        if ids is None:
            ids = {it.get("id") for it in M.items}
        if h.get("before") and h["before"] in ids:
            continue
        b = anchor(M, h.get("file", ""), h.get("at", ""))
        if b != h.get("before", ""):
            h["before"] = b
            n += 1
    return n


_SEC_WORD = re.compile(r"^\s*(SECTION|ATTACHMENT|EXHIBIT|APPENDIX|ANNEX|VOLUME|PART)\s+([A-Za-z0-9][\w.\-]*)\s*[-–—:.]?\s*(.*)$", re.I)


def _norm(t):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).split())


def suggest(M, file, lines, toc=()):
    """The headings the app suggests for one document, in its order: [{"key" or "id", "num", "title", "level", "at"}].
    lines: the reader's heading lines [{"text", "at", "id" (the piece that holds the line, when one does)}]; toc: the
    PDF's bookmarks [(depth, title)]. A line is suggested when it carries a printed number (L.3.2, 4.2.3(b), J-3,
    Section L) or is one of the bookmarks; its level goes by the number, else by the bookmark's depth. A heading
    already marked is not suggested again, nor is a line whose first piece was marked as that heading (how a heading
    line had to be marked before 4.90.0)."""
    hs = heads(M)
    depth = {_norm(t): d for d, t in toc or () if _norm(t)}
    after = []                                      # a heading marked on the first piece under a line stands for the line
    if any(not is_line(k) for k in hs):
        after = sorted((_pos(it.get("place")), it.get("id")) for it in M.items if it.get("file") == file and _pos(it.get("place")))
    out = []
    for ln in lines or ():
        text = " ".join((ln.get("text") or "").split())
        iid = ln.get("id") or ""
        key = iid or line_key(file, ln.get("at", ""))
        if not text or key in hs:
            continue
        if after and not iid and _pos(ln.get("at")):
            k = bisect.bisect_right(after, (_pos(ln["at"]), "\uffff"))
            h = hs.get(after[k][1]) if k < len(after) else None
            if h is not None and _norm(text).startswith(_norm(label(h)) or "\0"):
                continue
        num, title, level = propose({"text": text})
        m = None if num else _SEC_WORD.match(text)
        if m:
            num, title, level = f"{m.group(1).capitalize()} {m.group(2)}", " ".join(m.group(3).split()[:14]), 1
        booked = _norm(text) in depth
        if not num and not booked:
            continue
        if not num:
            level = max(1, min(3, depth[_norm(text)] + 1))
        if len(text.split()) > 20:
            continue                                        # a numbered sentence, not a heading
        out.append({"key": "" if iid else key, "id": iid, "num": num, "title": title, "level": level, "at": ln.get("at", "")})
    return out


def accept(M, file, sugs):
    """Mark every suggestion given (Accept all, or one). Returns how many were marked."""
    by = {it.get("id"): it for it in M.items} if any(s.get("id") for s in sugs) else {}
    n = 0
    for s in sugs:
        if s.get("id"):
            it = by.get(s["id"])
            ok = bool(it is not None and s["id"] not in heads(M) and mark(M, it, s["num"], s["title"], s["level"]))
        else:
            ok = bool(line_key(file, s["at"]) not in heads(M) and mark_line(M, file, s["at"], s["num"], s["title"], s["level"]))
        n += 1 if ok else 0
    return n


def above(M, it):
    """The nearest customer heading marked above a piece in its own document (the piece's own when it is one), or None."""
    hs = heads(M)
    if not hs:
        return None
    if it.get("id") in hs:
        return hs[it["id"]]
    lines = _lines(M, it.get("file")) if any(is_line(k) for k in hs) else {}
    best = None
    for x in M.items:
        if x.get("file") != it.get("file"):
            if x is it:
                break
            continue
        if lines and x.get("id") in lines:
            best = lines[x["id"]][-1][1]
        if x is it or x.get("id") == it.get("id"):
            break
        if x.get("id") in hs:
            best = hs[x["id"]]
    return best


def ref_of(M, it):
    """The customer's reference for a piece, as printed: the number of the customer heading above it (its title when it
    has no number), else the section the reader found. The page is kept beside it by the columns that show it."""
    h = above(M, it)
    if h:
        return h.get("num") or h.get("title") or ""
    return it.get("section") or ""


def tree(M, file=None):
    """The marked headings in the customer's order: [{"id", "file", "label", "level"}]."""
    return [{"id": k, "file": it.get("file", ""), "label": label(h), "level": h.get("level", 2)}
            for k, h, it in walk(M, file) if h is not None]


# ------------------------------------------------------------------ Send to Outline
def sent(M):
    """The pieces sent to the Outline page and not yet dealt with there, in the customer's order."""
    ids = set(SD.setup_of(M).get("to_outline") or [])
    return [it for it in M.items if it.get("id") in ids]


def send(M, it):
    """Send to Outline: the piece waits on the Outline page; nothing else changes. Returns False when it already waits."""
    S = SD.setup_of(M)
    cur = list(S.get("to_outline") or [])
    if it.get("id") in cur:
        return False
    cur.append(it.get("id"))
    S["to_outline"] = cur
    M.log(it.get("id", ""), "sent to Outline")
    M.pending = True
    return True


def unsend(M, iid):
    S = SD.setup_of(M)
    cur = [i for i in (S.get("to_outline") or []) if i != iid]
    if len(cur) == len(S.get("to_outline") or []):
        return False
    S["to_outline"] = cur
    M.pending = True
    return True


# ------------------------------------------------------------------ the tree's fixes (4.88.0, step S5)
def by_id(M, iid):
    if is_line(iid):
        h = heads(M).get(iid)
        return _pseudo(iid, h) if h is not None else None
    return next((x for x in M.items if x.get("id") == iid), None)


def refs(M, file=None):
    """{piece id: its customer reference} for every piece (of one document), to say what a fix changed."""
    return {it["id"]: ref_of(M, it) for it in M.items if it.get("id") and (file is None or it.get("file") == file)}


def changed(before, after):
    """How many pieces' references a fix changed. A heading's own piece is not counted."""
    return sum(1 for k, v in after.items() if before.get(k, v) != v)


def set_level(M, iid, level):
    h = heads(M).get(iid)
    if h is None or level not in NAME or h.get("level") == level:
        return False
    h["level"] = level
    M.pending = True
    return True


def rename(M, iid, text):
    """A heading renamed in place: "L.3.2: Technical Approach" or "L.3.2 Technical Approach". The level stays."""
    h = heads(M).get(iid)
    num, title = parse(text)
    if h is None or not (num or title) or (num, title) == (h.get("num", ""), h.get("title", "")):
        return ""
    h["num"], h["title"] = " ".join(num.split()), " ".join(title.split())[:160]
    M.log(iid, f"Customer heading renamed: {label(h)}")
    M.pending = True
    return label(h)


def above_head(M, iid):
    """The id of the customer heading marked just above this one in the same document, or None."""
    it = by_id(M, iid)
    if it is None:
        return None
    best = None
    for r in tree(M, it.get("file")):
        if r["id"] == iid:
            return best
        best = r["id"]
    return None


def merge_up(M, iid):
    """Merge with the heading above: this heading's mark comes off, so the pieces under it fall under the one above,
    which keeps its own number and title. Returns the heading above's label, or ""."""
    up = above_head(M, iid)
    if up is None or iid not in heads(M):
        return ""
    heads(M).pop(iid)
    M.log(iid, f"Customer heading merged into {label(heads(M)[up])}")
    M.pending = True
    return label(heads(M)[up])


def take_off(M, iid):
    if heads(M).pop(iid, None) is None:
        return False
    M.log(iid, "Customer heading taken off")
    M.pending = True
    return True


def dropped_level(M, src, tgt, where):
    """The level a heading gets when dragged on the tree: onto another heading, one level under it (Subhead at most);
    above or below one, that heading's level. The customer's order never changes."""
    t = heads(M).get(tgt)
    if t is None or src == tgt or src not in heads(M):
        return None
    lv = t.get("level", 2)
    return min(3, lv + 1) if where == "into" else lv


def under(M, marked, file=None):
    """{heading id: how many pieces sit directly under it that something was captured from} (marked: a set of
    piece ids). A piece under a subhead counts for the subhead, not again for the heading above it."""
    out = {i: 0 for i in heads(M)}
    cur = {}
    for k, h, it in walk(M, file):
        f = it.get("file")
        if h is not None:
            cur[f] = k
            continue
        hk = cur.get(f)
        if hk is not None and it.get("id") in marked:
            out[hk] += 1
    return out


# ------------------------------------------------------------------ a new version and the marked headings (4.90.0, S7)
def touched(M, file, rows, old, new):
    """Which marked headings of a document a new version touches. rows: the compare rows of the two versions (with
    "oi" and "nj", the piece's place in each); old, new: the two versions' pieces as kept ([{"s", "t", "x"}]).
    Returns, in the customer's order, [{"id", "label", "changed", "added", "removed", "now", "gone"}] for each
    marked heading with a change under it, a heading line the new version renumbered or renamed ("now"), or no
    piece left ("gone"). A heading with nothing changed is not listed."""
    import compliance as C
    hs = heads(M)
    if not any((h.get("file") == file) if is_line(k) else True for k, h in hs.items()):
        return []
    under_, order, cur = {}, [], None
    for k, h, it in walk(M, file):
        if h is not None:
            cur = k
            order.append(k)
            under_[k] = {}
            if is_line(k):
                continue
        if cur is not None and it.get("text"):
            lead = (it.get("lead") + " ") if it.get("lead") else ""
            under_[cur][C.text_key(lead + it["text"])] = it
            under_[cur][C.text_key(it["text"])] = it
    if not order:
        return []
    where = {tk: k for k in order for tk in under_[k]}
    out = {k: {"id": k, "label": label(hs[k]), "changed": 0, "added": 0, "removed": 0, "now": "", "gone": False,
               "kept": 0, "nows": {}} for k in order}
    by_num = {(hs[k].get("num") or "").lower(): k for k in order if hs[k].get("num")}
    for r in rows:
        k = where.get(C.text_key(r["old"])) if r.get("old") else None
        if r["kind"] == "added":
            sec = (new[r["nj"]].get("s", "") if r.get("nj") is not None and r["nj"] < len(new) else "").lower()
            k = by_num.get(sec)
            if k is not None:
                out[k]["added"] += 1
            continue
        if k is None:
            continue
        if r["kind"] == "removed":
            out[k]["removed"] += 1
            continue
        out[k]["kept"] += 1
        if r["kind"] == "changed":
            out[k]["changed"] += 1
        oi, nj = r.get("oi"), r.get("nj")
        if oi is None or nj is None or oi >= len(old) or nj >= len(new):
            continue
        was = (old[oi].get("s", ""), old[oi].get("t", ""))
        now = (new[nj].get("s", ""), new[nj].get("t", ""))
        h = hs[k]
        if was != now and was[0] and was[0].lower() == (h.get("num") or "").lower():
            lab = " ".join(x for x in now if x)
            out[k]["nows"][lab] = out[k]["nows"].get(lab, 0) + 1
    res = []
    for k in order:
        o = out[k]
        if o["nows"]:
            lab, n = max(o["nows"].items(), key=lambda kv: kv[1])
            if n * 2 > o["kept"] and lab != o["label"]:
                o["now"] = lab
        o["gone"] = bool(o["removed"] and not o["kept"])
        if o["changed"] or o["added"] or o["removed"] or o["now"]:
            res.append({x: o[x] for x in ("id", "label", "changed", "added", "removed", "now", "gone")})
    return res


def touched_text(t):
    """One touched heading in words: "L.3.2 Technical Risk: 1 changed, 2 added; now L.3.3 Technical Risk"."""
    bits = [f"{t[k]} {k}" for k in ("changed", "added", "removed") if t.get(k)]
    out = t["label"] + (": " + ", ".join(bits) if bits else "")
    if t.get("gone"):
        out += "; none of its pieces is in the new version"
    elif t.get("now"):
        out += f"; now {t['now']}"
    return out
