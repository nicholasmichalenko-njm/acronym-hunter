"""4.95.1 (error E3's freeze): long work the person started and waits for, done off the window's thread.

run(host, title, detail, fn) runs fn() on a worker thread and comes back with what it returned, or raises what it
raised, exactly as a plain call would. While it works the window is covered (progress.Overlay) with what is happening,
it keeps drawing and its timers keep running, so it never reads as Not Responding; keys, clicks and the window's Close
are held back until the work is done, so nothing else can start halfway through. The caller's code does not change
shape: it still gets its result on the next line.

First user: the Word copy of a PDF (redlineprep.prepare: Redlining's Prepare, Quick tools, Reviewer markups,
Deliverables' Make a Word file), which took 12 s on the window's thread for eight pages. 4.95.2 (error E2): link(),
the linking of a large matrix's pieces after documents or a new version are added. 4.102.1 (C2 checkpoint):
text_check(), the check after a read that nothing was missed. 4.102.2: a note still showing at the foot of the
window is put away before the cover goes up (_hide_note). 4.102.4 (open item B23): load_matrix(), the compliance
matrix read from its workbook when an effort opens; run() under a cover that is already up keeps that cover.
4.168.4: garbage collection leaves the app's long-lived objects alone while a worker runs (run).
Rules only (No AI); nothing leaves the PC."""
import gc
import os

from PySide6.QtCore import QEvent, QEventLoop, QObject, QThread
from PySide6.QtWidgets import QApplication, QWidget

from . import progress as PR

SAFE = "The window answers again as soon as it is done."
_HELD = (QEvent.KeyPress, QEvent.KeyRelease, QEvent.Shortcut, QEvent.ShortcutOverride, QEvent.MouseButtonPress,
         QEvent.MouseButtonRelease, QEvent.MouseButtonDblClick, QEvent.Wheel, QEvent.ContextMenu, QEvent.DragEnter,
         QEvent.Drop, QEvent.Close)
_running = []                                             # the windows with work under way (one job at a time each)


class _Hold(QObject):
    """Holds back what the person does while the work runs. A Close is refused, not kept for later."""

    def eventFilter(self, obj, ev):
        if ev.type() in _HELD:
            if ev.type() == QEvent.Close:
                ev.ignore()
            return True
        return False


class _Work(QThread):
    """fn() on its own thread. What it returned, or the error it raised, is kept for the caller, who decides what an
    error means (a file open in Word is not a fault), so nothing is logged here."""

    def __init__(self, fn):
        super().__init__()
        self.fn, self.res = fn, None

    def run(self):
        try:
            self.res = self.fn()
        except BaseException as ex:  # noqa: BLE001
            self.res = ex


def _hide_note(host):
    """4.102.2: a note still showing at the foot of the window (design.Toast) is put away before the cover goes up.
    The note is drawn through an opacity effect: each time the cover's bar moved, the note was drawn again and the
    whole window's layout was worked out behind it, and with a worker busy in Python that kept the window's thread
    from everything else until the work ended (28 s of a 30 s check on the build PC). Under the cover it could not
    be read anyway."""
    t = getattr(host, "toaster", None)
    try:
        if t is not None and t.isVisible():
            t.timer.stop(); t.anim.stop(); t.hide()
            if hasattr(host, "status"):
                host.status(t.said)                      # 4.357.0 (I2): not read yet, and the status bar no longer has it
    except (AttributeError, RuntimeError):
        pass


def _still(host, ov):
    """4.102.7: what is under the cover is not redrawn while the cover is up. Each time the cover's bar moved, the page
    under it was drawn again, and with a worker busy in Python that kept the window's thread from its timers and from
    everything else for seconds at a time (the build PC: 5.5 s of a 6.5 s save; 0.5 s with this). Returns what to
    let draw again."""
    held = []
    for c in host.children():
        if isinstance(c, QWidget) and c is not ov and not c.isWindow() and c.isVisible() and c.updatesEnabled():
            c.setUpdatesEnabled(False)
            held.append(c)
    return held


def _draw_again(held):
    for c in held:
        try:
            c.setUpdatesEnabled(True)
        except RuntimeError:                              # the widget went while the work ran
            pass


def busy(host):
    return host in _running


def run(host, title, detail, fn, safe=SAFE):
    """fn() on a worker thread, the window covered meanwhile. Returns fn's result; raises what fn raised.
    4.102.4: when a cover is already up (an effort opening after a start or an update, open_with_progress), it is
    kept as it is, with its own words and how far it had come, and it stays up afterwards for whoever put it up."""
    app = QApplication.instance()
    if app is None or host is None or busy(host):         # no window to keep answering (or already inside one): plainly
        return fn()
    if getattr(host, "overlay", None) is None:
        if not isinstance(host, QWidget):                 # 4.375.0: a page on its own, with no window to cover
            return fn()
        host.overlay = PR.Overlay(host)
    ov = host.overlay
    was = ov.safe.text()
    up, far = ov.isVisible(), ov.bar.value()
    worker = _Work(fn)
    loop = QEventLoop()
    worker.finished.connect(loop.quit)                    # queued to the window's thread, also when it is already done
    hold = _Hold()
    _running.append(host)
    still = _still(host, ov)                              # before the cover is drawn: its first drawing counts too
    try:
        if not up:
            ov.safe.setText(safe)
            ov.begin(title, detail)
        ov.bar.setRange(0, 0)                             # how long is not known: a bar that moves, not a share done
        app.installEventFilter(hold)
        _hide_note(host)
        gc.freeze()                                       # 4.168.4: the objects the app already holds are set aside from
        # garbage collection while the worker runs. A big save makes so many objects that Python starts a full
        # collection, which walked everything the app holds with the window's thread stopped: half a second on the
        # build PC when an effort closed, longer with each release as the app grew (qt_saveoff41027: 0.46 s on
        # 2026-12-07, 0.61 s on 2026-12-09). Set aside, a collection walks only what the work itself made.
        worker.start()
        loop.exec()
        worker.wait()
    finally:
        gc.unfreeze()
        _draw_again(still)
        app.removeEventFilter(hold)
        ov.bar.setRange(0, PR.SCALE)
        if up:
            ov.bar.setValue(far)
        else:
            ov.finish()
            ov.safe.setText(was)
        _running.remove(host)
        PR.let_go(worker)
    res = worker.res
    if isinstance(res, BaseException):
        raise res
    return res


def link(host, items):
    """4.95.2 (error E2): complink.link_items for the window. Up to complink.INLINE pieces it is done in place, as
    before (under half a second). Above that the working out is done on a copy, on a worker thread, under the cover,
    and each piece is given its links when it comes back: 35 s at 25,000 pieces no longer holds the window."""
    import complink as CL
    if len(items) <= CL.INLINE:
        return CL.link_items(items)
    rows = CL.rows_of(items)
    links = run(host, "Linking the pieces", f"{len(items):,} pieces: each to the instructions it concerns",
                lambda: CL.links_of(rows))
    for it, got in zip(items, links):
        it["links"] = got
    return items


class _Rows:
    """What the text check reads of a matrix, copied, so the worker never reads a list the window may change."""

    def __init__(self, M):
        self.items = [dict(it) for it in M.items]
        self.sources, self.headings = list(M.sources), list(M.headings)
        self.setup = dict(M.setup) if isinstance(getattr(M, "setup", None), dict) else None


def text_check(host, M):
    """4.102.1 (C2 checkpoint, error E2's kind): compliance_read.text_check for the window, after a read. Up to
    compliance_read.INLINE_CHECK pieces it is done in place, as before. Above that it is worked out on a copy, on a
    worker thread, under the cover: 6 to 83 s for 7,500 pieces no longer holds the window. The results are the same."""
    import compliance_read as CR
    if M is None or len(M.items) <= CR.INLINE_CHECK:
        return CR.text_check(M)
    rows = _Rows(M)
    return run(host, "Checking that nothing was missed", f"{len(M.items):,} pieces against the words of each file",
               lambda: CR.text_check(rows))


LOAD_INLINE = 200 * 1024       # a matrix workbook up to this many bytes (about 1,200 pieces) is read in place (4.102.4)
OPEN_SAFE = "Your work is safe. Nothing is lost while it opens."


def load_matrix(host, path, name=""):
    """4.102.4 (open item B23, error E2's kind): compliance.Matrix(path).load() for the window, when an effort opens.
    A workbook up to LOAD_INLINE bytes is read in place, as before (about a third of a second). A larger one is read
    on a worker thread under the cover an effort opens under: 2 of the 3.7 s the window did not answer when an effort
    of 7,500 pieces was opened. The matrix is the same; an error is raised to the caller as a plain read raises it."""
    import compliance as C
    try:
        big = os.path.getsize(path) > LOAD_INLINE
    except OSError:
        big = False
    if not big:
        return C.Matrix(path).load()
    return run(host, f"Opening {name}" if name else "Opening the effort", "Loading the compliance matrix",
               lambda: C.Matrix(path).load(), safe=OPEN_SAFE)


SAVE_INLINE = 2000             # a matrix of up to this many pieces is saved in place (4.102.7), as complink.INLINE


def save_matrix(host, M):
    """4.102.7 (open item B23, error E2's kind): M.save() for the window, when the save has to be on disk before what
    follows (MainWindow.save_now: the end of a first read, before an export, closing or switching efforts). Up to
    SAVE_INLINE pieces it is written in place, as before (about half a second). Above that it is written on a worker
    thread under the cover: 2.6 s for 7,500 pieces no longer holds the window. Keys and clicks wait meanwhile, so
    the matrix cannot change under the write. The workbook is the same; a workbook open in Excel raises as before."""
    def write():                                     # 4.185.0 (ER5): with what the next reading of the workbook compares with
        got = M.save()
        __import__("skqt.matrixliveview", fromlist=["x"]).wrote(host, M)
        return got

    if M is None or len(M.items) <= SAVE_INLINE:
        return write()
    return run(host, "Saving the matrix", f"{len(M.items):,} pieces to the effort's workbook", write)


def told(host, title, detail, fn, safe=SAFE):
    """4.375.0 (E42): run() for work in several steps. fn(say) calls say(text) from its thread; the cover shows the last
    one, set on the window's own thread."""
    from PySide6.QtCore import QTimer
    now = [detail]
    seen = QTimer(interval=150)

    def show():
        ov = getattr(host, "overlay", None)
        if ov is not None and busy(host) and ov.detail.text() != now[0]:
            ov.detail.setText(now[0])
    seen.timeout.connect(show)
    seen.start()
    try:
        return run(host, title, detail, lambda: fn(lambda text, *_a: now.__setitem__(0, str(text))), safe)
    finally:
        seen.stop()
