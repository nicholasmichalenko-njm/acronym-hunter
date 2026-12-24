"""Acronym work left behind by a program document that was taken off Documents by mistake (4.329.1; Nicholas 2026-12-23
19:59 MT: "the acronyms work I had done on the doc up to this point didn't come up").

From 4.295.0 to 4.329.0 the folder check took a program's own documents for the app's published files (a program is kept
inside Stationkeeper Data), took them off Documents, and added them again as the customer's, under a new number. A
document's finds, list and decisions are kept in a folder named by its number (programdocs), so it opened empty; the
folder it had is still there.

bring_back(ws, d) -> the numbers of the folders whose work came to the document d. Called when a program document opens
(programdocs.open_session). A folder counts when no document on Documents has its number and it was kept for the same
document (its name, or its last reading was of the same file).
- Nothing decided in the document since: the newest folder with a decision in it is copied whole, and what the document
  held is kept under its backups.
- The decisions of the other folders (all of them, when something was decided since) are added for the terms the document
  has no decision on. What was decided since always stays.
A folder left behind is only read: never changed, moved or deleted. Each is used once (document.json, "from").
Rules only (No AI); nothing leaves the PC; no Qt."""
import copy, datetime, os, shutil, time

import diag
import effort as E
import programdocs as PD
import workspace as W

FROM = "from"                                     # document.json: the folders whose work this document already has
KEPT = "before_4.329.1"                           # under the document's backups: what it held before
COMING = "_coming"                                # a folder being copied, beside the document's own; never a document's


def _slot(root):
    got = W.read_json(os.path.join(root, PD.SLOT), None)
    return got if isinstance(got, dict) else None


def _list(root, name):
    p = PD.list_path(root, name)
    return E.EffortList(p, name).load() if E.present(p) else None


def _own(root, L):
    """The terms decided in the document itself, not the ones that are Not a term only because the program says so."""
    st = W.read_json(os.path.join(root, "settings.json"), {})
    marked = set((st.get(PD.MARKED) if isinstance(st, dict) else None) or [])
    return [t for t in (L.order if L is not None else []) if t in L.rows and t not in marked]


def _when(root, name):
    out = 0
    for p in (os.path.join(root, "session.json"), E.store(PD.list_path(root, name))):
        try:
            out = max(out, os.stat(p).st_mtime_ns)
        except OSError:
            pass
    return out


def left_behind(ws, d, used=()):
    """[(number, folder, name)] of the document's earlier folders not used yet, the newest first."""
    import acrchecks as AK
    import draftvols as DV
    lib = DV._library(ws)
    top = os.path.join(ws.root, PD.FOLDER)
    if lib is None or not os.path.isdir(top):
        return []
    live = {x["id"] for x in lib.all}
    files = {os.path.normcase(f) for f in d["files"]}
    names = {x.get("name") for x in lib.all} - {d["name"]}
    out = []
    for n in os.listdir(top):
        root = os.path.join(top, n)
        if n == PD.NONE or COMING in n or n in live or n in used or not os.path.isdir(root):
            continue
        name = (_slot(root) or {}).get("name") or ""
        same = name == d["name"]
        if name and not same and name not in names:       # it had been renamed on Documents: known by the file last read
            h = AK.history(ws, name)
            same = bool(h) and os.path.normcase(h[-1].get("file") or "") in files
        if same:
            out.append((n, root, name))
    return sorted(out, key=lambda x: _when(x[1], x[2]), reverse=True)


def _move(a, b):
    """A folder's name changed; tried again for a moment while a sync tool or a scanner holds a file in it."""
    for attempt in range(6):
        try:
            return os.rename(W.long_path(a), W.long_path(b))
        except OSError:
            if attempt == 5:
                raise
            time.sleep(0.3)


def _copy_whole(src, root):
    """src's files into the document's folder; what it held goes under its backups first. Nothing of src changes. A copy
    that stops halfway leaves the document's folder as it was."""
    stage, held = root + COMING, None
    shutil.rmtree(W.long_path(stage), ignore_errors=True)
    try:
        shutil.copytree(W.long_path(src), W.long_path(stage))
        if os.path.isdir(root):
            held = root + COMING + "_held"
            _move(root, held)
        _move(stage, root)
    except OSError:
        if held is not None and os.path.isdir(held) and not os.path.isdir(root):
            _move(held, root)
        shutil.rmtree(W.long_path(stage), ignore_errors=True)
        raise
    if held is not None:
        os.makedirs(W.long_path(os.path.join(root, "backups")), exist_ok=True)
        _move(held, os.path.join(root, "backups", KEPT + datetime.datetime.now().strftime("_%Y%m%d_%H%M%S_%f")))


def _add_rows(root, name, L):
    """L's decisions for the terms the document's list has none on."""
    T = _list(root, name) or E.EffortList(PD.list_path(root, name), name).load()
    new = [t for t in L if t not in T.rows]
    for t in new:
        T.order.append(t)
        T.rows[t] = copy.copy(L[t])
    if new:
        T.pending = True
        T.save()
    return len(new)


def _follow(ws, old, new):
    """The program's own notes name the document by its number: by the new one from now on."""
    got = PD._nots(ws.root)
    if got and any(set(old) & set(v) for v in got.values()):
        PD._keep_nots(ws, {t: list(dict.fromkeys(new if x in old else x for x in v)) for t, v in got.items()})
    import toollists as TL
    if set(old) & set(TL.on(ws, "acronyms")) and new not in TL.out(ws, "acronyms"):
        TL.add(ws, "acronyms", [new])


def bring_back(ws, d):
    try:
        return _bring_back(ws, d)
    except Exception:  # noqa: BLE001  a list open in Excel, a folder being synced: tried again the next time it opens
        diag.swallowed()
        return []


def _bring_back(ws, d):
    root = PD.folder(ws, d["id"])
    slot = _slot(root) or {}
    used = list(slot.get(FROM) or [])
    found = left_behind(ws, d, used)
    if not found:
        return []
    rows = {}
    for n, r, name in found:
        L = _list(r, name)
        rows[n] = {t: L.rows[t] for t in _own(r, L)} if L is not None else {}
    came = []
    if not _own(root, _list(root, d["name"])):
        first = next((x for x in found if rows[x[0]]), None)
        if first is None and not slot:                    # never opened since: its earlier finds, though nothing is decided
            first = found[0]
        if first is not None:
            _copy_whole(first[1], root)
            slot = _slot(root) or {}
            came.append(first[0])
    for n, _r, _name in found:
        if n not in came and rows[n] and _add_rows(root, d["name"], rows[n]):
            came.append(n)
    if not came and not slot:
        return []
    used = list(dict.fromkeys(used + list(slot.get(FROM) or []) + [n for n, _r, _x in found]))
    W.write_json(os.path.join(root, PD.SLOT), dict(slot, **{FROM: used}))
    if came:
        _follow(ws, [n for n, _r, _x in found], d["id"])
        diag.activity("program_document_work_back", n=len(came))
    return came
