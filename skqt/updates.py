"""Updates and security in Qt (2.76.0): the Updates card (Install update pack, Roll back the update, Verify program files)
and the About and security card (why Stationkeeper runs without admin rights), for Stationkeeper and Stationkeeper
Training. The work is updatepack's; this is the window around it. Offline: the person picks the file."""
import os
from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QFileDialog, QMessageBox, QVBoxLayout
import diag
import updatepack as U
from . import design as D

WHY_NO_ADMIN = (
    "Why Stationkeeper runs without an administrator password. Windows asks for one only when a program says it needs "
    "it, or when it changes protected, machine-wide places: Program Files, the Windows folder, the machine-wide registry, "
    "services and drivers. Installers ask because they write there. Stationkeeper has no installer. Its program says "
    "'run as the person who started me' (asInvoker), and it writes only inside its own folder, which you own. So "
    "Windows has nothing to ask permission for.\n\n"
    "The Windows sandbox is not the reason. Only the OCR reader (Tesseract) runs in a Windows AppContainer, and that "
    "takes rights away (no network, no files beyond two folders); a sandbox cannot grant or skip admin rights.\n\n"
    "What it means for security. Without admin rights the program cannot change Windows, install services or drivers, "
    "or touch other people's files. It can still read and write what you can, as any program you run can, so "
    "'no admin' is not an approval. Stationkeeper's protection comes from elsewhere: it has no network code, the build "
    "fails if a program file links a networking API, the OCR reader runs in the no-network sandbox, its third-party "
    "parts are pinned, listed (SBOM) and checked for known advisories, documents open read-only, and update packs must "
    "carry the publisher's signature.\n\n"
    "Running does not mean approved. It runs because this PC does not block programs in your own folders "
    "(AppLocker or WDAC); IT can turn that on at any time, and company policy may require approval for any program. "
    "Give IT security SECURITY.md (in About Stationkeeper), the SBOM and the checksums. Because the program folder is yours, "
    "other software running as you could change its files: Verify program files compares every file with this "
    "version's list.")


def program_name():
    import app_gui as A
    return "StationkeeperTraining" if getattr(A, "TRAINING_APP", False) else "Stationkeeper"


def app_dir():
    import app_gui as A
    return A.BASE_DIR


def version_text():
    import app_gui as A
    v = U.installed_version(app_dir())
    if not v:
        return (f"Version {A.APP_VERSION}. This copy has no list of its program files (it was not built as a release), "
                "so update packs cannot be checked against it.")
    b = U.backup_info(app_dir())
    return (f"Version {v}. Update packs (.skupdate) from the approved folder bring it up to date. Only program files "
            "change: efforts, settings, the database and training data stay as they are."
            + (f" Roll back the update goes back to {b['from']}." if b and b.get("to") == v else ""))


def updates_card(win, on_close=None, install=None, undo=None):
    """win: a window with status() and toast(). on_close: saves and closes before the program restarts. install, undo:
    the page's own (it refreshes after)."""
    install = install or (lambda: install_update(win, on_close=on_close))
    undo = undo or (lambda: undo_update(win, on_close=on_close))
    card = D.Card("Updates", "Install Stationkeeper once; each new version arrives as one signed update pack.")
    card.lbl = card.add(D.label(version_text(), "muted"))
    from .flow import FlowLayout
    row = FlowLayout(spacing=D.SPACE["s"])               # 4.378.0: a second line where there is no room
    row.addWidget(D.button("Install update pack...", "primary", lambda: install()))
    row.addWidget(D.button("Roll back the update", None, lambda: undo()))
    row.addWidget(D.button("Verify program files", None, lambda: check_program(win),
                           "Compares every program file with this version's list and says whether they all match"))
    row.addWidget(D.button("What's new", None, lambda: __import__("skqt.helpcenter", fromlist=["x"]).show_whats_new(win, last="2.75.0"),
                           "What changed in each version, newest first"))
    row.addStretch(1)
    card.body.addLayout(row)
    card.add(D.label("Get update packs only from the approved SharePoint folder. A pack that is not signed by the "
                     "Stationkeeper publisher, or was changed after it was made, is refused and nothing changes.", "muted"))
    return card


def security_card():
    card = D.Card("About and security", "Why Stationkeeper runs without an administrator password, and what that means.")
    lab = card.add(D.label(WHY_NO_ADMIN))
    lab.setWordWrap(True)
    return card


def _confirm(win, title, text, ok_text):
    box = QMessageBox(win); box.setWindowTitle(title); box.setText(text)
    ok = box.addButton(ok_text, QMessageBox.AcceptRole); box.addButton("Not now", QMessageBox.RejectRole)
    box.exec()
    return box.clickedButton() is ok


HANDOFF_WAIT_S = 120


class Handoff(QDialog):
    """2.82.0: shown by the old version from the moment the files are swapped until the new version's window is up,
    so there is never a blank gap: what happened, that the new version is starting, and that the work reopens."""

    def __init__(self, folder, to, kind="update"):
        super().__init__(None)
        import time
        from PySide6.QtCore import Qt, QTimer
        from PySide6.QtWidgets import QProgressBar
        self.folder, self.t0, self.time = folder, time.time(), time
        self.setWindowTitle("Stationkeeper")
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setMinimumWidth(520)
        v = QVBoxLayout(self); v.setSpacing(D.SPACE["s"])
        head = f"Updated to {to}" if kind == "update" else f"Back to {to}"
        self.title = D.label(f"{head}. Starting the new version...", "title"); v.addWidget(self.title)
        self.detail = D.label("Your work was saved before the update and reopens where you left off in a moment. "
                              "Program files only changed; efforts, settings and data were not touched.")
        v.addWidget(self.detail)
        self.bar = QProgressBar(); self.bar.setRange(0, 0); self.bar.setMaximumHeight(10); v.addWidget(self.bar)
        self.ok = D.button("Close", None, self.accept); self.ok.hide(); v.addWidget(self.ok, 0, Qt.AlignRight)
        self.state = "waiting"
        self.timer = QTimer(self, interval=300, timeout=self.poll)
        self.timer.start()

    def poll(self):
        if U.started_seen(self.folder):
            self.state = "started"
            self.timer.stop()
            self.accept()
        elif self.time.time() - self.t0 > HANDOFF_WAIT_S:
            self.state = "slow"
            self.timer.stop()
            self.bar.setRange(0, 1); self.bar.setValue(0)
            self.title.setText("The new version is taking longer than usual to start.")
            self.detail.setText("Look for Stationkeeper on the taskbar. If no window appears, start Stationkeeper.exe "
                                "again from its folder: the update is installed and your work is saved.")
            self.ok.show()


def _closed():
    import app_gui as A
    import supportfile as SF
    SF.ended(A.SANDBOX_DIR)


def _finish(win, on_close, restart, to="", kind="update"):
    """Save and close, start the new version, show the hand-over until its window is up, then quit this one."""
    if on_close:
        on_close()
    if restart is None:
        folder = app_dir()
        U.clear_handoff(folder)
        _closed()                                    # 4.375.0 (E37): closed, on record before the new version reads it
        started = U.restart(folder, program_name(), ["--after-update"])
        if started and to:
            win.hide()
            d = Handoff(folder, to, kind)
            d.exec()
        QApplication.instance().quit()
    else:
        restart()


def install_update(win, path=None, answer=None, on_close=None, restart=None):
    """answer (tests): 'install' or 'later'. restart (tests): called instead of restarting. Returns the result or None."""
    if path is None:
        path, _ = QFileDialog.getOpenFileName(win, "Install update pack (from the approved SharePoint folder)", "",
                                              f"Stationkeeper update pack (*{U.EXT})")
        if not path:
            return None
    prog, folder = program_name(), app_dir()
    try:
        plan = U.check(path, folder, prog)
    except U.UpdateError as e:
        diag.activity("update_refused")
        win.status(str(e))
        if answer is None:
            QMessageBox.information(win, "Update pack", str(e))
        return None
    info = plan["info"]
    text = (U.summary(plan) + "\n\nSigned by the Stationkeeper publisher; every file is checked before anything changes."
            + (f"\n\nNotes: {info['notes']}" if info.get("notes") else "")
            + "\n\nStationkeeper saves your work, closes, updates its program files and opens again (about a minute). "
              "Efforts, settings, the database and training data are not touched. Roll back the update goes back.")
    if answer is None:
        answer = "install" if _confirm(win, "Install update pack", text, "Update now") else "later"
    if answer != "install":
        return None
    closed = False
    try:
        U.stage(plan, path, folder)
        # 4.59.4 (Nicholas 2026-11-23, the update): the work is saved and closed BEFORE the program's files are changed.
        # It was done after, by a program whose own files had just been replaced under it; a part it had not loaded yet
        # was then read from the new files and failed (the error he saw while saving, in pyimod01_archive extract).
        if on_close:
            on_close()
            closed = True
        res = U.apply(plan, folder)
    except U.UpdateError as e:
        diag.activity("update_failed")
        win.status(str(e) + (" Your work was saved and closed first: open the effort again from the Effort box." if closed else ""))
        if restart is None:
            QMessageBox.warning(win, "Update pack", str(e) + ("\n\nYour work was saved and closed first. Open the effort again from "
                                                               "the Effort box." if closed else ""))
        return None
    diag.activity("update_installed", files=res["copied"])
    try:
        win.toast(f"Updated to {res['to']}. Opening the new version...")
    except Exception:  # noqa: BLE001  nothing after the change may stop the restart
        diag.swallowed()
    _finish(win, None, restart, res["to"], "update")
    return res


def undo_update(win, answer=None, on_close=None, restart=None):
    prog, folder = program_name(), app_dir()
    b = U.backup_info(folder)
    if b is None:
        win.status("There is no update to roll back.")
        return None
    if answer is None:
        answer = "undo" if rollback_dialog(win, b) else "later"
    if answer != "undo":
        return None
    closed = False
    try:
        if on_close:                                   # 4.59.4: saved and closed before the files change, as for an update
            on_close()
            closed = True
        res = U.undo(folder, prog)
    except U.UpdateError as e:
        win.status(str(e) + (" Your work was saved and closed first: open the effort again from the Effort box." if closed else ""))
        return None
    diag.activity("update_undone")
    try:
        win.toast(f"Back to {res['to']}. Opening it...")
    except Exception:  # noqa: BLE001
        diag.swallowed()
    _finish(win, None, restart, res["to"], "undo")
    return res


def rollback_dialog(win, b, run=True):
    """4.23.2: nothing rolls back at one click. The window says the version now, the version it goes back to, and what
    this version brought that goes away, and waits. Returns True to roll back (run=False: the dialog, for tests)."""
    import supportfile as SF
    from . import helpcenter as HC
    d = QDialog(win); d.setWindowTitle("Roll back the update"); d.setMinimumWidth(600)
    v = QVBoxLayout(d)
    d.said = D.label(f"<b>You are on version {b['to']}.</b> Rolling back opens version {b['from']} again. Stationkeeper saves "
                     "your work, closes, and opens the earlier version. Your efforts, settings, database and training data "
                     "are not touched.")
    d.said.setWordWrap(True); v.addWidget(d.said)
    d.notes = SF.whats_new(b["from"], b["to"])
    if d.notes:
        v.addWidget(D.label(f"What goes away with {b['to']}:", "label"))
        v.addWidget(HC.notes_area(d.notes), 1)
    else:
        v.addWidget(D.label("This copy has no list of what that version changed.", "muted"))
    v.addWidget(D.label(f"To come back to {b['to']} later, install its update pack again.", "muted"))
    bb = QDialogButtonBox()
    d.b_go = bb.addButton(f"Roll back to {b['from']}", QDialogButtonBox.AcceptRole)
    d.b_stay = bb.addButton(f"Stay on {b['to']}", QDialogButtonBox.RejectRole)
    d.b_stay.setDefault(True)
    bb.accepted.connect(d.accept); bb.rejected.connect(d.reject); v.addWidget(bb)
    HC.fit_screen(d, win)
    if not run:
        return d
    return d.exec() == QDialog.Accepted


def check_program(win, show=True):
    r = U.check_files(app_dir())
    text = U.check_text(r)
    diag.activity("program_files_checked", n=0 if r is None else len(r["changed"]) + len(r["missing"]) + len(r["extra"]))
    if show:
        d = QDialog(win); d.setWindowTitle("Verify program files"); d.setMinimumWidth(620)
        v = QVBoxLayout(d)
        lab = D.label(text); lab.setWordWrap(True); v.addWidget(lab)
        v.addWidget(D.label("This finds damaged or changed program files. It cannot prove a file is safe if someone "
                            "changed both a file and this version's list; the signed update packs and the published "
                            "checksums are the proof.", "muted"))
        bb = QDialogButtonBox(QDialogButtonBox.Ok); bb.accepted.connect(d.accept); v.addWidget(bb)
        d.exec()
    else:
        win.status(text.splitlines()[0])
    return r


def apply_headless(path, log):
    """--apply-update (IT, or the release build's test): install a pack with no window; the result goes to log."""
    prog, folder = program_name(), app_dir()
    try:
        plan = U.check(path, folder, prog)
        U.stage(plan, path, folder)
        res = U.apply(plan, folder)
        msg = f"UPDATE OK {res['from']} -> {res['to']} ({res['copied']} copied, {res['removed']} removed)"
        rc = 0
    except U.UpdateError as e:
        msg, rc = f"UPDATE REFUSED: {e}", 2
    _log(log, msg)
    return rc


def undo_headless(log):
    try:
        res = U.undo(app_dir(), program_name())
        msg, rc = f"UNDO OK {res['from']} -> {res['to']}", 0
    except U.UpdateError as e:
        msg, rc = f"UNDO REFUSED: {e}", 2
    _log(log, msg)
    return rc


def check_headless(log):
    r = U.check_files(app_dir())
    ok = r is not None and not (r["changed"] or r["missing"] or r["extra"])
    _log(log, ("CHECK OK " if ok else "CHECK FAILED ") + U.check_text(r).replace("\n", " | "))
    return 0 if ok else 3


def _log(log, msg):
    os.makedirs(os.path.dirname(log), exist_ok=True)
    with open(log, "a", encoding="utf-8") as f:
        f.write(msg + "\n")
