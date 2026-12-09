"""A term's type, changed on the list (4.168.3, TY1).

His words, 2026-12-09 12:55 MT: "I also need to be able to modify the type in the list view. Govt was listed as a unit
but it is actually an abbreviation"

change(s, terms, name) -> {"list": n, "database": n}: each term's row in the effort's list, its find, and this PC's
    database rows for it (its meanings; an Exclusion List row is left) take the type. The database follows because he
    chose so for a corrected meaning the same day (12:00 MT: "Database and this effort's list"). Definitions, status
    and every other column stay. name is Acronym, Abbreviation, Unit or Symbol; anything else changes nothing.
said(terms, name, got) -> the line that says what was done
Rules only (No AI); nothing leaves the PC."""
import acrpages as AG

TYPES = tuple(n for n, _k in AG.TYPES)


def _database(terms, name):
    import app_gui as A
    rows = A.read_db_rows()
    want = {A.fold(t) for t in terms}
    n = 0
    for r in rows:
        if A.fold(r[0]) in want and A._action_kind(r[3]) != "exclude" and A.base_type(r[1]) != name:
            r[1] = name
            n += 1
    if n:
        A.write_db_rows(rows)
    return n


def change(s, terms, name):
    got = {"list": 0, "database": 0}
    L = getattr(s, "effort", None)
    if name not in TYPES or L is None:
        return got
    done = []
    for t in terms:
        row = L.rows.get(t)
        if row is None or str(row.get("Type") or "") == name:
            continue
        L.add_or_update(t, change_note=f"type: {row.get('Type') or 'none'} to {name}", Type=name)
        done.append(t)
    if not done:
        return got
    got["list"] = len(done)
    AG.set_type(s, done, name)
    s._save_effort_list()
    try:
        got["database"] = _database(done, name)
    except PermissionError:
        got["locked"] = True                                    # open in Excel: the list changed, the database did not
    s.apply_effort()
    s.save()
    return got


def said(terms, name, got):
    a = "an" if name[:1] in "AEIOU" else "a"
    who = terms[0] if len(terms) == 1 else f"{len(terms)} terms"
    verb = "is" if len(terms) == 1 else "are each"
    line = f"{who} {verb} {a} {name.lower()} in this effort's list"
    if got.get("locked"):
        return line + ". Your database is open in another program, so it was not changed there: close it and change the type again."
    if got.get("database"):
        return line + f" and in your database ({got['database']} row{'' if got['database'] == 1 else 's'})."
    return line + "."
