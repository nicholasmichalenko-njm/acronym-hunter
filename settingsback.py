"""Settings put back from a backup (4.378.0, D107 (1); his card pick 2026-12-31: "Finish two, drop one"). The backup folder
holds one zip a day of the app's settings and Global lists (keepsafe.zip_settings). This says what each part of a zip would
change on this PC, and puts back the parts picked. What is here now is kept as a zip of its own first, so it can be undone.

    backups(folder)                       [(path, when, kept)], newest first; kept: made by put_back, before a change
    plan(zip, config_dir, settings_file, linked)   {"parts": [{"key", "name", "names", "says"}], "stays": [sentences]}
    put_back(zip, config_dir, settings_file, keys, folder, linked)  {"kept": path of the copy, "n": files put back}

Never put back: which version of the Global Standards this PC is on, its notice, and which folder this PC is linked to. On
a PC linked to a Global folder the Global parts stay out too: a change to them there is shared at once with every PC. The
efforts only gain what is missing here; none is taken off the list.

Standard library only. Rules only (No AI); nothing leaves the PC."""
import datetime, hashlib, json, os, re, zipfile

import keepsafe as K
from counted import s as _pl

KEPT = "Stationkeeper settings kept before putting back"
OWN, REST, EFFORTS = "own", "rest", "efforts"
NAMES = {OWN: "This PC's settings", REST: "The app's other lists, and what it learned here", EFFORTS: "Efforts missing from the list here"}
HERE = ("global_standards_folder", "backup_dir", "window")          # what this PC says of itself now, when it says it
_DATED = re.compile(r"(\d{4}-\d{2}-\d{2})(?: (\d{4}))?(?: \(\d+\))?\.zip$")


def backups(folder):
    out = []
    for f in os.listdir(folder) if folder and os.path.isdir(folder) else ():
        kept, m = f.startswith(KEPT + " "), _DATED.search(f)
        if m and (kept or f.startswith((K.SETTINGS_ZIP + " ", K.OLD_SETTINGS_ZIP + " "))):
            out.append((os.path.join(folder, f), m.group(1) + (f" {m.group(2)[:2]}:{m.group(2)[2:]}" if m.group(2) else ""), kept))
    return sorted(out, key=lambda x: (x[1][:10], not x[2], x[1]), reverse=True)


def _specs():
    """{name in the zip, or a folder's with / at its end: (key, name)} of every Global part."""
    import globalstd as GS
    out = {}
    for key, (name, _v, files, folders, near) in GS._specs().items():
        out.update({f.lower(): (key, name) for f in files})
        out.update({d.lower() + "/": (key, name) for d in folders})
        out.update({(K.APP_DATA + f).lower(): (key, name) for f in near})
    return out


def _part(name, specs):
    import globalfile as GX, globalstd as GS
    low = name.lower()
    if low in (GS.FILE, GX.NOTICE):
        return None
    if low.startswith("app settings/"):
        return OWN, NAMES[OWN]
    if low == "efforts.json":
        return EFFORTS, NAMES[EFFORTS]
    return specs.get(low) or next((v for k, v in specs.items() if k.endswith("/") and low.startswith(k)), (REST, NAMES[REST]))


def _here(name, config_dir, settings_file):
    if name.startswith("app settings/"):
        return settings_file
    if name.startswith(K.APP_DATA):
        return os.path.join(os.path.dirname(os.path.abspath(config_dir)), name[len(K.APP_DATA):])
    return os.path.join(config_dir, *name.split("/"))


def _sha(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return ""


def _load(data):
    try:
        d = json.loads(data.decode("utf-8") if isinstance(data, bytes) else data)
        return d if isinstance(d, dict) else {}
    except (ValueError, UnicodeDecodeError):
        return {}


def _read(path):
    try:
        with open(path, "rb") as f:
            return _load(f.read())
    except OSError:
        return {}


def _missing(blob, config_dir):
    """The efforts the backup lists and this PC does not, whose workbook is still where it was."""
    here = _read(os.path.join(config_dir, "efforts.json")).get("efforts") or {}
    there = _load(blob).get("efforts") or {}
    return {n: e for n, e in there.items() if n not in here and isinstance(e, dict) and os.path.isfile(e.get("path") or "")}


def _own(blob, settings_file):
    """The backup's settings, with what this PC says of itself now."""
    now = _read(settings_file)
    return dict(_load(blob), **{k: now[k] for k in HERE if now.get(k)})


def plan(zip_path, config_dir, settings_file="", linked=False):
    """Raises OSError or ValueError when the file is not a settings backup."""
    specs, got, held = _specs(), {}, set()
    try:
        with zipfile.ZipFile(zip_path) as z:
            names = [i.filename for i in z.infolist() if not i.is_dir()]
            if not any(n.startswith("app settings/") or n in ("efforts.json", "app_settings.json") or n.lower() in specs for n in names):
                raise ValueError("This is not a backup of Stationkeeper's settings.")
            for n in names:
                p = _part(n, specs)
                if p is None or ".." in n.split("/"):
                    continue
                key, name = p
                if linked and key in {k for k, _n in specs.values()} and key != "access":
                    held.add(name); continue
                blob = z.read(n)
                if key == EFFORTS:
                    new = _missing(blob, config_dir)
                    if new:
                        got[key] = {"key": key, "name": name, "names": [n], "says": ", ".join(sorted(new, key=str.casefold))}
                    continue
                here = _here(n, config_dir, settings_file)
                if key == OWN:
                    same, there = _own(blob, settings_file) == _read(settings_file), os.path.isfile(settings_file or "")
                else:
                    same, there = hashlib.sha256(blob).hexdigest() == _sha(here), os.path.isfile(here)
                if not same:
                    d = got.setdefault(key, {"key": key, "name": name, "names": [], "new": 0})
                    d["names"].append(n); d["new"] += not there
    except (zipfile.BadZipFile, KeyError) as e:
        raise ValueError("This file could not be read as a backup.") from e
    for d in got.values():
        if "says" not in d:
            new, n = d.pop("new"), len(d["names"])
            d["says"] = "Not on this PC now: it is added" if new == n else ("Replaced by the backup's" if n == 1 else
                                                                         f"{n} files replaced or added")
    stays = []
    if held:
        stays.append("This PC is linked to a Global folder, so its Global Standards and lists stay as they are: they come from there.")
    if not any(n.startswith(K.APP_DATA) for n in names) and not linked:
        stays.append("This backup is from before the acronym database was in it, so the acronym database stays as it is.")
    order = {OWN: 0, EFFORTS: 1, REST: 9}
    return {"parts": sorted(got.values(), key=lambda d: (order.get(d["key"], 5), d["name"].casefold())), "stays": stays}


def put_back(zip_path, config_dir, settings_file, keys, folder, linked=False, when=None):
    """Raises OSError or ValueError; nothing is changed before the copy of what is here is written."""
    parts = [d for d in plan(zip_path, config_dir, settings_file, linked)["parts"] if d["key"] in keys]
    if not parts:
        return {"kept": "", "n": 0}
    os.makedirs(folder, exist_ok=True)
    kept = K.zip_settings(K._free(os.path.join(folder, f"{KEPT} {when or datetime.datetime.now():%Y-%m-%d %H%M}.zip")), config_dir, settings_file)
    n = K.restore_settings(zip_path, config_dir, only={x for d in parts if d["key"] not in (OWN, EFFORTS) for x in d["names"]})
    with zipfile.ZipFile(zip_path) as z:
        for d in parts:
            if d["key"] == EFFORTS:
                p = os.path.join(config_dir, "efforts.json"); now = _read(p)
                now.setdefault("efforts", {}).update(_missing(z.read(d["names"][0]), config_dir))
                _write(p, now); n += 1
            elif d["key"] == OWN:
                _write(settings_file, _own(z.read(d["names"][0]), settings_file)); n += 1
    return {"kept": kept, "n": n}


def _write(path, d):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(path + ".tmp", path)


def words(n):
    return f"{n} part{_pl(n)}"
