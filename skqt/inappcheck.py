"""Check Picture in Graphics Review inside Stationkeeper (4.287.0, GI-C, as Check acronyms; picacrcheck.py): a button
beside the zoom reads the picture in view and outlines, dashed, each term not on the open effort's list (amber) or in a
form the Wall of Truth says is wrong (red), each with a tip saying why. 4.323.0 (GV-1): the same reading also outlines,
in blue, the lines that look smaller than the effort's smallest graphic text when the picture is printed (picsize.py), at
the width picked on the button's menu, which is remembered for the picture. The outlines are not marks: nothing is
decided or kept. They stay on that version while the button is on; another picture or version turns it off, and pressing
it there reads that one."""
from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QRectF, QSize, Qt
from PySide6.QtGui import QActionGroup, QColor, QImage, QImageReader, QPen
from PySide6.QtWidgets import QGraphicsRectItem, QMenu, QToolButton

import diag
import grjoin as J
import grmodel as M
import grstore
import inkbox as IB
import picacrcheck as PC
import picsize as PS

READS_AS_IS = ("png", "jpg", "bmp")                      # the reader opens these itself
LONG_SIDE = 2400                                         # a drawing (SVG) is drawn this large for the reader
NOTHING_READ = "No words were read on this picture. Nothing was saved."

COLORS = {PC.NOT_LISTED: "#f08c00", PC.WRONG: "#e03131"}
SMALL = "#1971c2"


def install(win, host):
    """Add the button to the zoom bar of an in-app review window. host: Stationkeeper's window (the open effort)."""
    b = QToolButton(); b.setText("Check Picture"); b.setCheckable(True)
    b.setToolTip("Outline the terms on this picture that are not on the effort's list or are in a wrong form, and text "
                 "that looks too small when printed. The arrow picks how wide it is printed. Nothing is decided.")
    menu = QMenu(b); group = QActionGroup(menu)
    win.width_acts = {}
    for key, word in PS.WIDTHS:
        a = menu.addAction(word); a.setCheckable(True); group.addAction(a); win.width_acts[key] = a
        a.triggered.connect(lambda _=False, key=key: pick_width(win, key))
    menu.aboutToShow.connect(lambda: show_widths(win))
    b.setMenu(menu); b.setPopupMode(QToolButton.MenuButtonPopup)
    win.stage.zoombar.layout().addWidget(b)
    win.check_btn, win.check_host, win.check_found, win.check_key, win.check_items = b, host, [], None, []
    win.check_lines, win.check_small = [], []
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
    import programdocs as PD                             # 4.295.0: a program's lists, one for each document, as one
    try:
        L = PD.merged(host.effort_path, host.effort_name)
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


def standard(host):
    import prodrules as PRL
    try:
        return PRL.for_effort(host.config_dir, host.ws)
    except Exception:  # noqa: BLE001  no standard to read: Letter, 1 in margins and the starter smallest text
        diag.swallowed()
        return {}


def show_widths(win):
    p = M.picture(win.st, win.pid) if win.pid else None
    std = standard(win.check_host)
    for key, word in PS.WIDTHS:
        a = win.width_acts[key]
        a.setText("%s (%g in)" % (word, round(PS.widths(std)[key][0], 2)))
        a.setEnabled(bool(p)); a.setChecked(bool(p) and J.printed(p) == key)


def pick_width(win, key):
    """How wide the picture is printed, kept with it; an open check is judged again without another reading."""
    p = M.picture(win.st, win.pid) if win.pid else None
    if p is None or J.printed(p) == key:
        return
    win.commit(J.set_printed, win.st, win.pid, key)
    if win.check_btn.isChecked():
        win.statusBar().showMessage(say(win), 15000)


def judge(win):
    """The lines too small at the picture's printed width, from the last reading. Returns (printed width, limit)."""
    import prodgraphics as PG
    v, std = win.version(), standard(win.check_host)
    width = PS.printed_width(std, J.printed(M.picture(win.st, win.pid)), v["w"], v["h"])
    limit = PG.rules_of(std).get("min_text_pt")
    win.check_small = PS.small(win.check_lines, v["w"] / width, limit)
    return width, limit


def say(win):
    terms, n = win.check_found, len(win.check_small)
    if not n:
        return PC.say(terms)
    small = "%d line%s that look%s too small when printed" % (n, "" if n == 1 else "s", "s" if n == 1 else "")
    if not terms:
        return "Outlined in blue: %s (an estimate). Every term is on the effort's list. Nothing was decided." % small
    return PC.say(terms) + " Also in blue: %s (an estimate)." % small


def for_reader(data):
    """(PNG or JPEG bytes the reader opens, scale from the picture as shown to those bytes). GIF, WebP, TIFF and SVG
    are drawn by Qt as the canvas draws them (review: the reader read nothing of them); a drawing is drawn larger."""
    if grstore.picture_kind(data) in READS_AS_IS:
        return data, 1.0
    buf = QBuffer(); buf.setData(QByteArray(data)); buf.open(QIODevice.ReadOnly)
    r = QImageReader(buf)
    size, k = r.size(), 1.0
    if grstore.picture_kind(data) == "svg" and size.isValid() and max(size.width(), size.height()) > 0:
        k = max(1.0, min(4.0, LONG_SIDE / max(size.width(), size.height())))
        r.setScaledSize(QSize(round(size.width() * k), round(size.height() * k)))
    img = r.read()
    if img.isNull():
        raise ValueError("Qt could not draw it")
    out = QBuffer(); out.open(QIODevice.WriteOnly)
    img.save(out, "PNG")
    return bytes(out.data()), k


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
    failed, raw, k, gray = "", [], 1.0, None
    try:
        from . import offthread as OT                     # 4.375.0 (E42): reading a picture held the window for 10 s
        data, k = for_reader(data)
        raw = OT.run(win, "Reading the picture", "Its words, to check them", lambda: read(data))
        gray = IB.gray_of(QImage.fromData(data))
        win.check_lines = [dict(ln, box=tuple(c / k for c in ln["box"]), em=ln["em"] / k)
                           for ln in PS.measure(QImage.fromData(data), raw)]
    except Exception as e:  # noqa: BLE001  a picture the reader cannot read: say so, keep nothing
        diag.swallowed()
        win.check_lines = []
        raw = []
        failed = f"The picture could not be read ({type(e).__name__})."
    host = win.check_host
    found = PC.check(raw, known_terms(host), PC.rules_for(rec_of(host)), gray)       # on the picture as it was read, then to the size shown
    win.check_found = [dict(f, box=tuple(round(c / k, 1) for c in f["box"])) for f in found]
    win.check_key = (win.pid, win.n)
    draw(win)
    said = failed or (NOTHING_READ if not raw else say(win))
    win.statusBar().showMessage(said, 15000)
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
    win.check_small = []
    if not win.check_lines or not win.version():
        return
    width, limit = judge(win)
    for s in win.check_small:
        x0, y0, x1, y1 = s["box"]
        it = QGraphicsRectItem(QRectF(x0 - 5, y0 - 5, x1 - x0 + 10, y1 - y0 + 10))      # outside a term's own outline
        pen = QPen(QColor(SMALL)); pen.setWidthF(2); pen.setStyle(Qt.DashLine); pen.setCosmetic(True)
        it.setPen(pen); it.setBrush(Qt.NoBrush); it.setZValue(495); it.setAcceptedMouseButtons(Qt.NoButton)
        it.setToolTip(PS.tip(s, width, limit))
        sc.addItem(it)
        win.check_items.append(it)


def clear(win):
    win.check_found, win.check_key, win.check_lines = [], None, []
    draw(win)
