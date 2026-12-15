"""Stationkeeper Review (GR1, open item 162): authors and subject matter experts mark up graphics, the designer sees
exactly what they drew and who drew it, and every version and decision travels in one .skreview file. A second program
built from Stationkeeper's code (build.ps1 -App review, StationkeeperReview.spec), slim: Qt and the shared network
guard only, no engine, no reader, no Word. It writes no logs, bug reports or training data; the only files it writes
are the review files the person saves and the name it keeps on this PC. Rules only (No AI); nothing leaves the PC.

    StationkeeperReview.exe [file.skreview]          open a review (or start an empty one)
    StationkeeperReview.exe --selftest <report.txt>  the build's check: starts, draws, saves and reopens a review"""
import netguard                                      # noqa: F401  first: no network from the first line
import os
import sys
import tempfile


def selftest(app, report):
    """Show the window, make a picture, add it, draw a mark, save, reopen and compare; write PASS or FAIL to report."""
    from PySide6.QtGui import QColor, QImage
    import skreviewfile as RF
    from skqt.skrwin import ReviewWindow
    ok, detail = False, ""
    folder = tempfile.mkdtemp(dir=os.path.dirname(os.path.abspath(report)))
    try:
        img = QImage(200, 120, QImage.Format_RGB32); img.fill(QColor("#1F5FAD"))
        pic = os.path.join(folder, "selftest.png"); img.save(pic)
        w = ReviewWindow(); w.show(); app.processEvents()
        w.add_pictures([pic])
        w.on_drawn("box", [10, 10, 50, 30])
        path = os.path.join(folder, "selftest.skreview")
        w.save_to(path)
        back = RF.load(path)
        ok = (w.windowTitle().startswith("Stationkeeper Review ") and len(back.pictures) == 1
              and back.newest(back.pictures[0]["id"])["marks"][0]["geom"] == [10, 10, 50, 30] and "app_gui" not in sys.modules)
        detail = f"version {w.version_text}, {len(back.pictures)} picture, engine {'loaded' if 'app_gui' in sys.modules else 'not loaded'}"
        w.dirty = False
        w.close()
    except Exception as e:                           # noqa: BLE001  the build reads the report
        detail = f"failed: {type(e).__name__}"
    finally:
        for d, _ds, fs in os.walk(folder, topdown=False):
            for f in fs:
                os.remove(os.path.join(d, f))
            os.rmdir(d)
    with open(report, "w", encoding="utf-8") as f:
        f.write("REVIEW SELFTEST " + ("PASS" if ok else "FAIL") + f" ({detail})\n")
    return 0 if ok else 1


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    from PySide6.QtWidgets import QApplication, QInputDialog
    from skqt import skrstyle
    import skreviewfile as RF
    app = QApplication(argv)
    app.setApplicationName("Stationkeeper Review")
    skrstyle.apply(app)
    if "--selftest" in argv:
        i = argv.index("--selftest")
        report = argv[i + 1] if len(argv) > i + 1 else os.path.join(os.getcwd(), "review_selftest.txt")
        return selftest(app, report)
    from skqt.skrwin import ReviewWindow
    if not os.path.isfile(os.path.join(RF._home(), "settings.json")):     # first start: the name on your marks
        name, ok = QInputDialog.getText(None, "Stationkeeper Review", "The name on your marks and decisions:",
                                        text=RF.signin_name())
        if ok and name.strip():
            RF.set_my_name(name)
    w = ReviewWindow()
    w.resize(1500, 920)
    w.show()
    files = [a for a in argv[1:] if a.lower().endswith(".skreview") and os.path.isfile(a)]
    if files:
        w.open_file(files[0])
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
