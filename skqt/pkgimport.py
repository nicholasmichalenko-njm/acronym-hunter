"""Import an effort package in Qt (2.74.0): open a .skpkg someone handed over (Settings > Import effort package..., or
double-click the file now that Stationkeeper.exe is the Qt window) and continue where it was. When the effort is
already on this PC: use the package (this PC's saved work is backed up first) or keep both (the package opens as a
second effort). Same engine as the classic window (effortpkg); nothing leaves the PC.
"""
import datetime, os
from PySide6.QtWidgets import QFileDialog, QMessageBox
import diag
import effortpkg as P
import effortrec as RR
import workspace as W


def import_package(win, path=None, dest=None, mode=None):
    """win: the main window. mode when the effort already exists: "replace" or "both". Returns the unpacked paths with
    "name", or None."""
    if path is None:
        path, _ = QFileDialog.getOpenFileName(win, "Import effort package", "",
                                              "Stationkeeper effort package (" + " ".join("*" + e for e in P.EXTS) + ")")
        if not path:
            return None
    try:
        man = P.read_manifest(path)
    except P.PackageError as e:
        win.status(str(e))
        return None
    try:                                                 # 2.79.0: a package from a newer Stationkeeper waits for the update
        import updatepack as U
        if man.get("app") and U.vtuple(man["app"]) > U.vtuple(win.version or "0"):
            win.status(f"This package was saved by Stationkeeper {man['app']}; this PC has {win.version}. Install the "
                       f"update pack for {man['app']} (Settings > Updates), then open the package.")
            return None
    except U.UpdateError:
        pass
    name = man.get("effort") or "Effort"
    desc = (f"{name}\nSaved by {man.get('saved_by', '?')} on {man.get('saved_at', '').replace('T', ' ')}"
            + (f"\nStage: {man['stage']}" if man.get("stage") else "") + f"\n{len(man.get('files', {}))} files")
    exists = name in win.efforts.names()
    compare = compare_with(win, name, path, man) if exists else None
    if mode is None and exists:
        box = QMessageBox(win); box.setWindowTitle("Import effort package")
        box.setText(desc + f"\n\n'{name}' is already on this PC.\n\n" + compare["text"])
        use = box.addButton("Use the package (back up this PC's copy first)", QMessageBox.AcceptRole)
        both = box.addButton("Keep both", QMessageBox.ActionRole)
        box.addButton(QMessageBox.Cancel)
        box.exec()
        if box.clickedButton() not in (use, both):
            return None
        mode = "replace" if box.clickedButton() is use else "both"
    elif mode is None and dest is None:
        if QMessageBox.question(win, "Import effort package", desc + "\n\nImport it?") != QMessageBox.Yes:
            return None
    new_name = name
    if exists and mode == "both":
        base = f"{name} (from {man.get('saved_by', 'package')})"
        new_name, k = base, 2
        while new_name in win.efforts.names():
            new_name, k = f"{base} {k}", k + 1
    if dest is None:
        dest = QFileDialog.getExistingDirectory(win, "Where should the effort's files go?")
        if not dest:
            return None
    folder = os.path.join(dest, new_name)
    if exists and mode == "replace":
        old = win.efforts.get(name) or {}
        if not _set_book_aside(win, name, old):
            return None
        try:
            if win.effort_name == name:
                win.close_effort()
            stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
            od = W.data_dir_for(old.get("path", "")) if old.get("path") else ""
            if od and os.path.isdir(od):
                P.backup_folder(od, os.path.join(os.path.dirname(od), f"{name} - before import {stamp}.zip"))
        except Exception:
            diag.swallowed()
    try:
        got = P.unpack(path, folder, W.data_dir_for)
    except (P.PackageError, OSError) as e:
        diag.swallowed()
        win.status(str(e) if isinstance(e, P.PackageError) else f"The package could not be unpacked ({type(e).__name__}).")
        return None
    P.repoint(got["data"], got["customer_dir"], got["matrix"], got.get("moved"))
    inf = man.get("info", {})
    put = {k: inf.get(k) for k in ("first_use", "client", "solicitation", "internal_no", "list_format") if inf.get(k) is not None}
    import effortfolders as EF
    customer = os.path.join(folder, "Customer Documents") if not EF.own_layout(got["list"]) else ""      # 4.376.0: his folders only
    win.efforts.put(new_name, path=got["list"], customer_dir=got["customer_dir"] or customer, volumes_dir=got["volumes_dir"] or "", **put)
    if customer:
        os.makedirs(customer, exist_ok=True)
    diag.activity("package_imported", files=len(man.get("files", {})))
    if not win.open_effort(new_name):
        return got
    if new_name != name:                                 # keep both: the effort list says its new name too
        try:
            import effort as E
            L = E.EffortList(got["list"]).load()
            L.name = new_name
            L.pending = True
            L.save()
        except Exception:
            diag.swallowed()
    try:
        RR.Record(win.ws.root).log("effort", f"Effort package imported: saved by {man.get('saved_by', '?')} on "
                                             f"{man.get('saved_at', '').replace('T', ' ')}"
                                   + (f" at {man['stage']}" if man.get("stage") else ""), save=True)
    except Exception:
        diag.swallowed()
    merge_authors(win, man, new_name)
    win.go("overview")
    win.safety.restore_view()                            # 2.79.0: where the sender was
    win.toast(f"{new_name}: package imported")
    got["name"] = new_name
    got["compare"] = compare
    return got


def _set_book_aside(win, name, old):
    """4.187.1 (Overview walk 1, OV3): a package does not hold the effort's workbook, which mirrors the effort; left in
    place, its newer rows came back as typed in Excel and undid what was put back. It is set aside beside itself as
    '<name> - before import <stamp>.xlsx' and written again from the effort at its next reading. False (and said)
    while Excel has it open: nothing is put back then."""
    if not old.get("path"):
        return True
    import effortbookfile as F
    p = F.book_path(old["path"], name)
    if not os.path.isfile(p):
        return True
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    try:
        os.replace(p, os.path.splitext(p)[0] + f" - before import {stamp}.xlsx")
    except OSError:
        diag.swallowed()
        win.status("The effort's workbook is open in Excel. Close it there, then put the backup back.")
        return False
    return True


def compare_with(win, name, path, man):
    """2.79.0: which copy is newer, and what differs in the compliance matrix. {relation, text, diff}"""
    import json, tempfile, zipfile
    import lineage as LG
    old = win.efforts.get(name) or {}
    od = W.data_dir_for(old.get("path", "")) if old.get("path") else ""
    mine = LG.read(od) if od else None
    theirs, their_matrix = None, ""
    try:
        with zipfile.ZipFile(path) as z:
            if "data/revision.json" in z.namelist():
                theirs = json.loads(z.read("data/revision.json").decode("utf-8"))
            mx = next((n for n in z.namelist() if n.startswith("matrix/") and n.lower().endswith(".xlsx")), None)
            if mx:
                their_matrix = os.path.join(tempfile.mkdtemp(), os.path.basename(mx))
                with open(their_matrix, "wb") as f:
                    f.write(z.read(mx))
    except (OSError, zipfile.BadZipFile, ValueError, KeyError):
        diag.swallowed()
    c = LG.compare(mine, theirs)
    my_matrix = (W.read_json(os.path.join(od, "settings.json"), None) or {}).get("compliance_path", "") if od else ""
    d = LG.diff_matrices(my_matrix, their_matrix) if their_matrix else None
    text = LG.describe(c) + ("\n" + LG.diff_text(d) if d else "")
    return {"relation": c["relation"], "text": text, "diff": d, "compare": c}


def merge_authors(win, man, effort):
    """2.79.0: the author-list names that showed in this effort on the sender's PC show here too (added, never removed)."""
    names = [a.get("name", "") for a in (man.get("extra") or {}).get("authors", []) if isinstance(a, dict)]
    added = 0
    for n in names:
        if not win.authors.find(n):
            added += win.authors.add(n, [effort], source="from a package", save=False)
        elif not win.authors.shows_in(win.authors.find(n), effort):
            win.authors.find(n)["efforts"].append(effort)
    if names:
        win.authors.save()
    if added:
        diag.activity("package_authors_added", added=added)
    return added
