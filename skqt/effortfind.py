"""Find a moved effort and open an effort from its folder (3.68.0), for the main window. effortrelink holds the rules.

find_moved(win, name, folder=None) -> True when the effort was found and re-pointed (the window then opens it)
open_from_folder(win, path=None) -> the effort's name, or None
mark(win) writes the marker in the open effort's folder.
own_folder(win) keeps the effort being opened on its own files (4.374.0, D99).
not_opened(win) leaves nothing open, and says nothing is, when an effort is refused after the last one closed (4.375.0)."""
import os

from PySide6.QtWidgets import QFileDialog, QMessageBox

import diag
import effortrelink as ER
import programs as PG
from counted import s as _pl


def find_moved(win, name, folder=None):
    """The effort's Effort List is not where it was: say so, let the person pick the folder it is in now, re-point it.
    Nothing is made at the old place."""
    info = win.efforts.get(name) or {}
    old = info.get("path", "")
    if folder is None and os.environ.get("AH_TEST"):
        win.status(f"{name} was not opened: its folder was not found.")
        return False
    if folder is None:
        ask = QMessageBox(win)
        ask.setWindowTitle("Effort not found")
        ask.setText(f"{name}'s folder is not where Stationkeeper last saw it:\n{os.path.dirname(old)}\n\nIt may have been "
                    "moved or renamed, or the drive may be offline. Find its folder now? Nothing is changed until it is found.")
        find = ask.addButton("Find its folder...", QMessageBox.AcceptRole); ask.addButton("Not now", QMessageBox.RejectRole)
        ask.exec()
        if ask.clickedButton() is not find:
            win.status(f"{name} was not opened: its folder was not found.")
            return False
        folder = QFileDialog.getExistingDirectory(win, f"The folder {name} is in now")
        if not folder:
            return False
    lst = ER.find_list(folder)
    if not lst:
        win.status("No Effort List with its app data folder is in that folder.")
        return False
    got = ER.relink(lst, old)
    win.efforts.put(name, path=lst, customer_dir=_customer(lst))
    diag.activity("effort_relinked", n=got["repointed"])
    win.toast(f"{name} found: {got['repointed']} saved path{_pl(got['repointed'])} now {_pl(got['repointed'], 'point', 'points')} at its new place")
    return True


def open_from_folder(win, path=None):
    """Open an effort from its folder, its Effort List or its marker file: registered (or found again) and opened."""
    if path is None:
        path = QFileDialog.getExistingDirectory(win, "The effort's folder")
        if not path:
            return None
    lst = ER.find_list(path)
    if not lst:
        win.status("No Effort List with its app data folder was found there. Pick the folder that holds "
                   "<name>_Effort_List.xlsx and its app data folder.")
        return None
    same = next((n for n in win.efforts.names() if os.path.normcase(os.path.abspath((win.efforts.get(n) or {}).get("path") or ""))
                 == os.path.normcase(os.path.abspath(lst))), None)
    if same:
        win.open_effort(same)
        return same
    got = ER.relink(lst)
    name = got["name"] or "Effort"
    have = win.efforts.get(name)
    if have and not ER.missing(have):                 # another effort of that name is still where it was: keep both
        base, k = name, 2
        while win.efforts.get(f"{base} ({k})"):
            k += 1
        name = f"{base} ({k})"
    _books_follow(lst, got["name"] or "Effort", name)
    prog = lst.endswith(PG.LIST_TAIL)       # 4.50.0: a program's folder comes back as a program
    win.efforts.put(name, path=lst, customer_dir=os.path.join(os.path.dirname(lst), PG.DOCS) if prog else _customer(lst),
                    program=True if prog else None)
    diag.activity("effort_opened_from_folder", n=got["repointed"])
    win.fill_efforts()
    win.open_effort(name)
    win.toast(f"{name} opened from its folder" + (f": {got['repointed']} saved path{_pl(got['repointed'])} re-pointed" if got["repointed"] else ""))
    return name


def _books_follow(lst, was, name):
    """4.374.0: an effort's two workbooks go by its name. A copy opened under a name of its own takes the ones copied with it, so
    what is typed in them is still read; before, it started new ones beside them."""
    if was == name:
        return
    import effortbookfile as F
    from teamnames import effort_book_names
    d = os.path.dirname(os.path.abspath(lst))
    old = [os.path.join(d, n) for n in effort_book_names(lst, was)]
    pairs = [(F.book_path(lst, was), F.book_path(lst, name)),
             (next((p for p in old if os.path.isfile(p)), old[0]), os.path.join(d, effort_book_names(lst, name)[0]))]
    for a, b in pairs:
        try:
            if os.path.isfile(a) and not os.path.exists(b):
                os.rename(a, b)
        except OSError:                               # open in Excel: it stays, and the effort writes its own
            diag.swallowed()


def own_folder(win):
    """4.374.0 (D99): the effort just held for opening, on its own files. One whose folder is not where it was last opened
    (a copy, or a move) is pointed at its own; a copy that had been saving into the original until now is said once.
    False: it could not be parted from the original now, so it must not open."""
    try:
        old = ER.settle(win.effort_path, lambda p: win.ws.backup(p, "matrix", force=True))
    except Exception:  # noqa: BLE001  a workbook open in Excel, or a folder that cannot be written
        diag.swallowed()
        m = win.ws.get("compliance_path") or ""
        if not (os.path.isfile(m) and ER.came_from(win.effort_path)):
            return True                               # nothing of another effort is in reach: it opens as before
        QMessageBox.information(win, "This effort is a copy", PART_SAYS.format(name=win.effort_name, m=m))
        return False
    if old:
        diag.activity("effort_copy_parted")
        QMessageBox.information(win, "This effort is a copy", COPY_SAYS.format(name=win.effort_name, old=old))
    return True


def not_opened(win):
    """4.375.0 (E43): refused after the effort before it closed, so nothing is open. The window kept a name, and the menu and
    the card took that effort as open and did not open it again. Its hold is let go; Efforts and Programs shows. False."""
    if win.ws is not None:
        try:
            win.ws.release_lock()
        except Exception:  # noqa: BLE001
            diag.swallowed()
    win.ws, win.effort_name, win.effort_path = None, "", ""
    win.fill_efforts()
    win.go("efforts")
    win.title()
    return False


PART_SAYS = ("{name} is a copy, and its matrix is still the original's:\n{m}\n\nIt could not be given its own just now, so it was "
             "not opened. If the copy's matrix is open in Excel, close it there and open the effort again.")

COPY_SAYS = ("{name} is a copy of the effort in:\n{old}\n\nUntil now the copy's matrix was saved into the original's. From "
             "now on each keeps its own. The copy starts with the matrix as you last saw it; an older one of its own is in "
             "its backups.\n\nThe original's matrix was not changed just now, but it may hold work done in the copy. Check it "
             "before you use it.")


def mark(win):
    """The marker file in the open effort's folder, written when missing or out of date."""
    try:
        if win.ws is not None and win.effort_path:
            ER.write_marker(win.effort_path, win.effort_name)
    except Exception:  # noqa: BLE001  a read-only folder: the effort still opens
        diag.swallowed()


def ready(win, name, info):
    """Before an effort opens: its info when its folder is there (or was found again), else {}."""
    if not ER.missing(info):
        return info
    return (win.efforts.get(name) or {}) if find_moved(win, name, getattr(win, "find_folder", None)) else {}


def _customer(lst):
    """The effort's customer documents folder where it is now (4.24.0: by the team's tree, or the older folder)."""
    import effortfolders as EF
    return EF.folder(lst, "customer", make=False)
