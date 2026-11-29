"""Cancelled and re-issued (4.87.0; claude/stationkeeper-document-intake-direction-2026-11-24.md, section 2, and open items
44 j and 45 a): a mark on a package. The customer may cancel a solicitation and issue it again after a major change. The
team marks the package (right-click its group line on Documents), names the package it was re-issued as, with its own
solicitation number, and the app does the rest:

- The cancelled package's documents stay in Documents and in their groups. Each is marked "cancelled" (the withdrawn mark
  of 2.94.0 and 4.85.0, with why "cancelled" and the package), and a Customer document becomes Reference, so it stops
  building the matrix. The matrix rows it built before are not touched.
- The package leaves Part of in Add documents; the package it was re-issued as is offered in its place.
- A file of the re-issue that is a New version of a cancelled document brings that document back in force, with the
  purpose it had, under the re-issue (compare across the re-issue works as for any new version).
- Not cancelled (the same right-click) undoes the mark: every document it marked is back, with the purpose it had. The
  new package stays, with what was added to it.

The mark is one optional key in Documents' own record ("cancelled": {package: {"as", "when", "who", "number_was"}}), so
no saved format changes and an older effort reads the same. Standard library only; nothing leaves the PC."""
import datetime
import getpass

import docpackages as DP

CANCELLED = "cancelled"
KEY = "cancelled"


def _marks(lib):
    m = (getattr(lib, "extra", None) or {}).get(KEY)
    return m if isinstance(m, dict) else {}


def mark_of(lib, part):
    """The mark on a package ({"as", "when", "who", ...}), or None."""
    m = _marks(lib).get(part)
    return m if isinstance(m, dict) and m.get("as") else None


def is_cancelled(lib, part):
    return mark_of(lib, part) is not None


def current(lib, part):
    """The package a cancelled one lives on as (followed through each re-issue); the package itself when not cancelled."""
    seen = set()
    while part and is_cancelled(lib, part) and part not in seen:
        seen.add(part)
        part = mark_of(lib, part)["as"]
    return part


def origin(lib, part):
    """The package a re-issue came from, back to the first (a package that is no re-issue is its own origin)."""
    back = {m["as"]: p for p, m in _marks(lib).items() if isinstance(m, dict) and m.get("as")}
    seen = set()
    while part in back and part not in seen:
        seen.add(part)
        part = back[part]
    return part


def open_names(lib):
    """Part of's list in Add documents: every package but a cancelled one."""
    return [n for n in DP.package_names(lib) if not is_cancelled(lib, n)]


def cancelled_with(d):
    """The package a document was marked cancelled with, or ""."""
    w = d.get("withdrawn") or {}
    return w.get("package", "") if w.get("why") == CANCELLED else ""


def part_of_group(lib, key):
    """The package a group line on Documents stands for: a release's package; As issued and an amendment added before
    4.84.0 are the Solicitation's; Internal ("") is none."""
    if not key:
        return ""
    if key.startswith(DP.REL):
        return key[len(DP.REL):].split("|", 1)[0] or DP.PACKAGES[0]
    return DP.PACKAGES[0]


def docs_of(lib, part):
    """The customer's documents in the package, whether or not they are marked."""
    return [d for d in lib.all if d.get("category", "customer") in DP.CUSTOMER_SIDE and DP.in_part(d, part)]


def home_release(lib, d):
    """(part, name, date) of the release that groups the document: the one that brought it, except that a document a
    re-issue took up is grouped by the first version that came in a package not cancelled. None with no release."""
    first = DP.first_release(d)
    if first is None or d.get("withdrawn") or not is_cancelled(lib, first[0]):
        return first
    for v in d.get("versions") or []:
        if v.get("arrived_as") and not is_cancelled(lib, v.get("part_of", "")):
            return v.get("part_of", ""), v["arrived_as"], v.get("arrived_on", "")
    return first


def name_free(lib, name):
    """True when no package has this name already (a re-issue is a package of its own)."""
    return bool(name) and name.casefold() not in {x.casefold() for x in DP.package_names(lib)}


def suggest_name(lib, part):
    """'Solicitation (re-issued)', or with a number when that is taken ('Solicitation (re-issued 2)')."""
    base = origin(lib, part)
    n, name = 1, f"{base} (re-issued)"
    while not name_free(lib, name):
        n += 1
        name = f"{base} (re-issued {n})"
    return name


def cancel(lib, rec, part, new_name, number="", number_was="", who=None):
    """Mark a package cancelled and re-issued as new_name (a package of its own, with its solicitation number). Every
    customer document in it that is not already marked is marked cancelled and stops building the matrix. Returns how
    many documents were marked, or None when it cannot be done (no such package, already cancelled, the name taken)."""
    new_name = " ".join(str(new_name or "").split())[:80]
    if part not in DP.package_names(lib) or is_cancelled(lib, part) or not name_free(lib, new_name):
        return None
    who = who or getpass.getuser()
    when = datetime.datetime.now().isoformat(timespec="minutes")
    DP.add_package(lib, new_name, number)
    lib.extra.setdefault(KEY, {})[part] = {"as": new_name, "when": when, "who": who, "number": " ".join(str(number or "").split())[:60],
                                           "number_was": " ".join(str(number_was or "").split())[:60]}
    n = 0
    for d in docs_of(lib, part):
        if d.get("withdrawn"):
            continue
        d["withdrawn"] = {"when": when, "who": who, "why": CANCELLED, "package": part, "role": d.get("role") or ""}
        if lib.role_of(d) == "matrix":
            d["role"] = "reference"
        n += 1
    lib.save()
    if rec is not None:
        rec.log("document", f"{part} cancelled and re-issued as {new_name}: {n} document" + ("" if n == 1 else "s")
                + " kept, no longer building the matrix", who=who, save=True)
    return n


def _restore(d):
    w = d.pop("withdrawn")
    if w.get("role"):
        d["role"] = w["role"]
    else:
        d.pop("role", None)


def uncancel(lib, rec, part, who=None):
    """Undo the mark: the documents it marked are in force again, with the purpose each had. The package it was
    re-issued as stays. Returns the mark taken off, or None."""
    m = mark_of(lib, part)
    if m is None:
        return None
    _marks(lib).pop(part, None)
    if not _marks(lib):
        lib.extra.pop(KEY, None)
    n = 0
    for d in lib.all:
        if cancelled_with(d) == part:
            _restore(d)
            n += 1
    lib.save()
    if rec is not None:
        rec.log("document", f"{part}: not cancelled; {n} document" + ("" if n == 1 else "s") + " back in force",
                who=who or getpass.getuser(), save=True)
    return m


def took_up(lib, made):
    """After an add: a cancelled document given a new version that came in the package it was re-issued as (or a later
    re-issue) is back in force, with the purpose it had. Returns how many. The caller saves."""
    n = 0
    for d, v in made or []:
        was = cancelled_with(d)
        if not was or not v.get("arrived_as"):
            continue
        part = v.get("part_of", "")
        p, seen = was, set()
        while p in _marks(lib) and p not in seen:
            seen.add(p)
            p = _marks(lib)[p].get("as", "")
            if p == part:
                _restore(d)
                n += 1
                break
    return n


def numbers_was(lib):
    """The solicitation numbers of cancelled packages, still left out when old files' names are matched."""
    return [m.get("number_was", "") for m in _marks(lib).values() if isinstance(m, dict) and m.get("number_was")]


def group_note(lib, key):
    """(words for a group line, hover) when the group's package is cancelled, else None."""
    part = part_of_group(lib, key)
    m = mark_of(lib, part) if part else None
    if m is None:
        return None
    return (f"Cancelled, re-issued as {m['as']}",
            f"Marked {m.get('when', '').replace('T', ' ')} by {m.get('who', '')}. Its documents are kept and no longer build "
            "the matrix. Right-click > Not cancelled undoes it.")
