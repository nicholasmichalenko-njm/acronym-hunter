"""A document taken out of an effort into the Acronym Finder, as a job of its own (4.190.0, the last piece of step EF2;
Nicholas 2026-12-14 22:50 MT, card: "Finish on Documents (gap only)", after his P6 of 2026-12-11 11:17 MT: "On Documents,
finds follow the file"). The reverse of the Finder's carry (acrcarry) for one document: its files, its finds with their
places and what was decided about those terms go into a new Finder job named by the document. The acronym scan is not
run again.

holds(...) only reads. take_out(...) makes the job and changes nothing of the effort: the caller takes the document out
through its Trash (skqt/docfinderout.py), so Put back returns it and nothing is lost. A draft's readings on Changes
have no home in the Finder; they stay with the document in the effort's Trash. Rules only (No AI); nothing leaves the
PC. No Qt."""
import os, shutil, tempfile

import acrdocpart as P
import docmove as MV

LIST_NAME = "Acronym_Finder_List.xlsx"       # the Finder job's own list (skqt.acrtool.LIST_NAME)
FILES = "files"                              # inside the job's folder: the document's files, copied


def holds(s, ws, lib, d):
    """What goes with the document (as Move to another effort... says it)."""
    return MV.holds(s, ws, lib, d)


def free_name(root, name):
    """A job name for the document that no job uses yet: its name, then 'name (2)', ..."""
    import acrlists as AL
    base = AL.clean(name) or "Document"
    taken = {n.casefold() for n in AL.names(root)}
    n, i = base, 2
    while n.casefold() in taken:
        n = AL.clean(f"{base[:52]} ({i})"); i += 1
    return n


def _copy(lib, d, dest):
    """Every version's file into dest, oldest first, so a newer version of the same file name is the one kept. Returns
    ({file name: its copy}, the newest copy or '', how many files were not on this PC)."""
    import docversions as DV
    os.makedirs(dest, exist_ok=True)
    where, newest, missing = {}, "", 0
    for v in d.get("versions") or []:
        src = lib.path_of(v) or ""
        name = v.get("file") or os.path.basename(src)
        if not src or not os.path.isfile(src) or not name:
            missing += 1
            continue
        to = os.path.join(dest, name)
        if not os.path.exists(to) or DV.sha256(to) != DV.sha256(src):
            shutil.copy2(src, to)       # versions of one name: places are kept by name, so the newer file stands for both
        where[name] = to
        newest = to
    return where, newest, missing


def take_out(root, ws, lib, s, d, source):
    """The document d of the open effort (ws, lib, its acronym session s; known as source) laid into a new Acronym
    Finder job under root (<config>/acronym_tool). Returns {"ok": False, "why"} or {"ok": True, "job", "holds",
    "missing", "finds", "listed" (terms written to the job's list)}. Nothing of the open effort changes here."""
    import acrcarry as AC
    import acrlists as AL
    import effort as E
    import effortmerge as EM
    import workspace as W
    name = d.get("name", "") or "The document"
    p = MV.part_of(s, ws, lib, d)
    h = dict(P.counts(p), name=name, versions=len(d.get("versions") or []), listed=P.listed_alone(p))
    os.makedirs(root, exist_ok=True)
    job = AL.create(root, free_name(root, name))
    if not job:
        return {"ok": False, "why": f"A job for {name} could not be made in the Acronym Finder, so nothing was taken out."}
    folder = AL.folder(root, job)
    try:
        where, newest, missing = _copy(lib, d, os.path.join(folder, FILES))
        if not newest:
            AL.remove(root, job)
            return {"ok": False, "why": f"{name}'s files are not on this PC, so nothing was taken out."}
        files = {n: n for n in where}
        tmp = tempfile.mkdtemp(prefix="taking-out-", dir=folder)
        try:
            sess = {"results": p["results"], "last_scan": {"paths": []}}
            for k in P.TERM_KEYS + P.PLACE_KEYS:
                sess[k] = p.get(k) or {}
            W.write_json(os.path.join(tmp, "session.json"), sess)
            W.write_json(os.path.join(tmp, "settings.json"), p.get("settings") or {})
            found = AC.lay_session(tmp, folder, files, {os.path.basename(newest): newest})
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        rows = []
        if s is not None and s.effort is not None:
            rows = [dict(s.effort.rows[t], Term=t) for t in p["results"] if t in s.effort.rows]
        listed = []
        if rows:
            T = E.EffortList(os.path.join(folder, LIST_NAME), "Acronym Finder" if job == AL.FIRST else f"Acronym Finder: {job}").load()
            EM.merge_rows(T, rows, source)
            T.pending = True
            T.save()
            listed = [r["Term"] for r in rows]
        return {"ok": True, "job": job, "holds": h, "missing": missing, "finds": found, "listed": listed}
    except Exception:
        AL.remove(root, job)                                  # nothing half made is left in the Finder
        raise


def taken_text(name, job, out):
    """The notice after it is taken out, one short line; and the rest for the status line."""
    more = ""
    if out.get("missing"):
        more += f"{MV._n(out['missing'], 'file')} could not be found on this PC, so only the others are in the job. "
    if out["holds"].get("readings"):
        more += "A draft's readings on Changes have no place in the Acronym Finder: they stay with it in this effort's Trash. "
    return (f"Took {name} out to the Acronym Finder as the job {job}: {MV.holds_text(out['holds'])}. "
            "It is in this effort's Trash until emptied.", more.strip())
