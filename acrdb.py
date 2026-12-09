"""This PC's acronym database, from the acronym pages (3.51.0).

The provided database is the foundation; a person adds select items to it, apart from adding them to an effort's
acronym list (usually after submission: the terms worth knowing for every effort).

add_terms(items)            [(term, category, meaning)] added as known meanings (Include rows); counts
exclusion_list()            the Exclusion List: terms never shown in any effort on this PC (database Exclude rows)
exclusion_add(items)        [(term, category, reason)] onto the Exclusion List; a term the database already explains is
                            set to Exclude and remembers that, so taking it off puts its meanings back
exclusion_remove(terms)     off the Exclusion List
Writes go through app_gui's atomic database write; a database open in Excel raises PermissionError. Rules only."""
import app_gui as A

WAS = "Excluded from"            # extra column: the action a row had before it went onto the Exclusion List


def add_terms(items):
    """Adds meanings to the database. Returns {"added", "updated", "same"}."""
    out = {"added": 0, "updated": 0, "same": 0}
    for term, cat, defn in items:
        defn = (defn or "").strip()
        if not term or not defn or defn.startswith("["):
            continue
        st, _row = A.db_add(term, (cat or "Acronym").replace(" (Candidate)", ""), defn, "Include")
        out["added" if st == "added" else "updated" if st == "updated" else "same"] += 1
    return out


FROM_COL = "Corrected from"        # 4.168.3 (ME1): the wording a corrected row had, so loading his file again keeps the fix


def edit_meaning(term, old, new):
    """4.168.3 (ME1): one meaning of a term corrected in place (capitals, a misspelling). The row keeps its type, action
    and other columns and notes the wording it had. Returns "changed", "merged" (the correction is the term's other
    row: one is left), "same" (nothing to do) or "missing" (no such row, or nothing to write)."""
    new = " ".join(str(new or "").split())
    rows = A.read_db_rows()
    ft, od, nd = A.fold(term), A.norm_def(old), A.norm_def(new)
    mine = [r for r in rows if A.fold(r[0]) == ft and A.norm_def(r[2]) == od and A._action_kind(r[3]) != "exclude"]
    if not mine or not new:
        return "missing"
    r = mine[0]
    if r[2] == new:
        return "same"
    twin = [x for x in rows if x is not r and A.fold(x[0]) == ft and A.norm_def(x[2]) == nd and A._action_kind(x[3]) != "exclude"]
    if len(r) < 5 or not isinstance(r[4], dict):
        r[:] = list(r[:4]) + [{}]
    if od != nd:
        had = [x for x in str(r[4].get(FROM_COL) or "").split(" | ") if x]
        r[4][FROM_COL] = " | ".join(had + [old] if old not in had else had)
    if twin:
        keep = twin[0]
        if od != nd:
            if len(keep) < 5 or not isinstance(keep[4], dict):
                keep[:] = list(keep[:4]) + [{}]
            was = [x for x in str(keep[4].get(FROM_COL) or "").split(" | ") if x]
            keep[4][FROM_COL] = " | ".join(was + [x for x in r[4][FROM_COL].split(" | ") if x not in was])
        rows.remove(r)
        A.write_db_rows(rows)
        return "merged"
    r[2] = new
    A.write_db_rows(rows)
    return "changed"


def exclusion_list():
    """[(term, category, reason)] on the Exclusion List, sorted."""
    rows = [(r[0], r[1], r[2]) for r in A.read_db_rows() if A._action_kind(r[3]) == "exclude"]
    seen, out = set(), []
    for t, c, d in sorted(rows, key=lambda r: r[0].casefold()):
        if A.fold(t) not in seen:
            seen.add(A.fold(t)); out.append((t, c, d))
    return out


def on_exclusion_list(term):
    ft = A.fold(term)
    return any(A.fold(t) == ft for t, _c, _d in exclusion_list())


def exclusion_add(items):
    """Puts terms on the Exclusion List. Returns how many."""
    rows = A.read_db_rows()
    n = 0
    for term, cat, reason in items:
        ft = A.fold(term)
        mine = [r for r in rows if A.fold(r[0]) == ft]
        if mine:
            for r in mine:
                if A._action_kind(r[3]) != "exclude":
                    r[4] = dict(r[4] if len(r) > 4 and isinstance(r[4], dict) else {}, **{WAS: r[3]})
                    r[3] = "Exclude"
        else:
            rows.append([term, (cat or "Acronym").replace(" (Candidate)", ""), reason or "On the Exclusion List", "Exclude", {}])
        n += 1
    A.write_db_rows(rows)
    return n


def exclusion_remove(terms):
    """Takes terms off the Exclusion List: rows that had meanings get them back; rows made only to exclude go. Returns how many."""
    want = {A.fold(t) for t in terms}
    keep, n = [], 0
    for r in A.read_db_rows():
        if A.fold(r[0]) in want and A._action_kind(r[3]) == "exclude":
            n += 1
            extra = r[4] if len(r) > 4 and isinstance(r[4], dict) else {}
            was = extra.pop(WAS, None)
            if was:
                r[3] = was
                keep.append(r)
        else:
            keep.append(r)
    A.write_db_rows(keep)
    return n


def save_as(path):
    """4.168.3 (his word 2026-12-09 14:09 MT, taking the offer of 11:49 MT): a copy of this PC's database where he says,
    as the CSV the app keeps (UTF-8 with the mark Excel reads it by, so symbols and units hold). The database itself is
    only read. -> {"path", "rows"}; ValueError when path is the database itself; PermissionError when it is open."""
    import os
    import shutil
    import app_gui as A
    if not os.path.splitext(path)[1]:
        path += ".csv"
    if os.path.exists(A.DB_FILE) and os.path.exists(path) and os.path.samefile(path, A.DB_FILE):
        raise ValueError("own")
    if not os.path.exists(A.DB_FILE):
        A.write_db_rows([])
    tmp = path + ".tmp"
    shutil.copyfile(A.DB_FILE, tmp)
    os.replace(tmp, path)
    return {"path": path, "rows": len(A.read_db_rows())}

