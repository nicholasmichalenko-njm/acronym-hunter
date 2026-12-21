"""Stationkeeper (Qt): the start of the Qt edition (2.59.0). It shares the app folder, its config and every effort
file with Stationkeeper (classic); its temp folder is its own. Importing app_gui first installs the network guard
and the folder sandbox; no tkinter window is opened. Rules only (No AI); nothing leaves the PC."""
import os
import sys

os.environ.setdefault("SK_SANDBOX_TEMP", "temp_qt")      # never the classic app's temp folder (it is wiped at start)


def _recover_update():
    """2.76.0: before anything else loads, put back an update that stopped part-way (standard library only)."""
    try:
        import updatepack
        here = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
        return updatepack.recover(here)
    except Exception:
        return ""


_recover_update()
import app_gui as A                                        # network guard, sandbox, config folder, the readers


def _selftest_scan():
    """Write a small Word file in the temp folder and scan it as Scan and review does: 'ok, N terms' or what failed."""
    import tempfile
    import docxw
    try:
        d = tempfile.mkdtemp(dir=A.SANDBOX_TEMP if os.path.isdir(A.SANDBOX_TEMP) else None)
        p = os.path.join(d, "selftest.docx")
        doc = docxw.Doc()
        doc.para("The Statement of Work (SOW) sets the Integrated Master Schedule (IMS) for the Critical Design Review (CDR).")
        doc.save(p)
        res = A.analyze_batch([p], lambda _m: None)
        return f"ok, {len(res)} terms" if "SOW" in res else f"no SOW in {len(res)} terms"
    except Exception as e:
        return f"failed: {type(e).__name__}"


def _install_knowledge(path):
    """--install-knowledge (build.ps1 -KnowledgePack): install a pack with no window and write the result to the logs."""
    import traceback
    with open(A.admin_report("knowledge_install.txt"), "w", encoding="utf-8") as f:     # 3.0.1: never logs\ in SCIF-ready
        try:
            f.write(A.install_knowledge_pack(path) + "\nINSTALL OK\n")
        except Exception:
            f.write(traceback.format_exc() + "INSTALL FAILED\n")
    return 0


def _update_args(args):
    """2.76.0, with no window (IT, or the release build's test): --apply-update <pack>, --undo-update, --check-program.
    The result goes to logs/update.txt (3.0.1: _local_sandbox/update.txt in SCIF-ready, which keeps no logs)."""
    if len(args) < 2 or args[1] not in ("--apply-update", "--undo-update", "--check-program"):
        return None
    from skqt import updates as UP
    log = A.admin_report("update.txt")
    if args[1] == "--apply-update":
        return UP.apply_headless(args[2], log) if len(args) > 2 else 2
    return UP.undo_headless(log) if args[1] == "--undo-update" else UP.check_headless(log)


def _real(w):
    """2.91.0: the efforts on this PC other than Unfiled work."""
    return [n for n in w.efforts.names() if not any((w.efforts.get(n) or {}).get(k) for k in ("unfiled", "quick"))]


def main(argv=None):
    args = list(sys.argv if argv is None else argv)
    if len(args) > 2 and args[1] == "--install-knowledge":     # 2.74.0: Stationkeeper.exe is the Qt window now
        return _install_knowledge(args[2])
    up = _update_args(args)
    if up is not None:
        return up
    from PySide6.QtWidgets import QApplication
    from PySide6.QtGui import QIcon
    from skqt import design
    from skqt.mainwin import MainWindow
    from skqt import winfit                          # 4.205.0 (WS2): Settings > Appearance > Size, read before Qt starts
    winfit.apply_size((A.load_settings() or {}).get("ui_size"))
    app = QApplication(args)
    winfit.install(app)                              # 4.205.0 (WS1): no pop-up bigger than the screen or partly off it
    app.setApplicationName("Stationkeeper")
    ico = A.asset_path("scanner.ico")              # 4.19.0: built, the icon is in _internal\assets, not beside the exe
    if ico:
        app.setWindowIcon(QIcon(ico))
    try:                                             # 3.91.0: Settings > Appearance (Follow Windows, Light, Dark)
        design.apply(app, (A.load_settings() or {}).get("appearance"))
    except Exception:                                # noqa: BLE001  settings unreadable: Windows decides
        design.apply(app)
    import diag
    import scifbuild as SB                            # 4.256.0 (SR3): the SCIF build leaves the watch out
    if SB.has("diagwatch"):
        import diagwatch                              # 4.43.1 (ST53): Qt's own messages, a window that stops answering,
        diagwatch.install(app)                        # and errors while Python cleans up
    diag.activity("qt_started")
    try:                                             # 4.30.1: the program's own working folder is out of sight. Only
        if "--selftest" not in args and getattr(sys, "frozen", False):     # in the installed program, never while it is
            import hidefolders as _HF                # built or tested: the build lists the program's files, and a hidden
            _HF.program(A.BASE_DIR)                  # folder is left out of a plain listing (4.30.3)
            import homefolders as _HO                # 4.184.0 (ER4): the folder a person sees. Global Standards and
            _st = A.load_settings() or {}            # Efforts beside the launcher; the rest carries the Hidden mark
            if not os.path.basename(sys.executable).lower().startswith("stationkeepertraining"):   # the folders follow
                A.HOME = _HO.setup(A.BASE_DIR, A.DATA_DIR, A.DATA_WHY, _st, A.CONFIG_DIR, save_settings=A.save_settings)   # Stationkeeper only
            _HO.hide(A.BASE_DIR, A.DATA_DIR, A.DATA_WHY)
    except Exception:                                # noqa: BLE001
        pass
    import supportfile as SF                         # 2.81.0: two starts in a row that never finished: a safe start
    safe = SF.begin(A.SANDBOX_DIR) if "--selftest" not in args else False
    if "--firstuse" in args or "/firstuse" in args:          # 3.50.0: First Use Check alone
        from skqt.firstusetool import open_tool as _open_fu
        _fu = _open_fu(A.CONFIG_DIR, [a for a in args[1:] if a.lower().endswith(".docx") and os.path.isfile(a)])
        return app.exec()
    if "--fulltext" in args or "/fulltext" in args:          # 3.51.0: Full Text alone
        from skqt.fulltexttool import open_tool as _open_ft
        _ft = _open_ft(A.CONFIG_DIR, [a for a in args[1:] if os.path.isfile(a)])
        return app.exec()
    if "--acronyms" in args or "/acronyms" in args:                         # 3.50.0: Acronym Finder alone, for a quick scan and list
        from skqt.acrtool import open_tool
        _tool = open_tool(A.CONFIG_DIR)
        return app.exec()
    opening = None
    if "--selftest" not in args:                     # 4.30.1: say the app is opening while the window is built
        from skqt import opening as _OP
        opening = _OP.show(app, A.APP_VERSION, ico or "")
    try:
        w = MainWindow(app, A.CONFIG_DIR, A.APP_VERSION)
    except Exception:
        if opening is not None:
            _OP.done(opening)
        raise
    w.safety.install_crash_screen()                  # 2.78.0: save first, then a plain message
    if "--selftest" in args:            # the build checks the built program starts (no effort opened)
        w.show()
        app.processEvents()
        ok = "Stationkeeper" in w.windowTitle() and "classic" not in w.windowTitle() and not app.windowIcon().isNull()
        scan = _selftest_scan()                          # 2.64.0: the built program reads a Word file and finds its terms
        ok = ok and scan.startswith("ok")
        with open(os.path.join(A.SANDBOX_DIR, "qt_selftest.txt"), "w", encoding="utf-8") as f:
            import secure                                # 2.97.0: the SCIF build's check reads the mode here
            f.write("QT SELFTEST " + ("PASS" if ok else "FAIL") + f" (scan: {scan})"
                    + (" mode: SCIF-ready" if secure.ACTIVE else "")
                    + (" " + SB.report() if secure.build_scif() else "") + "\n")   # 4.256.0 (SR3): what the SCIF build left out
        w.close()
        files = [a for a in args[args.index("--selftest") + 1:] if os.path.isfile(a)]
        if files:                                        # 2.74.0: the release smoke test scans the sample files
            A.run_selftest(files)
        return 0 if ok else 1
    winfit.place(w, (A.load_settings() or {}).get("window"))     # 4.205.0 (WS1): fits the screen; then as it was closed
    w.show()
    app.processEvents()
    if opening is not None:
        _OP.done(opening)
    from skqt.usage import install as _count_use                 # 3.74.0: button use, on this PC only
    w.usage = _count_use(w)
    app.aboutToQuit.connect(lambda: w.usage.flush() if w.usage else None)
    last = (A.load_settings() or {}).get("last_version", "")
    after = "--after-update" in args or bool(last and last != A.APP_VERSION)
    from skqt import updates as UPD
    import updatepack as UPK
    UPK.signal_started(UPD.app_dir(), A.APP_VERSION)   # 2.82.0: the old version's "Starting..." closes now
    try:                                             # 4.186.0: that makes the update's folder on a first start, after
        if "--selftest" not in args and getattr(sys, "frozen", False):     # the hiding above ran: mark it now, not
            __import__("homefolders").hide(A.BASE_DIR, A.DATA_DIR, A.DATA_WHY)   # at the second start
    except Exception:                                # noqa: BLE001
        pass
    from PySide6.QtCore import QTimer as _QT
    _QT.singleShot(8000, lambda: SF.started(A.SANDBOX_DIR))
    w._alive_timer = _QT(w); w._alive_timer.setInterval(60000); w._alive_timer.timeout.connect(lambda: SF.alive(A.SANDBOX_DIR)); w._alive_timer.start()   # 4.59.3
    app.aboutToQuit.connect(lambda: SF.ended(A.SANDBOX_DIR))      # 4.59.3: closed by the person, not ended by a fault
    from skqt import helpcenter as HC
    from skqt import modes as MO                     # 2.79.0: where is this PC used? (asked once)

    def then():                                      # questions and what's new wait until the work is back on screen
        HC.after_update(w)

    if safe:
        w.status(("Safe start: Stationkeeper stopped soon after it reopened the last effort, so that effort was not opened this "
                  "time. Open it from the Effort box" if SF.REASON == "soon" else
                  "Safe start: Stationkeeper did not finish starting twice, so the last effort was not opened. Open it from "
                  "the Effort box") + "; if it fails again, create a support file (Settings > Help and support).")
        w.go("overview")                             # 4.52.0 (decision 7): the app opens on the Overview
        _QT.singleShot(800, then)
    elif w.efforts.current or len(_real(w)) == 1:
        cur = w.efforts.current or _real(w)[0]   # 2.84.0: the effort last open (or the only one), every start
        SF.opened(A.SANDBOX_DIR)                  # 4.59.3: a run that ends badly soon after this makes the next start safe
        title = (f"Stationkeeper {A.APP_VERSION} is ready. Reopening your work" if after else "Opening " + __import__("homes").shown_name(w.efforts, cur))
        _QT.singleShot(0, lambda: (w.open_with_progress(cur, title), w.go("overview"), _QT.singleShot(600, then)))   # 4.52.0: its Overview
    else:
        w.go("overview")                             # 4.52.0 (decision 7): the landing: drop a document, the three doors
        _QT.singleShot(800, then)
    from skqt import draftreader as _DRD              # 4.176.0 (DC1): a draft filed on Documents is read in the background
    _DRD.install(w)
    if not os.environ.get("AH_TEST"):                # 4.51.0: once, after the first effort is open: name what Unfiled holds
        from skqt import unfiledview as _UV          # from before, or leave it where it is (nothing moves by itself)
        _QT.singleShot(0, lambda: _UV.offer_at_start(w))
        from skqt import quickoffer as _QO          # 4.158.0 (QT2): work kept from Quick tools, offered once
        _QT.singleShot(0, lambda: _QO.offer_at_start(w))
    from PySide6.QtCore import QTimer
    pkg = next((a for a in args[1:] if a.lower().endswith((".skpkg", ".ahpkg")) and os.path.isfile(a)), None)
    if pkg:                                              # 2.74.0: an effort package double-clicked
        QTimer.singleShot(800, lambda: w.import_package(pkg))
    mk = next((a for a in args[1:] if a.lower().endswith(".skeffort") and os.path.isfile(a)), None)
    if mk:                                               # 3.68.0: an effort's marker double-clicked: open it from its folder
        from skqt.effortfind import open_from_folder
        QTimer.singleShot(800, lambda: open_from_folder(w, mk))
    upk = next((a for a in args[1:] if a.lower().endswith(".skupdate") and os.path.isfile(a)), None)
    if upk:                                              # 2.76.0: an update pack double-clicked: what it changes, then Update
        QTimer.singleShot(800, lambda: (w.go("settings"), w.settings_page.install_update(upk)))
    kp = next((a for a in args[1:] if a.lower().endswith(".skknow") and os.path.isfile(a)), None)
    if kp:                                               # a Knowledge Pack double-clicked: the install card
        QTimer.singleShot(800, lambda: (w.go("settings"), w.settings_page.install_pack(kp)))
    rc = app.exec()
    winfit.start_again()                             # 4.205.0: Restart now (Settings > Appearance > Size)
    return rc


if __name__ == "__main__":
    sys.exit(main())
