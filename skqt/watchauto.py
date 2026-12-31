"""The effort's own folder, watched (4.25.1; Nicholas 2026-11-12 16:49 and 17:08, answers 8 and 9). A file dropped into
the effort's folder is added to Documents by itself: one of our own documents, kept for reference, where it sits (it is
not copied anywhere), in any kind of file. A line says what came in. 4.29.2 (answer 2 of 2026-11-13): a file dropped
into the customer's folder is added by itself too, as the customer's, For the shred, with its type and initial read from
its name (change them on its row); what the folder holds at its first check still goes through the table. The folders a
person chose to watch keep the table.

Left out of the effort's folder: our volumes, Response Setup, Exports, Redlines, Deleted (the Trash), the app's own
data, and the files beside the effort list. What was already in the folder the first time it is checked is left alone.
Rules only (No AI); nothing leaves the PC."""
import os

import diag
from counted import s as _pl


def where(win):
    """{"effort_root", "skip", "not_in"} for watch.check; {} with no effort open or when it cannot be worked out."""
    try:
        return _where(win)
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return {}


def _where(win):
    if getattr(win, "ws", None) is None or not win.effort_path:
        return {}
    import effortfolders as EF
    import doctrash as T
    root = EF.root(win.effort_path)
    if not root or not os.path.isdir(root):
        return {}
    info = win.efforts.get(win.effort_name) or {}
    skip = [EF.folder(win.effort_path, k, make=False) for k in ("volumes", "setup", "exports", "redlines")]
    skip += [info.get("volumes_dir") or "", T.folder(win.ws), os.path.join(root, T.VISIBLE)]
    skip = [s for s in skip if s and os.path.normcase(os.path.abspath(s)) != os.path.normcase(os.path.abspath(root))]
    return {"effort_root": root, "skip": skip, "not_in": [root, os.path.dirname(os.path.abspath(win.effort_path))]}


class _Same(dict):
    """The same choice for every file (the page's add takes choices by file name)."""

    def get(self, _name, _default=None):
        return dict(self)


def tidy(win):
    """4.30.3 (Nicholas 2026-11-13 16:34): the app's own published files (Stationkeeper Data: README, manifest, rules,
    schema, the effort's template and dictionary) were being added as documents. Once per effort each session, any
    already added are taken off the list; the files stay. Returns their names."""
    try:
        page = win.library_page
        if win.ws is None or page.lib is None or page.running() or getattr(win, "_wa_tidied", None) == win.ws.root:
            return []
        win._wa_tidied = win.ws.root
        import watch as WA
        gone = WA.drop_app_data(page.lib)
        try:
            if WA.not_customers(win.ws, page.lib):       # 4.329.1
                page.refresh()
        except OSError:                                  # 4.378.0 (D42 s): it cannot save now, and is tried at the next open
            diag.swallowed()
        if gone:
            diag.activity("documents_app_files_removed", n=len(gone))
            page.refresh()
            win.toast(f"{len(gone)} of the app's own files were taken off Documents (they are not documents): " + ", ".join(gone[:5]))
        return gone
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return []


def _tried(win):
    """The files tried once in this sitting, for the effort open now. 4.187.8 (Nicholas 2026-12-14: "it should know how to
    handle any number of file deletions"): another effort opened in the same window starts with none."""
    root = os.path.normcase(getattr(win.ws, "root", "") or "")
    tried = win.__dict__.setdefault("_wa_tried", set())
    if win.__dict__.setdefault("_wa_tried_root", root) != root:
        tried.clear()
        win._wa_tried_root = root
    return tried


def forget(win, paths):
    """4.187.8: files deleted in Documents leave the files tried, so the same file put back is added by itself again (it
    was only offered in the strip, and its folder's type was lost). Returns how many were forgotten."""
    tried = win.__dict__.get("_wa_tried") or set()
    n = 0
    for p in paths or ():
        k = os.path.normcase(p)
        if k in tried:
            tried.discard(k)
            n += 1
    return n


def _waits(win):
    """4.353.2 (open item D60): the watch adds nothing while documents are being added, a window waits for an answer, or
    work runs under the cover. A second add started behind Add Documents closed the app or lost what was picked. What
    it found is still there at the next check."""
    from PySide6.QtWidgets import QApplication
    from . import offthread as OT
    return win.library_page.running() or QApplication.activeModalWidget() is not None or OT.busy(win)


def came_in(win, found):
    """Add the files that came into the effort's folder, by themselves. Returns the paths it started on ([] when
    there are none, or the page is busy: the next check finds them again). A file tried once this session and not
    added is offered in the strip instead, so nothing is tried over and over."""
    tidy(win)
    auto = list((found or {}).get("auto") or [])
    if not auto or win.ws is None:
        return []
    tried = _tried(win)
    fresh = [(p, c) for p, c in auto if os.path.normcase(p) not in tried]
    stale = [(p, c) for p, c in auto if os.path.normcase(p) in tried]
    if stale:
        found["new"] = list(found.get("new", [])) + stale
    found["auto"] = []
    if not fresh:
        return []
    page = win.library_page
    if page.lib is None or _waits(win):
        return []
    import watch as WA
    prog = __import__("programs").holds(win.ws)          # 4.329.1: a program's folder holds its own documents, never the customer's
    if prog:
        fresh = [(p, WA.AUTO) for p, _c in fresh]
    cust = [p for p, c in fresh if c == WA.CUSTOMER]     # 4.29.2 (answer 2): the customer's folder, For the shred
    paths = cust or [p for p, _c in fresh]
    if cust and len(cust) < len(fresh):                  # one kind at a time: the rest is found again at the next check
        found["auto"] = [(p, c) for p, c in fresh if c != WA.CUSTOMER]
    tried.update(os.path.normcase(p) for p in paths)
    rel = WA.relative_folders(paths, win.ws.root, win.watch_customer_dir(), where(win).get("effort_root", ""))
    names = ", ".join(os.path.basename(p) for p in paths[:4]) + ("..." if len(paths) > 4 else "")
    win.last_came_in = (f"{len(paths)} file{_pl(len(paths))} came into the " + ("customer's" if cust else "program's" if prog else "effort's") + " folder and "
                        + ("was" if len(paths) == 1 else "were") + " added to Documents "
                        + ("as the customer's documents" if cust else "with no type yet") + f": {names}")   # 4.234.0 (NR1): nothing runs
    win.status(win.last_came_in)
    diag.activity("qt_watch_came_in", n=len(paths))
    page._land_auto = True                               # 4.172.0 (DH3): it came in by itself, so it takes its folder's type
    got = page.add(paths, folders=rel, category=WA.CUSTOMER if cust else WA.AUTO,
                   choices=_Same(role="matrix" if cust else "not_needed"), edited="version", by_likeness=False)   # 4.59.3; 4.234.0 (N3)
    if got is None:
        page._land_auto = False
    return paths if got is not None else []


def follow(win, found):
    """4.187.8: a document whose file went to another place in the watched folders (the same contents, found there by the
    check) follows its file, without asking: it is not missing, and the file is not offered as new. Returns the names."""
    moved = list((found or {}).get("moved") or [])
    if not moved or getattr(win, "ws", None) is None:
        return []
    import watch as WA
    page = getattr(win, "library_page", None)
    if page is not None and page.running():              # 4.353.2: the add writes the same list; the next check finds it again
        return []
    try:
        lib, rec = win.watch_lib_rec()
        names = [d["name"] for p, d, _v, was in moved if WA.found_at(lib, rec, d["id"], p, was=was)]
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return []
    found["moved"] = []
    if names:
        win.status(f"{len(names)} document file{_pl(len(names))} moved, and the documents follow them: " + ", ".join(names[:4])
                   + ("..." if len(names) > 4 else ""))
        diag.activity("qt_watch_followed", n=len(names))
        if page is not None and page.lib is not None:
            page.refresh()
    return names
