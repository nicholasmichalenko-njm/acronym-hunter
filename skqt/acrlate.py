"""A customer's list or a database added part way through (4.167.4, SF3).

His words, 2026-12-08 (hands-on sign-off): "What if I begin the acronym process but forget to add the acronym database
or the customer acronym database? I need to be able to add it before mid or after the acronym process and have a way to
decide what meanings they carry."
- Added (or taken away) after a scan, it applies at once: the effort's files are read again (no Scan again to remember).
- A decided term keeps its meaning (nothing is changed on its own); the scan's toast counts the decided terms whose
  meaning now differs from the customer's list or is not in the database, and says where to decide: The list, Show.
  Beside the row, Use this takes the customer's (or the database's) meaning.
Rules only (No AI); nothing leaves the PC."""


def apply(page, note):
    """Read the effort's files again so a list or database just added applies. Returns the scan, or None (no scan yet,
    or the files are gone: then the toast says to scan)."""
    s = page.session
    if s is None or not s.results:
        page.host.toast(note)
        return None
    if page.worker is not None:
        page.host.toast(note + ". It applies when this scan is read again: Scan again once it finishes.")
        return None
    page.late = True
    got = page.scan_again()
    if got is None:
        page.late = False
        page.host.toast(note + ". Scan again to apply it.")
        return None
    page.host.toast(note + ". Reading this effort's files again so it applies.")
    return got


def after_scan(page):
    """The words the scan's toast adds after a late list or database: how many decided terms differ, and where."""
    if not getattr(page, "late", False):
        return ""
    page.late = False
    s = page.session
    if s is None or s.effort is None:
        return ""
    import acrcustlist as CL, acrsuggest as AS
    from .effortlistpage import CUSTDIFF, DBDIFF
    rows = s.effort.rows
    out = []
    n = len(CL.differs(s.results, rows))
    if n:
        out.append(f"{n} decided term{'' if n == 1 else 's'} differ{'s' if n == 1 else ''} from the customer's list "
                   f"(The list, Show: {CUSTDIFF})")
    m = len([t for t in AS.differs_from_database(s.results) if t in rows])
    if m:
        out.append(f"{m} decided term{'' if m == 1 else 's'} {'has' if m == 1 else 'have'} a meaning not in your database "
                   f"(The list, Show: {DBDIFF})")
    if out:                                        # SF17 (4.167.5): the choice itself opens, term by term
        from PySide6.QtCore import QTimer
        from . import meanwins as MW
        QTimer.singleShot(0, lambda: MW.open_window(page))
        return ". " + "; ".join(out) + ". Which meaning wins is open to choose"
    return ""
