"""Accept or Keep Ours, for a tagged section the draft renamed or moved (HT-3 of open item 274; his pick of 2026-12-24 15:55 MT,
"List it, I accept or keep ours"; claude/stationkeeper-hidden-tags-direction.md). Submission Check > Outline makes the rows
(subsections); only a heading found by its hidden tag is offered, because words alone can name the wrong one.

  rows(want, have, at, tagged, moved, renamed, kept)   a row a section: {"oid", "ours", "draft", "title", "what", "after", "kept"}
  accept(M, row)      the draft's name or place in our outline. Returns its label now; None when nothing changed
  keep(answers, row)  Keep Ours: the answers with this one in. It holds while the draft says the same, and is asked again after
Reads and changes the outline only, never the draft. Rules only; nothing leaves the PC."""
import re

RENAMED, MOVED, BOTH = "Renamed", "Moved", "Renamed and moved"


def under(want, i):
    """The places under heading i."""
    j = i + 1
    while j < len(want) and want[j][0] > want[i][0]:
        j += 1
    return range(i + 1, j)


def _title(ht, num, strip):
    if num and re.match(re.escape(num) + r"(?=[\s.:)\-]|$)", ht, re.I):
        return re.sub(r"^[\s.:)\-]+", "", ht[len(num):]) or ht
    return strip.sub("", ht, 1).strip() or ht


def rows(want, have, at, tagged, moved, renamed, kept, strip):
    """want: [(level, label, number, title, oid)]; at: {place in want: place in have}; moved, renamed: places in want."""
    inside = {k for i in moved for k in under(want, i)}       # a section moves with the one it is under
    out = []
    for i in sorted((set(moved) - inside | set(renamed)) & set(tagged)):
        _lvl, lab, num, _t, oid = want[i]
        ht, after = have[at[i]][1], ""
        if i in moved and i not in inside:
            not_it = set(moved) | {i} | set(under(want, i))
            before = [(j, k) for k, j in at.items() if j < at[i] and k not in not_it]
            after = want[max(before)[1]][4] if before else "first"
        row = {"oid": oid, "ours": lab, "draft": ht, "title": _title(ht, num, strip), "after": after,
               "what": BOTH if after and i in renamed else MOVED if after else RENAMED}
        row["kept"] = kept.get(oid) == _said(row)
        out.append(row)
    return out


def _said(row):
    return [row["draft"] if row["what"] != MOVED else "", row["after"]]


def keep(answers, row):
    return dict(answers or {}, **{row["oid"]: _said(row)})


def _move(M, i, after):
    import compliance as C
    import outline_ops as O
    lab, lvl = C.outline_label(M.outline[i]), M.outline[i]["level"]
    vols = set(O.volume_heads(M))
    if after == "first":                                       # before the first section of its own volume at its level
        a = i
        while a >= 0 and C.outline_label(M.outline[a]) not in vols:
            a -= 1
        k = next((k for k in range(a + 1, i) if M.outline[k]["level"] == lvl), None)
        return O.move_to(M, lab, C.outline_label(M.outline[k]), "before") if k is not None else None
    p = next((k for k, o in enumerate(M.outline) if o.get("oid") == after), None)
    if p is None:
        return None
    if M.outline[p]["level"] < lvl:                            # right under the heading before it: its first section
        kids = [k for k in O.subtree(M, p)[1:] if M.outline[k]["level"] == M.outline[p]["level"] + 1 and k != i]
        return O.move_to(M, lab, C.outline_label(M.outline[kids[0] if kids else p]), "before" if kids else "into")
    while p is not None and M.outline[p]["level"] > lvl:
        p = O.parent_of(M, p)
        p = p if p is not None and p >= 0 else None
    return O.move_to(M, lab, C.outline_label(M.outline[p]), "after") if p is not None else None


def taken(M, row):
    """The section of ours that already has the name the draft gives this one; "" for none."""
    import compliance as C
    o = next((o for o in M.outline if o.get("oid") == row["oid"]), None)
    if o is None or row["what"] == MOVED:
        return ""
    lab = C.outline_label(dict(o, title=" ".join(row["title"].split())[:160]))
    return lab if any(x is not o and C.outline_label(x) == lab for x in M.outline) else ""


def accept(M, row):
    import compliance as C
    import outline_ops as O
    i = next((k for k, o in enumerate(M.outline) if o.get("oid") == row["oid"]), None)
    if i is None or taken(M, row):
        return None
    o, done = M.outline[i], None
    if row["what"] in (RENAMED, BOTH):
        done = O.rename(M, C.outline_label(o), row["title"])
    if row["what"] in (MOVED, BOTH):
        done = _move(M, M.outline.index(o), row["after"]) or done
    if done is None:
        return None
    M.pending = True
    return C.outline_label(o)
