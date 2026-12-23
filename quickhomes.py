"""Quick work (4.93.0; Nicholas 2026-11-23: "we may start with an effort or we may not"; 2026-11-30 00:36: no question
first). A Quick tool works at once, with no question about an effort. What it makes is kept under the file's own name
(decision 60's named home, with nothing asked): an ordinary effort the registry marks quick, saved in
Stationkeeper Data\\Quick work\\<name>, so Documents, Shred and every other page work in it as in any effort. It is not
listed with the efforts: Quick tools lists it under Recent work, and while it is open the line across the page reads
"Kept in: <name>" with Move to an effort... beside it. Moving makes it an effort the person names and saves where they
choose (decisions 184, 185); skqt/quickview does that, by an effort package, so every path follows and nothing is read
again. 4.106.0: Make a Word file from a PDF keeps its work the same way (skqt/quickword): the PDF in Documents, its Word
file in the work's Redlines folder. 4.108.0: the Submission Check on one file keeps its volume and its last report
the same way (skqt/quickcheck). Nothing here moves or removes a file. Standard library plus the effort modules.
"""
import datetime, os, re
from saydate import day as say_day

KEY = "quick"
FOLDER = "Quick work"
FALLBACK = "Quick work"
KEPT_WHY = "Work from Quick tools, kept under its file's name until you move it to an effort."


def quick_dir(data_dir):
    return os.path.join(data_dir, FOLDER)


def _info(registry, name):
    return (registry.get(name) or {}) if name else {}


def is_quick(registry, name):
    return bool(_info(registry, name).get(KEY))


def names(registry):
    """The quick homes this PC knows, newest first (by when each was made), only those whose list is still there."""
    got = [n for n in registry.names() if is_quick(registry, n) and os.path.isfile(_info(registry, n).get("path", ""))]
    return sorted(got, key=lambda n: (_info(registry, n).get("made", ""), n.casefold()), reverse=True)


def _stem(name):
    return re.sub(r"[^A-Za-z0-9 _.-]+", "", name).strip().replace(" ", "_") or "Quick_work"


def make(registry, data_dir, paths, when=None):
    """A home named from the first file's name (" 2", " 3"... when the name is taken), made empty and registered quick.
    Nothing is asked. Returns its name."""
    import effort as E
    import effortfolders as EF
    import homes as HM
    name = HM.free_name(registry, HM.suggest_name(paths) or FALLBACK)
    root, stem = quick_dir(data_dir), _stem(name)
    folder, k = os.path.join(root, stem), 2
    while os.path.exists(folder):
        folder = os.path.join(root, f"{stem}_{k}")
        k += 1
    os.makedirs(folder)
    path = os.path.join(folder, f"{stem}_Effort_List.xlsx")
    L = E.EffortList(path, name)
    L.pending = True
    L.save()
    EF.create_all(path)
    made = (when or datetime.datetime.now()).isoformat(timespec="seconds")
    registry.put(name, path=path, customer_dir=EF.folder(path, "customer"), volumes_dir=EF.folder(path, "volumes"),
                 first_use="volume", **{KEY: True, "made": made})
    return name


def documents(registry, name):
    """How many documents the home holds, read from its saved files (0 when it cannot be read)."""
    path = _info(registry, name).get("path", "")
    if not path or not os.path.isfile(path):
        return 0
    try:
        import docversions as DV
        import workspace as W
        return len(DV.Library(os.path.join(W.data_dir_for(path), "documents")).load().all)
    except Exception:  # noqa: BLE001
        return 0


def volumes(registry, name):
    """How many volumes the home's Submission Check holds (4.108.0), read from its saved settings (0 when not read)."""
    path = _info(registry, name).get("path", "")
    if not path or not os.path.isfile(path):
        return 0
    try:
        import workspace as W
        return len((W.read_json(os.path.join(W.data_dir_for(path), "settings.json"), {}) or {}).get("submission_volumes") or [])
    except Exception:  # noqa: BLE001
        return 0


def holds_text(docs, shredded=None, total=None, copies=0, volumes=0):
    """'1 document', '2 documents, 31 of 77 pieces shredded', '1 document, 1 Word file' or 'nothing yet'.
    copies (4.106.0): the Word files Make a Word file from a PDF made, kept in the work's Redlines folder.
    volumes (4.108.0): the Word files the Submission Check holds as volumes ("1 volume")."""
    parts = []
    if docs:
        parts.append(f"{docs} document" + ("" if docs == 1 else "s"))
    if total:
        import shredwords as SW
        parts.append(SW.progress(shredded or 0, total))
    if copies:
        parts.append(f"{copies} Word file" + ("" if copies == 1 else "s"))
    if volumes:
        parts.append(f"{volumes} volume" + ("" if volumes == 1 else "s"))
    return ", ".join(parts) if parts else "nothing yet"


def word_files(list_path):
    """The Word files made from the work's PDFs and pictures (4.106.0), in its Redlines folder: their paths."""
    import effortfolders as EF
    import redlinecopy as RC
    folder = EF.folder(list_path, "redlines", make=False) if list_path else ""
    return RC.copies(folder) if folder and os.path.isdir(folder) else []


def row_text(registry, name):
    """Recent work's line for a home: its name, what it holds and the day it was made."""
    made = say_day(str(_info(registry, name).get("made", "")))
    return f"{name}    ({holds_text(documents(registry, name), volumes=volumes(registry, name))}{', ' + made if made else ''})"


def listed(registry, name, open_name=""):
    """Whether a home shows in the Working on box: an effort or a program always; a quick home only while it is open;
    Unfiled while it is open or holds work from before (4.51.0)."""
    info = _info(registry, name)
    if info.get(KEY):
        return name == open_name
    if info.get("unfiled"):
        import homes as HM
        return name == open_name or HM.holds_work(registry)
    return True


def kept_line(name):
    return f"Kept in: {name}"


def moved_text(old, new, docs, shredded=None, total=None, copies=0, volumes=0):
    """The notice after a move: the home's name, the effort's name and what moved."""
    what = holds_text(docs, shredded, total, copies, volumes)
    who = f"{old} moved to {new}" if old.casefold() != new.casefold() else f"{new} is an effort now"
    return f"{who}: {what}." if what != "nothing yet" else f"{who}."


KEEPS = (".json", ".bak", ".tmp", ".lock", ".log")       # the app's own bookkeeping in a home's data folder
OWN = ("about this folder.txt",)                         # and the files the app writes there on opening


def empty(registry, name):
    """4.132.0: whether the home holds nothing (no document, no volume, no Word file): only then can it be taken away.
    Strict (review on PR 6): a store that cannot be read, or any other file in the home's folder (beyond its list and
    the app's own bookkeeping), counts as holding something."""
    if not is_quick(registry, name):
        return False
    path = _info(registry, name).get("path", "")
    if not path or not os.path.isfile(path):
        return False
    try:
        import docversions as DV
        import workspace as W
        data = W.data_dir_for(path)
        if DV.Library(os.path.join(data, "documents")).load().all:
            return False
        if os.path.exists(os.path.join(data, "settings.json")):
            got = W.read_json(os.path.join(data, "settings.json"), None)
            if not isinstance(got, dict) or got.get("submission_volumes"):
                return False
        if word_files(path):
            return False
    except Exception:  # noqa: BLE001
        return False                                         # not read: not known to be empty
    root, lst = os.path.dirname(os.path.abspath(path)), os.path.abspath(path)
    for d, _sub, files in os.walk(root):
        for f in files:
            fp = os.path.abspath(os.path.join(d, f))
            if fp == lst or f.casefold().endswith(".skeffort") or (fp.startswith(os.path.abspath(data) + os.sep)
                                                                    and (f.casefold().endswith(KEEPS) or f.casefold() in OWN)):
                continue
            return False
    return True
