"""The new version of a matrix (4.370.0, open item 302, call f): a copy of it, every row as it was, with the requirements
a person added put in where they belong in the solicitation's order and marked New. A new row has the customer's words
and their reference; the rest is for the team. The original is never written. Rules only; nothing leaves the PC."""
import os
import re

import xlsxrows

MARK, HEAD = "New", "New Version"


def adds(over):
    """The passages going in: added by the person, and still not found."""
    return [p for p in over.counted() + [p for p in over.passages if p["kind"] == "soft" and not p["old"]] if over.added(p["id"]) and over.state(p["id"]) == "no"]


def _under(over):
    """[(passage, the row it goes under, None for before the first)]: under the row that comes before it in the solicitation, one
    of its own document first."""
    came = over.came()
    at = {}
    for r in over.rows:
        for p in came.get(r["n"], ()):
            at.setdefault(p["file"], []).append((over.at[p["id"]], r["n"]))
    line = {r["n"]: k for k, r in enumerate(over.rows)}
    out = []
    for p in sorted(adds(over), key=lambda p: over.at[p["id"]]):
        i = over.at[p["id"]]
        same = at.get(p["file"], [])
        ahead = [x for x in same if x[0] < i]
        if ahead:
            top = max(x[0] for x in ahead)
            out.append((p, max((n for k, n in ahead if k == top), key=line.get)))
        elif same:                                    # before the first of its document
            n = min(same)[1]
            k = line[n]
            out.append((p, over.rows[k - 1]["n"] if k else None))
        else:
            before = [x for xs in at.values() for x in xs if x[0] < i]
            out.append((p, max(before)[1] if before else over.rows[-1]["n"] if over.rows else None))
    return out


def order(over):
    """[("row", their row) or ("new", passage)]: the matrix as it will be."""
    under = {}
    for p, n in _under(over):
        under.setdefault(n, []).append(("new", p))
    out = list(under.get(None, ()))
    for r in over.rows:
        out.append(("row", r))
        out += under.get(r["n"], ())
    return out


def cells(sheet, roles, p):
    """({column: text} of a new row, the column a heading of ours is needed in, or None)."""
    by = {}
    for c, role in roles.items():
        by.setdefault(role, c)
    out = {by["requirement"]: p["full"]}
    if "ref" in by and p["section"]:
        out[by["ref"]] = p["section"]
    extra = None
    if "notes" not in by:
        extra = max(sheet["heads"]) + 1
    out[by.get("notes", extra)] = MARK
    return out, extra


def first(sheet, roles):
    """The row a new one goes under to be the first: the one above the first row with wording (the headings, or a line that
    names its section)."""
    want = next(c for c, r in roles.items() if r == "requirement")
    return next((n for n, r in sheet["rows"] if r.get(want)), sheet["head_row"] + 1) - 1


def write(over, book, sheet, roles, out):
    """Their matrix with the new rows, at out. Returns how many."""
    todo = _under(over)
    if book.get("kind") == "word":
        import outsideword
        return outsideword.write(todo, book, sheet, roles, out)
    spans = xlsxrows.merged(book["path"], sheet["name"])
    new, extra, top = [], None, first(sheet, roles)
    for p, n in todo:
        at = n if n is not None else top
        c, extra = cells(sheet, roles, p)
        while True:                                   # inside cells merged down it joins them, unless they would cover its own words
            end = max((b for a, b, x, y in spans if a <= at < b and any(x <= k <= y for k in c)), default=at)
            if end == at:
                break
            at = end
        new.append((at, c))
    more = [(sheet["head_row"], extra, HEAD, extra - 1)] if extra is not None else []
    xlsxrows.insert(book["path"], out, sheet["name"], new, more, top)
    return len(new)


def write_own(over, M, out, effort_name=""):
    """This effort's matrix as it exports, one row for each piece, with the new rows."""
    import matrixdesign as MD
    import outsidematrix as OM
    d = MD.default("sentences")
    keys = [("reference", "Reference"), ("doc", "Source"), ("rfp_ref", "Section"), ("text", "Requirement"), ("volume", "Volume"), ("section", "Proposal section"),
            ("owner", "Owner"), ("status", "Status"), ("notes", "Notes"), ("id", "Stationkeeper ID")]
    d.update(columns=[{"key": k, "heading": h} for k, h in keys], context="rows", customer_sheet=False, empty_sections=False, title="")
    tmp = out + ".export.xlsx"
    try:
        MD.export(M, tmp, d, effort_name)
        book = OM.read(tmp)
        sheet = book["sheets"][book["best"]]
        col = {h: c for c, h in sheet["heads"].items()}
        roles = {c: "" for c in sheet["heads"]}
        roles.update({col["Requirement"]: "requirement", col["Section"]: "ref", col["Notes"]: "notes"})
        at = {}
        for n, r in sheet["rows"]:
            at[r.get(col["Stationkeeper ID"], "")] = n
        top = first(sheet, roles)
        new = [(at.get(n, top), cells(sheet, roles, p)[0]) for p, n in _under(over)]
        xlsxrows.insert(tmp, out, sheet["name"], new, (), top)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return len(new)


def name_for(path, folder):
    """Where the new version goes: "Their matrix, version 2.xlsx", the next number that is free."""
    stem, ext = os.path.splitext(os.path.basename(path))
    stem = re.sub(r" \(theirs, \d{4}-\d\d-\d\d\)( \d+)?$", "", stem)
    stem = re.sub(r", version \d+$", "", stem)
    k = 2
    while os.path.exists(os.path.join(folder, f"{stem}, version {k}{ext}")):
        k += 1
    return os.path.join(folder, f"{stem}, version {k}{ext}")
