"""Readers from the linked folder (TR4, 4.163.0; reader training direction, his card answer of 2026-12-07 11:32 MT,
"Picked up from the linked folder"). A new reader reaches colleagues the way Global Standards does (globalfolder): the
trainer's Share with everyone writes a numbered version into the linked folder, and each PC takes the newest sound one
by itself, at start and when the folder changes.

    <linked folder>\\Readers\\r0004\\reader.skknow      the Knowledge Pack, as Share with everyone made it
    <linked folder>\\Readers\\r0004\\manifest.json      {"format", "version", "by", "when", "note", "files": {name: sha256}}

A version is written whole under another name, checked, then renamed, and is never edited after. A PC takes a version
only when its pack matches the manifest; a half-synced version is skipped and the PC keeps the reader it has. The lock
is the folder's own: only someone who can write there (the administrator) shares a reader. This PC's version in use is
kept in reader_from_folder.json in the config folder; Put back (Settings) returns to the reader before it and the same
version is not taken again. The app makes no network connection. Standard library only; rules only (No AI)."""
import datetime, hashlib, json, os, re, shutil

SUB = "Readers"
PACK, MANIFEST, STATE = "reader.skknow", "manifest.json", "reader_from_folder.json"
FORMAT = 1
_VDIR = re.compile(r"^r(\d{4,})$")


def where(linked):
    """The readers' folder inside the linked folder ('' with no linked folder)."""
    return os.path.join(linked, SUB) if linked else ""


def vname(n):
    return f"r{int(n):04d}"


def _sha(path):
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""):
                h.update(b)
    except OSError:
        return ""
    return h.hexdigest()


def _json(p):
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def versions(folder):
    try:
        return sorted(int(m.group(1)) for m in (_VDIR.match(n) for n in os.listdir(folder)) if m)
    except OSError:
        return []


def read(folder, n):
    """The manifest of version n when its pack is there and matches; None otherwise."""
    man = _json(os.path.join(folder, vname(n), MANIFEST))
    if not man or man.get("format") != FORMAT or man.get("version") != n or not isinstance(man.get("files"), dict):
        return None
    if set(man["files"]) != {PACK} or _sha(os.path.join(folder, vname(n), PACK)) != man["files"][PACK]:
        return None
    return man


def newest(folder):
    """The newest sound version's manifest, or None."""
    for n in sorted(versions(folder), reverse=True):
        man = read(folder, n)
        if man:
            return man
    return None


def pack_path(folder, n):
    return os.path.join(folder, vname(n), PACK)


def share(folder, pack, by="", note="", when=None):
    """Write the next version from a Knowledge Pack file. Returns its manifest. Raises OSError when the folder cannot be
    written."""
    os.makedirs(folder, exist_ok=True)
    n = max(versions(folder) + [0]) + 1
    tmp = os.path.join(folder, f"{vname(n)}.writing")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    shutil.copy2(pack, os.path.join(tmp, PACK))
    man = {"format": FORMAT, "version": n, "by": by, "note": note,
           "when": (when or datetime.datetime.now()).strftime("%Y-%m-%d %H:%M"), "files": {PACK: _sha(os.path.join(tmp, PACK))}}
    with open(os.path.join(tmp, MANIFEST), "w", encoding="utf-8") as f:
        json.dump(man, f, indent=1)
    if _sha(os.path.join(tmp, PACK)) != _sha(pack):
        shutil.rmtree(tmp, ignore_errors=True)
        raise OSError("the copy in the linked folder does not match the pack")
    os.replace(tmp, os.path.join(folder, vname(n)))
    return man


def in_use(config_dir):
    return int((_json(os.path.join(config_dir, STATE)) or {}).get("version") or 0)


def set_in_use(config_dir, n):
    os.makedirs(config_dir, exist_ok=True)
    with open(os.path.join(config_dir, STATE), "w", encoding="utf-8") as f:
        json.dump({"version": int(n)}, f)


def ready(config_dir, folder):
    """A newer sound version than this PC took, or None. Only versions past the one in use are checked (each check reads
    the whole pack; this runs on the team library's tick)."""
    if not folder or not os.path.isdir(folder):
        return None
    have = in_use(config_dir)
    for n in sorted((v for v in versions(folder) if v > have), reverse=True):
        man = read(folder, n)
        if man:
            return man
    return None


def take(config_dir, folder, install):
    """Put the newest sound version on this PC with install(pack path) (app_gui.install_knowledge_pack, which keeps the
    reader before it for Put back). Returns the manifest, or None when nothing newer is there."""
    man = ready(config_dir, folder)
    if not man:
        return None
    install(pack_path(folder, man["version"]))
    set_in_use(config_dir, man["version"])
    return man
