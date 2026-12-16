"""Documents' folders are the effort's folder on disk (4.171.0, step DH2 of the Documents hub; Nicholas 2026-12-10:
"I need to be able to create a file system in the documents page and select where things go when uploaded and be able
to move things around"; his card answer the same day: "The effort's folder, plus four new").

A place is a folder's path under the effort's folder, with "/" between the names ("" is the effort's folder itself). The
tree is read from the disk each time, so File Explorer shows the same folders; nothing about it is saved. An older
effort's categories are already folders there (Library\\Bidders Library, Library\\Our Documents, ...), so they show as
they are. A document is where its newest file is. Moving a document moves its files; what the document is (its source
and purpose) never changes with a move.

places(lib)                 every folder shown, sorted, parents before children
place_of(lib, d)            where a document is: a place, or ELSEWHERE for a file kept outside the effort's folder
where(lib) / count(at, place)   {document: place}; how many documents are in a folder or below it
new_folder(lib, parent, name) -> the new place, or ""
move(lib, doc_id, place)    -> [(from, to)]
rename(lib, place, name) / move_folder(lib, place, parent) -> the new place, or "" with why in last_error
delete(lib, place)          an empty folder is removed -> True
made(lib)                   the files the app made (setups, exports, redline copies, the effort's workbooks)
start(effort_path)          a new effort's folders take the types and colors the team's tree gives them (DF1)
Rules only; nothing leaves the PC."""
import os, re, shutil

ELSEWHERE = "*elsewhere"
MADE_ROLES = ("setup", "exports", "redlines")
HIDE_ROLES = ("exports", "redlines")              # the app's own, shown only once a document is kept there. 4.187.8 (Nicholas
                                                  # 2026-12-14: "the base folder 01_Proposal is missing"): the volumes' folder
                                                  # always shows; DF1 (call f): so does 10_Proposal Management (Response Setup)
last_error = ""


def _norm(p):
    return os.path.normcase(os.path.abspath(p))


def root(lib):
    return getattr(lib, "effort_root", "") or "" if lib is not None else ""


def path(lib, place):
    r = root(lib)
    return os.path.join(r, *[x for x in (place or "").split("/") if x]) if r else ""


def rel(lib, p):
    """The place of a folder path inside the effort's folder; None outside it."""
    r = root(lib)
    if not r or not p:
        return None
    a, b = _norm(p), _norm(r)
    if a == b:
        return ""
    if not a.startswith(b + os.sep):
        return None
    return os.path.relpath(os.path.abspath(p), os.path.abspath(r)).replace(os.sep, "/")


def _own(name):
    """The app's own folders, never shown: its data, what the macros read, the Trash, readable copies."""
    import doctrash as T
    import watch as WA
    return (name.startswith(".") or name in (WA.APP_DATA, T.VISIBLE) or name.endswith(" - app data")
            or "readable copy" in name.lower())


def role_places(lib, roles):
    """{place: role} for the folders the app saves into (the team's tree, or the older names where they are in use)."""
    import effortfolders as EF
    out = {}
    r = root(lib)
    for k in roles if r else ():
        try:
            got = rel(lib, EF.folder(os.path.join(r, "x.xlsx"), k, make=False))   # EF works from the list's path
        except Exception:  # noqa: BLE001
            got = None
        if got:
            out[got] = k
    return out


def place_of(lib, d):
    vs = d.get("versions") or []
    p = lib.path_of(vs[-1]) if vs else ""
    got = rel(lib, os.path.dirname(os.path.abspath(p))) if p else None
    return ELSEWHERE if got is None else got


def _under(place, parent):
    return place == parent or place.startswith(parent + "/")


def where(lib):
    """{document id: its place}, worked out once for a fill."""
    return {d["id"]: place_of(lib, d) for d in lib.all}


def places(lib, at=None):
    """Every folder under the effort's folder a document can be in. The app's own folders are left out; Exports and
    Redlines, where the app saves its own files, show only when a document is in them; every other folder of the tree
    shows even when empty (4.187.8; DF1)."""
    r = root(lib)
    if not r or not os.path.isdir(r):
        return []
    used = set((at if at is not None else where(lib)).values()) - {ELSEWHERE}
    hide = role_places(lib, HIDE_ROLES)
    out = []
    for dp, dn, _fn in os.walk(r):
        dn[:] = sorted((x for x in dn if not _own(x)), key=str.lower)
        here = rel(lib, dp)
        if not here:
            continue
        if any(_under(here, h) for h in hide) and not any(_under(u, here) for u in used):
            dn[:] = []
            continue
        out.append(here)
    return out


def _in(p, place):
    return p == place if place in ("", ELSEWHERE) else p != ELSEWHERE and _under(p, place)


def count(at, place):
    """How many documents are in the folder or below it. at: where(lib)."""
    return sum(1 for p in at.values() if _in(p, place))


def in_place(lib, docs, place, at=None):
    """The documents in a folder or below it (in the effort's folder itself: only the ones directly in it)."""
    if place is None:
        return list(docs)
    at = at if at is not None else where(lib)
    return [d for d in docs if _in(at.get(d["id"], ELSEWHERE), place)]


def clean(name):
    name = " ".join((name or "").split()).strip("/\\. ")
    return re.sub(r'[<>:"|?*/\\]', "_", name)


def new_folder(lib, parent, name):
    """A real folder inside parent ("" is the effort's folder). Returns its place, or "" (no name, or no effort)."""
    name = clean(name)
    if not name or not root(lib) or parent == ELSEWHERE:
        return ""
    place = "/".join(x for x in ((parent or ""), name) if x)
    os.makedirs(path(lib, place), exist_ok=True)
    return place


def _unique(dest):
    if not os.path.exists(dest):
        return dest
    import datetime
    base, ext = os.path.splitext(dest)
    return f"{base}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}"


def _keep_words(lib, d, place):
    """The saved category and folder follow the file when it stays inside its own category's folder (what the older
    pages and a new version's copy read); anywhere else they are left as they were."""
    import effortlib as EL
    cat = d.get("category", "customer")
    if cat == "customer":
        return
    top = rel(lib, EL.folder_path(lib, cat, "")) if getattr(lib, "library_root", "") else None
    if top and _under(place, top):
        d["folder"] = place[len(top):].strip("/")


def move(lib, doc_id, place, only=None):
    """The document's files move into the folder (only: just these versions' files, 4.173.0). A file kept outside the
    effort's folder is copied in, and the copy is the document's file from then on. Returns [(from, to)]."""
    import effortlib as EL
    d = lib.doc(doc_id)
    dest_dir = path(lib, place)
    if d is None or not dest_dir or place == ELSEWHERE:
        return []
    moves = []
    for v in d.get("versions", []):
        src = lib.path_of(v)
        if not src or not os.path.isfile(src) or _norm(os.path.dirname(src)) == _norm(dest_dir) or (only is not None and v["id"] not in only):
            continue
        os.makedirs(dest_dir, exist_ok=True)
        dest = _unique(os.path.join(dest_dir, os.path.basename(src)))
        if rel(lib, os.path.dirname(os.path.abspath(src))) is None and not EL._ours(lib, src):
            shutil.copy2(src, dest)
        else:
            shutil.move(src, dest)
        EL.set_path(lib, v, dest)
        moves.append((src, dest))
    if moves:
        _keep_words(lib, d, place)
        lib.save()
    return moves


def fixed(lib, place):
    """Why a folder cannot be renamed, moved or deleted here ('' when it can): the app saves into it."""
    roles = role_places(lib, MADE_ROLES + ("volumes", "customer"))
    if place in roles:
        return "Stationkeeper saves into this folder. Change its name in Settings > Folders and file names."
    if place in ("", ELSEWHERE):
        return "This is not a folder you can change here."
    return ""


def _fail(text):
    global last_error
    last_error = text
    return ""


def _relocate(lib, place, to):
    src, dest = path(lib, place), path(lib, to)
    if not src or not os.path.isdir(src):
        return _fail("That folder is no longer there.")
    if _norm(src) == _norm(dest):
        return to
    if os.path.exists(dest):
        return _fail("A folder with that name is already there.")
    if _under(to, place):
        return _fail("A folder cannot go inside itself.")
    files = [(d, v, lib.path_of(v)) for d in lib.all for v in d.get("versions", [])]
    inside = [(d, v, p) for d, v, p in files if p and _norm(p).startswith(_norm(src) + os.sep)]
    import effortlib as EL
    try:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.move(src, dest)
    except OSError:
        return _fail("The folder could not be moved (a file in it is open in another program?). Close it, then try again.")
    for d, v, p in inside:
        EL.set_path(lib, v, os.path.join(dest, os.path.relpath(os.path.abspath(p), os.path.abspath(src))))
        _keep_words(lib, d, place_of(lib, d))
    __import__("typemarks").moved(lib, place, to)          # 4.172.0 (DH3): the type the folder gives goes with it
    __import__("foldercolors").moved(lib, place, to)       # DF1: and its color
    lib.save()
    return to


def rename(lib, place, name):
    name = clean(name)
    why = fixed(lib, place)
    if why or not name:
        return _fail(why or "Give the folder a name.")
    return _relocate(lib, place, "/".join(place.split("/")[:-1] + [name]))


def move_folder(lib, place, parent):
    why = fixed(lib, place)
    if why or parent == ELSEWHERE:
        return _fail(why or "Pick a folder in the effort's folder.")
    return _relocate(lib, place, "/".join(x for x in ((parent or ""), place.split("/")[-1]) if x))


def delete(lib, place):
    """Only an empty folder goes (folders inside it that are empty too go with it)."""
    why = fixed(lib, place)
    p = path(lib, place)
    if why or not p or not os.path.isdir(p):
        return bool(_fail(why or "That folder is no longer there."))
    if any(fn for _dp, _dn, fn in os.walk(p)):
        return bool(_fail("The folder still holds files. Move or delete them first."))
    try:
        for dp, _dn, _fn in os.walk(p, topdown=False):
            os.rmdir(dp)
    except OSError:
        return bool(_fail("The folder could not be removed. Close anything that has it open, then try again."))
    gone = __import__("typemarks").moved(lib, place, None)
    if __import__("foldercolors").moved(lib, place, None) or gone:
        lib.save()
    return True


def made(lib):
    """The files the app made, newest first: [{"name", "path", "place", "when", "earlier": [paths]}]. A file saved again
    under the same name with a later date or number stacks under the newest one."""
    import docversions as DV
    r = root(lib)
    if not r:
        return []
    found = []
    for place in role_places(lib, MADE_ROLES):
        for dp, dn, fn in os.walk(path(lib, place)):
            dn[:] = [x for x in dn if not _own(x)]
            found += [os.path.join(dp, f) for f in fn if not f.startswith(("~$", "."))]
    try:
        found += [os.path.join(r, f) for f in os.listdir(r)
                  if f.lower().endswith((".xlsx", ".xlsm")) and not f.startswith("~$") and os.path.isfile(os.path.join(r, f))]
    except OSError:
        pass
    known = {_norm(lib.path_of(v)) for d in lib.all for v in d.get("versions", []) if lib.path_of(v)}
    groups = {}
    for p in found:
        if _norm(p) in known:
            continue
        key = (_norm(os.path.dirname(p)), DV.stem(os.path.basename(p)) or os.path.basename(p).lower(), os.path.splitext(p)[1].lower())
        groups.setdefault(key, []).append(p)
    out = []
    for ps in groups.values():
        ps.sort(key=lambda p: os.path.getmtime(p) if os.path.exists(p) else 0, reverse=True)
        import datetime
        when = datetime.datetime.fromtimestamp(os.path.getmtime(ps[0])).strftime("%Y-%m-%d %H:%M") if os.path.exists(ps[0]) else ""
        out.append({"name": os.path.basename(ps[0]), "path": ps[0], "place": rel(lib, os.path.dirname(ps[0])) or "",
                    "when": when, "earlier": ps[1:]})
    return sorted(out, key=lambda e: e["when"], reverse=True)


def start(effort_path):
    """A new effort (DF1; before, four unnumbered folders were made here): each folder of the team's tree gives the type
    and shows the color Settings > Folders and file names sets for it. Returns {place: (type, color)}."""
    try:
        return __import__("foldercolors").seed(effort_path)
    except Exception:  # noqa: BLE001  the effort is made all the same; its folders give no type yet
        import diag
        diag.swallowed()
        return {}
