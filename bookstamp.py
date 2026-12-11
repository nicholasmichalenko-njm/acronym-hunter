"""Which rows of the Global Standards workbook the app changed (moved out of standardsbook.py in 4.175.0 to keep that
file within its size; standardsbook still offers each name): the Changed mark (who, when, in the app) on a row whose
values differ, and a fingerprint of every row's values to tell which changed since the last write. Rules only."""
import getpass, json


def stamp_app_changes(old_company, new_company, user=None):
    """Mark the rows the app changed (Changed: who, when, in the app) in new_company's book_meta. Returns the names."""
    import standardsbook as SB
    who = user or getpass.getuser()
    meta_all = new_company.setdefault("book_meta", {})
    out = []
    for sheet, _p, _s, _k in SB.SHEETS:
        a, b = dict(SB.rows_of(old_company, sheet)), dict(SB.rows_of(new_company, sheet))
        meta = meta_all.setdefault(sheet, {})
        for name, props in b.items():
            if SB._clean(a.get(name)) != SB._clean(props):
                meta.setdefault(name, {})["changed"] = f"{who} {SB._now()} (app)"
                out.append((sheet, name))
    return out


def row_hashes(company):
    """{"sheet/name": fingerprint} of every row's values, to tell which rows the app changed since the last write."""
    import standardsbook as SB
    import hashlib
    out = {}
    for sheet, _p, _s, _k in SB.SHEETS:
        for name, props in SB.rows_of(company, sheet):
            out[f"{sheet}/{name}"] = hashlib.sha256(json.dumps(SB._clean(props), sort_keys=True, default=str).encode()).hexdigest()[:12]
    return out


def stamp_since(company, last_hashes, user=None):
    """Changed (who, when, in the app) on every row whose values differ from last_hashes. Returns the row keys."""
    import standardsbook as SB
    who = user or getpass.getuser()
    meta_all = company.setdefault("book_meta", {})
    out = []
    for key, h in row_hashes(company).items():
        if last_hashes and last_hashes.get(key) != h:
            sheet, name = key.split("/", 1)
            meta_all.setdefault(sheet, {}).setdefault(name, {})["changed"] = f"{who} {SB._now()} (app)"
            out.append(key)
    return out
