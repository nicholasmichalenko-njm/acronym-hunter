"""Check acronyms in Graphics Review inside Stationkeeper (4.287.0, GI-C; picacrcheck.py): a button beside the zoom
reads the picture in view and outlines, dashed, each term not on the open effort's list (amber) or in a form the Wall of
Truth says is wrong (red), each with a tip saying why. The outlines are not marks: nothing is saved, decided or kept.
They stay on that version while the button is on; another picture or version turns it off, and pressing it there reads
that one."""
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPen
from PySide6.QtWidgets import QApplication, QGraphicsRectItem, QToolButton

import diag
import picacrcheck as PC

COLORS = {PC.NOT_LISTED: "#f08c00", PC.WRONG: "#e03131"}


def install(win, host):
    """Add the button to the zoom bar of an in-app review window. host: Stationkeeper's window (the open effort)."""
    b = QToolButton(); b.setText("Check acronyms"); b.setCheckable(True)
    b.setToolTip("Outline the terms on this picture that are not on the effort's list or are in a wrong form. "
                 "Read only: nothing is saved or decided.")
    win.stage.zoombar.layout().addWidget(b)
    win.check_btn, win.check_host, win.check_found, win.check_key, win.check_items = b, host, [], None, []
    b.toggled.connect(lambda on: run(win) if on else clear(win))
    refresh = win.refresh

    def refresh_then_outline(keep_view=True):
        refresh(keep_view)
        if not b.isChecked():
            return
        if (win.pid, win.n) != win.check_key:
            b.setChecked(False)
        else:
            draw(win)
    win.refresh = refresh_then_outline


def known_terms(host):
    import effort as E
    try:
        L = E.EffortList(host.effort_path, host.effort_name).load()
        return set(L.rows)
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return set()


def rec_of(host):
    try:
        import effortrec as R
        return R.Record(host.ws.root) if host.ws is not None else None
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return None


def run(win, read=None):
    """Read the picture in view and outline what to look at. read(bytes) -> readings (tests); else the scan's reader."""
    v = win.version()
    if not v:
        win.check_btn.setChecked(False)
        return []
    data = win.data(v["file"])
    if read is None:
        import app_gui as A
        read = A.scan_readings
    failed = ""
    QApplication.setOverrideCursor(Qt.WaitCursor)
    try:
        readings = read(data)
    except Exception as e:  # noqa: BLE001  a picture the reader cannot read: say so, keep nothing
        diag.swallowed()
        readings, failed = [], f"The picture could not be read ({type(e).__name__})."
    finally:
        QApplication.restoreOverrideCursor()
    host = win.check_host
    win.check_found = PC.check(readings, known_terms(host), PC.rules_for(rec_of(host)))
    win.check_key = (win.pid, win.n)
    draw(win)
    win.statusBar().showMessage(failed or PC.say(win.check_found), 15000)
    diag.activity("qt_graphics_check_acronyms")
    return win.check_found


def draw(win):
    sc = win.canvas.scene()
    for it in win.check_items:
        try:
            if it.scene() is sc:
                sc.removeItem(it)
        except RuntimeError:                      # the scene was cleared with the picture redrawn: already gone
            pass
    win.check_items = []
    for f in win.check_found:
        x0, y0, x1, y1 = f["box"]
        it = QGraphicsRectItem(QRectF(x0 - 2, y0 - 2, x1 - x0 + 4, y1 - y0 + 4))
        pen = QPen(QColor(COLORS[f["why"]])); pen.setWidthF(2); pen.setStyle(Qt.DashLine); pen.setCosmetic(True)
        it.setPen(pen); it.setBrush(Qt.NoBrush); it.setZValue(500)
        it.setAcceptedMouseButtons(Qt.NoButton)
        it.setToolTip(f"{f['term']}: write it as {f['right']}" if f["why"] == PC.WRONG else f"{f['term']}: {PC.NOT_LISTED}")
        sc.addItem(it)
        win.check_items.append(it)


def clear(win):
    win.check_found, win.check_key = [], None
    draw(win)
