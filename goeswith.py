"""Goes with: lead and supporting text (4.128.0; step SM3 of claude/stationkeeper-shred-one-menu-direction.md, section 3;
his model of 2026-12-04 08:24 MT, agreed 08:29: "highlight a sentence as being the L or the M, and then the supporting
content for that").

- The lead is the requirement: a piece marked Response Instruction (L), Evaluation Criterion (M) or Work Requirement (a
  Keep row of the matrix). A heading is structure only and never a lead.
- Supporting text goes with a lead: it is the matrix's support (decision Context, "context_for" the lead's ID, since
  2.29.0), so it sits in its lead's cell of the matrix (2.58.0) and follows the lead to its section.
- An Evaluation Criterion (M) that closes an instruction (L) item goes with that L (decision 172) and stays a criterion
  of its own (its importance is set on its own row, SM5). It is kept on its row as "goes_with" (the matrix workbook's
  Goes with column: additive, no format change) and is put in the L's section, beside it.
- The lead offered is the last lead marked in this document when it is above the selection, else the nearest lead
  above; the nearest leads above are offered after it, so another can be picked.

Rules only (No AI); nothing leaves the PC. Standard library only."""
import compliance as C
import setupdoc as SD

FIELD = "goes_with"
OFFER = 4                         # leads offered in the menu: the suggested one and three more above it


def is_lead(it):
    return it is not None and it.get("decision") == "Keep" and it.get("type") != "Heading"


def is_m(it):
    """An Evaluation Criterion (M) marked in the shred: it goes with an L and stays a criterion."""
    import shredtypes as ST
    return is_lead(it) and "evaluation" in ST.types_of(it) and "instruction" not in ST.types_of(it)


def is_l(it):
    import shredtypes as ST
    return is_lead(it) and "instruction" in ST.types_of(it)


def _by(M):
    return {it.get("id"): it for it in M.items}


def lead_of(M, it):
    """The lead a piece goes with, or None: a support sentence's first requirement, or an M's L."""
    if it is None:
        return None
    by = _by(M)
    if it.get("decision") == "Context":
        for i in C.cf_ids(it.get("context_for", "")):
            if is_lead(by.get(i)):
                return by[i]
        return None
    if it.get(FIELD) and is_lead(it):                # a criterion cleared or set aside goes with nothing (review on PR 4)
        x = by.get(it[FIELD])
        return x if is_lead(x) else None
    return None


def with_it(M, lead):
    """What goes with a lead, in document order: its supporting text, then any M that goes with it."""
    if lead is None:
        return []
    lid = lead.get("id")
    return [x for x in M.items if (x.get("decision") == "Context" and lid in C.cf_ids(x.get("context_for", "")))
            or (x.get(FIELD) == lid and is_lead(x))]


def goes(M, rows):
    """True when every piece goes with a lead (the option shows pressed)."""
    return bool(rows) and all(lead_of(M, it) is not None for it in rows)


def leads_above(M, rows, want=is_lead, n=OFFER, last=None):
    """The leads offered for these pieces, best first: the last lead marked (when it is in the same document, above the
    first piece and not one of them), then the nearest leads above the first piece in the same document."""
    if not rows:
        return []
    items = M.items
    ids = {it.get("id") for it in rows}
    pos = {id(x): k for k, x in enumerate(items)}
    first = min(rows, key=lambda x: pos.get(id(x), 0))
    at = pos.get(id(first))
    if at is None:
        return []
    f = first.get("file", "")
    out = []
    by = _by(M)
    lx = by.get(last) if last else None
    if lx is not None and want(lx) and lx.get("id") not in ids and lx.get("file", "") == f and pos.get(id(lx), at) < at:
        out.append(lx)
    for j in range(at - 1, -1, -1):
        x = items[j]
        if x.get("file", "") != f:
            continue
        if x.get("id") in ids or not want(x) or x in out:
            continue
        out.append(x)
        if len(out) >= n:
            break
    return out


def offer(M, rows, last=None):
    """The leads offered for Goes with: an M alone is offered the Ls above it (decision 172); anything else every lead."""
    if len(rows) == 1 and is_m(rows[0]):
        return leads_above(M, rows, is_l, last=last) or leads_above(M, rows, last=last)
    return leads_above(M, rows, last=last)


def attach(R, rows, lead_id):
    """The pieces go with the lead (one Undo step on R): an M keeps its mark and goes into the L's section beside it;
    anything else becomes the lead's supporting text (its own mark comes off: it is no longer a requirement of its
    own). Returns how many now go with it."""
    import shredtypes as ST
    M = R.M
    lead = _by(M).get(lead_id)
    rows = [it for it in rows if it is not lead]
    if not is_lead(lead) or not rows:
        return 0
    ms = [it for it in rows if is_m(it) and not is_m(lead)]
    sup = [it for it in rows if it not in ms]
    with R.group():
        R.snap(f"Goes with {lead_id}")
        for it in ms:
            it[FIELD] = lead_id
            for lab in SD.item_sections(M, lead):
                SD.add_section(M, it, lab)
            M.log(it["id"], f"goes with {lead_id}")
        if sup:
            for it in sup:
                it[FIELD] = ""
            ST.set_types(sup, [], lambda i, m: M.log(i, m))
            R.ctx(sup, [lead_id])
            for it in sup:                              # a support sentence of its own lead now goes with this one
                for x in M.items:
                    if x.get("decision") == "Context" and it["id"] in C.cf_ids(x.get("context_for", "")):
                        x["context_for"] = C.join_ids(lead_id if i == it["id"] else i for i in C.cf_ids(x["context_for"]))
    M.pending = True
    return len(rows)


def detach(R, rows):
    """Goes with pressed again: the pieces no longer go with their lead. An M stays a criterion; supporting text is
    not decided any more. Returns how many changed."""
    M = R.M
    rows = [it for it in rows if lead_of(M, it) is not None]
    if not rows:
        return 0
    with R.group():
        R.snap("Goes with taken off")
        ms = [it for it in rows if it.get("decision") == "Keep"]
        for it in ms:
            it[FIELD] = ""
            M.log(it["id"], "goes with nothing")
        sup = [it for it in rows if it not in ms]
        if sup:
            R.clear(sup)
    M.pending = True
    return len(rows)


def follow(M, lead_ids, label):
    """A lead put in a section: its supporting text and an M that goes with it, with no section yet, go there too (the
    group travels together, section 3). Returns how many."""
    n = 0
    ids = set(lead_ids)
    for x in M.items:
        if SD.item_sections(M, x):
            continue
        sup = x.get("decision") == "Context" and (C.cf_ids(x.get("context_for", "")) or [""])[0] in ids
        if sup or (x.get(FIELD) in ids and is_lead(x)):
            SD.place(M, x["id"], label)
            n += 1
    return n


def regroup(out):
    """The matrix's rows (matrixdesign.rows, before support is folded into cells): an M that goes with an L in the same
    section follows the L and its supporting text, with its own supporting text under it, so they read as one group."""
    blocks = []
    for r in out:                                   # a requirement and the support rows under it are one block
        if r.get("_kind") == "ctx" and blocks and blocks[-1][0].get("_kind") == "req" and r.get("_host") == blocks[-1][0].get("id"):
            blocks[-1].append(r)
        else:
            blocks.append([r])
    heads = {(b[0].get("id"), b[0].get("map", "")) for b in blocks if b[0].get("_kind") == "req"}
    key = lambda b: (b[0].get(FIELD), b[0].get("map", ""))
    moving = [b for b in blocks if b[0].get("_kind") == "req" and b[0].get(FIELD) and b[0].get(FIELD) != b[0].get("id")
              and key(b) in heads]
    if not moving:
        return out
    after = {}
    for b in moving:
        after.setdefault(key(b), []).append(b)
    gone = {id(b[0]) for b in moving}
    res = []
    for b in blocks:
        if id(b[0]) in gone:
            continue
        res.extend(b)
        if b[0].get("_kind") == "req":
            for m in after.get((b[0].get("id"), b[0].get("map", "")), []):
                res.extend(m)
    return res


def describe(M, lead):
    """'L.3.2 · ID 0012: "The offeror shall address the following:"' for the menu."""
    if lead is None:
        return ""
    ref = ""
    try:
        import custstruct as CS
        ref = CS.ref_of(M, lead)
    except Exception:  # noqa: BLE001
        ref = ""
    words = " ".join((lead.get("text") or "").split())
    if len(words) > 70:
        words = words[:67].rstrip() + "..."
    return (f"{ref}, " if ref else "") + f"{lead.get('id', '')}: “{words}”"
