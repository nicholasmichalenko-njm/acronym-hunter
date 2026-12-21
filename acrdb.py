"""This PC's acronym database, from the acronym pages (3.51.0).

The provided database is the foundation; a person adds select items to it, apart from adding them to an effort's
acronym list (usually after submission: the terms worth knowing for every effort).

add_terms(items)            [(term, category, meaning)] added as known meanings (Include rows); counts
exclusion_list()            the Terminology tab of Exclusion Lists.xlsx (4.188.0, EL1; the database's Exclude rows before,
                            carried there once: app_gui._exclusion_lists)
exclusion_add(items)        [(term, category, reason)] onto Terminology
exclusion_remove(terms)     off Terminology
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


TERM_FROM_COL = "Term corrected from"   # 4.248.0 (TF-A): the letters a corrected term had (LEOPs for LEOps)


def has_term(term):
    """True when his database holds the term as written (not an Exclude row)."""
    ft = A.fold(term or "")
    return any(A.fold(r[0]) == ft and A._action_kind(r[3]) != "exclude" for r in A.read_db_rows())


def correct_term(old, new):
    """4.248.0 (TF-A, design 2): his database's rows of old get new's letters in place, keeping their meanings, type,
    Alt forms and use history; Term corrected from keeps old, so loading his file again keeps new (master_db). A row
    of new with the same meaning already there takes the other's Corrected from and the old row goes. Returns
    "changed", "merged", "same" or "missing"."""
    new = " ".join(str(new or "").split())
    rows = A.read_db_rows()
    fo, fn = A.fold(old or ""), A.fold(new)
    if not new or fo == fn:
        return "same"
    mine = [r for r in rows if A.fold(r[0]) == fo and A._action_kind(r[3]) != "exclude"]
    if not mine:
        return "missing"
    merged = False
    for r in mine:
        if len(r) < 5 or not isinstance(r[4], dict):
            r[:] = list(r[:4]) + [{}]
        had = [x for x in str(r[4].get(TERM_FROM_COL) or "").split(" | ") if x]
        r[4][TERM_FROM_COL] = " | ".join(had + [old] if old not in had else had)
        twin = next((x for x in rows if x is not r and A.fold(x[0]) == fn and A.norm_def(x[2]) == A.norm_def(r[2])
                     and A._action_kind(x[3]) != "exclude"), None)
        if twin is not None:
            if len(twin) < 5 or not isinstance(twin[4], dict):
                twin[:] = list(twin[:4]) + [{}]
            was = [x for x in str(twin[4].get(TERM_FROM_COL) or "").split(" | ") if x]
            twin[4][TERM_FROM_COL] = " | ".join(was + [x for x in r[4][TERM_FROM_COL].split(" | ") if x not in was])
            rows.remove(r)
            merged = True
        else:
            r[0] = new
    A.write_db_rows(rows)
    return "merged" if merged else "changed"


def exclusion_list():
    """[(term, category, reason)] on the Exclusion Lists' Terminology tab (4.188.0, EL1; database Exclude rows before,
    carried there once), sorted."""
    import exclusionlists as XL
    A.load_database()                                   # an Exclude row not carried yet reaches the workbook first
    rows = sorted(XL.read()[XL.TERMINOLOGY], key=lambda r: r["term"].casefold())
    return [(r["term"], "Ordinary word", r["note"]) for r in rows]


def on_exclusion_list(term):
    import exclusionlists as XL
    return XL.on_tab(XL.TERMINOLOGY, term)


def exclusion_add(items, added_from=""):
    """Puts terms on the Terminology tab (matched in any capitals). Returns how many were added. PermissionError while
    Exclusion Lists.xlsx is open in Excel."""
    import exclusionlists as XL
    items = [(t, c, r) for t, c, r in items if t]
    return XL.add(XL.TERMINOLOGY, [{"term": t, "note": r or "", "added_from": added_from} for t, _c, r in items])


def exclusion_remove(terms):
    """Takes terms off the Terminology tab: they come back to decide at the next scan. Returns how many."""
    import exclusionlists as XL
    return XL.remove(XL.TERMINOLOGY, terms)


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

