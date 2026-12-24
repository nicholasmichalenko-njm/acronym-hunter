"""Which Global version this PC is on, and what the app says about it. The set itself is what the Global Standards code
keeps (globalstd: a version number, its parts, the acronym database and the dictionaries among them; globalfile and
globalfolder: a file or a folder it comes from). Nothing is stored here and no saved file changes.

4.336.0 (GM-3; his card 2026-12-23 18:24 MT: "Drop the name and badge, keep sharing"): what 4.47.0 called the Production
Datum is said as Global, with the version number. The module and the saved key keep their names, so an effort's kept
number reads as before.

state(config_dir, folder)   {"kind": NONE | INSTALLED | READY, "number", "taken", "ready"}
mark(st)                    the top bar's words: "Global version 15 is ready"; "" when nothing newer is
line(st)                    where something is produced: "Global version: none" / "Global version 14"
record_start(ws, config_dir)   a new effort remembers which one it was started on (4.47.1; decision 36, point 5)
started(ws)                 "Started on Global version 12" / "Started with no Global version" / ""
will_change(config_dir, folder)   before a newer one is taken: the parts that differ, in counts

Rules only (No AI)."""
import os

import globalstd as GS

NAME = "Global version"
NONE, INSTALLED, READY = "none", "installed", "ready"
NOT_TOUCHED = "Your work is not touched."


def state(config_dir, folder=""):
    """Which of the three states this PC is in. folder: the folder it is connected to ("" when it is not)."""
    st = GS.state(config_dir)
    n, newer = st["version"], 0
    if folder and os.path.isdir(folder):
        try:
            import globalfolder as GF
            man = GF.ready(config_dir, folder)
            newer = int(man["version"]) if man else 0
        except Exception:  # noqa: BLE001  a folder that cannot be read is no newer one
            newer = 0
    kind = READY if newer and newer > n else INSTALLED if n else NONE
    return {"kind": kind, "number": n, "taken": st["taken"], "ready": newer if kind == READY else 0}


def mark(st):
    """The top bar speaks only when a newer version is ready to take."""
    return f"{NAME} {st['ready']} is ready" if st["kind"] == READY else ""


def line(st):
    """The line where something is produced (a setup, a template, the checks before submission)."""
    return f"{NAME}: none" if not st["number"] else f"{NAME} {st['number']}"


def _n(count, one, many):
    return f"{count} {one if count == 1 else many}"


def will_change(config_dir, folder):
    """Before a newer one is installed: {"number", "parts": [names of the parts that differ], "words"}; None when
    nothing newer is there. Counts only: the parts are named, their values are not read out."""
    st = state(config_dir, folder)
    if st["kind"] != READY:
        return None
    names = []
    try:
        import globalfolder as GF
        man = GF.read(folder, st["ready"]) or {}
        theirs = man.get("files") or {}
        mine = {m: (k, GS._sha_file(p)) for m, (k, p) in GF._members(config_dir).items()}
        part_of = {m: k for k, d in (man.get("parts") or {}).items() for m in d.get("files", [])}
        part_of.update({m: k for m, (k, _sha) in mine.items()})
        nm = GS.names()
        differ = {part_of.get(m, m) for m in set(mine) | set(theirs) if (mine.get(m) or ("", ""))[1] != theirs.get(m)}
        names = sorted(nm.get(k, k) for k in differ)
    except Exception:  # noqa: BLE001  the count is a courtesy; installing does not depend on it
        names = []
    words = (f"{_n(len(names), 'part', 'parts')} will change: " + ", ".join(names[:6])
             + (f" and {len(names) - 6} more" if len(names) > 6 else "") + ".") if names else "It replaces the one this PC is on."
    return {"number": st["ready"], "parts": names, "words": words}


STARTED_KEY = "datum_started"          # in the effort's own settings: the number it was started on (0: none installed)


def record_start(ws, config_dir):
    """A new effort remembers the Global version it was started on. Returns the number kept (0 when none)."""
    n = GS.state(config_dir)["version"]
    ws.set(STARTED_KEY, int(n))
    return n


def started(ws):
    """What an effort's details say; "" for an effort started before this was kept (nothing is guessed)."""
    n = ws.get(STARTED_KEY, None) if ws is not None else None
    if not isinstance(n, int) or isinstance(n, bool):
        return ""
    return f"Started on {NAME} {n}" if n else f"Started with no {NAME}"
