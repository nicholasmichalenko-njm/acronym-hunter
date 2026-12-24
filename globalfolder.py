"""The Global Standards folder (4.31.0, step 2a of the Standards board of 2026-11-14): numbered versions that a few
people write and every PC reads.

    <folder>\\current.json            {"format", "version", "by", "when", "note"}: the version in use
    <folder>\\v0013\\manifest.json     {"format", "version", "by", "when", "note", "files": {member: sha256},
                                       "parts": {key: {"name", "files": [members]}}}
    <folder>\\v0013\\config\\...  data\\...   every file of the version, under the member name the team data file uses

The folder is a path: a SharePoint library synced to the PC, or any folder. The app makes no network connection. The
lock is the folder's own: someone who can write to it can update the Global Standards (can_update); everyone else
reads. A version folder is written whole under another name, checked, then renamed, and is never edited after. A PC
takes a version only when every file matches the manifest; a half-synced version is skipped and the PC stays on the
one it has.

Words (Nicholas 2026-11-14): update, not publish; changes waiting, not a draft.

    can_update(folder)                    True when this PC can write there
    versions(folder)                      the version numbers the folder holds, sound or not
    read(folder, n)                       the manifest of a sound version, or None
    current(folder)                       the newest sound version's manifest (current.json's when it is sound), or None
    waiting(config_dir, folder)           [{"part", "file", "what", "old", "new"}] this PC's changes against that version
    update(config_dir, folder, by, note)  writes the next version from what this PC holds; returns its manifest
    ready(config_dir, folder)             the manifest of a newer sound version than the PC is on, or None
    take(config_dir, folder, n=None)      puts a version on this PC: {"version", "replaced": [part names], "backup"}
    put_back(config_dir, folder, files)   a waiting change is dropped: those files are as the version has them again
    folder(settings) / set_folder(path)   where this PC reads versions from (Settings > Global Standards)

Standard library only. Rules only (No AI); nothing leaves the PC."""
import datetime, hashlib, json, os, re, shutil

import globalstd as GS
import datumvalues
import teamdata as TD

FORMAT = 2
CURRENT, MANIFEST = "current.json", "manifest.json"
SETTING = "global_standards_folder"
BACKUPS = "Global Standards backups"
_VDIR = re.compile(r"^v(\d{4,})$")
MOST_VALUES = 40                       # value-by-value lines for one file; past that the file is one line


def vname(n):
    return f"v{int(n):04d}"


def can_update(folder):
    """True when a small file can be written to the folder and removed again."""
    if not folder or not os.path.isdir(folder):
        return False
    p = os.path.join(folder, f".sk-write-test-{os.getpid()}")
    try:
        with open(p, "w", encoding="utf-8") as f:
            f.write("x")
        os.remove(p)
        return True
    except OSError:
        return False


def versions(folder):
    try:
        return sorted(int(m.group(1)) for m in (_VDIR.match(n) for n in os.listdir(folder)) if m)
    except OSError:
        return []


def _json(p):
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


STORE = "files"                                  # 4.34.0 (format 2): each file once, under its fingerprint; a version is a list


def _member_path(folder, n, member):
    """Where a version's file is: in the version's own folder (format 1), or in the store under its fingerprint."""
    p = os.path.join(folder, vname(n), member.replace("/", os.sep))
    if os.path.isfile(p):
        return p
    sha = ((_json(os.path.join(folder, vname(n), MANIFEST)) or {}).get("files") or {}).get(member) or (
        _earlier_sets(folder, n) or {}).get("files", {}).get(member)
    return os.path.join(folder, STORE, str(sha)) if isinstance(sha, str) and sha.isalnum() else p


# ------------------------------------------------------------------ 4.332.0 (TS-1): the template sets
SETS_PART = "sets"
_NONE = set()                                    # (folder, version) of versions with no sets: a version is never edited


def _of_sets(member):
    return member == "config/template_sets.json" or member.startswith("config/template_sets/")


def _earlier_sets(folder, n):
    """The latest sound version before n that has the template sets: {"version", "files", "part"}, or None. An app from
    before 4.332.0 leaves them out of a version it writes; they are read from here, so its change loses none."""
    for k in sorted((x for x in versions(folder) if x < n and (folder, x) not in _NONE), reverse=True):
        raw = _json(os.path.join(folder, vname(k), MANIFEST)) or {}
        if not raw.get(SETS_PART):
            if raw:
                _NONE.add((folder, k))
            continue
        man = _sound(folder, k)
        if man:
            files = {m: s for m, s in man["files"].items() if _of_sets(m)}
            return {"version": k, "files": files, "part": {"name": GS.names().get(SETS_PART, SETS_PART), "files": sorted(files)}}
    return None


def has_sets(man):
    """True when a version says what the template sets are, itself or from an earlier one."""
    return bool(man and (man.get(SETS_PART) or man.get("sets_from")))


def read(folder, n):
    """The manifest of version n when every file it names is there and matches, with the template sets of the latest
    version that has them when it was written by an older app; None otherwise."""
    man = _sound(folder, n)
    if man and not man.get(SETS_PART):
        had = _earlier_sets(folder, n)
        if had:
            man["files"] = dict(man["files"], **had["files"])
            man["parts"] = dict(man.get("parts") or {}, **{SETS_PART: had["part"]})
            man["sets_from"] = had["version"]
    return man


def bring_sets(config_dir, folder):
    """The template sets of the version in use put on a PC that has none (it took that version with an older app).
    True when they were."""
    man = current(folder)
    if not has_sets(man):
        return False
    for m in man["files"]:
        if _of_sets(m):
            dst = TD._local_path(config_dir, m)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(_member_path(folder, man["version"], m), dst + ".tmp")
            os.replace(dst + ".tmp", dst)
    return True


def _against(config_dir, man, own=False):
    """This PC's files as they are compared with a version. A version from before the template sets says nothing about
    them, so this PC's are left out, unless it could share them (own)."""
    mine = _members(config_dir)
    return mine if own or has_sets(man) else {m: x for m, x in mine.items() if not _of_sets(m)}


def _sound(folder, n):
    man = _json(os.path.join(folder, vname(n), MANIFEST))
    if not man or man.get("format") not in (1, FORMAT) or man.get("version") != n or not isinstance(man.get("files"), dict):
        return None
    for member, sha in man["files"].items():
        if not TD._safe_member(member) or not (isinstance(sha, str) and sha.isalnum()):
            return None
        own = os.path.join(folder, vname(n), member.replace("/", os.sep))
        if GS._sha_file(own if os.path.isfile(own) else os.path.join(folder, STORE, sha)) != sha:
            return None
    return man


def current(folder):
    """The version in use: the one current.json names when it is sound, else the newest sound one."""
    if not folder or not os.path.isdir(folder):
        return None
    cur = _json(os.path.join(folder, CURRENT)) or {}
    order = ([cur["version"]] if isinstance(cur.get("version"), int) else []) + sorted(versions(folder), reverse=True)
    for n in dict.fromkeys(order):
        man = read(folder, n)
        if man:
            return man
    return None


def _members(config_dir):
    """{member: (part key, local path)} for everything of Global Standards this PC holds."""
    out = {}
    for k, (_name, members) in GS.parts(config_dir).items():
        for m, p in members.items():
            out[m] = (k, p)
    return out


def _flat(d, pre=""):
    out = {}
    if isinstance(d, dict):
        for k, v in d.items():
            out.update(_flat(v, f"{pre}{k}."))
    elif isinstance(d, list):
        for i, v in enumerate(d):
            name = v.get("name") or v.get("id") if isinstance(v, dict) else None
            out.update(_flat(v, f"{pre}{name if isinstance(name, str) and name else i + 1}."))
    else:
        out[pre[:-1]] = d
    return out


def _values(old_path, new_path):
    """[(what, old, new)] between two JSON files, or None when they are not both JSON objects or differ too widely."""
    a, b = _json(old_path), _json(new_path)
    if a is None or b is None:
        return None
    fa, fb = _flat(a), _flat(b)
    rows = [(k, fa.get(k), fb.get(k)) for k in sorted(set(fa) | set(fb)) if fa.get(k) != fb.get(k)]
    return rows if 0 < len(rows) <= MOST_VALUES else None


def _say(v):
    return "(not set)" if v is None else str(v)


def waiting(config_dir, folder, taking=False):
    """This PC's changes against the folder's version in use, one row a change: a value of a JSON file by its name, or
    a whole file changed, added or removed. With no version in the folder yet, every file is new."""
    man = current(folder)
    names = GS.names()
    was = (man or {}).get("files") or {}
    n = (man or {}).get("version", 0)
    mine = _against(config_dir, man, own=not taking and can_update(folder))
    rows = []
    for m in sorted(set(mine) | set(was)):
        part = names.get(mine[m][0], mine[m][0]) if m in mine else next(
            (p.get("name", k) for k, p in ((man or {}).get("parts") or {}).items() if m in (p.get("files") or [])), "")
        short = m.split("/", 1)[1]
        if m not in was:
            rows.append({"part": part, "file": short, "what": short, "old": "(not there)", "new": "added"})
        elif m not in mine:
            rows.append({"part": part, "file": short, "what": short, "old": "there", "new": "removed"})
        elif GS._sha_file(mine[m][1]) != was[m]:
            vals = _values(_member_path(folder, n, m), mine[m][1]) if m.endswith(".json") else None
            if vals:
                rows += [{"part": part, "file": short, "what": k, "old": _say(a), "new": _say(b)} for k, a, b in vals]
            else:
                rows.append({"part": part, "file": short, "what": short, "old": "as the version has it", "new": "changed"})
    return rows


def update(config_dir, folder, by="", note="", when=None, after=0):
    """Write the next version from what this PC holds and name it the one in use. Returns its manifest. Raises OSError
    when the folder cannot be written, ValueError when there is nothing to put in a version."""
    if _members(config_dir):
        datumvalues.keep(config_dir)      # 4.48.0 (decision 67): the values the code carried join the set, once
    mine = _members(config_dir)
    if not mine:
        raise ValueError("This PC holds nothing of the Global Standards yet.")
    os.makedirs(folder, exist_ok=True)
    cur = _json(os.path.join(folder, CURRENT)) or {}
    n = max(versions(folder) + [cur.get("version") if isinstance(cur.get("version"), int) else 0, int(after or 0)]) + 1
    stamp = (when or datetime.datetime.now()).strftime("%Y-%m-%d %H:%M")
    tmp = os.path.join(folder, f"{vname(n)}.writing")
    shutil.rmtree(tmp, ignore_errors=True)
    files, parts = {}, {}
    names = GS.names()
    os.makedirs(os.path.join(folder, STORE), exist_ok=True)
    os.makedirs(tmp, exist_ok=True)
    for m, (k, p) in sorted(mine.items()):
        sha = GS._sha_file(p)
        dst = os.path.join(folder, STORE, sha)
        if GS._sha_file(dst) != sha:                              # each file once: a version that changes one style adds one file
            shutil.copyfile(p, dst + f".{os.getpid()}.tmp")
            os.replace(dst + f".{os.getpid()}.tmp", dst)
            sha = GS._sha_file(dst)
        files[m] = sha
        parts.setdefault(k, {"name": names.get(k, k), "files": []})["files"].append(m)
    man = {"format": FORMAT, "version": n, "by": str(by or "")[:120], "when": stamp, "note": str(note or "")[:600],
           "files": files, "parts": parts}
    if any(_of_sets(m) for m in files):
        man[SETS_PART] = True
    with open(os.path.join(tmp, MANIFEST), "w", encoding="utf-8") as f:
        json.dump(man, f, indent=1, ensure_ascii=False)
    os.replace(tmp, os.path.join(folder, vname(n)))
    if read(folder, n) is None:
        raise OSError(f"Version {n} did not read back as it was written; the version in use is unchanged.")
    ctmp = os.path.join(folder, CURRENT + ".tmp")
    with open(ctmp, "w", encoding="utf-8") as f:
        json.dump({"format": FORMAT, "version": n, "by": man["by"], "when": stamp, "note": man["note"]}, f, indent=1, ensure_ascii=False)
    os.replace(ctmp, os.path.join(folder, CURRENT))
    GS.take(config_dir, n, GS.PUBLISHED, by=by, note=note, when=when)
    return man


def share(config_dir, folder, by="", when=None):
    """4.34.0 (ST18): a save on the Global Standards page reaches everyone at once. When this PC can write to the
    folder, is on the folder's version and holds a change, the change becomes the next version. Returns its manifest;
    None when there is nothing to share, the folder cannot be written, or the folder holds a newer version (ST13: this
    PC is told and chooses)."""
    if not can_update(folder) or ready(config_dir, folder):
        return None
    __import__("globalsets").ensure(config_dir)                    # 4.332.0: the folder's sets, or this PC's first ones
    if versions(folder) and not waiting(config_dir, folder):
        return None
    try:
        return update(config_dir, folder, by=by, when=when)
    except (OSError, ValueError):
        return None


RECEIPTS = "Receipts"


def _receipt_name(name, pc):
    keep = lambda t: "".join(c for c in str(t) if c.isalnum() or c in " -_.").strip()[:60]
    return f"{keep(name) or 'Someone'} ({keep(pc) or 'PC'}).json"


def receipt(config_dir, folder, name="", pc="", when=None):
    """ST19: this PC's own receipt in the shared folder: who, which PC, the version it is on, when. One file per person
    per PC, written by that PC only, rewritten whenever it is missing or out of date. Returns its path, "" when the
    folder cannot be written."""
    import getpass, platform
    try:
        name = name or getpass.getuser()
    except Exception:  # noqa: BLE001  no sign-in name on this system
        name = name or "Someone"
    pc = pc or platform.node() or "PC"
    d = {"format": 1, "name": name, "pc": pc, "version": GS.state(config_dir)["version"],
         "when": (when or datetime.datetime.now()).strftime("%Y-%m-%d %H:%M")}
    p = os.path.join(folder, RECEIPTS, _receipt_name(name, pc))
    was = _json(p) or {}
    if (was.get("version"), was.get("name"), was.get("pc")) == (d["version"], name, pc) and str(was.get("when", ""))[:10] == d["when"][:10]:
        return p
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            json.dump(d, f, indent=1, ensure_ascii=False)
        os.replace(p + ".tmp", p)
        return p
    except OSError:
        return ""


def receipts(folder, people=()):
    """Who is on which version: [{"name", "pc", "version", "when", "file"}], newest version first; a person in
    `people` with no receipt is listed with version None ("not seen yet")."""
    out = []
    try:
        names = sorted(os.listdir(os.path.join(folder, RECEIPTS)))
    except OSError:
        names = []
    for n in names:
        d = _json(os.path.join(folder, RECEIPTS, n)) if n.endswith(".json") else None
        if d and isinstance(d.get("version"), int):
            out.append({"name": str(d.get("name", "")), "pc": str(d.get("pc", "")), "version": d["version"],
                        "when": str(d.get("when", "")), "file": n})
    seen = {r["name"].strip().lower() for r in out}
    out.sort(key=lambda r: (-r["version"], r["name"].lower()))
    return out + [{"name": p, "pc": "", "version": None, "when": "", "file": ""} for p in people
                  if str(p).strip() and str(p).strip().lower() not in seen]


def forget_receipt(folder, file):
    """Remove one person's line (it comes back if that PC opens the app with the folder linked)."""
    if file and os.path.basename(file) == file and file.endswith(".json"):
        try:
            os.remove(os.path.join(folder, RECEIPTS, file))
            return True
        except OSError:
            pass
    return False


def ready(config_dir, folder):
    """The manifest of the folder's version in use when it is newer than the one this PC is on; None otherwise."""
    man = current(folder)
    return man if man and man["version"] > GS.state(config_dir)["version"] else None


def take(config_dir, folder, n=None, when=None):
    """Put a version on this PC. What the PC changed of the Global Standards since the version it was on is kept in a
    dated backup and replaced; a file of its own that the version does not have is in the backup too. Returns {"version", "replaced": [part names],
    "backup": folder or ""}; raises ValueError when the version is not sound."""
    man = read(folder, n) if n is not None else current(folder)
    if not man:
        raise ValueError("That version is not complete in the folder yet. This PC stays on the one it has.")
    n = man["version"]
    mine = _against(config_dir, man)
    names = GS.names()
    differ = [m for m in set(mine) | set(man["files"]) if m not in man["files"] or m not in mine
              or GS._sha_file(mine[m][1]) != man["files"][m]]
    on = GS.state(config_dir)["version"]
    old = ((read(folder, on) or {}).get("files") or {}) if on and on != n else {}
    had = [m for m in differ if m in mine and GS._sha_file(mine[m][1]) != old.get(m)]     # the PC's own, not the version it was on
    backup = ""
    if had:
        stamp = (when or datetime.datetime.now()).strftime("%Y-%m-%d %H%M%S")
        backup = os.path.join(TD._data_dir(config_dir), BACKUPS, f"{stamp} before version {n}")
        k = 2
        while os.path.exists(backup):                    # two in one second keep two backups
            backup = os.path.join(TD._data_dir(config_dir), BACKUPS, f"{stamp} before version {n} ({k})"); k += 1
        for m in had:
            dst = os.path.join(backup, m.replace("/", os.sep))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(mine[m][1], dst)
    replaced = sorted({names.get(mine[m][0], mine[m][0]) for m in had})
    for m in differ:
        if m in man["files"]:
            dst = TD._local_path(config_dir, m)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(_member_path(folder, n, m), dst + ".tmp")
            os.replace(dst + ".tmp", dst)
        else:
            try:
                os.remove(mine[m][1])
            except OSError:
                pass
    GS.take(config_dir, n, GS.LINKED, by=man.get("by", ""), note=man.get("note", ""), when=when)
    _book_follows(config_dir)
    return {"version": n, "replaced": replaced, "backup": backup}


def _book_follows(config_dir):
    """The workbook in the team library is written again from the values now on this PC (on the next tick)."""
    try:
        import teamlib
        teamlib.mark_dirty(config_dir)
    except Exception:                                             # noqa: BLE001  the workbook is a copy; the values are in
        pass


def put_back(config_dir, folder, files):
    """Drop the changes waiting in these files (as waiting() names them): each is as the version in use has it again;
    one the version does not have leaves. Returns how many files changed. The PC's version does not change."""
    man = current(folder)
    if not man:
        return 0
    mine = _against(config_dir, man)
    n = 0
    for m in sorted(set(mine) | set(man["files"])):
        if m.split("/", 1)[1] not in files:
            continue
        if m in man["files"]:
            if m in mine and GS._sha_file(mine[m][1]) == man["files"][m]:
                continue
            dst = TD._local_path(config_dir, m)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(_member_path(folder, man["version"], m), dst + ".tmp")
            os.replace(dst + ".tmp", dst)
            n += 1
        elif m in mine:
            os.remove(mine[m][1]); n += 1
    if n:
        _book_follows(config_dir)
    return n


def folder(settings=None):
    """The Global Standards folder this PC is linked to ("" when none)."""
    if settings is None:
        try:
            import app_gui as A
            settings = A.load_settings()
        except Exception:                                         # noqa: BLE001
            settings = {}
    return str((settings or {}).get(SETTING) or "")


def set_folder(path):
    import app_gui as A
    s = A.load_settings()
    s[SETTING] = str(path or "")
    A.save_settings(s)
    return s[SETTING]
