"""Watched folders (2.94.0): the effort's Customer Documents folder, and any folder added to the library, are checked
for what changed since the documents were read, subfolders included:

- New: a file no document has (by its contents), not set aside before. Offered to add (prefilled) or set aside
  ("Not these"; a set-aside file comes back only if its contents change).
- Changed: the file a document's latest version was read from now holds other contents. Offered as a new version.
- Missing: the file a document's latest version was read from is gone. The person decides: find it (point at where it
  went), keep the record without the original, or mark the document withdrawn. Until then it is reported every check.

Checked when the effort opens, when the library refreshes, and every few minutes. A file is fingerprinted again only
when its size or time changed. Nothing is added, removed or renamed by a check itself. The state lives in the
effort's app data (watch.json). Standard library plus the effort modules.
"""
import datetime, getpass, os, re
from counted import s as _pl

FILE = "watch.json"
KINDS = (".docx", ".pdf", ".pptx", ".xlsx", ".xls", ".doc", ".txt", ".csv", ".rtf", ".pptm", ".docm", ".xlsm", ".ppt",
         ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".gif", ".webp")                         # 2.96.0: pictures


def _now():
    return datetime.datetime.now().isoformat(timespec="minutes")


def _key(p):
    return os.path.normcase(os.path.abspath(p))


def load(data_dir):
    import workspace as W
    d = W.read_json(os.path.join(data_dir, FILE), None) or {}
    return {"folders": [f for f in d.get("folders", []) if isinstance(f, dict) and f.get("path")],
            "seen": d.get("seen", {}) if isinstance(d.get("seen"), dict) else {},
            "last": d.get("last", ""), "root_seen": bool(d.get("root_seen")), "cust_seen": bool(d.get("cust_seen"))}


def save(data_dir, st):
    import workspace as W
    W.write_json(os.path.join(data_dir, FILE), st)


def add_folder(data_dir, path, category="customer", who=None):
    """Watch a folder (and its subfolders). False when it is already watched."""
    st = load(data_dir)
    if any(_key(f["path"]) == _key(path) for f in st["folders"]):
        return False
    st["folders"].append({"path": os.path.abspath(path), "category": category, "added": _now(), "by": who or getpass.getuser()})
    save(data_dir, st)
    return True


def remove_folder(data_dir, path):
    st = load(data_dir)
    n = len(st["folders"])
    st["folders"] = [f for f in st["folders"] if _key(f["path"]) != _key(path)]
    save(data_dir, st)
    return len(st["folders"]) < n


def folders(data_dir, customer_dir="", effort_root=""):
    """[(path, category, built in)]: the Customer Documents folder first, then the ones added, then (4.25.1) the
    effort's own folder, whose new files are added by themselves."""
    out = []
    if customer_dir:
        out.append((os.path.abspath(customer_dir), "customer", True))
    for f in load(data_dir)["folders"]:
        if not any(_key(f["path"]) == _key(p) for p, _c, _b in out):
            out.append((f["path"], f.get("category", "customer"), False))
    if effort_root and not any(_key(effort_root) == _key(p) for p, _c, _b in out):
        out.append((os.path.abspath(effort_root), AUTO, True))
    return out


AUTO = "ours"            # 4.25.1: a file dropped into the effort's folder is one of our own documents, kept for reference
CUSTOMER = "customer"     # 4.29.2: a file dropped into the customer's folder, after its first check, is the customer's, For the shred
CUSTOMER_AUTO = True      # tests of the table (what a folder holds at its first check, a chosen folder) turn this off
AUTO_MOST = 25           # more new files than this at once are offered, not added by themselves
# In the effort's folder any kind of file is a document to keep (answer: "reference files of any type"), except what
# programs leave behind and Stationkeeper's own files.
NOT_DOCUMENTS = (".tmp", ".lnk", ".ini", ".db", ".url", ".skeffort", ".skpkg", ".skupdate", ".sktrain", ".skredline.json",
                 ".bak", ".crdownload", ".partial", ".ds_store", ".lock")


APP_DATA = "Stationkeeper Data"   # 4.30.3: what the app publishes for the Word macros (effortdata.FOLDER) is never a document
APP_FOLDERS = (APP_DATA, __import__("matrixhistory").FOLDER)     # 4.356.0 (D58, 7): nor are the dated copies kept of the matrix
KEPT_IN = ("Matrix Versions", "Outline Versions")       # 4.371.0: where the app keeps each matrix and outline it exports or is given
_KEPT = re.compile(r"( v\d+| \(theirs, \d{4}-\d\d-\d\d\)( \d+)?|, version \d+| Outline \d{4}-\d\d-\d\d)\.\w+$", re.I)


def kept_copy(p, effort_root):
    """4.371.0 (Nicholas 2026-12-28: "the matrix would appear in the Documents and sometimes I found it confusing"): the
    file is a copy the app made of a matrix or an outline, by its folder and the name the app gives it. A file of a
    person's own put in the same folder is still a document."""
    d = os.path.dirname(os.path.abspath(p))
    return bool(effort_root and _KEPT.search(os.path.basename(p))) and _key(d) in {_key(os.path.join(effort_root, n)) for n in KEPT_IN}


def app_data_docs(lib):
    """The documents that are only the app's own published files (README, manifest, rules, schema, the effort's template
    and dictionary under Stationkeeper Data), added by mistake before 4.30.3. 4.329.1: only what is in the effort's own
    Stationkeeper Data folder, beside its list. Programs and Quick work are kept inside a folder of that name, so
    every program document was taken for the app's, dropped, and added again as the customer's."""
    home = os.path.dirname(os.path.dirname(os.path.abspath(lib.folder)))
    pub = tuple(_key(os.path.join(home, n)) + os.sep for n in APP_FOLDERS)

    def own(v):
        return bool(v.get("path")) and _key(v["path"]).startswith(pub)
    root = __import__("docfolders").root(lib)

    def kept(d):                    # 4.371.0: only as the folder check adds them; one a person gave a type stays
        return (d.get("category") == AUTO and d.get("role") == "not_needed" and not d.get("type")
                and all(not v.get("source") and kept_copy(lib.path_of(v) or v.get("path") or "", root) for v in d["versions"]))
    return [d for d in lib.all if d.get("versions") and (all(own(v) for v in d["versions"]) or kept(d))]


def drop_app_data(lib):
    """Take those documents off the list (the files themselves are the app's and stay where they are). Returns their
    names."""
    gone = app_data_docs(lib)
    for d in gone:
        lib.all.remove(d)
    if gone:
        lib.save()
    return [d.get("name", "") for d in gone]


LABELS_DONE = "program_labels_checked"     # the program's setting: not_customers looked at it


def not_customers(ws, lib):
    """4.329.1: a program's documents that the folder check dropped and added back as the customer's, For the shred (4.29.2
    to 4.329.0; see app_data_docs), have no type again. Only what the check itself put there: a type a person gave a
    document is said to be theirs (role_by), and a file added in the window keeps where it came from. Once a program: a
    label given after that is never looked at. Returns the names."""
    import programs as PG
    if lib is None or not PG.holds(ws) or ws.get(LABELS_DONE):
        return []
    out = []
    for d in lib.all:
        v = (d.get("versions") or [{}])[0]
        if (d.get("category", "customer") == CUSTOMER and d.get("role") == "matrix" and (d.get("role_by") or {}).get("suggested")
                and not v.get("source")):
            d.update(category=AUTO, role="not_needed", type="", initial="")
            out.append(d.get("name", ""))
    if out:
        lib.save()
    ws.set(LABELS_DONE, True)              # only once it is saved: a save that failed is tried again
    return out


def _skip(name):
    return name.startswith("~$") or name.startswith(".") or name.lower().endswith((".tmp", ".part.pdf"))


def walk(folder, data_dir="", skip=(), any_kind=False, not_in=()):
    """Every document under the folder, subfolders included; the app's own folders are left out. 4.25.1: skip: folders
    left out with all they hold; any_kind: every kind of file but what programs leave behind; not_in: folders whose own
    files are left out (their subfolders are still walked)."""
    out = []
    skip_dirs = ({_key(data_dir)} if data_dir else set()) | {_key(x) for x in skip if x}
    own = {_key(x) for x in not_in if x}
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith(".") and _key(os.path.join(root, d)) not in skip_dirs and d not in APP_FOLDERS
                   and not d.endswith((" - app data", "- readable copy (Stationkeeper)")) and "readable copy" not in d.lower()]
        if _key(root) in own:
            continue
        for f in files:
            if _skip(f):
                continue
            if f.lower().endswith(KINDS) or (any_kind and not f.lower().endswith(NOT_DOCUMENTS)):
                out.append(os.path.join(root, f))
    return sorted(out)


def _inside(p, roots):
    k = _key(p)
    return any(k == r or k.startswith(r + os.sep) for r in roots)


def _made_here(p):
    """4.59.3: the file is a redline copy the app made (its name and the note Prepare keeps beside it)."""
    if __import__("editednext").is_working(p):               # 4.358.0 (ID-1): a draft's copy with lost edits put back
        return True
    if " - redline copy - " not in os.path.basename(p):
        return False
    try:
        import redlinecopy as RC
        return bool(RC.sidecar(p))
    except Exception:  # noqa: BLE001
        return False


def check(lib, data_dir, customer_dir="", sha=None, effort_root="", skip=(), not_in=()):
    """{"new": [(path, category)], "changed": [(path, doc, version)], "missing": [(doc, version, path)], "auto":
    [(path, category)], "moved": [(path now, doc, version, path before)]} for the watched folders. Updates the size and
    time cache (so the next check fingerprints only what changed).

    4.25.1 (answer 9): effort_root is the effort's own folder. A file that appears in it, outside the customer's
    folder and the folders given in skip (our volumes, Response Setup, Exports, Redlines, Deleted), is in "auto": the
    window adds it by itself as one of our documents, for reference, where it sits. What was already in the folder of
    an effort that has documents, the first time it is checked, is left alone (it was never dropped in to be added), and more than AUTO_MOST
    new files at once are offered in "new" instead.

    4.29.2 (Nicholas 2026-11-13 answer 2): a file that appears in the customer's folder after that folder's first check
    is in "auto" too, as the customer's (CUSTOMER): the window adds it by itself, For the shred. What is in the folder
    at its first check is offered in "new", as before: those are read with the table, where each gets its type."""
    import docversions as DV
    sha = sha or DV.sha256
    st = load(data_dir)
    seen = st["seen"]
    watched = folders(data_dir, customer_dir, effort_root)
    roots = [_key(p) for p, _c, _b in watched if os.path.isdir(p)]
    er = _key(effort_root) if effort_root else ""
    first_root = bool(er) and not st.get("root_seen") and bool(lib.all)     # a new effort has nothing "from before"
    ck = _key(customer_dir) if customer_dir else ""
    cust_later = CUSTOMER_AUTO and bool(ck) and bool(st.get("cust_seen"))    # 4.29.2: after its first check, the customer's folder adds by itself
    auto = []
    import ourcopy as OC                          # 4.377.0: our copy of a customer's file that is gone does not stand for that file
    shas = {v.get("sha256") for d in lib.all for v in d["versions"] if not (OC.is_blank(d, v) and OC.source(lib, d) is None)}
    latest = {}                                   # file path -> (doc, version) of each document's latest version
    sources = {}                                  # 3.15.1: where a latest version came from, outside the effort
    for d in lib.all:
        if d["versions"]:
            v = d["versions"][-1]
            p = lib.path_of(v)
            if p:
                latest[_key(p)] = (d, v)
            if v.get("source") and not v.get("source_gone"):
                sources[_key(v["source"])] = (d, v)
    out = {"new": [], "changed": [], "missing": [], "auto": [], "moved": []}
    found = set()
    again = {}                                    # 4.187.8: a fingerprint here already, at a place no document is read from
    for folder, cat, _b in watched:
        if not os.path.isdir(folder):
            continue
        is_root = bool(er) and _key(folder) == er
        for p in (walk(folder, data_dir, skip, True, not_in) if is_root else walk(folder, data_dir)):
            k = _key(p)
            if k in found:
                continue
            found.add(k)
            try:
                s = os.stat(p)
            except OSError:
                continue
            c = seen.get(k) or {}
            if c.get("size") == s.st_size and c.get("mtime") == int(s.st_mtime) and c.get("sha"):
                h = c["sha"]
            else:
                try:
                    h = sha(p)
                except OSError:
                    continue
            seen[k] = {"size": s.st_size, "mtime": int(s.st_mtime), "sha": h, "state": c.get("state", "") if c.get("sha") == h else ""}
            if k in latest or k in sources:
                d, v = latest.get(k) or sources[k]
                if OC.link(d) and not d.get("draft"):              # 4.377.0: our copy being filled in: its row says In Work
                    continue
                if h != v.get("sha256") and h not in shas and seen[k]["state"] != "ignored":
                    out["changed"].append((p, d, v))
                continue
            if h in shas:
                again.setdefault(h, []).append(p)
                continue
            if seen[k]["state"] in ("ignored", "before"):
                continue
            if _made_here(p) or (is_root and kept_copy(p, effort_root)):    # 4.371.0; 4.59.3: a Word copy Prepare made is not a document that came in
                seen[k]["state"] = "ignored"
                continue
            if is_root:
                if first_root:
                    seen[k]["state"] = "before"      # here before the effort's folder was watched: left alone
                else:
                    auto.append((p, AUTO))
                continue
            rel = os.path.relpath(os.path.dirname(p), folder).replace(os.sep, "/").strip("./")
            if cust_later and _key(folder) == ck:
                auto.append((p, CUSTOMER))           # 4.29.2 (answer 2): added by itself, For the shred
                continue
            out["new"].append((p, cat or DV.guess_category(rel + "/" + os.path.basename(p), "customer")))
    for k, (d, v) in latest.items():
        if d.get("withdrawn") or v.get("missing_kept"):
            continue
        if k not in found and _inside(k, roots) and not os.path.isfile(k):
            out["missing"].append((d, v, lib.path_of(v)))
    for k, (d, v) in sources.items():             # 3.15.1: the file it came from left its watched folder
        if d.get("withdrawn") or v.get("missing_kept") or k in latest:
            continue
        if k not in found and _inside(k, roots) and not os.path.isfile(v["source"]):
            out["missing"].append((d, v, v["source"]))
    for m in list(out["missing"]):               # 4.187.8: the same file found at another place in the folders: it moved
        if m[1].get("sha256") in again:
            out["missing"].remove(m)
            at = again[m[1]["sha256"]]            # 4.377.0: a customer's file and our copy both moved: each to its own side
            best = min(at, key=lambda p: (_inside(p, [ck]) if m[0].get("made_from") else bool(ck) and not _inside(p, [ck]), os.path.basename(p) != os.path.basename(m[2])))
            at.remove(best)
            if not at:
                again.pop(m[1]["sha256"])
            out["moved"].append((best, m[0], m[1], m[2]))
    for k in [k for k in seen if k not in found]:            # forget files that are gone (missing documents are in the library)
        seen.pop(k, None)
    if er and os.path.isdir(effort_root):
        st["root_seen"] = True
    if ck and os.path.isdir(customer_dir):
        st["cust_seen"] = True
    out["auto" if len(auto) <= AUTO_MOST else "new"] += auto
    st["last"] = _now()
    save(data_dir, st)
    return out


def still_missing(found, lib):
    """4.356.0 (open item D49): what a check found, with "missing" looked at once more against the documents as they are
    now (lib, just loaded). The check runs beside the add: a file the app moved to its own folder meanwhile was read as
    gone, and stayed so on the screen until the next check."""
    if not found or not found.get("missing"):
        return found
    left = []
    for d, v, p in found["missing"]:
        now = lib.doc(d["id"])
        if not now or not now["versions"] or now.get("withdrawn") or now["versions"][-1].get("missing_kept"):
            continue
        last = now["versions"][-1]
        if _key(p) in [_key(q) for q in (lib.path_of(last), last.get("source")) if q] and not os.path.isfile(p):
            left.append((d, v, p))
    found["missing"] = left
    return found


def set_aside(data_dir, paths):
    """'Not these': the files are not offered again unless their contents change."""
    st = load(data_dir)
    for p in paths:
        c = st["seen"].setdefault(_key(p), {})
        c["state"] = "ignored"
    save(data_dir, st)
    return len(paths)


def _source_only(lib, v, path):
    """3.15.1: the file gone is the one it was added from, and the effort's own copy is still here."""
    import docversions as DV
    return bool(path) and DV.same_path(path, v.get("source", "")) and lib.has_original(v)


def keep_without_original(lib, rec, doc_id, who=None, path=None):
    """The document stays, read text and all, with its original file gone; the check stops asking. 3.15.1: when only
    the file it came from is gone (the effort's copy is here), the check stops asking about that file."""
    d = lib.doc(doc_id)
    if d is None or not d["versions"]:
        return False
    v = d["versions"][-1]
    if _source_only(lib, v, path):
        v["source_gone"] = {"when": _now(), "who": who or getpass.getuser()}
        lib.save()
        if rec is not None:
            rec.log("document", f"{d['name']}: its file left the watched folder; the effort's copy is kept", who=who, save=True)
        return True
    v["missing_kept"] = {"when": _now(), "who": who or getpass.getuser()}
    lib.save()
    if rec is not None:
        rec.log("document", f"{d['name']}: original file gone; record kept without it", who=who, save=True)
    return True


def mark_withdrawn(lib, rec, doc_id, who=None):
    """The customer withdrew the document: it stays in the library, marked withdrawn, and stops building the matrix."""
    d = lib.doc(doc_id)
    if d is None:
        return False
    d["withdrawn"] = {"when": _now(), "who": who or getpass.getuser()}
    if d.get("role") == "matrix":
        d["role"] = "reference"
    lib.save()
    if rec is not None:
        rec.log("document", f"{d['name']}: marked withdrawn (its file is gone)", who=who, save=True)
    return True


def found_at(lib, rec, doc_id, path, who=None, was=None):
    """'Find it': the document's latest version is the file at path now. True when its contents match (the file only
    moved); False when they differ (then it is a new version, added the usual way)."""
    import docversions as DV
    d = lib.doc(doc_id)
    if d is None or not d["versions"] or not os.path.isfile(path):
        return False
    v = d["versions"][-1]
    if DV.sha256(path) != v.get("sha256"):
        return False
    if _source_only(lib, v, was):                 # 3.15.1: it came from a watched folder: follow the file there
        v["source"] = os.path.abspath(path)
        v.pop("source_gone", None)
        lib.save()
        if rec is not None:
            rec.log("document", f"{d['name']}: the file it came from was found at a new place", who=who, save=True)
        return True
    import effortlib as EL                          # 3.78.0: rel and erel follow the file
    EL.set_path(lib, v, path)
    v.pop("missing_kept", None)
    lib.save()
    if rec is not None:
        rec.log("document", f"{d['name']}: its file was found at a new place", who=who, save=True)
    return True


def relative_folders(found_paths, data_dir, customer_dir="", effort_root=""):
    """{path: its folder relative to the watched folder it is in} (the folder names become tags)."""
    roots = sorted((p for p, _c, _b in folders(data_dir, customer_dir, effort_root)), key=len, reverse=True)
    out = {}
    for p in found_paths:
        for r in roots:
            if _key(p).startswith(_key(r) + os.sep):
                rel = os.path.relpath(os.path.dirname(p), r).replace(os.sep, "/")
                out[p] = "" if rel == "." else rel
                break
    return out


def summary(found):
    """One line for the notice."""
    parts = []
    if found["new"]:
        parts.append(f"{len(found['new'])} new file{_pl(len(found['new']))}")
    if found["changed"]:
        parts.append(f"{len(found['changed'])} changed file{_pl(len(found['changed']))}")
    if found["missing"]:
        parts.append(f"{len(found['missing'])} document file{_pl(len(found['missing']))} missing")
    if found.get("auto"):
        parts.append(f"{len(found['auto'])} file{_pl(len(found['auto']))} came into the effort's folder")
    return ", ".join(parts)
