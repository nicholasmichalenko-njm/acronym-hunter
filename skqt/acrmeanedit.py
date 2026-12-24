"""Correct a meaning in the Acronym Database, from the list (4.168.3, ME1; Nicholas 2026-12-09 11:58 MT: "I also want to be able
to modify meaning options from the app and have it update the database. I'm seeing some inconsistent capitalization and
I want to resolve these as I go").

Edit beside a meaning that comes from the Acronym Database asks for the corrected wording and writes it to the database
at once (acrdb.edit_meaning); the meaning shown changes with it. Where the open effort's list uses the old wording,
alone or as one of two meanings kept in a row, the row is corrected too; other efforts are not touched. A customer's
meaning has no Edit: it is the customer's. No AI; nothing leaves the PC."""
import re

import app_gui as A
import acrdb
import diag

LIST_TOO = True             # his pick, card of 2026-12-09 12:00 MT: "Database and this effort's list"


def editable(x):
    """A suggestion that comes from the Acronym Database."""
    return x.get("source") == "This PC" and not x.get("customer")


def _in_list(s, term, old, new):
    L = getattr(s, "effort", None)
    row = (L.rows.get(term) if L is not None else None) or {}
    parts = [p for p in re.split(r"\s*;\s*", str(row.get("Definition") or "")) if p]
    if not any(A.norm_def(p) == A.norm_def(old) for p in parts):
        return False
    text = "; ".join(new if A.norm_def(p) == A.norm_def(old) else p for p in parts)
    return bool(s.list_definition(term, text))


def correct(page, term, old, new=None):
    """Returns what the database did: "changed", "merged", "same" or "missing"; None when he cancelled."""
    s = page.session
    if new is None:
        from . import symbols as SYM
        new, ok = SYM.ask_text(page, "Correct a meaning", f"{term} in the Acronym Database. Correct the meaning:", old)
        if not ok:
            return None
    try:
        got = acrdb.edit_meaning(term, old, new)
    except PermissionError:
        page.host.status(A.DB_LOCKED_MSG)
        return None
    if got in ("changed", "merged"):
        new = " ".join(str(new).split())
        d = (s.results or {}).get(term) if s is not None else None
        for key in ("definitions", "db_definitions"):          # what the last scan read from the database
            if d is not None and isinstance(d.get(key), list):
                seen, out = set(), []
                for x in (new if A.norm_def(x) == A.norm_def(old) else x for x in d[key]):
                    if x not in seen:
                        seen.add(x); out.append(x)
                d[key] = out
        also = LIST_TOO and s is not None and _in_list(s, term, old, new)
        if s is not None:
            s.save()
        diag.activity("acronym_meaning_corrected", n=1)
        page.host.toast(f"{term}: corrected in the Acronym Database" + (" and in this effort's list." if also else "."))
        keep = page.selected()
        page.fill()
        if keep and page.selected() != keep:
            page.select(keep)
        page.show_where()
    else:
        page.host.status("Nothing to correct." if got == "same" else f"The Acronym Database has no such meaning for {term}.")
    return got
