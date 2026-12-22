"""The admin's lock on the roles (4.284.0, PR-B; claude/stationkeeper-roles-direction.md, his card "Admin password,
shared"). Unlocked by default. Once an admin sets a password, every PC that reads the Global Standards folder shows each
role's tools, the admin names and the lock itself greyed until an admin unlocks with their name and the password; the
unlock lasts until the app closes (call e). The lock is a file beside Global Standards.xlsx (LOCK_FILE), so a team
pack's Undo never lifts it. A forgotten password is cleared by removing that file from the shared folder.

It keeps changes in place; it is not security. Anyone who can edit the shared folder, or who downloads the full app,
can get round it. Anything that must really be locked down stays with Windows and IT.

The password is never kept: only a salted PBKDF2-SHA256 of it (standard library). Offline; rules only."""
import datetime, hashlib, hmac, json, os, secrets

LOCK_FILE = "Stationkeeper roles lock.json"
FORMAT = 1                                              # formats.py "roles lock"
ROUNDS = 200_000
MIN_LENGTH = 6
_open = set()                                           # locks unlocked in this run of the app (their path and hash)


def path(config_dir):
    import teamlib
    return os.path.join(teamlib.folder(config_dir), LOCK_FILE)


def _hash(password, salt, rounds=ROUNDS):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), rounds).hex()


def read(config_dir):
    """The lock as saved ({"admins", "salt", "hash", "rounds", "by", "when"}), or None when there is none."""
    try:
        with open(path(config_dir), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(d, dict) or not d.get("hash") or not d.get("salt"):
        return None
    d["admins"] = [a for a in (d.get("admins") or []) if isinstance(a, str) and a.strip()]
    return d


def locked(config_dir):
    return read(config_dir) is not None


def admins(config_dir):
    d = read(config_dir)
    return list(d["admins"]) if d else []


def _key(config_dir, d):
    return (os.path.normcase(os.path.abspath(path(config_dir))), d["hash"])


def held(config_dir):
    """True while the lock greys the roles here: there is a lock and no admin has unlocked it in this run."""
    d = read(config_dir)
    return d is not None and _key(config_dir, d) not in _open


def names(text):
    """Admin names typed with commas or semicolons."""
    out = []
    for n in str(text or "").replace(";", ",").split(","):
        n = " ".join(n.split())
        if n and n.casefold() not in (x.casefold() for x in out):
            out.append(n)
    return out


def set_lock(config_dir, password, admin_names, by=""):
    """Lock (or change the lock): the password and who the admins are. Only when not held. Stays unlocked here."""
    if held(config_dir):
        raise PermissionError("Unlock first.")
    admin_names = names(admin_names) if isinstance(admin_names, str) else names(",".join(admin_names))
    if not admin_names:
        raise ValueError("Name at least one admin.")
    if len(password or "") < MIN_LENGTH:
        raise ValueError(f"Use a password of at least {MIN_LENGTH} characters.")
    salt = secrets.token_hex(16)
    d = {"format": FORMAT, "admins": admin_names, "salt": salt, "rounds": ROUNDS, "hash": _hash(password, salt),
         "by": by or "", "when": datetime.datetime.now().replace(microsecond=0).isoformat()}
    p = path(config_dir)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1)
    os.replace(tmp, p)
    _open.add(_key(config_dir, d))
    return d


def unlock(config_dir, name, password):
    """An admin's name and the password open the lock until the app closes. True when they match."""
    d = read(config_dir)
    if d is None:
        return True
    who = " ".join(str(name or "").split()).casefold()
    if who not in (a.casefold() for a in d["admins"]):
        return False
    try:
        ok = hmac.compare_digest(_hash(password or "", d["salt"], int(d.get("rounds") or ROUNDS)), d["hash"])
    except (ValueError, TypeError):
        return False
    if ok:
        _open.add(_key(config_dir, d))
    return ok


def lock_again(config_dir):
    """Grey the roles here again without waiting for the app to close."""
    d = read(config_dir)
    if d is not None:
        _open.discard(_key(config_dir, d))


def take_off(config_dir):
    """Remove the lock (only when not held): every PC that reads the folder is unlocked."""
    if held(config_dir):
        raise PermissionError("Unlock first.")
    try:
        os.remove(path(config_dir))
    except FileNotFoundError:
        pass
