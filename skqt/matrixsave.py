"""The matrix saved without stopping the window (4.30.4, the scale pass after Nicholas's 700-page document). Two seconds
after the last change the whole matrix workbook is written. With 4,200 pieces that took 12 seconds on the window's own
thread, so the window froze every time a person paused. Now the timer's save copies the matrix as it stands and writes
that copy on another thread; the status line says Saving the matrix, then nothing. The window keeps answering while
it is written, more slowly (both threads share Python's one lock), where before it did not answer at all. A change made while it is written
is a new wait and is saved by the next one. Closing, switching efforts and Save now still write at once, after waiting
for a write under way (settle), so the newest is always the last on disk. Rules only (No AI); nothing leaves the PC."""
import copy
import pickle

from PySide6.QtCore import QCoreApplication, Qt, QThread, Slot

THREADED = True          # 4.43.1 (ST52): on again, as skqt.acrfast.THREADED. Was off from         # 4.30.4: as skqt.acrfast.THREADED: on the window's thread until the 2026-11-13 access violation is understood
DONE_ON = None

import diag


SAVING = "Saving the matrix..."


class _Saver(QThread):
    """Writes the copy. What follows runs on the window's thread: the connection is to this object, which lives there
    (a bare function would run on the writing thread and touch the window from it)."""
    def __init__(self, win, clone):
        super().__init__(win)
        self.win, self.clone, self.result, self.error = win, clone, "error", None
        ws = getattr(win, "ws", None)
        self.data = ws.root if ws is not None else None      # the effort's app data folder as it is now, not when the write ends
        self.finished.connect(self.after, Qt.QueuedConnection)

    @Slot()
    def after(self):
        _done(self.win, self)

    def run(self):
        try:
            self.clone.save()
            self.result = "ok"
            if self.data:                                # 4.185.0 (ER5): what the next reading of the workbook compares
                try:                                     # with, kept here, off the window's thread
                    __import__("matrixlive").keep_base(self.data, self.clone)
                except Exception:  # noqa: BLE001
                    diag.swallowed()
        except Exception as e:  # noqa: BLE001
            self.result, self.error = "error", e


def _blob(M):
    """The matrix as it stands, without its saved mark: two of these are equal when nothing changed between them."""
    return pickle.dumps({k: v for k, v in vars(M).items() if k != "pending"}, pickle.HIGHEST_PROTOCOL)


def settle(win):
    """Wait for a write under way and finish what follows it (before a save on this thread, a close, another effort)."""
    t = getattr(win, "_matrix_saver", None)
    if t is not None and t.isRunning():
        from . import offthread as OT                    # 4.102.7: a large matrix's write is waited for under the cover,
        M = getattr(t, "M", None)                        # so the window keeps answering (it was held until the write ended)
        if M is not None and len(M.items) > OT.SAVE_INLINE and not OT.busy(win):
            OT.run(win, "Saving the matrix", f"{len(M.items):,} pieces to the effort's workbook", t.wait)
        else:
            t.wait()
    if t is not None and not getattr(t, "handled", True):
        _done(win, t)


def soon(win):
    """The timer's save. Returns the thread, or None when it saved here or had nothing to save."""
    win.save_timer.stop()
    r = win.review
    if r is None or not r.M.pending:
        win.title()
        return None
    t = getattr(win, "_matrix_saver", None)
    if (t is not None and t.isRunning()) or __import__("skqt.offthread", fromlist=["x"]).busy(win):   # 4.102.7: or a save under the cover
        win.save_timer.start()                           # one write at a time: this change waits for the next
        return None
    M = r.M
    if not THREADED:                                     # on the window's thread: the status line says so, then it writes
        win.status(SAVING)
        QCoreApplication.processEvents()
        win.save_now()
        if win.statusBar().currentMessage() == SAVING:
            win.statusBar().clearMessage()
        return None
    if not win.safety.before_save(M):
        win.title()
        return None
    try:
        blob = _blob(M)
        clone = copy.copy(M)
        clone.__dict__ = dict(pickle.loads(blob), pending=True)
    except Exception:  # noqa: BLE001  something in it cannot be copied: saved here, as before
        diag.swallowed()
        return win.save_now()
    t = win._matrix_saver = _Saver(win, clone)
    t.handled, t.M, t.blob = False, M, blob              # the matrix stays "not saved yet" until this is on disk
    win.status(SAVING)
    t.start()
    return t


def promised(win):
    """4.374.0 (D103): the window says Saving... and nothing would save: no wait running, no write under way, no trouble
    already said and tried again by safety.tick. It was so when opening an effort took in a document's new type
    (setupdoc.sync_docs). The wait is started, so the words are true."""
    t = getattr(win, "_matrix_saver", None)
    if win.save_timer.isActive() or getattr(win, "matrix_error", None) is not None or t is not None and not getattr(t, "handled", True):
        return False
    win.save_timer.start()
    return True


def saved(win):
    """A save went through: the line that said otherwise goes."""
    if getattr(win, "matrix_error", None) is not None:
        win.matrix_error = None
        win.save_strip.refresh()


def refused(win, error):
    """A save of the matrix did not go through (4.353.3): said by its true reason. A workbook open in Excel is tried again
    in two seconds, as before; a folder that cannot take it by safety.tick. The matrix stays "not saved yet"."""
    import savetrouble as ST
    ws = getattr(win, "ws", None)
    k = ST.kind(error, ws.root) if ws is not None else ("open" if isinstance(error, PermissionError) else "other")
    if k == "open":
        win.status("The matrix is open in Excel: close it there, and it is saved again in two seconds.")
        win.save_timer.start()
        return k
    diag.event("matrix", "The matrix could not be saved", type=k)
    win.matrix_error = error
    win.status("The matrix could not be saved.")
    if getattr(win, "save_strip", None) is not None:
        win.save_strip.refresh()
    return k


def _done(win, t):
    global DONE_ON
    DONE_ON = QThread.currentThread() is QCoreApplication.instance().thread()                    # tests: True on the window's thread
    if getattr(t, "handled", True):
        return
    t.handled = True
    M = t.M
    same = win.review is not None and win.review.M is M
    if t.result == "ok":
        try:
            M.pending = _blob(M) != t.blob               # saved, unless it changed while it was written
            if same:
                saved(win)
            if same and not M.pending:
                win.safety.saved(M.path)                 # clears the recovery copy; a dated copy now and then
            elif same:
                win.safety.loaded(M.path)                # changed since: the newer recovery copy stays for the next save
            try:
                __import__("matrixhistory").keep(M.path)
            except Exception:
                diag.swallowed()
            if same:
                win.fill_search()
                if win.statusBar().currentMessage() == SAVING:
                    win.statusBar().clearMessage()
        except Exception:
            diag.swallowed()
    else:
        M.pending = True
        if same:
            refused(win, t.error)
    if same:
        if M.pending and t.result == "ok":
            win.save_timer.start()
        win.title()
