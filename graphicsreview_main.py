"""Graphics Review (GR1, open item 162), since 4.286.0 (GI-B) the Author edition: authors mark up graphics, comment and
decide; the designer side (resolving threads, new versions) is inside Stationkeeper (skqt/inappreview.py). Before:
authors and designers mark up graphics, talk each mark through in its own
thread, and decide on each version, by effort. Review Packs carry an effort's review and its pictures between PCs.
A second program built from Stationkeeper's code (build.ps1 -App review, GraphicsReview.spec), slim: Qt and the
shared network guard only, no engine, no reader, no Word. Its only files are in its own folder
(%LOCALAPPDATA%\\Graphics Review: settings and one folder per effort) and the Review Packs the person exports. Rules
only (No AI); nothing leaves the PC.

    GraphicsReview.exe [pack.skrpack | old.skreview]   open the app (and a Review Pack or an old review file)
    GraphicsReview.exe --selftest <report.txt>         the build's check: uploads, draws, comments, packs and reopens"""
import netguard                                      # noqa: F401  first: no network from the first line
import os
import sys
import tempfile

APP_NAME = "Graphics Review"


def app_version():
    import skreviewfile
    return skreviewfile.app_version()


def dark(app):
    """Stationkeeper's dark look (his ask 2026-12-15 10:26 MT, "dark mode like stationkeeper"): its palette, font and
    style sheet from skqt/design.py, the DARK tokens. Not design.apply: that reads Stationkeeper's settings and tunes
    its tables, which this slim program does not load."""
    from PySide6.QtGui import QColor, QFont, QPalette
    from skqt import design as D
    t = D.DARK
    from skqt import motion as MO                    # 4.241.0 (LF2): tooltips wait half a second, as in Stationkeeper
    app._sk_style = MO.style()
    app.setStyle(app._sk_style)
    from skqt import titlecase as TC                 # 4.290.0: titles and buttons in title case, as in Stationkeeper
    TC.install_sizes(); TC.title_windows(app)
    pal = QPalette()
    for role, key in ((QPalette.Window, "bg"), (QPalette.WindowText, "text"), (QPalette.Base, "surface"),
                      (QPalette.AlternateBase, "surface2"), (QPalette.Text, "text"), (QPalette.Button, "surface"),
                      (QPalette.ButtonText, "text"), (QPalette.Highlight, "accent"), (QPalette.HighlightedText, "accent_fg"),
                      (QPalette.ToolTipBase, "surface"), (QPalette.ToolTipText, "text"), (QPalette.Link, "accent"),
                      (QPalette.PlaceholderText, "faint"), (QPalette.Mid, "border")):
        pal.setColor(role, QColor(t[key]))
    app.setPalette(pal)
    from PySide6.QtGui import QFontDatabase
    D.UI_FONT = D.pick_font(QFontDatabase.families())   # 4.240.0 (LF1): Segoe UI Variable where Windows has it
    app.setFont(QFont(D.UI_FONT, D.TYPE["body"]))
    app.setStyleSheet(D.qss(t))
    D._current.update(t=t, dark=True)


def selftest(app, report):
    """Upload a see-through picture, draw a box, post a reply, decide, export a pack, open it in a second folder and
    compare; write PASS or FAIL to report."""
    from PySide6.QtGui import QColor, QImage
    import grmodel as M
    import grstore
    from skqt.grwin import ReviewWindow
    ok, detail = False, ""
    folder = tempfile.mkdtemp(dir=os.path.dirname(os.path.abspath(report)))
    try:
        img = QImage(200, 120, QImage.Format_ARGB32); img.fill(QColor(31, 95, 173, 90))
        pic = os.path.join(folder, "selftest.png"); img.save(pic)
        store = grstore.Store(os.path.join(folder, "a")); store.set_me("Self Test")
        w = ReviewWindow(store, app_version(), edition="author"); w.show(); app.processEvents()
        w.upload([pic])
        w.drawn("box", [10, 10, 50, 30])
        mid = w.version()["marks"][0]["id"]
        w.bus.post.emit(mid, "Check this")
        w.decide(M.WITH_CHANGES)
        packs = w.export_packs(folder, [w.eid])
        other = grstore.Store(os.path.join(folder, "b"))
        eid, _counts = other.import_pack(packs[0])
        back = other.load(eid)
        v = M.newest(back["pics"][0])
        ok = (w.windowTitle().startswith(APP_NAME) and v["marks"][0]["geom"] == [10, 10, 50, 30]
              and v["marks"][0]["comments"][0]["text"] == "Check this" and v["decisions"] == {"Self Test": M.WITH_CHANGES}
              and os.path.isfile(other.picture_path(eid, v["file"])) and "app_gui" not in sys.modules
              and not any(a.text() in ("Edit roles...", "People and roles...") for m in w.menuBar().actions() if m.menu()
                          for a in m.menu().actions()))      # 4.286.0 (GI-B): the Author edition picks no role
        detail = "version %s, engine %s" % (w.version_text, "loaded" if "app_gui" in sys.modules else "not loaded")
        w.close()
    except Exception as e:                           # noqa: BLE001  the build reads the report
        detail = "failed: %s %s" % (type(e).__name__, e)
    finally:
        for d, ds, fs in os.walk(folder, topdown=False):
            for f in fs:
                os.remove(os.path.join(d, f))
            for x in ds:
                os.rmdir(os.path.join(d, x))
        os.rmdir(folder)
    with open(report, "w", encoding="utf-8") as f:
        f.write("REVIEW SELFTEST " + ("PASS" if ok else "FAIL") + " (" + detail + ")\n")
    return 0 if ok else 1


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    from PySide6.QtWidgets import QApplication, QInputDialog
    import grstore
    from skqt import winfit                          # 4.205.0 (WS2): the Size chosen in View > Size, read before Qt starts
    kept = winfit.review_read(grstore.home())
    winfit.apply_size(kept["size"])
    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    dark(app)
    if "--selftest" in argv:
        i = argv.index("--selftest")
        report = argv[i + 1] if len(argv) > i + 1 else os.path.join(os.getcwd(), "review_selftest.txt")
        return selftest(app, report)
    from skqt.grwin import ReviewWindow
    store = grstore.Store()
    if not store.s["me"]:                            # first start: the name on your marks
        name, ok = QInputDialog.getText(None, APP_NAME, "The name on your marks and comments:", text=store.me())
        if ok and name.strip():
            store.set_me(name)
    w = ReviewWindow(store, app_version(), edition="author")   # 4.286.0 (GI-B): the Author edition, no role picker
    winfit.place(w, kept["window"], (1440, 900))     # 4.205.0 (WS1): fits the screen; then as it was closed
    winfit.install(app)                              # pop-ups never bigger than the screen
    w.show()
    for a in argv[1:]:
        if os.path.isfile(a) and a.lower().endswith(grstore.PACK_EXT):
            w.open_pack(a)
        elif os.path.isfile(a) and a.lower().endswith(".skreview"):
            w.open_old(a)
    rc = app.exec()
    winfit.start_again()                             # Restart now (View > Size)
    return rc


if __name__ == "__main__":
    sys.exit(main())
