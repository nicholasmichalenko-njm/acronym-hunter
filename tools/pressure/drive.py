"""The pressure test's hands and eyes: Stationkeeper's own window, started the way a person starts it, worked only by
what is visible on it. A click is a mouse click on a visible part found by its words, a file goes in by the file window
or a drop, text is typed key by key. Nothing here calls a page's functions: a step that cannot be done from the screen
fails, and that is a finding.

The app runs on its own thread with its real event loop (so a pop-up, a menu or a freeze behaves as it does for a
person); the script runs beside it on a worker thread and asks for one action at a time through Ui.

Used by run.py (scripted scenarios), monkey.py (random use) and hands.py (one command at a time, for a review that
decides each step from the picture). Development only: nothing here ships (the build takes named modules, never tools/).

    SK_DATA_DIR must name a folder made for the test, with the file pressure-test.txt in it, or nothing starts."""
import faulthandler
import gc
import os
import re
import sys
import threading
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
MARK = "pressure-test.txt"
FREEZE_S = 5.0                 # the app's own measure of a window that stopped answering (diagwatch.py)
FORBIDDEN = ("stationkeeper real data",)


class StepFailed(Exception):
    """The step could not be done from what is on the screen."""


class Stopped(Exception):
    """The run was ended on purpose (stop or kill)."""


def guard(folder):
    """The data folder, or SystemExit: only a folder made for the test, never a person's own."""
    folder = os.path.abspath(folder or "")
    low = folder.lower()
    if not folder or any(x in low for x in FORBIDDEN) or not os.path.isfile(os.path.join(folder, MARK)):
        raise SystemExit("PRESSURE_TEST_REFUSED: the data folder is not one made for the test")
    return folder


def make_data(folder):
    """The scenario's data folder. A folder that already holds something is taken only when this script marked it."""
    os.makedirs(folder, exist_ok=True)
    if os.listdir(folder) and not os.path.isfile(os.path.join(folder, MARK)):
        raise SystemExit("PRESSURE_TEST_REFUSED: the data folder is not one made for the test")
    with open(os.path.join(folder, MARK), "w", encoding="utf-8") as f:
        f.write("Made for the pressure test. Fictional files only.\n")
    return folder


def plain(s):
    """Words as they are compared: no shortcut mark, no key after a tab, one space, small letters."""
    s = re.sub(r"<[^>]+>", " ", str(s or "").split("\t")[0]).replace("&&", "\0").replace("&", "").replace("\0", "&")
    return re.sub(r"\s+", " ", s).strip().rstrip(".\u2026").strip().lower()


class Ui:
    """One running app. Every method may be called from the script's thread only."""

    def __init__(self, out, shots=True):
        self.out, self.shots_on = out, shots
        os.makedirs(out, exist_ok=True)
        self.log, self.errors, self.freezes, self.opened = [], [], [], []
        self.n, self.standins, self._held = 0, [], []
        self._typed = None                           # the field last typed in
        self.app = self.poster = None
        self._beat = time.time()
        self.closed = threading.Event()

    # ------------------------------------------------------------------ on the window's thread
    def attach(self, app):
        from PySide6.QtCore import Qt, QTimer, QUrl
        from PySide6.QtGui import QDesktopServices
        from poster import Poster
        self.app = app
        self.poster = Poster()
        self.poster.go.connect(self.poster.run, Qt.QueuedConnection)
        self.timer = QTimer()
        self.timer.setInterval(100)
        self.timer.timeout.connect(self._tick)
        self.timer.start()
        app.aboutToQuit.connect(self.closed.set)

        def opened(url):                         # the PC would open Word or a folder: note it, open nothing
            self.opened.append(url.toString() if isinstance(url, QUrl) else str(url))
            return True
        QDesktopServices.openUrl = staticmethod(opened)
        import wordedit
        wordedit.open_in_word = lambda path, opener=None: opened(path)
        hook = sys.excepthook

        def caught(t, e, tb):
            self.error("window", "".join(traceback.format_exception(t, e, tb)))
            hook(t, e, tb)
        sys.excepthook = caught
        threading.excepthook = lambda a: self.error("background", "".join(
            traceback.format_exception(a.exc_type, a.exc_value, a.exc_traceback)))

    def error(self, where, text):
        self.errors.append({"step": self.n, "where": where, "text": text})

    def _tick(self):
        now = time.time()
        gap = now - self._beat
        if gap > FREEZE_S:
            self.freezes.append({"step": self.n, "seconds": round(gap, 1)})
        self._beat = now
        self._own_garbage()

    # ------------------------------------------------------------------ between the threads
    def _own_garbage(self):
        """Window objects must be let go on the window's thread. Python's collector runs on whichever thread fills it, and
        the script's thread is one the app does not have, so while a script runs the collector runs here only. The app
        does the same for its own threads (bgwork.py)."""
        n = gc.get_count()
        if n[0] > 2000:
            gc.collect(2 if n[2] > 10 else 1 if n[1] > 10 else 0)
        now = time.time()
        self._held = [x for x in self._held if now - x[0] < 30]

    def _keep(self, v):
        """What is handed to the script's thread stays held here a while, so that thread is never the last to let it go."""
        if v is not None and not isinstance(v, (bool, int, str)):
            self._held.append((time.time(), v))
        return v

    def ask(self, fn, wait=600):
        """fn() run on the window's thread; its answer. A window that never answers is a failed step."""
        box, done = {}, threading.Event()

        def run():
            try:
                box["v"] = self._keep(fn())
            except BaseException as e:           # noqa: BLE001  handed to the script's thread
                box["e"] = e
            done.set()
        self.poster.go.emit(run)
        end = time.time() + wait
        while not done.wait(0.2):
            if self.closed.is_set():
                raise Stopped("Stationkeeper has closed")
            if time.time() > end:
                raise StepFailed("the window did not answer for %d seconds" % wait)
        if "e" in box:
            raise box["e"]
        return box.get("v")

    def tell(self, fn):
        """fn() run on the window's thread without waiting: a click may open a pop-up that holds it."""
        self.poster.go.emit(fn)

    def settle(self, quiet=0.25, wait=120):
        """Until the window has answered promptly for a moment (work on its thread is over)."""
        end, good = time.time() + wait, 0
        while time.time() < end:
            t = time.time()
            self.ask(lambda: None, wait)
            good = good + 1 if time.time() - t < 0.05 else 0
            if good >= 3:
                return
            time.sleep(quiet / 3)

    # ------------------------------------------------------------------ what is on the screen
    def _top(self):
        from PySide6.QtWidgets import QWidget
        a = self.app
        w = a.activePopupWidget() or a.activeModalWidget() or a.activeWindow()
        if w is None or not w.isVisible():
            tops = [t for t in a.topLevelWidgets() if t.isVisible() and isinstance(t, QWidget)]
            w = max(tops, key=lambda t: t.width() * t.height(), default=None)
        return w

    def _tops(self):
        """Where a person can click now: the open menu or pop-up alone, else every window of the app."""
        a = self.app
        if a.activePopupWidget():
            return [a.activePopupWidget()]
        if a.activeModalWidget():
            return [a.activeModalWidget()]
        return [t for t in a.topLevelWidgets() if t.isVisible() and not t.testAttribute(_qt().WA_TransparentForMouseEvents)]

    def _seen(self, w):
        return w.isVisible() and w.width() > 1 and w.height() > 1 and not w.visibleRegion().isEmpty()

    def _parts(self, top):
        """(words, kind, widget, point in the widget, enabled) for each thing with words in this window."""
        from PySide6.QtCore import QPoint, QRect
        from PySide6.QtWidgets import (QAbstractButton, QAbstractItemView, QComboBox, QGroupBox, QHeaderView, QLabel,
                                       QLineEdit, QMenu, QPlainTextEdit, QStatusBar, QTabBar, QTextEdit, QWidget)
        out = []
        for w in [top] + top.findChildren(QWidget):
            if not self._seen(w):
                continue
            r = w.visibleRegion().boundingRect()
            mid = r.center()
            if isinstance(w, QMenu):
                for a in w.actions():
                    if a.isSeparator() or not a.isVisible():
                        continue
                    out.append((a.text(), "menu", w, w.actionGeometry(a).center(), a.isEnabled()))
            elif isinstance(w, QAbstractButton):
                words = w.text() or w.accessibleName() or w.toolTip().split("\n")[0]
                p = QPoint(min(r.left() + 10, r.right()), mid.y()) if w.isCheckable() and w.metaObject().className() in ("QCheckBox", "QRadioButton") else mid
                out.append((words, "button", w, p, w.isEnabled()))
            elif isinstance(w, QTabBar):
                for i in range(w.count()):
                    if w.isTabVisible(i) and r.intersects(w.tabRect(i)):
                        out.append((w.tabText(i), "tab", w, w.tabRect(i).center(), w.isTabEnabled(i)))
            elif isinstance(w, QComboBox):
                out.append((w.currentText() or w.placeholderText(), "chooser", w, mid, w.isEnabled()))
            elif isinstance(w, QHeaderView):
                continue
            elif isinstance(w, QAbstractItemView):
                self._cells(w, out, QRect)
            elif isinstance(w, (QLineEdit, QTextEdit, QPlainTextEdit)):
                if isinstance(w.parentWidget(), QComboBox):
                    continue
                words = w.placeholderText() if hasattr(w, "placeholderText") else ""
                val = w.text() if isinstance(w, QLineEdit) else w.toPlainText()[:4000]
                out.append((words or w.accessibleName() or val, "field", w, mid, w.isEnabled()))
                if val:
                    out.append((val, "text", w, mid, w.isEnabled()))
            elif isinstance(w, QLabel) and w.text():
                out.append((w.text(), "label", w, mid, w.isEnabled()))
            elif isinstance(w, QStatusBar) and w.currentMessage():
                out.append((w.currentMessage(), "status", w, mid, True))
            elif isinstance(w, QGroupBox) and w.title():
                out.append((w.title(), "label", w, mid, w.isEnabled()))
        return out

    @staticmethod
    def _cells(view, out, QRect):
        m, port = view.model(), view.viewport()
        if m is None:
            return
        area, seen, y = port.rect(), set(), 2
        xs = range(4, max(5, area.width()), 24)
        while y < area.height() and len(seen) < 3000:
            tall = 0
            for x in xs:
                ix = view.indexAt(_pt(x, y))
                if not ix.isValid():
                    continue
                key = (ix.row(), ix.column(), ix.internalId())
                rect = view.visualRect(ix).intersected(area)
                tall = max(tall, rect.bottom() - y + 2)
                if key in seen:
                    continue
                seen.add(key)
                words = ix.data() or ix.data(_qt().AccessibleTextRole)      # a row drawn by hand says what it holds to a screen reader
                if words not in (None, ""):
                    out.append((str(words), "row", port, rect.center(), bool(m.flags(ix) & _qt().ItemIsEnabled)))
            y += max(6, tall)

    def _find(self, words, kind=None, nth=0, near=None, part=False, off=False):
        want = plain(words)
        hits = []
        for top in self._tops():
            for t, k, w, p, on in self._parts(top):
                if kind and k != kind or not (on or off):
                    continue
                have = plain(t)
                if have == want or part and want in have:
                    hits.append((0 if have == want else 1, {"menu": 0, "button": 1, "tab": 2, "row": 3, "chooser": 4,
                                                            "field": 5, "text": 7, "label": 6, "status": 8}[k], k, w, p, t))
        hits.sort(key=lambda h: h[:2])
        if near and hits:
            n = self._find(near, part=True, off=True)
            if n is None:
                return None                      # never the first of its name instead: that would press the wrong one
            a = n[1].mapToGlobal(n[2])
            hits.sort(key=lambda h: (h[0], _apart(h[3].mapToGlobal(h[4]), a)))
        return hits[nth][2:5] if len(hits) > nth else None

    def screen(self):
        """Everything that can be read on the screen now, as [(kind, words, enabled)]."""
        return self.ask(lambda: [(k, t, on) for top in self._tops() for t, k, _w, _p, on in self._parts(top) if plain(t)])

    def has(self, words, part=True, kind=None):
        want = plain(words)
        return any((want in plain(t) if part else want == plain(t)) for k, t, _on in self.screen() if not kind or k == kind)

    # ------------------------------------------------------------------ the steps
    def _step(self, what, target, fn, count=True):
        self.n += 1
        t0, errs, frz = time.time(), len(self.errors), len(self.freezes)
        row = {"n": self.n, "do": what, "on": target, "counts": count}
        try:
            self._beat = time.time()
            fn()
            self.settle()
            row["ok"] = True
        except StepFailed as e:
            row["ok"], row["why"] = False, str(e)
            raise
        finally:
            row["seconds"] = round(time.time() - t0, 2)
            row["errors"], row["freezes"] = len(self.errors) - errs, len(self.freezes) - frz
            self.log.append(row)
            if self.shots_on and not self.closed.is_set():
                row["picture"] = self.picture()
            self.save()                          # after every step: a crash still leaves what led to it

    def picture(self, name=None):
        """The main window and any pop-up over it, as one PNG."""
        name = (name or "%03d" % self.n) + ".png"

        def grab():
            from PySide6.QtCore import QPoint
            from PySide6.QtGui import QPainter
            tops = [t for t in self.app.topLevelWidgets() if t.isVisible() and t.width() > 20 and t.height() > 20]
            if not tops:
                return None
            base = max(tops, key=lambda t: t.width() * t.height())
            pm = base.grab()
            q = QPainter(pm)
            for t in tops:
                if t is not base:
                    q.drawPixmap(t.mapToGlobal(QPoint(0, 0)) - base.mapToGlobal(QPoint(0, 0)), t.grab())
            q.end()
            pm.save(os.path.join(self.out, name))
            return name
        try:
            return self.ask(grab, 60)
        except (StepFailed, Stopped):
            return None

    def wait_for(self, words, seconds=60, part=True, kind=None, gone=False):
        end = time.time() + seconds
        while time.time() < end:
            if self.has(words, part, kind) != gone:
                return True
            time.sleep(0.2)
        raise StepFailed("%s after %d seconds: %s" % ("still shown" if gone else "not shown", seconds, words))

    def click(self, words, kind=None, nth=0, near=None, part=False, right=False, double=False, seconds=5, count=True, keys=(), box=False):
        """box: press the small box at the left of a row, not its words."""
        def go():
            end, hit = time.time() + seconds, None
            while hit is None:
                hit = self.ask(lambda: self._find(words, kind, nth, near, part))
                if hit is None and time.time() > end:
                    off = self.ask(lambda: self._find(words, kind, nth, near, part, off=True))
                    raise StepFailed(("it is there but turned off: " if off else "nothing on the screen says: ") + str(words)
                                     + (" (near %s)" % near if near else ""))
                if hit is None:
                    time.sleep(0.15)
            at = hit[2]
            if box:
                from PySide6.QtCore import QPoint
                at = QPoint(11, at.y())
            self._press(hit[1], at, right, double, keys)
        self._step("right-click" if right else "double-click" if double else "click", str(words), go, count)

    def _press(self, w, p, right=False, double=False, keys=()):
        from PySide6.QtCore import Qt
        b = Qt.RightButton if right else Qt.LeftButton
        mod = Qt.NoModifier
        for k in keys:
            mod |= {"ctrl": Qt.ControlModifier, "shift": Qt.ShiftModifier}[k]

        def run():
            # posted, not sent: Qt then opens a button's own menu from its loop, with Python free to go on beside it
            from PySide6.QtCore import QEvent, QPointF
            from PySide6.QtGui import QContextMenuEvent, QMouseEvent
            at, up = QPointF(p), QPointF(w.mapToGlobal(p))
            if self.app.activeWindow() is None:      # off screen nothing gives the focus back when a file window closes; a click does on a PC
                w.window().activateWindow()

            def put(kind, button, held):
                self.app.postEvent(w, QMouseEvent(kind, at, up, button, held, mod))
            put(QEvent.MouseMove, Qt.NoButton, Qt.NoButton)
            for k in (QEvent.MouseButtonPress, QEvent.MouseButtonDblClick)[:2 if double else 1]:
                put(k, b, b)
                put(QEvent.MouseButtonRelease, b, Qt.NoButton)
            if right:
                self.app.postEvent(w, QContextMenuEvent(QContextMenuEvent.Mouse, p, w.mapToGlobal(p)))
        self.tell(run)
        time.sleep(0.05)

    def click_at(self, x, y, right=False, double=False):
        """A click at a place on the picture of the main window (a page's text, a box drawn on it)."""
        def go():
            def under():
                from PySide6.QtCore import QPoint
                tops = self._tops()
                all_tops = [t for t in self.app.topLevelWidgets() if t.isVisible()]
                base = max(all_tops, key=lambda t: t.width() * t.height())
                g = base.mapToGlobal(QPoint(x, y))
                for top in sorted(tops, key=lambda t: t.width() * t.height()):
                    q = top.mapFromGlobal(g)
                    if top.rect().contains(q):
                        c = top.childAt(q) or top
                        return c, c.mapFromGlobal(g)
                return None
            hit = self.ask(under)
            if hit is None:
                raise StepFailed("nothing to click at %d, %d" % (x, y))
            self._press(hit[0], hit[1], right, double)
        self._step("click at", "%d, %d" % (x, y), go)

    def drag(self, x1, y1, x2, y2):
        def go():
            def run():
                from PySide6.QtCore import QPoint, Qt
                from PySide6.QtTest import QTest
                base = max((t for t in self.app.topLevelWidgets() if t.isVisible()), key=lambda t: t.width() * t.height())
                a, b = base.mapToGlobal(QPoint(x1, y1)), base.mapToGlobal(QPoint(x2, y2))
                w = base.childAt(QPoint(x1, y1)) or base
                QTest.mousePress(w, Qt.LeftButton, Qt.NoModifier, w.mapFromGlobal(a))
                for i in range(1, 11):
                    QTest.mouseMove(w, w.mapFromGlobal(a + (b - a) * (i / 10)), 5)
                QTest.mouseRelease(w, Qt.LeftButton, Qt.NoModifier, w.mapFromGlobal(b))
            self.tell(run)
            time.sleep(0.1)
        self._step("drag", "%d, %d to %d, %d" % (x1, y1, x2, y2), go)

    def choose(self, chooser, item, near=None, part=False):
        """Pick `item` from the chooser that now shows `chooser` (its words) or sits nearest `near`."""
        def go():
            hit = self.ask(lambda: self._combo(chooser, near))
            if hit is None:
                raise StepFailed("no chooser shows: %s" % (chooser or near))

            def at():
                names, want = [plain(hit.itemText(i)) for i in range(hit.count())], plain(item)
                tests = [lambda t: t == want]
                if part:                                   # whole words first: "Volume I" is not "Volume II"
                    tests += [lambda t: re.search(re.escape(want) + r"(?!\w)", t), lambda t: want in t]
                return next((i for test in tests for i, t in enumerate(names) if test(t)), -1)
            i = self.ask(at)
            if i < 0:
                raise StepFailed("the chooser has no: %s. It has: %s" % (item, "; ".join(self.ask(
                    lambda: [hit.itemText(j) for j in range(min(30, hit.count()))]))))

            def pick():
                hit.showPopup()
                v = hit.view()
                v.scrollTo(v.model().index(i, hit.modelColumn()))
                self.app.processEvents()
                from PySide6.QtCore import Qt
                from PySide6.QtTest import QTest
                r = v.visualRect(v.model().index(i, hit.modelColumn()))
                QTest.mouseMove(v.viewport(), r.center())
                QTest.mouseClick(v.viewport(), Qt.LeftButton, Qt.NoModifier, r.center())
                if hit.currentIndex() != i and v.isVisible():
                    QTest.keyClick(v, Qt.Key_Return)
            self.tell(pick)
            time.sleep(0.6)                      # the list ignores a click right after it opens, as on Windows
            if self.ask(lambda: hit.view().isVisible()):
                def again():
                    from PySide6.QtCore import Qt
                    from PySide6.QtTest import QTest
                    v = hit.view()
                    QTest.mouseClick(v.viewport(), Qt.LeftButton, Qt.NoModifier,
                                     v.visualRect(v.model().index(i, hit.modelColumn())).center())
                self.tell(again)
        self._step("choose", "%s: %s" % (chooser or near, item), go)

    def _combo(self, words, near):
        from PySide6.QtWidgets import QComboBox
        c = [(t, w, p) for top in self._tops() for t, k, w, p, on in self._parts(top) if k == "chooser" and on and isinstance(w, QComboBox)]
        if words:
            c = [x for x in c if plain(x[0]) == plain(words)]
        if near and c:
            n = self._find(near, part=True, off=True)
            if n is None:
                return None
            a = n[1].mapToGlobal(n[2])
            c.sort(key=lambda x: _apart(x[1].mapToGlobal(x[2]), a))
        return c[0][1] if c else None

    def type(self, text, field=None, near=None, enter=False, clear=True):
        """Type into the field with these placeholder words, the one nearest `near`, or where the cursor is."""
        def go():
            def run():
                from PySide6.QtCore import QEvent, Qt
                from PySide6.QtGui import QKeyEvent
                from PySide6.QtTest import QTest
                w = self.app.focusWidget()
                if field or near:
                    fields = [(t, w1, p) for top in self._tops() for t, k, w1, p, on in self._parts(top) if k == "field" and on]
                    if field:
                        fields = [f for f in fields if plain(field) in plain(f[0])]
                    if near and fields:
                        n = self._find(near, kind="label", part=True, off=True) or self._find(near, part=True, off=True)
                        if n is None:
                            return "nothing on the screen says: %s" % near
                        a = n[1].mapToGlobal(n[2])
                        fields.sort(key=lambda f: _apart(f[1].mapToGlobal(f[2]), a))
                    if not fields:
                        return "no field: %s" % (field or near)
                    w = fields[0][1]
                    QTest.mouseClick(w.viewport() if hasattr(w, "viewport") else w, Qt.LeftButton)
                if w is None:
                    return "the cursor is nowhere"
                self._typed = w
                if clear:
                    QTest.keyClick(w, Qt.Key_A, Qt.ControlModifier)
                    QTest.keyClick(w, Qt.Key_Delete)
                for c in text:                   # QTest stops the whole program on anything but plain letters
                    if c.isascii() and c.isprintable():
                        QTest.keyClick(w, c)
                    else:
                        for kind in (QEvent.KeyPress, QEvent.KeyRelease):
                            self.app.sendEvent(w, QKeyEvent(kind, Qt.Key_Return if c == "\n" else 0, Qt.NoModifier, c))
                return ""
            why = self.ask(run)
            if why:
                raise StepFailed(why)
            if enter:
                self._key("Return")
        secret = "password" in plain("%s %s" % (field or "", near or "")) or self.ask(self._hidden)
        self._step("type", "%s = %s" % (field or near or "here", "(hidden)" if secret else text[:80]), go)

    def _hidden(self):
        """Whether what is typed into the field with the cursor shows as dots: its words are not written down."""
        from PySide6.QtWidgets import QLineEdit
        w = self.app.focusWidget()
        return isinstance(w, QLineEdit) and w.echoMode() != QLineEdit.Normal

    def _key(self, name):
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        bits = name.split("+")
        mod = Qt.NoModifier
        for b in bits[:-1]:
            mod |= {"Ctrl": Qt.ControlModifier, "Shift": Qt.ShiftModifier, "Alt": Qt.AltModifier}[b]
        k = getattr(Qt, "Key_" + bits[-1])

        def run():
            w = self.app.focusWidget()
            if w is None or not w.isVisible():       # off screen, a chooser's closed list can still hold the focus
                w = self._typed if self._typed_on() else self._top()
            QTest.keyClick(w, k, mod)
        self.tell(run)
        time.sleep(0.05)

    def _typed_on(self):
        """The field last typed in is still on the screen."""
        import shiboken6
        return self._typed is not None and shiboken6.isValid(self._typed) and self._typed.isVisible()

    def key(self, name):
        self._step("press", name, lambda: self._key(name))

    def pick_files(self, *paths):
        """Answer the open file window: a person types or picks the names and presses Open or Save."""
        def go():
            end = time.time() + 10
            while True:
                dlg = self.ask(self._file_window)
                if dlg is not None or time.time() > end:
                    break
                time.sleep(0.1)
            if dlg is None:
                raise StepFailed("no file window is open")
            names = paths[0] if len(paths) == 1 else " ".join('"%s"' % p for p in paths)

            def fill():
                from PySide6.QtWidgets import QLineEdit
                e = dlg.findChild(QLineEdit, "fileNameEdit")
                e.setFocus()
                e.setText(names)
            self.ask(fill)
            self.tell(dlg.accept)
            time.sleep(0.1)
        self._step("file window", "; ".join(os.path.basename(p) or p for p in paths), go)

    def _file_window(self):
        from PySide6.QtWidgets import QFileDialog
        return next((t for t in self.app.topLevelWidgets() if isinstance(t, QFileDialog) and t.isVisible()), None)

    def drop(self, paths, on=None):
        """Drop files from Windows on the part that says `on`, or on the middle of the window."""
        def go():
            def run():
                from PySide6.QtCore import QEvent, QMimeData, QPoint, QPointF, Qt, QUrl
                from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent, QDropEvent
                hit = self._find(on, part=True, off=True) if on else None
                top = self._tops()[0]
                w = hit[1] if hit else (top.childAt(top.rect().center()) or top)
                g = w.mapToGlobal(hit[2] if hit else w.rect().center())
                mime = QMimeData()
                mime.setUrls([QUrl.fromLocalFile(p) for p in paths])
                while w is not None:
                    p = w.mapFromGlobal(g)
                    if w.acceptDrops():
                        ev = QDragEnterEvent(p, Qt.CopyAction, mime, Qt.LeftButton, Qt.NoModifier)
                        self.app.sendEvent(w, ev)
                        if ev.isAccepted():
                            self.app.sendEvent(w, QDragMoveEvent(p, Qt.CopyAction, mime, Qt.LeftButton, Qt.NoModifier))
                            self.tell(lambda: self.app.sendEvent(w, QDropEvent(QPointF(p), Qt.CopyAction, mime, Qt.LeftButton, Qt.NoModifier, QEvent.Drop)))
                            return ""
                    w = w.parentWidget()
                return "nothing here takes a dropped file"
            why = self.ask(run)
            if why:
                raise StepFailed(why)
            time.sleep(0.2)
        self._step("drop", "; ".join(os.path.basename(p) for p in paths), go)

    def wheel(self, turns, on=None):
        def go():
            def run():
                from PySide6.QtCore import QPoint, QPointF, Qt
                from PySide6.QtGui import QWheelEvent
                hit = self._find(on, part=True, off=True) if on else None
                top = self._tops()[0]
                w = hit[1] if hit else (top.childAt(top.rect().center()) or top)
                p = hit[2] if hit else w.rect().center()
                for _ in range(abs(turns)):
                    at, to = w.mapToGlobal(p), w
                    while to is not None:            # as with a real wheel: what does not scroll hands it to what holds it
                        ev = QWheelEvent(QPointF(to.mapFromGlobal(at)), QPointF(at), QPoint(), QPoint(0, -120 if turns > 0 else 120),
                                         Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False)
                        ev.ignore()
                        if self.app.sendEvent(to, ev) and ev.isAccepted() or to.isWindow():
                            break
                        to = to.parentWidget()
            self.ask(run)
        self._step("scroll", str(turns), go)

    def close_window(self, wait=60):
        """Close Stationkeeper with the X, as a person does. False: it asked something first (answer it, then again)."""
        self.n += 1
        self.log.append({"n": self.n, "do": "close", "on": "Stationkeeper", "counts": True, "ok": False})
        row = self.log[-1]
        self.tell(lambda: max((t for t in self.app.topLevelWidgets() if t.isVisible()),
                              key=lambda t: t.width() * t.height()).close())
        end = time.time() + wait
        while time.time() < end:
            if self.closed.wait(0.3):
                row["ok"] = True
                return True
            try:
                if self.ask(lambda: self.app.activeModalWidget() is not None):
                    row["why"] = "it asked something first"
                    return False
            except Stopped:
                row["ok"] = True
                return True
        raise StepFailed("Stationkeeper did not close in %d seconds" % wait)

    def kill(self):
        """End the app at once, as Task Manager or a power cut does. Nothing after this line runs."""
        self.save({"killed": True})
        sys.stdout.flush()
        os.kill(os.getpid(), 9)

    def save(self, more=None):
        import json
        d = {"steps": self.log, "errors": self.errors, "freezes": self.freezes, "opened": self.opened, "standins": self.standins}
        d.update(more or {})
        with open(os.path.join(self.out, "session.json"), "w", encoding="utf-8") as f:
            json.dump(d, f, indent=1)


def _qt():
    from PySide6.QtCore import Qt
    return Qt


def _apart(p, q):
    """How far two places are to a reader: what sits on the same line is near, however wide the line."""
    return abs(p.y() - q.y()) * 4 + abs(p.x() - q.x())


def _pt(x, y):
    from PySide6.QtCore import QPoint
    return QPoint(x, y)


def start(script, out, shots=True, size=(1500, 950)):
    """Start Stationkeeper as skqt_main does and run script(ui) beside it. Returns the Ui when the app has closed.

    The one thing changed is where main() hands over to Qt: the script's thread starts there, and the app's own loop
    runs until the script closes the window or ends."""
    guard(os.environ.get("SK_DATA_DIR"))
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.chdir(ROOT)
    sys.path.insert(0, ROOT)
    if HERE not in sys.path:
        sys.path.append(HERE)
    import standins
    standins.before(os.path.dirname(os.path.abspath(out)))
    import skqt_main
    standins.after()
    from PySide6.QtWidgets import QApplication
    ui, box = Ui(out, shots), {}
    gc.collect()
    gc.disable()
    gc.enable = lambda: None                     # see Ui._own_garbage
    ui.standins = standins.USED
    loop = QApplication.exec

    def exec_(*_a):
        app = QApplication.instance()
        ui.attach(app)
        faulthandler.enable()                    # a hard crash writes where it was to the session's log
        win = max((t for t in app.topLevelWidgets() if t.isVisible()), key=lambda t: t.width() * t.height(), default=None)
        if win is not None and size:
            win.resize(*size)

        def run():
            try:
                ui.settle()
                box["v"] = script(ui)
            except StepFailed as e:
                box["failed"] = str(e)
            except Stopped:
                box["closed"] = True
            except Exception:                    # noqa: BLE001  the script's own fault, told apart from the app's
                box["script_error"] = traceback.format_exc()
            ui.save({k: v for k, v in box.items() if k != "v"} | {"result": box.get("v")})
            if not ui.closed.is_set():
                ui.tell(app.quit)
                if not ui.closed.wait(10):       # a pop-up still open holds the app: its session is written, so end it
                    os._exit(0)
        th = threading.Thread(target=run, daemon=True)
        th.start()
        code = loop()
        ui.closed.set()
        th.join(15)                              # the script writes its last lines
        return code
    QApplication.exec = staticmethod(exec_)
    code = skqt_main.main(["Stationkeeper"])
    ui.save({k: v for k, v in box.items() if k != "v"} | {"result": box.get("v"), "exit": code})
    return ui
