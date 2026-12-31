"""Global Standards on screen (4.34.0, ST14 to ST23 of 2026-11-14; before that a card in Settings, 4.30.0 to 4.33.1).
add_card is the Global Standards page's own card: what this PC is on, how a change travels, a newer version to choose
(Use it now). add_link is Settings > Where the Global Standards come from: the shared folder, or a file taken and a
file to send; setup of the PC, done once.

A save in the Global Standards on a PC that can write to the shared folder is shared at once (share_now): no Update
button, no Put back, no list of what changed. A PC with its own change while the folder holds a newer version is told
and chooses (ST13). The number is in the window's title (badge). Rules only (No AI); nothing leaves the PC."""
import os

import diag
import globalfile as GX
import globalfolder as GF
import globalstd as GS
from . import design as D


def add_card(page, v):
    """The Global Standards page's own card (4.34.0, ST20 to ST23): what this PC is on, how a change travels, a newer
    version to choose, and the count of who has it. No setup here: that is Settings."""
    page.gs_card = D.Card("Global Standards", "The foundation every effort starts from: formatting, styles, Quick Parts, page "
                          "layout, templates and rules, with the lists every effort shares. Several template sets, one version number.")
    page.gs_text = page.gs_card.add(D.label("", None)); page.gs_text.setWordWrap(True)
    page.gs_folder = page.gs_card.add(D.label("", "muted")); page.gs_folder.setWordWrap(True)
    page.gs_setup = page.gs_card.add(D.button("Connect this PC in Settings", None, lambda: page.host.go("settings"),
                                              "Settings > Where Global comes from: connect to a folder, or from a file."))
    page.gs_ready = page.gs_card.add(D.label("", None)); page.gs_ready.setWordWrap(True)
    page.gs_use = page.gs_card.add(D.button("Use it now", "primary", lambda: use_now(page)))
    v.addWidget(page.gs_card)
    return page.gs_card


def add_link(page, v):
    """Settings > Where the Global Standards come from (ST21): the shared folder, or a file taken and a file to send.
    Setup of this PC, done once; changing the standards is the Global Standards page."""
    from PySide6.QtWidgets import QWidget
    from .flow import FlowLayout
    page.gsl_card = D.Card("Where Global comes from", "Global is the template sets, the rules, and the words and terms every effort "
                           "shares, with one version number. Connect to the folder it is kept in (OneDrive, SharePoint or a "
                           "network drive) and this PC stays current by itself. With no folder, it travels as a file.",
                           actions=[D.button("Open Template Sets", None, lambda: page.host.go("tplsets"))])
    page.gsl_text = page.gsl_card.add(D.label("", None)); page.gsl_text.setWordWrap(True)
    page.gsl_folder = page.gsl_card.add(D.label("", "muted")); page.gsl_folder.setWordWrap(True)
    row = QWidget(); h = FlowLayout(row, D.SPACE["s"])                 # 4.378.0: a second line where there is no room
    page.gs_link = D.button("Connect to a folder...", None, lambda: __import__("skqt.datummark", fromlist=["x"]).connect_folder(page.host),
                            "The folder Global is kept in. This PC reads it from there each time Stationkeeper opens.")
    page.gs_install = D.button("Connect from a file...", None, lambda: install(page),
                               "For a PC with no folder to connect to: Global from a file (.skgs). It is checked whole first.")
    page.gs_save = D.button("Save a file to send...", None, lambda: save_file(page),
                            "For a team with no shared folder: Global as this PC has it, in one file to send.")
    for b in (page.gs_link, page.gs_install, page.gs_save):
        h.addWidget(b)
    h.addStretch(1)
    page.gsl_card.add(row)
    v.addWidget(page.gsl_card)
    return page.gsl_card


def _scif_warning(folder):
    import workmode as WM
    try:
        return WM.datum_warning(__import__("app_gui").load_settings() or {}, folder)
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return ""


def folder_words(cfg, folder):
    """How this PC is connected, in one sentence (and, in SCIF-ready, the warning for a synced folder: SR2)."""
    warn = _scif_warning(folder) if folder else ""
    return _folder_words(cfg, folder) + (" " + warn if warn else "")


def _folder_words(cfg, folder):
    if not folder:
        return NOT_CONNECTED if not GS.state(cfg)["version"] else "This PC is not connected to a folder. It keeps the Global version it was given as a file."
    if not os.path.isdir(folder):
        return f"The shared folder {folder} cannot be reached now. This PC stays on the version it has."
    return f"Shared folder: {folder}. " + ("A change you save in the Global Standards reaches everyone the next time they open Stationkeeper."
                                           if GF.can_update(folder) else "This PC reads the Global Standards from it.")


def show_link(page):
    """Settings: the line, the connection, and which of the file buttons apply."""
    try:
        cfg, folder = page.host.config_dir, GF.folder()
        page.gsl_text.setText(GS.line(cfg))
        page.gsl_folder.setText(folder_words(cfg, folder))
        linked = bool(folder) and os.path.isdir(folder)
        page.gs_install.setVisible(not linked); page.gs_save.setVisible(not linked)
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return page.gsl_text.text()


def _who(page):
    try:
        from .modes import settings
        return (settings() or {}).get("my_name", "")
    except Exception:  # noqa: BLE001
        return ""


def ready_words(cfg, folder):
    """What to say about a newer version in the folder ("" when there is none)."""
    man = GF.ready(cfg, folder) if folder else None
    if not man:
        return ""
    by = f", updated by {man['by']}" if man.get("by") else ""
    note = f' Note: "{man["note"]}"' if man.get("note") else ""
    n = len(GS.changed(cfg)) if GS.state(cfg)["version"] else 0
    lose = f" It replaces what this PC changed itself in {n} part{'s' if n != 1 else ''}; a backup is kept." if n else ""
    return f"Global version {man['version']} is ready{by} on {man.get('when', '')}.{note}{lose}"


def show(page):
    """Whichever of the two this is (the Global Standards page or Settings), read again. Returns the line."""
    if not hasattr(page, "gs_card"):
        return show_link(page)
    try:
        cfg, folder = page.host.config_dir, GF.folder()
        page.gs_text.setText(GS.line(cfg))
        page.gs_folder.setText(folder_words(cfg, folder))
        page.gs_setup.setVisible(not folder or not os.path.isdir(folder))
        said = ready_words(cfg, folder)
        page.gs_ready.setText(said); page.gs_ready.setVisible(bool(said)); page.gs_use.setVisible(bool(said))
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return page.gs_text.text()


NOT_CONNECTED = ("This PC has no Global version yet. Stationkeeper runs on its own defaults.")      # 4.47.0 (decisions 36, 67)
STARTER = NOT_CONNECTED


def install(page, path=None):
    """Take a version from its file. Returns what was said ("" when nothing was chosen or the file was refused)."""
    if path is None:
        from PySide6.QtWidgets import QFileDialog
        path, _f = QFileDialog.getOpenFileName(page, "Connect from a file: a Global version", "", f"Global version (*{GX.EXT})")
        if not path:
            return ""
    try:
        got = GX.install(page.host.config_dir, path)
    except (OSError, ValueError) as e:
        page.host.status(f"The file was not installed: {e}")
        return ""
    diag.activity("global_standards_installed")
    said = _tell(page.host, got)
    _reload(page.host)
    show(page)
    return said


def link(page, path=None):
    """Point this PC at the Global Standards folder. Returns the folder, or None when nothing was chosen."""
    if path is None:
        from PySide6.QtWidgets import QFileDialog
        path = QFileDialog.getExistingDirectory(page, "Connect to a folder: the folder Global is kept in", GF.folder())
        if not path:
            return None
    GF.set_folder(path)
    diag.activity("global_standards_linked")
    warn = _scif_warning(path)                       # 4.256.0 (SR2): a synced folder in SCIF-ready, said, never refused
    if warn:
        try:
            page.host.status(warn)
        except Exception:  # noqa: BLE001
            diag.swallowed()
    show(page)
    return path


def _tell(host, got):
    """After a version is taken: its number, and once, what it replaced and where the backup is."""
    by = ""
    try:
        by = GS.state(host.config_dir).get("by") or ""
    except Exception:  # noqa: BLE001
        pass
    said = f"This PC is on Global version {got['version']}" + (f", changed by {by}." if by else ".")
    if got.get("replaced"):
        said += " It replaced this PC's own changes in: " + ", ".join(got["replaced"]) + f". They are kept in {got['backup']}."
    try:
        host.status(said)
        __import__("skqt.globalnotice", fromlist=["x"]).show(host)      # 4.378.0 (D107, 3): what it changed on this PC
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return said


def _reload(host):
    """The page in view reads the standards again (every page reads them when it is opened)."""
    try:
        fn = getattr(host.stack.currentWidget(), "refresh", None)
        if callable(fn):
            fn()
    except Exception:  # noqa: BLE001
        diag.swallowed()


def use_now(page):
    """Take the version that is ready. Returns what was said, or "" when nothing is ready."""
    cfg, folder = page.host.config_dir, GF.folder()
    if not GF.ready(cfg, folder):
        return ""
    try:
        got = GX.take(cfg, folder)
    except (OSError, ValueError) as e:
        page.host.status(f"The version could not be taken: {e}")
        return ""
    diag.activity("global_standards_taken")
    said = _tell(page.host, got)
    try:
        GF.receipt(cfg, folder, name=_who(page)); page.host.title()
    except Exception:  # noqa: BLE001
        diag.swallowed()
    _reload(page.host)
    show(page)
    return said


def at_open(w):
    """The version the folder holds, then the Global template sets (4.332.0: made the first time)."""
    said = _at_open(w)
    try:
        if __import__("globalsets").ensure(w.config_dir):
            said = said or share_now(w)
        if w.ws is not None:
            adopt(w)
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return said


def adopt(w):
    """An effort from before the sets gets the name of the one it starts from; its values stay (globalsets.adopt)."""
    return __import__("globalsets").adopt(w.config_dir, w.ws, w.effort_path)


def _at_open(w):
    """When the app opens: a linked PC takes a newer version by itself, unless it can update and has changes waiting
    (then it is only told). Returns what was said ("" when nothing happened)."""
    try:
        cfg, folder = w.config_dir, GF.folder()
        if folder and os.path.isdir(folder) and not GF.ready(cfg, folder):
            return share_now(w) or (GF.receipt(cfg, folder, name=_who_host(w)) and "")     # 4.34.0: nothing newer; share what was saved, leave the receipt
        if not folder or not GF.ready(cfg, folder):
            return ""
        if GS.state(cfg)["version"] and GS.changed(cfg) and GF.can_update(folder):
            said = ready_words(cfg, folder) + " Click it in the top bar, then Use it now."
            w.status(said)
            return said
        said = _tell(w, GX.take(cfg, folder))
        GF.receipt(cfg, folder, name=_who_host(w)); w.title()
        return said
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return ""


def watch(w):
    """While the app runs (the team library's tick): say once when a newer version is ready. Nothing is taken."""
    try:
        man = GF.ready(w.config_dir, GF.folder())
        n = man["version"] if man else 0
        if n and n != getattr(w, "_gs_said", 0):
            w._gs_said = n
            said = f"Global version {n} is ready. It is taken the next time Stationkeeper opens, or now from the mark in the top bar."
            w.status(said)
            return said
        if not n:
            return share_now(w)                                     # 4.34.0: a save reaches everyone without a button
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return ""


def share_now(host):
    """ST18: what was saved in the Global Standards on this PC becomes the next version in the folder, with no button.
    Returns what was said ("" when there was nothing to share or this PC only reads)."""
    try:
        cfg, folder = host.config_dir, GF.folder()
        if not folder or not os.path.isdir(folder):
            return ""
        with __import__("effortset").as_global():
            man = GF.share(cfg, folder, by=_who_host(host))
            GF.receipt(cfg, folder, name=_who_host(host))
        if not man:
            return ""
        diag.activity("global_standards_shared")
        said = f"Global version {man['version']}: your change is shared. Everyone gets it the next time they open Stationkeeper."
        host.status(said)
        try:
            host.title()
        except Exception:  # noqa: BLE001
            diag.swallowed()
        return said
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return ""


def _who_host(host):
    try:
        from .modes import settings
        return (settings() or {}).get("my_name", "")
    except Exception:  # noqa: BLE001
        return ""


def badge(host):
    """For the window's title: the number every PC can be checked against at a glance."""
    try:
        n = GS.state(host.config_dir)["version"]
        return f"  \u00b7  Global version {n}" if n else ""
    except Exception:  # noqa: BLE001
        return ""


def save_file(page, path=None):
    """Save a file to share...: the Global Standards as this PC has them, in one file. Returns its path ("" when
    nothing was chosen or it could not be written)."""
    import shutil, tempfile
    cfg, folder = page.host.config_dir, GF.folder()
    tmp = ""
    try:
        with __import__("effortset").as_global():
            if folder and os.path.isdir(folder) and GF.current(folder):
                share_now(page.host)
                src, n = folder, GF.current(folder)["version"]
            else:                                                   # no shared folder: the next number when something changed since the last file
                tmp = tempfile.mkdtemp(prefix="skgs_out_")
                on = GS.state(cfg)["version"]
                src, n = tmp, GF.update(cfg, tmp, by=_who(page), after=on if (not on or GS.changed(cfg)) else on - 1)["version"]
            name = GX.file_name(n)
            if path is None:
                from PySide6.QtWidgets import QFileDialog
                path, _f = QFileDialog.getSaveFileName(page, "Save a file to share", name, f"Global version (*{GX.EXT})")
                if not path:
                    return ""
            made = GX.write(src, n)
            if os.path.abspath(made) != os.path.abspath(path):
                shutil.copyfile(made, path)
                if not tmp and os.path.dirname(os.path.abspath(made)) == os.path.abspath(folder):
                    os.remove(made)                                # the folder holds the version itself; the file is the copy to send
    except (OSError, ValueError) as e:
        page.host.status(f"The file was not saved: {e}")
        return ""
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
    diag.activity("global_standards_file_saved")
    page.host.status(f"Saved {os.path.basename(path)}. On the other PC: Settings > Where Global comes from > Connect from a file...")
    show(page)
    return path
