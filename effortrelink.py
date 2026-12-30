"""Open an effort from its folder, and find an effort that moved (3.68.0). An effort is its Effort List workbook with
"<list> - app data" beside it (effortfolders). The app remembers the workbook's full path; when the folder is moved or
copied, this finds the workbook again and points the effort's saved paths at the new place: the customer document
versions, the compliance matrix and every deliverable's file, first by where each sat inside the old effort folder,
then by name anywhere in the new one (effortpkg.repoint, as a package import does).

A small marker file, "Open this effort.skeffort", sits in the effort's folder: it names the effort and its Effort List
relative to the folder, so opening the marker (or picking the folder) finds the effort wherever the folder now lives.

4.374.0 (D99): a copy is not a move. While the original was still there, a copy's saved paths still opened, so its matrix
was saved into the original's workbook. Now a path inside the effort's old folder is pointed at the copy's own file
whether or not the old one is there, and an effort remembers the folder it was last opened in (settings.json, HOME).

find_list(path) -> the Effort List path, or ""     (path: the effort's folder, its Effort List, or the marker)
relink(list_path, old_list_path="") -> {"list", "data", "name", "repointed", "old_root", "new_root"}
came_from(list_path) -> the other folder this effort's saved paths are in, or "" when it is in its own
settle(list_path) -> before an effort is used: relinks it when its folder is another one than last time
write_marker(list_path, name) -> marker path or ""; missing(info) -> True when the remembered list is gone.
Standard library and the app's own modules; nothing leaves the PC; nothing in the effort's folder is deleted."""
import json, os, shutil

import workspace as W

MARKER = "Open this effort.skeffort"
EXT = ".skeffort"
LIST_TAIL = "_Effort_List.xlsx"
DEPTH = 3
HOME = "effort_home"          # in the effort's settings: the folder it was last opened in


def _is_list(p):
    """An effort's list: the workbook with its app data folder beside it, or (4.183.0, ER3) the name the list had when
    it is now the app's copy inside that folder."""
    import effort as E
    return p.lower().endswith(".xlsx") and E.present(p) and os.path.isdir(W.data_dir_for(p))


def find_list(path):
    """The Effort List for a folder, a workbook or a marker: the workbook with its app data folder beside it."""
    if not path:
        return ""
    path = os.path.abspath(path)
    if path.lower().endswith(EXT) and os.path.isfile(path):
        try:
            with open(path, encoding="utf-8") as f:
                m = json.load(f) or {}
        except (OSError, ValueError):
            m = {}
        cand = os.path.join(os.path.dirname(path), m.get("list") or "")
        if m.get("list") and _is_list(cand):
            return os.path.abspath(cand)
        path = os.path.dirname(path)                  # the marker's folder: look there
    if os.path.isfile(path) or (path.lower().endswith(".xlsx") and _is_list(path)):
        return path if _is_list(path) else ""
    if not os.path.isdir(path):
        return ""
    found = []
    base = path.rstrip(os.sep).count(os.sep)
    for d, subs, files in os.walk(path):
        if d.count(os.sep) - base >= DEPTH:
            subs[:] = []
        for s in subs:                                # 4.183.0 (ER3): a list carried over is named by its app data folder
            if s.endswith(W.DATA_SUFFIX):
                p = os.path.join(d, s[:-len(W.DATA_SUFFIX)] + ".xlsx")
                if not os.path.isfile(p) and _is_list(p):
                    found.append(p)
        subs[:] = [s for s in subs if not s.endswith(W.DATA_SUFFIX)]
        for f in files:
            p = os.path.join(d, f)
            if f.lower().endswith(".xlsx") and _is_list(p):
                found.append(p)
    found.sort(key=lambda p: (not p.endswith(LIST_TAIL), p.count(os.sep), p.lower()))
    return found[0] if found else ""


def _old_paths(data_dir):
    """Every file path the effort saved: the customer document versions, the matrix, the deliverables' files."""
    out = []
    idx = W.read_json(os.path.join(data_dir, "documents", "index.json"), None) or {}
    for doc in idx.get("docs", []) if isinstance(idx, dict) else []:
        out += [v.get("path", "") for v in doc.get("versions", []) if v.get("path")]
    s = W.read_json(os.path.join(data_dir, "settings.json"), None) or {}
    if isinstance(s, dict) and s.get("compliance_path"):
        out.append(s["compliance_path"])
    rec = W.read_json(os.path.join(data_dir, "record.json"), None) or {}
    out += [d.get("file") for d in (rec.get("deliverables") or []) if isinstance(rec, dict) and d.get("file")]
    return [p for p in out if p]


def _old_root(paths, old_list_path="", up=0):
    """The effort's old folder: where its list was (as many folders up as the effort keeps it), else the folder the
    saved paths share."""
    if old_list_path:
        d = os.path.dirname(os.path.abspath(old_list_path))
        for _ in range(up):
            d = os.path.dirname(d)
        return d
    if not paths:
        return ""
    try:
        return os.path.commonpath([os.path.dirname(os.path.abspath(p)) for p in paths])
    except ValueError:                                # paths on different drives
        return ""


def _norm(p):
    return os.path.normcase(os.path.abspath(p))


def _under(p, root):
    return bool(p and root) and _norm(p).startswith(_norm(root).rstrip(os.sep) + os.sep)


def _same(a, b):
    """The same file or folder, under whatever name it is reached (a drive letter and the share behind it)."""
    if _norm(a) == _norm(b):
        return True
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def _root_of(list_path):
    import effortfolders as EF
    return EF.root(list_path) or os.path.dirname(os.path.abspath(list_path))


def _settings(list_path):
    s = W.read_json(os.path.join(W.data_dir_for(list_path), "settings.json"), None)
    return s if isinstance(s, dict) else {}


def _holds_list(root, list_path):
    """True when root is a folder of the same effort: the same list and app data at the same place in it."""
    return bool(root) and _is_list(os.path.join(root, os.path.relpath(os.path.abspath(list_path), _root_of(list_path))))


def came_from(list_path):
    """The folder the effort's saved paths are in when that is not its own: it was moved, or it is a copy. An effort last
    opened before 4.374.0 does not remember its folder: the matrix it saved tells it (kept in another folder that holds
    the same Effort List), or with no matrix, its documents (each keeps its place in the effort's folder too)."""
    root, s = _root_of(list_path), _settings(list_path)
    home, m = s.get(HOME) or "", s.get("compliance_path") or ""
    if home:
        return "" if _same(home, root) else home
    if _under(m, root):
        return ""
    d = os.path.dirname(os.path.abspath(m)) if m else ""
    while d and os.path.dirname(d) != d:
        if _same(d, root):
            return ""
        if _holds_list(d, list_path):
            return d
        d = os.path.dirname(d)
    if m and not os.path.exists(m) and os.path.isfile(os.path.join(root, os.path.basename(m))):
        return os.path.dirname(os.path.abspath(m))    # the old folder is gone, and the same matrix is here
    return "" if m else _by_documents(list_path, root)


def _by_documents(list_path, root):
    idx = W.read_json(os.path.join(W.data_dir_for(list_path), "documents", "index.json"), None)
    for doc in (idx.get("docs") or []) if isinstance(idx, dict) else []:
        for v in doc.get("versions", []):
            p, e = _norm(v["path"]) if v.get("path") else "", v.get("erel") or ""
            tail = os.sep + os.path.normcase(os.path.join(*e.split("/"))) if e else ""
            if tail and p.endswith(tail):
                d = os.path.abspath(v["path"])[:-len(tail)]
                return "" if _same(d, root) else d
    return ""


def _swap(value, place):
    """A saved value with every path place() answers for put at its new place (text, lists and dictionaries, keys too)."""
    if isinstance(value, str):
        return place(value)
    if isinstance(value, list):
        return [_swap(v, place) for v in value]
    if isinstance(value, dict):
        return {place(k) if isinstance(k, str) else k: _swap(v, place) for k, v in value.items()}
    return value


def _follow_all(data, old_root, place):
    """Every other file path the effort's app data holds (what the watched folders were seen to hold, changes waiting for
    a workbook), pointed at the effort's own files. Dated copies are left as they were."""
    root = os.path.abspath(old_root)
    needles = {json.dumps(root, ensure_ascii=x)[1:-1].casefold() for x in (True, False)}
    for d, subs, files in os.walk(data):
        subs[:] = [x for x in subs if x not in ("backups", "recovery")]
        for f in files:
            p = os.path.join(d, f)
            if not f.lower().endswith(".json") or f in ("lock.json", "settings.json"):
                continue
            try:
                with open(W.long_path(p), encoding="utf-8") as fh:
                    text = fh.read()
                low = text.casefold()
                if not any(n in low for n in needles):
                    continue
                was = json.loads(text)
                now = _swap(was, place)
                if now != was:
                    W.write_json(p, now)
            except (OSError, ValueError):             # one that cannot be read or written now stays as it is
                __import__("diag").swallowed()


def _unsaved_follows(data, old, new):
    """The unsaved work kept for the matrix is filed under the matrix's path: it follows the matrix."""
    a, b = (os.path.join(data, "recovery", f"matrix_{W._key(p)}.json") for p in (old, new))
    rec = W.read_json(a, None)
    if isinstance(rec, dict) and not os.path.isfile(b):
        W.write_json(b, dict(rec, path=os.path.abspath(new)))
        os.remove(a)


def _own_matrix(m, old_root, new_root, moved):
    """The effort's own matrix for the one it saved: the same file here when it was in the old folder. A copy with none of
    its own (made without it, or its matrix is kept outside the effort's folder) gets a copy of it here: two efforts never
    save into one matrix. old_root: "" when it is not known for sure, and the saved one stays while it is there."""
    if not m:
        return ""
    if _norm(m) in moved:
        return moved[_norm(m)]
    if not os.path.isfile(m):
        return ""
    if _under(m, new_root) or not (old_root and os.path.isdir(old_root)):
        return m
    if _any_matrix(new_root):
        return ""
    own = os.path.join(new_root, os.path.relpath(os.path.abspath(m), os.path.abspath(old_root)) if _under(m, old_root)
                       else os.path.basename(m))
    os.makedirs(os.path.dirname(own), exist_ok=True)
    if not os.path.exists(own):
        shutil.copy2(m, own)
    return own


def _any_matrix(*folders):
    return next((os.path.join(d, f) for d in dict.fromkeys(folders) for f in sorted(os.listdir(d))
                 if f.lower().endswith("_compliance_matrix.xlsx")), "")


def relink(list_path, old_list_path="", keep_lock=False):
    """Points the effort's saved paths at its folder's new place. Returns what it did. A path inside the old folder goes to
    the same file here even while the old one is still there (4.374.0: the effort is then a copy). keep_lock: the caller
    holds the effort."""
    import effortpkg as P
    data = W.data_dir_for(list_path)
    new_root = _root_of(list_path)
    here = os.path.dirname(os.path.abspath(list_path))
    up = os.path.relpath(here, new_root).count(os.sep) + 1 if _norm(new_root) != _norm(here) else 0
    olds = _old_paths(data)
    old_root = "" if old_list_path else came_from(list_path)
    sure = bool(old_root)                             # else a guess from the folder the saved paths share
    old_root = old_root or _old_root(olds, old_list_path, up)
    copied = bool(old_root) and not _same(old_root, new_root)

    def place(p):
        """Where a saved path is now: the same file in this folder when it was in the old one, else as it was."""
        if not (copied and p and os.path.isabs(p) and _under(p, old_root)) or \
                (_under(p, new_root) and not _under(old_root, new_root)):
            return p
        if not (sure or old_list_path) and os.path.exists(p):
            return p                                  # the old folder is only a guess: a file still there is left alone
        cand = os.path.join(new_root, os.path.relpath(os.path.abspath(p), os.path.abspath(old_root)))
        return cand if os.path.exists(cand) else p
    moved = {_norm(p): place(p) for p in olds if place(p) != p}
    m = _settings(list_path).get("compliance_path") or ""
    matrix = _own_matrix(m, old_root if sure and copied else "", new_root, moved) or _any_matrix(here, new_root)
    n = P.repoint(data, new_root, matrix, moved, keep_lock=keep_lock)   # by old place first, then by name anywhere in the folder
    if copied:
        _follow_all(data, old_root, place)
    if m and matrix and _norm(m) != _norm(matrix):
        try:
            _unsaved_follows(data, m, matrix)
        except OSError:
            __import__("diag").swallowed()
    remember(list_path)
    import effort as E
    try:
        name = E.EffortList(list_path).load().name
    except Exception:  # noqa: BLE001  an unreadable list: its file name
        name = os.path.splitext(os.path.basename(list_path))[0].replace("_Effort_List", "")
    return {"list": list_path, "data": data, "name": name, "repointed": n, "old_root": old_root, "new_root": new_root,
            "matrix": matrix}


def remember(list_path):
    """The folder the effort is in, kept with it, so the next opening knows a move or a copy."""
    st = os.path.join(W.data_dir_for(list_path), "settings.json")
    root = _root_of(list_path)
    with W.saving(st):
        s = W.read_json(st, None)
        if s is None and os.path.exists(st):
            return                                    # it could not be read now: never written over
        s = s if isinstance(s, dict) else {}
        if not s.get(HOME) or not _same(s[HOME], root):
            s[HOME] = root
            W.write_json(st, s)


def settle(list_path, backup=None):
    """An effort about to be used, held by the caller: relinked when its folder is not the one it was last opened in.
    Returns "" or, for a copy that had been saving into the original until now, the original's folder.

    Such a copy (made and worked in before 4.374.0) is given what it last showed: the original's matrix is copied over
    its own when it is the newer of the two, after backup(path) kept its own. The original is only read."""
    old = came_from(list_path)
    if not old:
        remember(list_path)
        return ""
    s = _settings(list_path)
    m, shared = s.get("compliance_path") or "", ""
    if not s.get(HOME) and _under(m, old) and os.path.isfile(m):
        own = os.path.join(_root_of(list_path), os.path.relpath(os.path.abspath(m), os.path.abspath(old)))
        if not os.path.isfile(own):
            shared = old                              # relink copies it over
        elif not _same(m, own) and os.path.getmtime(m) > os.path.getmtime(own):
            shared = old
            if backup is not None:
                backup(own)
            try:
                shutil.copy2(m, own + ".tmp")
                os.replace(own + ".tmp", own)
            except OSError:                           # open in Excel: nothing is left beside it
                if os.path.exists(own + ".tmp"):
                    os.remove(own + ".tmp")
                raise
    relink(list_path, keep_lock=True)
    return shared


def missing(info):
    """True when both the remembered Effort List and its app data folder are gone (the folder was moved, renamed or is
    offline). A new effort whose list is not saved yet, or whose app data folder is not made yet, is not missing."""
    p = (info or {}).get("path") or ""
    return bool(p) and not os.path.isfile(p) and not os.path.isdir(W.data_dir_for(p))


def write_marker(list_path, name):
    """The marker beside the effort's folder content: written when missing or out of date; never more."""
    import effortfolders as EF
    root = EF.root(list_path)
    if not root or not os.path.isdir(root):
        return ""
    path = os.path.join(root, MARKER)
    body = {"format": 1, "effort": name, "list": os.path.relpath(os.path.abspath(list_path), root),
            "about": "Open this file with Stationkeeper (or pick this folder in Efforts > Open an effort from its folder) "
                     "to open the effort, wherever the folder now lives."}
    try:
        with open(path, encoding="utf-8") as f:
            if json.load(f) == body:
                return path
    except (OSError, ValueError):
        pass
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(body, f, indent=1)
    except OSError:
        return ""
    return path
