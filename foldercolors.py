"""A folder's color on Documents (step DF1; Nicholas 2026-12-15: "I want folder icons next to the folders in documents and
I want to be able to change the folder colors"; his cards: "Settings, change on Documents", "From a set of named colors").

Windows keeps no color on a folder, so the color is the app's own: it shows in Documents, not in File Explorer. A folder
of the team's tree (Settings > Folders and file names) may carry one, and a new effort's folders start with it; Color...
on a folder's right-click changes it for that effort only (kept with the documents as "folder_colors": {place: color}).
A folder with no color shows the plain grey icon. Moving or renaming a folder takes its color along.

NAMES / ORDER / HEX                 the ten named colors, in the order a list shows them
of(lib, place) -> key or ""         set_color(lib, place, key) -> True when it changed
moved(lib, old, new)                a folder was renamed or moved (new), or deleted (new None)
seed(effort_path) -> {place: (type, color)}   a new effort's folders take the tree's types and colors
Rules only; nothing leaves the PC."""
import os

# made to read on the dark look (design.DARK's surface #121B2C) and the light one; Black is drawn with a light outline
COLORS = (("blue", "Blue", "#4F8EF7"), ("pink", "Pink", "#EC6AAE"), ("red", "Red", "#E5484D"), ("gold", "Gold", "#E2B93B"),
          ("green", "Green", "#3FB868"), ("white", "White", "#F2F4F7"), ("black", "Black", "#15181E"),
          ("purple", "Purple", "#9B6BF2"), ("orange", "Orange", "#F08A3C"), ("grey", "Grey", "#8A94A6"))
NAMES = {k: n for k, n, _h in COLORS}
HEX = {k: h for k, _n, h in COLORS}
ORDER = [k for k, _n, _h in COLORS]
PLAIN = "#8A94A6"                         # a folder with no color: the app's plain grey
KEY = "folder_colors"


def hex_of(key):
    return HEX.get(key or "", PLAIN)


def _kept(lib):
    return dict((getattr(lib, "extra", None) or {}).get(KEY) or {})


def of(lib, place):
    k = _kept(lib).get(place or "", "")
    return k if k in NAMES else ""


def set_color(lib, place, key):
    """key: one of the ten, or "" for none. Kept with the documents."""
    if not place or (key and key not in NAMES):
        return False
    kept = _kept(lib)
    if kept.get(place, "") == key:
        return False
    if key:
        kept[place] = key
    else:
        kept.pop(place, None)
    lib.extra = dict(getattr(lib, "extra", None) or {}, **{KEY: kept})
    lib.save()
    return True


def moved(lib, old, new):
    """What was set for the folder and the folders inside it follows it (new None: it was deleted). Not saved here."""
    kept = _kept(lib)
    out, changed = {}, False
    for p, k in kept.items():
        if p == old or p.startswith(old + "/"):
            changed = True
            if new is not None:
                out[new + p[len(old):]] = k
        else:
            out[p] = k
    if changed:
        lib.extra = dict(getattr(lib, "extra", None) or {}, **{KEY: out})
    return changed


def seed(effort_path):
    """A new effort: each folder of the team's tree gives its type and shows its color, as the tree in Settings sets them.
    Written into the effort's documents file before it is first opened. Returns {place: (type, color)}."""
    import docversions as DV
    import effortfolders as EF
    import folderplan as FP
    import workspace as W
    if not effort_path:
        return {}
    fields = EF.fields_of(effort_path)
    got = {}
    for t in FP.current()["tree"]:
        parts = FP.folder_path(t["path"], fields)
        place = os.path.relpath(EF.on_disk(EF.root(effort_path), parts), EF.root(effort_path)).replace(os.sep, "/") if parts else ""
        if place and (t.get("type") or t.get("color")):
            got[place] = (t.get("type") or "", t.get("color") or "")
    if not got:
        return {}
    lib = DV.Library(os.path.join(W.data_dir_for(effort_path), "documents")).load()
    types = dict((lib.extra or {}).get("folder_types") or {})
    colors = _kept(lib)
    for place, (k, c) in got.items():
        if k:
            types.setdefault(place, k)
        if c:
            colors.setdefault(place, c)
    lib.extra = dict(lib.extra or {}, folder_types=types, **{KEY: colors})
    os.makedirs(lib.folder, exist_ok=True)
    lib.save()
    return got
