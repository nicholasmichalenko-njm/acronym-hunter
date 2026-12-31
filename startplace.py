"""Where a new effort lives, worked out from the files it starts with (4.376.0, step SF-1 of
claude/stationkeeper-documents-hub-direction.md, "Start an effort from files and folders"). Nicholas 2026-12-30: "give me
the option to use the same folder I imported from as the place to save or to pick a new place".

gather(paths) -> {"files": [(path, the folder it sits in)], "tops": [folders picked]}
settle(got, name, saved, here, roots) -> {"root", "own", "copies", "places", "why"}
- here (Use This Folder): the folder picked is the effort. Nothing is copied, moved or renamed (decision 214).
- a folder saved somewhere else: his folders are made in the effort's own folder and the files copied into them.
- loose files alone: the effort gets the default folders.
- the files already in the place picked: used where they are, never a second copy.
- inside another effort's folder, or around one: refused (why says so in one sentence).
own: the effort keeps his folders and gets none of the default ones (effortfolders.own_layout).
Standard library plus the effort modules; nothing here makes or changes a file."""
import os
import re

CHOOSE = "Choose where it is saved."
UP = 8                                              # how many folders above are looked at for another effort


def _key(p):
    return os.path.normcase(os.path.abspath(p))


def inside(p, folder):
    """p is the folder or in it."""
    a, b = _key(p), _key(folder).rstrip("\\/")
    return a == b or a.startswith(b + os.sep)


def gather(paths):
    """The files in what was picked or dropped: a folder brings every file in it and in the folders inside it."""
    import docintake as DI
    paths = [os.path.abspath(p) for p in paths or [] if p]
    dirs = list({_key(p): p for p in reversed(paths) if os.path.isdir(p)}.values())[::-1]      # one folder, however it is typed
    tops = [d for d in dirs if not any(d != o and inside(d, o) for o in dirs)]
    files, seen = [], set()
    for d in tops:
        for p, rel in DI.walk(d):
            if _key(p) not in seen:
                seen.add(_key(p)); files.append((p, rel))
    for p in paths:
        if os.path.isfile(p) and _key(p) not in seen:
            seen.add(_key(p)); files.append((p, ""))
    return {"files": files, "tops": tops}


def suggest_name(got):
    import homes as HM
    if got["tops"]:
        return HM.suggest_name([os.path.basename(got["tops"][0].rstrip("\\/")) + "."])      # a folder's name has no ending to drop
    return HM.suggest_name([got["files"][0][0]]) if got["files"] else ""


def can_use(got):
    """One folder was picked, so it can be the effort's folder."""
    return len(got["tops"]) == 1


_LISTED = {}                                        # {folder: (when it last changed, the app data folder in it)}


def _data_in(d):
    """The app data folder in this folder, or "". A folder that has not changed is not listed again (it is asked at every
    letter of a name, and a full or a network folder is slow to list)."""
    import workspace as W
    try:
        at = os.stat(d).st_mtime_ns
        if _LISTED.get(d, (None,))[0] != at:
            _LISTED[d] = at, next((n for n in os.listdir(d) if n.endswith(W.DATA_SUFFIX) and os.path.isdir(os.path.join(d, n))), "")
        return _LISTED[d][1]
    except OSError:
        return ""


def _other_above(root):
    """The effort (or program) whose folder this one is in, by the app data folder beside its list, or ""."""
    import workspace as W
    d = os.path.dirname(os.path.abspath(root))
    for _ in range(UP):
        hit = _data_in(d)
        if hit:
            return hit[:-len(W.DATA_SUFFIX)].replace("_Effort_List", "").replace("_", " ")
        if os.path.dirname(d) == d:
            break
        d = os.path.dirname(d)
    return ""


def _around(root, roots):
    """root holds another effort's folder."""
    return any(inside(r, root) and _key(r) != _key(root) for r in roots if r)


def folder_name(name):
    """The effort's own folder's name (as effortfolders.new_list_path makes it)."""
    return (re.sub(r"[^A-Za-z0-9 _.-]+", "", name or "").strip() or "Effort").replace(" ", "_")


def list_path(root, name):
    """The effort list of an effort that is this folder."""
    import folderplan as FP
    return os.path.join(root, FP.name_of("effort_list", {"Effort": name}))


def settle(got, name, saved="", here=False, roots=()):
    """Where the effort goes. roots: the folders of the efforts already on this PC."""
    files, tops = got["files"], got["tops"]
    out = {"root": "", "own": bool(tops), "copies": 0, "places": {}, "why": ""}
    use = here and can_use(got)
    if use:
        out["root"] = tops[0]
    elif not saved:
        out["why"] = CHOOSE
    elif any(inside(saved, t) and _key(saved) != _key(t) for t in tops):
        out["why"] = "That place is inside the folder you added. Use the folder itself, or choose a place outside it."
    elif len(tops) == 1 and not _strays(files, saved) and (_key(tops[0]) == _key(saved) or _key(os.path.dirname(tops[0])) == _key(saved)):
        out["root"] = tops[0]                            # already there: used where it is
    elif files and not _strays(files, saved) and not _around(saved, roots):
        out["root"], out["own"] = saved, True
    else:
        out["root"] = os.path.join(saved, folder_name(name))
    if out["why"]:
        return out
    root = out["root"]
    other = _other_above(root)
    if other:
        out["why"] = f"That is inside the folder of {other}. Choose a place outside it."
        return out
    if out["own"] and _around(root, roots):
        out["why"] = "That folder holds another effort. Choose a folder that is only this effort's."
        return out
    out["copies"] = sum(1 for p, _r in files if not inside(p, root))
    if out["own"]:
        lone = len(tops) == 1
        for p, rel in files:
            if inside(p, root):
                r = os.path.relpath(os.path.dirname(p), root).replace(os.sep, "/")
                out["places"][p] = "" if r == "." else r
            else:                                        # the one folder's contents are the effort's; beside loose files or
                parts = rel.split("/") if rel else []     # other folders it keeps its own name
                if lone and all(r0 for _p, r0 in files):
                    parts = parts[1:]
                out["places"][p] = "/".join(parts)
    return out


def _strays(files, folder):
    return [p for p, _r in files if not inside(p, folder)]
