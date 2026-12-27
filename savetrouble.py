"""Why a save did not go through (4.353.3, faults E8 to E10 of the pressure test), in words the person can act on.

kind(error, root)     "gone" the effort's folder is not where it was; "full" its disk is full; "refused" nothing can be
                      written in it; "open" the file is open in another program; "other"
reason(kind, folder)  one or two sentences: what is wrong, and what to do about it
Nothing is changed here but a small test file, made and removed at once. No network, no window."""
import errno
import os

import workspace as W

FULL_WIN = {39, 112}                      # ERROR_HANDLE_DISK_FULL, ERROR_DISK_FULL
FULL = {errno.ENOSPC, getattr(errno, "EDQUOT", errno.ENOSPC)}
PROBE = 65536


def _full(e):
    return getattr(e, "errno", None) in FULL or getattr(e, "winerror", None) in FULL_WIN


def probe(root):
    """Write and remove a small file in the folder. The error it met, or None."""
    if not os.path.isdir(W.long_path(root)):
        return W.FolderGone(2, "The effort's folder is not where it was", root)
    name = None
    try:
        fd, name = W.temp_file(W.long_path(root), ".sk_", ".tmp")
        with os.fdopen(fd, "wb") as f:
            f.write(b"\0" * PROBE)
            f.flush()
        return None
    except OSError as e:
        return e
    finally:
        if name and os.path.exists(name):
            try:
                os.remove(name)
            except OSError:
                pass


def kind(error, root):
    if not os.path.isdir(W.long_path(root)):
        return "gone"
    if _full(error):
        return "full"
    met = probe(root)
    if met is not None:
        return "full" if _full(met) else "refused"
    if isinstance(error, PermissionError) or type(error).__name__ in ("ListLocked", "Locked"):
        return "open"
    return "other"


def folder_trouble(error, root):
    """The kind when it is the effort's folder itself that cannot take a save, else ""."""
    k = kind(error, root)
    return k if k in ("gone", "refused") or (k == "full" and probe(root) is not None) else ""


SHORT = {"gone": "the effort's folder is not where it was.", "full": "the disk is full.", "refused": "the folder can't be written to.",
         "open": "a file is open in another program."}          # beside the tabs, in a window with no line under its header


def reason(k, folder):
    return {
        "gone": f"The effort's folder is not where it was: {folder}. It was moved or renamed, or its drive is offline. "
                "Put it back there, under the same name.",
        "full": f"The disk that holds the effort's folder is full: {folder}. Free some space on it.",
        "refused": f"Nothing can be written in the effort's folder: {folder}. It may be set to read-only, or you may not have "
                   "permission to change it. Turn read-only off in its properties, or ask whoever keeps the folder for permission.",
        "open": "A file it is kept in is open in another program, most likely Excel. Close it there.",
    }.get(k, f"Something stopped the save in the effort's folder: {folder}. Look at it in File Explorer.")
