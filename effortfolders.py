"""An effort's own folders (2.90.0): one folder per effort, laid out so a person can find everything without the app.

    <effort>\\
      Customer Documents\\     the RFP and its attachments, as the customer sent them
      Volumes\\                the Word volumes the team writes
      Response Setup\\         the documents writers start from
      Exports\\                acronym lists, status reports, the calendar, reviews, Export all
      <name>_Compliance_Matrix.xlsx
      <name>_Effort_List.xlsx
      <name>_Effort_List - app data\\   the app's working files for the effort (a note inside says not to edit them)

A new effort gets the team's tree (4.24.0: eleven numbered folders unless the team set its own; folderplan). An older
effort keeps its files where they are (its older folder is used where the tree's is not there); a folder appears the first time
something is saved into it. Every save still asks where to put the file: these are only where the dialog starts.
Standard library only.
"""
import os

SUBS = {"customer": "Customer Documents", "volumes": "Volumes", "setup": "Response Setup", "exports": "Exports",
        "redlines": "Redlines"}                          # 4.8.0: the redline copies and exception tables
NOTE = "About this folder.txt"
NOTE_TEXT = ("Stationkeeper keeps this effort's working files here: the record, the document library and its versions,\r\n"
             "what was taken from documents, change decisions, backups of the matrix and the calendar.\r\n\r\n"
             "Do not edit, move or rename anything in this folder. Keep it beside the effort list: effort packages and\r\n"
             "backups carry it, and the effort opens from it. Your own files go in the folders beside it.\r\n")


_FIELDS = {}                       # 2.95.0: effort root -> its fields (name, client, solicitation...) for folder and file names


def root(effort_path):
    """The effort's folder. 2.95.0: when the team keeps the effort list in a folder of its tree (Settings > Folders and
    file names), the root is that many folders up (kept in the effort's settings as root_up)."""
    if not effort_path:
        return ""
    d = os.path.dirname(os.path.abspath(effort_path))
    up = _root_up(effort_path)
    for _ in range(up):
        d = os.path.dirname(d)
    return d


def _root_up(effort_path):
    try:
        return max(0, min(4, int(_settings(effort_path).get("root_up", 0))))
    except (ValueError, TypeError):
        return 0


def _settings(effort_path):
    import json
    import workspace as W
    try:
        with open(os.path.join(W.data_dir_for(effort_path), "settings.json"), encoding="utf-8") as f:
            got = json.load(f)
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def own_layout(effort_path):
    """4.376.0 (SF-1; decision 214): the effort started in a folder with its own layout, or with a copy of one. None of
    the default folders is made in it; a kind of file the app saves goes to the folder picked for it (own_places)."""
    return bool(effort_path) and _settings(effort_path).get("own_layout") is True


def own_places(effort_path):
    """{the kind of file (folderplan's jobs): its folder in the effort} as picked, for an effort with its own layout."""
    got = _settings(effort_path).get("own_places") if effort_path else None
    return {k: v for k, v in got.items() if isinstance(v, str)} if isinstance(got, dict) else {}


def set_own_place(effort_path, kind, place):
    import workspace as W
    W.Workspace(W.data_dir_for(effort_path), "").set("own_places", dict(own_places(effort_path), **{kind: place}))


def _own(effort_path, kind, p):
    """The folder for a kind of file in an effort with its own layout: the one picked, else his folder that has the
    default name, else the effort's folder."""
    r = root(effort_path)
    got = own_places(effort_path).get(kind)
    if got is not None:
        q = os.path.join(r, *[x for x in got.split("/") if x])
        if os.path.isdir(q):
            return q
    return p if os.path.isdir(p) else r


def remember(effort_path, fields):
    """2.95.0: the effort's fields for folder names with {Effort}, {Client}..."""
    if effort_path:
        _FIELDS[root(effort_path)] = {k: v for k, v in (fields or {}).items() if v}


def fields_of(effort_path):
    return dict(_FIELDS.get(root(effort_path), {}))


def _make(p, fallback):
    try:
        __import__("workspace").make_folder(p)
        return p
    except OSError:
        return fallback


def on_disk(r, parts):
    """The folder as it is spelled on disk (DF1: the tree's names are capitalized now; an effort made before keeps
    01_proposal, and Windows sees one folder, so the app does too, on any PC)."""
    cur = r
    for i, x in enumerate(parts):
        try:
            names = os.listdir(cur)
        except OSError:
            names = []
        hit = x if x in names else next((n for n in names if n.lower() == x.lower() and os.path.isdir(os.path.join(cur, n))), None)
        if hit is None:
            return os.path.join(cur, *parts[i:])
        cur = os.path.join(cur, hit)
    return cur


def folder(effort_path, kind, make=True):
    """The effort's folder with that job (customer, volumes, setup, exports; 2.95.0: as the team's tree names it), created
    unless make is False; '' with no effort."""
    import folderplan as FP
    r = root(effort_path)
    if not r:
        return ""
    parts = FP.folder_path(FP.folder_of(role=kind), fields_of(effort_path)) or [SUBS[kind]]
    p = _kept(r, on_disk(r, parts), kind)
    if own_layout(effort_path):                      # 4.376.0: with nothing picked, looking says the default (as in a program)
        got = _own(effort_path, kind, p)
        return got if make or got != r else p
    return _make(p, r) if make else p


def _kept(r, p, kind):
    """4.24.0: an effort made before the tree changed keeps its folders. The older folder for a job (Customer
    Documents, Volumes, Response Setup, Exports) is used while it holds files, or while the tree's folder is not
    there; Make the folders in this effort adds the tree to an older effort and changes nothing else. Move the files
    into the tree's folder and that one is used from then on."""
    if kind in SUBS:
        old = os.path.join(r, SUBS[kind])
        if os.path.isdir(old) and os.path.normcase(old) != os.path.normcase(p) and (_holds(old) or not os.path.isdir(p)):
            return old
    return p


def _holds(p):
    """A file anywhere under the folder."""
    for _dp, _dn, fn in os.walk(p):
        if fn:
            return True
    return False


def place(effort_path, key, fields=None, ext=None, make=True):
    """2.95.0: where a save dialog starts for an output: its folder in the team's tree, with its name by the team's
    pattern ("" for an output that is a folder). Fields add to the effort's own."""
    import folderplan as FP
    r = root(effort_path)
    f_all = dict(fields_of(effort_path), **{k: v for k, v in (fields or {}).items() if v})
    if not r:
        return FP.name_of(key, f_all, ext=ext) if key in FP.OUT else ""
    rel = FP.folder_of(key)
    parts = FP.folder_path(rel, f_all)
    d = on_disk(r, parts) if parts else r
    if parts:
        d = _kept(r, d, next((t["role"] for t in FP.current()["tree"] if t["path"] == rel), ""))
    if parts and own_layout(effort_path):
        d = _own(effort_path, FP.OUT[key][1] if key in FP.OUT else "exports", d)
    elif make:
        d = _make(d, r)
    if key not in FP.OUT or not FP.OUT[key][3] and ext is None:
        return d
    return os.path.join(d, FP.next_version(d, key, f_all, ext=ext))


def out(effort_path, name="", kind="exports"):
    """Where a save dialog starts: the effort's Exports (or other) folder, with the suggested file name."""
    f = folder(effort_path, kind)
    return os.path.join(f, name) if f and name else (f or name)


def create_all(effort_path, fields=None):
    """Every folder of the team's tree (2.95.0), then the four jobs' folders. Existing folders are left as they are."""
    import folderplan as FP
    if fields:
        remember(effort_path, fields)
    r = root(effort_path)
    if not r:
        return []
    made = []
    for t in FP.current()["tree"]:
        parts = FP.folder_path(t["path"], fields_of(effort_path))
        if parts:
            made.append(_make(on_disk(r, parts), r))
    return list(dict.fromkeys(made + [folder(effort_path, k) for k in SUBS]))


def new_list_path(efforts_dir, name, fields=None):
    """2.95.0: where a new effort's list goes: Efforts/<name>/[the team's home folder]/<list name>. Returns (path, how
    many folders up the effort's root is)."""
    import folderplan as FP
    import re
    safe = re.sub(r"[^A-Za-z0-9 _.-]+", "", name).strip() or "Effort"
    f = dict(fields or {}, Effort=name)
    home = FP.folder_path(FP.current().get("home", ""), f)
    nm = FP.name_of("effort_list", f)
    return os.path.join(efforts_dir, safe.replace(" ", "_"), *home, nm), len(home)


def note_app_data(data_dir):
    """The note inside the effort's app data folder (written once)."""
    p = os.path.join(data_dir, NOTE)
    if data_dir and os.path.isdir(data_dir) and not os.path.exists(p):
        try:
            with open(p, "w", encoding="utf-8") as f:
                f.write(NOTE_TEXT)
        except OSError:
            pass
    return p
