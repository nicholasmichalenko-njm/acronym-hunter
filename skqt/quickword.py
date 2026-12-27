"""Quick tools > Make a Word file from a PDF keeps its work (4.106.0; the Quick tools row of
claude/stationkeeper-direction-for-build-sessions.md; Nicholas 2026-12-02 23:09 MT: "In the work"). Before, the Word
file was written beside the PDF and nothing was kept. Now the tool works in a home and asks nothing:
- an effort is open: in that effort;
- quick work is open that already holds this very file: in that work;
- otherwise (nothing open, a program, other quick work): kept under the file's own name as quick work (quickhomes),
  with "Kept in: <name>" across the page and Move to an effort... beside it.
There the file joins Documents (a file Documents already has is used, with no second copy and its purpose as it was), is
marked Redline to return the way Redlining's own Select a Document... marks one (so Deliverables has its Redline We
Return), its Word file is made in the Redlines folder by Redlining's Prepare, and Redlining opens on it. Nothing is
asked and no table is shown: the file is read once for Documents, under a cover. Moving the work carries the PDF, the
Word file and the tie between them (skqt/quickview, quickcarry). Rules only (No AI); nothing leaves the PC."""
import os

import diag


def _sha(path):
    """The file's fingerprint as Documents keeps it ('' when it cannot be read)."""
    import docversions as DV
    try:
        return DV.sha256(path)
    except OSError:
        return ""


def _lib(host):
    import docversions as DV
    return DV.Library(host.ws.p("documents")).load()


def doc_of(lib, sha):
    """The document that holds a file of this content, or None."""
    return next((d for d in lib.all for v in d["versions"] if sha and v.get("sha256") == sha), None)


def home_for(host, paths):
    """The home the tool works in, opened when it has to be made. Returns its name, or '' (the status line says why)."""
    import programs as PG
    import quickhomes as QH
    from . import quickview as QV
    h = host
    here = h.effort_name if h.ws is not None else ""
    if here and not PG.is_program(h.efforts, here):
        if not QH.is_quick(h.efforts, here):
            return here                                   # an effort: the work joins it
        try:
            lib = _lib(h)
            if all(doc_of(lib, _sha(p)) is not None for p in paths):
                return here                               # quick work that already holds these files
        except Exception:  # noqa: BLE001
            diag.swallowed()
    if not QV.start(h, paths):
        return ""
    h.status(QH.kept_line(h.effort_name))
    return h.effort_name


def add(host, paths):
    """The files into the open home's Documents, read once, under a cover. Returns [doc id or None], one per path."""
    import acrcarry as AC
    import docintake as DI
    from . import offthread as OT
    h = host
    info = dict(h.efforts.get(h.effort_name) or {})
    names = ", ".join(os.path.basename(p) for p in paths[:2]) + (f" and {len(paths) - 2} more" if len(paths) > 2 else "")
    try:
        OT.run(h, "Adding it to Documents", names + ": read once, then its Word file is made",
               lambda: AC.add_documents(info, list(paths), what="reference", who=getattr(h, "my_name", None) or None))
    except DI.Spill as res:                               # marked above CUI: stop, nothing copied (2.97.0)
        from .sensgate import spill_stop
        spill_stop(h, res)
        return [None for _p in paths]
    except DI.Stopped:
        return [None for _p in paths]
    lib = _lib(h)
    return [(doc_of(lib, _sha(p)) or {}).get("id") for p in paths]


def make(host, paths):
    """Make a Word file from each PDF or picture, kept in a home. Returns [the Word file's path, or None], or None when
    there is no home to keep it in."""
    import redlineprep as RP
    from . import redlinechoose as RCH
    h = host
    good = [p for p in paths if not RP.unreadable(p)]     # 4.354.1 (error E19): one that does not open is said, not kept
    if not good:
        h.status(RP.unreadable(*paths))
        return [None for _p in paths]
    if not home_for(h, good):
        return None
    ids = dict(zip(good, add(h, good)))
    try:
        h.library_page.refresh()                          # Documents shows what joined it, if it is looked at next
    except Exception:  # noqa: BLE001
        diag.swallowed()
    out = []
    h.go("redline")
    rp = h.redline_page
    for p in paths:
        did = ids.get(p)
        if p not in ids:
            out.append(None)
            continue
        if not did:
            h.status(f"{os.path.basename(p)} could not be added to Documents, so no Word file was made of it.")
            out.append(None)
            continue
        RCH.mark(h, did)                                  # Redline to return, and its Redline We Return on Deliverables
        if not rp.select(did):
            out.append(None)
            continue
        r = next(i for i, row in enumerate(rp.rows) if row[0] == did)
        out.append(rp.prepare(r, anyway=True))            # as read, as the tool always did; Redlining's own button still checks
        rp.select(did)
    if len(out) == 1 and out[0]:
        rp.open_doc(ids[paths[0]], anyway=True)                  # 4.354.0 (RL-A): on its page, ready to mark
    if len(good) < len(paths):                           # said last, so it is what the status line keeps
        h.status(RP.unreadable(*paths))
    diag.activity("quick_word_made", n=sum(1 for x in out if x))
    return out
