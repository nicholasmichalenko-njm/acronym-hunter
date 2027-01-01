"""Adding a checked plan to the open effort (4.376.0: out of librarypage, so Start an Effort adds its files the same way
Add Documents does). run(page, plan) copies and records in the background; page._added shows what came in.
again(page, dlg) reads the files picked from inside the Add Documents window and opens it again with the answers kept."""
from PySide6.QtCore import QTimer

import diag
import docintake as DI
import docversions as DV
from counted import s as _pl
from .progress import JobWorker


def left_out(e):
    return bool(e.get("dup")) or e["choice"] == "skip"


def run(page, plan):
    host = page.host
    dups = [e["path"] for e in plan if e.get("dup")]
    if dups and host.ws is not None:                    # 3.15.1: already here: the watched folders stop offering them
        try:
            import watch as WA
            WA.set_aside(host.ws.root, dups)
        except Exception:  # noqa: BLE001
            diag.swallowed()
    from . import docstatus, sharedfacts, usedfor, yourname
    yourname.ask(host)                                   # 4.378.0 (D105): this PC has no name yet
    folder, cd = page.lib.folder, page._customer_dir()
    usedfor.split_uses(plan)                             # 4.61.0
    page._plan = plan                                    # 4.85.0: the summary after the add reads it
    lines, who = [], sharedfacts.who() or None           # 4.374.0 (D103): the name set in the app

    def job(prog, stop):
        lib = DV.Library(folder).load()                  # the job's own copy; the page reloads when it ends
        if getattr(page.lib, "effort_root", ""):         # 4.376.0: the copy knows the effort's folder too, so a file goes
            lib.effort_root, lib.library_root = page.lib.effort_root, page.lib.library_root      # straight to its own
        return docstatus.warm(lib, DI.apply(lib, plan, cd, lambda k, t, ref=None: lines.append((k, t, ref)), prog, who))   # 4.102.5
    page.worker = JobWorker(job)
    page.worker.progress.connect(page.panel.step)
    page.worker.done.connect(lambda made: (usedfor.after_added(page, plan, made), page._added(made, lines)))
    n = sum(1 for e in plan if not left_out(e))
    page.panel.start(f"Adding {n} document{_pl(n)}", "Copying into the effort")
    page.worker.start()
    return page.worker


def merged(plan, picked):
    """(paths, {path: its folder}) of a plan and what startplace.gather found, each file once."""
    paths = [e["path"] for e in plan]
    folders = {e["path"]: e.get("folder", "") for e in plan}
    for p, rel in picked["files"]:
        if p not in folders:
            paths.append(p); folders[p] = rel
    return paths, folders


def reader(plan):
    """Reads a file, or gives back what was read of it already."""
    had = {e["path"]: e["sents"] for e in plan if e.get("sents")}
    return lambda p: had.get(p) or DI.read(p)


def again(page, dlg):
    paths, folders = merged(dlg.plan, dlg.more)
    keep, put, read = dlg.answers(), page.__dict__.get("_put_was"), reader(dlg.plan)

    def go():                                            # once this add has ended: a page adds one list at a time
        page._carry, page._put_in = keep, put
        if page.add(paths, folders=folders, reader=read) is None:
            page._carry = page._put_in = page.then = None
    QTimer.singleShot(0, page, go)
