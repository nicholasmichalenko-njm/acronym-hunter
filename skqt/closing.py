"""4.354.1 (error E20): the window closes and the program ends with it. Every background job was asked to stop and waited
for, but a job that reads looks at Stop only between files, so one big document kept the program on with no window for
minutes, and its answer then opened the Add Documents window by itself.

Jobs are of two kinds. One that only reads (Reads; JobWorker(fn, reads=True)) is cut off where it is: what it found is
thrown away anyway, and every file it makes on the way is written beside its name first, then put in place. One that
writes is asked to stop and waited for, as before (3.14.3), so nothing is cut off halfway through a file.

While one reads, the window gets its turn quickly (_quick), and a Yes to the question about closing ends the reading
before anything else is saved.

finish(win) ends them; done(win) says the window has closed, for an answer that arrives after. Rules only (No AI);
nothing leaves the PC."""
import ctypes
import gc
import os
import sys
import threading

from PySide6.QtCore import QThread, QTimer

import diag


class Cut(BaseException):
    """Ends a reading job. BaseException, so a reader's own error handling (except Exception) lets it through."""


TURN = 0.001                                               # seconds the window waits for its turn while something reads
_quick_on, _quick_lock, _quick_was = [], threading.Lock(), []


def _timer(on):
    """Windows wakes a waiting thread on its own clock's tick, 16 ms apart, unless a program asks for 1 ms."""
    if os.name == "nt":
        getattr(ctypes.windll.winmm, "timeBeginPeriod" if on else "timeEndPeriod")(1)


def _quick(who, on):
    """While anything reads, Python hands the turn to the window within TURN. Each call the window makes into Qt gives
    the turn away and waits for it again, and a question on the screen takes hundreds of them: at Windows' own 16 ms
    each, 25,000 rows being read kept the question about closing away for 7 to 20 s on the build PC. No gc.freeze() here:
    finish() finds the running jobs among the objects Python lists, and a frozen one is not listed."""
    with _quick_lock:
        if on:
            _quick_on.append(who)
            if len(_quick_on) == 1:
                _quick_was[:] = [sys.getswitchinterval()]
                sys.setswitchinterval(min(TURN, _quick_was[0]))
                _timer(True)
        elif who in _quick_on:
            _quick_on.remove(who)
            if not _quick_on:
                sys.setswitchinterval(_quick_was[0])
                _timer(False)


def reads_now():
    """Whether something reads in the background."""
    return bool(_quick_on)


class Reads:
    """For a QThread that only reads: run its work inside reading(self.fn). cut() from the window's thread ends it at the
    next step of its Python code; a call into a reader's own library (a page, a picture) ends first."""
    _at = None                                            # the thread's number while the work runs

    def reading(self, fn):
        """(True, what fn returned), or (False, None) when it was cut off. What fn raises is raised."""
        self._gate = threading.Lock()
        quick = getattr(self, "reads", True)               # a JobWorker that writes runs as it always did
        if quick:
            _quick(self, True)
        try:
            self._at = threading.get_ident()
            try:
                return True, fn()
            finally:
                with self._gate:                          # from here on nothing can be cut
                    self._at = None
        except Cut:
            self._at = None
            return False, None
        finally:
            if quick:
                _quick(self, False)

    def cut(self):
        gate = getattr(self, "_gate", None)
        if gate is None or not gate.acquire(timeout=1):
            return False
        try:
            return self._at is not None and ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_ulong(self._at), ctypes.py_object(Cut)) == 1
        finally:
            gate.release()


def done(win):
    """True once the window has closed: an answer that arrives now opens nothing and changes nothing."""
    return bool(getattr(win, "closed_for_good", False))


def may_stop_adding(win, ask=None):
    """Before the window closes while files the person picked are read to be added. True to go on. ask: tests."""
    page = getattr(win, "library_page", None)
    w = getattr(page, "worker", None)
    if w is None or not getattr(w, "reads", False) or not w.isRunning() or getattr(page, "_land_auto", False):
        return True                                       # nothing is read, or the watch found it: it finds it again
    if ask is None:
        ask = (lambda: True) if os.environ.get("AH_TEST") else (lambda: _ask_adding(win))
    win.close_held = held = []                            # a reading that ends now waits, so no window opens over the question
    yes = False
    try:
        yes = bool(ask())
    finally:
        win.close_held = None
        if yes:                                           # ended now, before the close saves anything: a reading still
            w.stop_asked = True                           # going would slow that, or end under a question about it
            w.cut()
            page.drop_read()
        else:
            for go_on in held:
                QTimer.singleShot(0, go_on)
    return yes


def _ask_adding(win):
    from PySide6.QtWidgets import QMessageBox
    return QMessageBox.question(win, "Documents are being read", "The documents you picked are still being read.\n\nClose "
                                "Stationkeeper anyway? They are not added; add them again next time.",
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes


def hold(win, go_on):
    """True when the question about closing is on the screen: go_on() runs once it is answered."""
    held = getattr(win, "close_held", None)
    if held is None:
        return False
    held.append(go_on)
    return True


def finish(win, wait_ms=600000):
    """Every background job ends before the program does. Returns how many were running."""
    import app_gui as A
    import supportfile as SF
    win.closed_for_good = True
    SF.ended(A.SANDBOX_DIR)                               # the person closed it: on record before any wait, so a start in the
    running = []                                          # meantime is not taken for one after a fault
    gc.unfreeze()                                         # offthread.run sets objects aside: a job among them would be missed
    for o in gc.get_objects():
        try:
            if isinstance(o, QThread) and o.isRunning():
                running.append(o)
        except Exception:  # noqa: BLE001
            pass
    if not running:
        return 0
    win.hide()
    A.CANCEL.set()                                        # a scan or a check of volumes stops at its next page
    for t in running:
        if hasattr(t, "stop_asked"):
            t.stop_asked = True
        t.requestInterruption()
        if isinstance(t, Reads):
            t.cut()
    for t in running:
        t.wait(wait_ms)
    A.CANCEL.clear()
    diag.activity("background_jobs_finished_at_close", n=len(running))
    return len(running)
