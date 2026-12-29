"""A compliance matrix kept in a Word table (4.370.0, open item 302, MO-3), read into the shape outsidematrix reads a
workbook into, and its new version: a copy of the Word file with the new rows in its table. A matrix often has a table
for each section, or runs on in a second table with no headings: those are read as one. Rules only."""
import os

import wordrows as WR

LONG = 80                                             # letters: no heading is this long


def _rows(tbl):
    """[{column: text}] of every row, a cell merged down read on each of its rows."""
    out, above = [], {}
    for tr in WR.rows(tbl):
        r, now = {}, {}
        for k, tc, m in WR.cells(tr):
            t = above.get(k, "") if m == "on" else WR.text(tc)
            if m:
                now[k] = t
            if t:
                r[k] = t
        above = now
        out.append(r)
    return out


def _same(a, b):
    from outsidematrix import norm
    return {c: norm(t) for c, t in a.items()} == {c: norm(t) for c, t in b.items()}


def groups(root):
    """[(the tables of one matrix, [(row's number in them, {column: text})])]. A table with the headings of one before it
    belongs to it; so does the next table when it has as many columns and no headings."""
    import outsidematrix as OM
    out, last = [], None
    for tbl in WR.tables(root):
        rs = _rows(tbl)
        if not any(rs):
            continue
        wide = max(max(r) for r in rs if r) + 1
        got = OM.shape([(n, r) for n, r in enumerate(rs, 1) if r], "")
        home = None
        if got is not None:
            top = rs[got["head_row"] - 1]
            home = next((g for g in out if g["top"] and _same(g["top"], top)), None)
            if home is None and last is not None and last["top"] and wide == last["wide"] and (got["score"] < last["score"] or max(map(len, top.values())) > LONG):
                home = last                           # a row of the matrix that only reads a little like headings
            skip = got["head_row"] if home is not None and _same(home["top"], top) else 0
        elif last is not None and last["top"] and wide == last["wide"] and wide >= 3:
            home, skip = last, 0
        if home is None:
            home, skip = {"tables": [], "rows": [], "top": rs[got["head_row"] - 1] if got is not None else None, "wide": wide,
                          "score": got["score"] if got is not None else 0}, 0
            out.append(home)
        n = len(home["rows"])
        home["tables"].append(tbl)
        home["rows"] += [(n + k, {} if k <= skip else r) for k, r in enumerate(rs, 1)]
        last = home
    return [(g["tables"], g["rows"]) for g in out]


def read(path):
    """As outsidematrix.read. ValueError, in plain words, when no table reads like a matrix."""
    import diag
    import outsidematrix as OM
    name = os.path.basename(path)
    try:
        root = WR.load(path)
    except Exception as e:  # noqa: BLE001  not a Word file, protected with a password, or damaged
        import filecheck
        diag.swallowed()
        raise ValueError(f"{name} was not read: {filecheck.unread(path, e)}") from e
    got = []
    for k, (_t, rows) in enumerate(groups(root)):
        s = OM.shape([(n, r) for n, r in rows if r], f"Table {k + 1}")
        if s is not None:
            s["group"] = k
            got.append(s)
    if not got:
        raise ValueError(f"{name} has no table with a row of headings and a Requirement column.")
    return {"path": path, "file": name, "kind": "word", "sheets": got, "best": max(range(len(got)), key=lambda k: (got[k]["score"], len(got[k]["rows"])))}


def write(todo, book, sheet, roles, out):
    """The new version. todo: [(passage, the number of the row it goes under, None for before the first)]. Returns how many."""
    import overnew as ON
    root = WR.load(book["path"])
    tbls, _rows_ = groups(root)[sheet["group"]]
    trs = [tr for t in tbls for tr in WR.rows(t)]     # a row's number less one is its place here
    ends = {id(rs[-1]) for rs in (WR.rows(t) for t in tbls) if rs}
    after = lambda k: trs[k] if k < len(trs) and id(trs[k - 1]) not in ends else None     # the row under row k of the same table
    by, extra, top = {}, None, ON.first(sheet, roles)
    for p, n in todo:
        at = n if n is not None else top
        c, extra = ON.cells(sheet, roles, p)
        while after(at) is not None and any(m == "on" and k in c for k, _tc, m in WR.cells(after(at))):
            at += 1                                   # its own words would be covered by a cell merged down: under the last of them
        by.setdefault(at, []).append({k: v for k, v in c.items() if k != extra})
    if extra is not None:
        made = {id(trs[sheet["head_row"] - 1]): ON.HEAD}
        for t in tbls:
            line = _rows(t)[0]
            words = {k: made.get(id(tr), "") for k, tr in enumerate(WR.rows(t))}
            if t is not tbls[0] and _same(line, _rows_[sheet["head_row"] - 1][1]):
                words[0] = ON.HEAD
            WR.add_column(t, words)
    for at, news in by.items():
        base, below = trs[at - 1], after(at)
        like = below if at == top and below is not None else base
        wide = {k for k, _tc, _m in WR.cells(like)}
        for c in reversed(news):
            if extra is not None:
                c[max(wide)] = ON.MARK
            base.addnext(WR.new_row(like, c, below))
    WR.save(book["path"], out, root)
    return sum(len(x) for x in by.values())
