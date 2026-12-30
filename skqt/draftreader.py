"""A draft filed on Documents is offered, and read in the background when he says so (4.176.0, step DC1 of the
Acronyms drafts design, read it at once; 4.234.0, step NR1 of the Documents hub, his card N4 of 2026-12-18 20:10 MT:
"Offer it, one click": nothing is read until he presses Check it).

One step behind every way a draft lands on Documents: File as the next draft, File all, Add documents with the type
Draft, a new version added to a draft, a file dropped on a folder that gives the type Draft, a document given the type
Draft, and a draft carried in from the Acronym Finder. Each ends with Documents shown again, which calls notice():
the drafts whose newest version was not read (draftread.waiting) are offered on the line ("Draft 4 of Technical Volume
is new.", with Check it); once pressed (ask) they are read one after another on a worker thread, as
Read again reads them (text and figures), and each reading is kept on the window's thread exactly as Read again keeps
it (DraftAcrPage.took). The app stays usable; no window opens and the page he is on does not change (call 5).

A line under the Acronyms tab row says "Reading Draft 3 of Technical Volume..." and then how it stands against the
effort's list, with Open Lists (4.230.0, DL1: the Changes tab is gone); a short message says the same. A read that fails says so with Read it again; the file stays filed. An effort
that closes while its draft is read keeps nothing of that reading (the reading is kept in one step, on the window's
thread, only when the effort is still the one it was read for), and the draft is read when the effort is next open. A
newer draft of the same document filed meanwhile is the one kept.

install(host) -> the window's Reader (the app starts it, skqt_main; a window without one reads nothing by itself)
of(host) -> its Reader or None; notice(host, now=False) -> how many drafts wait (now: looked at once, not on a timer;
nothing is read); ask(host) -> how many are being read (Check it)
line_of(host) / show_line(host, on): the line under the tab row, on the four Acronyms tabs
Plain Qt; rules only (No AI); nothing leaves the PC."""
import gc

from PySide6.QtCore import QObject, QThread, QTimer, Slot
from PySide6.QtWidgets import QFrame, QHBoxLayout

import diag
import draftread as DR
from . import design as D
from . import progress as PR

OPEN, AGAIN, CHECK = "Open Lists", "Read it again", "Check it"
TIP_OPEN = "This draft against the effort's list: not in the list yet, and no longer found"
TIP_AGAIN = "Reads the draft's file on Documents again"
TIP_CHECK = "Reads the new draft against the effort's list, in the background. Nothing is read until you press it"


class _Read(QThread):
    """One draft read on its own thread. What it found, or the error, is kept for the window's thread."""

    def __init__(self, job, entries, reads, acronyms):
        super().__init__()
        self.job, self.entries, self.reads, self.acronyms = job, entries, reads, acronyms
        self.stop_asked, self.res, self.places = False, None, None

    def run(self):
        try:
            self.res = DR.read_one(self.job, self.entries, self.reads, self.acronyms,
                                   lambda: self.stop_asked or self.isInterruptionRequested())
            if self.res and self.res[0] is not None:       # 4.329.1: its terms' places too, not on the window's thread
                self.places = __import__("draftvols").places_sent(self.job["file"], self.job["volume"], self.res[0])
        except BaseException as ex:  # noqa: BLE001  said on the line, by the window's thread
            self.res = ex


class _Alive:
    """The read, as bgwork counts work under way (its settle() turns the cycle collector back on after the last)."""

    def __init__(self, w):
        self.w = w

    def is_alive(self):
        return not self.w.isFinished()


class Reader(QObject):
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        self.queue, self.worker, self.root = [], None, None
        self.offered = []                                 # 4.234.0 (NR1, N4): drafts waiting for Check it, never read by themselves
        self.failed = {}                                  # {doc id: (version id, the job, why)}: not tried again by itself
        self.timer = QTimer(self); self.timer.setSingleShot(True); self.timer.setInterval(300)
        self.timer.timeout.connect(self.look)

    # ------------------------------------------------------------ state
    def busy(self):
        return self.worker is not None or bool(self.queue)

    def reading(self):
        return self.worker.job if self.worker is not None else None

    def _m(self):
        R = getattr(self.host, "review", None)
        return R.M if R is not None else None

    # ------------------------------------------------------------ what waits
    def soon(self):
        """Documents changed: look once it has settled (a page fills several times for one filing)."""
        self.timer.start()

    @Slot()
    def look(self, go=False):
        """The drafts not read yet are offered (4.234.0, NR1); go (Check it): they join the queue and are read. Returns
        how many wait, the one being read included."""
        self.timer.stop()
        ws = getattr(self.host, "ws", None)
        if ws is None:
            return 0
        if self.root != ws.root:                          # another effort: what waited for the last one is dropped
            self.queue, self.failed, self.root, self.offered = [], {}, ws.root, []
        if self.worker is None and getattr(getattr(self.host, "acronym_page", None), "worker", None) is None:
            try:                                          # D109: a draft added, or its file changed, can rename another one
                from .draftofask import names_follow
                names_follow(self.host, __import__("draftvols")._library(ws))
            except Exception:  # noqa: BLE001
                diag.swallowed()
        try:
            every = DR.jobs(ws, self._m())
            now = {(j["doc"], j["version"]) for j in every}
            self.failed = {k: v for k, v in self.failed.items() if (k, v[0]) in now}   # no longer the draft's newest: forgotten
            want = DR.waiting(ws, self._m(), {k: v[0] for k, v in self.failed.items()}, every)
            gone = set(__import__("toollists").out(ws, "acronyms"))      # 4.235.0 (NR2): taken out of Acronyms, not offered
            want = [j for j in want if j["doc"] not in gone]
        except Exception:  # noqa: BLE001  a look that fails is not worth a page that will not open
            diag.swallowed()
            return 0
        cur = self.reading()
        have = {(j["doc"], j["version"]) for j in self.queue} | ({(cur["doc"], cur["version"])} if cur and self._mine() else set())
        self.queue = [j for j in self.queue if any(j["doc"] == x["doc"] and j["version"] == x["version"] for x in want)]
        new = [j for j in want if (j["doc"], j["version"]) not in have]
        if not go:                                        # offered only: the line says so; only what was asked is read
            self.offered = new
            self._next()
            show_line(self.host)
            return len(new) + len(self.queue) + (1 if self.worker is not None and self._mine() else 0)
        self.offered = []
        self.queue += new
        if new and self.worker is not None:
            self._say_reading()
        self._next()
        return len(self.queue) + (1 if self.worker is not None and self._mine() else 0)

    def ask(self):
        """Check it: the drafts offered are read, one after another. Returns how many are being read."""
        diag.activity("draft_read_asked")
        ws = getattr(self.host, "ws", None)
        if ws is not None and self.offered:               # 4.235.0 (NR2): on Acronyms' own list from then on
            __import__("toollists").add(ws, "acronyms", [j["doc"] for j in self.offered])
        return self.look(go=True)

    def _mine(self):
        ws = getattr(self.host, "ws", None)
        return ws is not None and self.worker is not None and getattr(self.worker, "root", None) == ws.root

    def again(self):
        """Read it again: the drafts that could not be read are tried once more."""
        self.failed = {}
        return self.look(go=True)

    # ------------------------------------------------------------ one read
    def _next(self):
        if self.worker is not None or not self.queue:
            return None
        host = self.host
        ap, fp = getattr(host, "acronym_page", None), getattr(host, "draftacr_page", None)
        if host.ws is None or ap is None or fp is None:
            self.queue = []
            return None
        if getattr(ap, "worker", None) is not None:       # the customer's documents are being read: after them
            QTimer.singleShot(1000, self._wake)
            return None
        s = fp.session()
        if s is None:
            self.queue = []
            return None
        job = self.queue.pop(0)
        from .acrlayout import list_entries, first_use_terms
        import acrkeep
        try:
            entries, terms = list_entries(s), first_use_terms(s)
            w = _Read(job, entries, acrkeep.reads(s), list(terms) if isinstance(terms, (list, tuple, set)) else terms)
        except Exception:  # noqa: BLE001
            diag.swallowed()
            self._failed(job, "the list could not be opened")
            return self._next()
        w.root = host.ws.root
        import app_gui as A
        A.CANCEL.clear()                                  # a Stop pressed on an earlier read is not meant for this one
        w.finished.connect(self._done)                    # a bound method of a QObject: runs on the window's thread
        self.worker = w
        import bgwork
        gc.collect(); gc.disable()                        # as bgwork: no cycle collection on a worker thread (window objects)
        bgwork._live.append(_Alive(w))                    # counted with its work, so the collector comes back on with the last
        self._say_reading()
        host.status(f"Reading {DR.name(job)}. Acronyms shows what changed when it is read.")
        diag.activity("draft_read_started")
        w.start()
        return job

    @Slot()
    def _wake(self):
        self._next()

    @Slot()
    def _done(self):
        w = self.worker
        if w is None or w.isRunning():
            return
        host = self.host
        from . import offthread as OT
        ws = getattr(host, "ws", None)
        if ws is not None and ws.root == w.root and (OT.busy(host) or getattr(getattr(host, "acronym_page", None), "worker", None) is not None):
            QTimer.singleShot(400, self._done)            # a save or a read of the customer's documents is under way: the
            return                                        # reading is kept after it, never in the middle of it
        self.worker = PR.let_go(w)
        __import__("bgwork").settle()
        job, res = w.job, w.res
        if ws is None or ws.root != w.root or isinstance(res, DR.Stopped):   # the effort closed while its draft was read:
            self.queue = [] if ws is None else self.queue                    # nothing is kept
            show_line(host)
            if ws is not None:
                QTimer.singleShot(0, self.look)
            return
        try:
            self._keep(ws, job, res, w.places)
        except Exception as e:  # noqa: BLE001
            diag.swallowed()
            self._failed(job, type(e).__name__)
        show_line(host)
        QTimer.singleShot(0, self.look)                   # the next one, and anything filed meanwhile

    def _keep(self, ws, job, res, places=None):
        import app_gui as A
        host = self.host
        if isinstance(res, A.ScanCancelled):                     # Stop was pressed on another read while this one ran
            return self._failed(job, "the reading was stopped")
        if isinstance(res, BaseException) or res is None or res[0] is None:
            return self._failed(job, "it is not a Word file that can be read" if isinstance(res, Exception) else "the reading stopped")
        now = next((j for j in DR.jobs(ws, self._m()) if j["doc"] == job["doc"]), None)
        if now is None or now["version"] != job["version"]:      # a newer draft was filed meanwhile, or it was taken off
            return None
        if DR.read_of(ws, job["doc"]).get("version") == job["version"]:   # Read again read it meanwhile
            return None
        rep, first = res
        fp = host.draftacr_page
        row = {"volume": now["volume"], "folder": "", "file": job["file"], "saved": "", "doc": job["doc"], "report": rep, "said": ""}
        row.update({k: v for k, v in next((d for d in __import__("draftvols").drafts(ws, self._m()) if d.get("doc") == job["doc"]), {}).items()})
        row["report"] = rep
        if row["volume"] == job["volume"]:
            row["places"] = places
        fp.took([row], firsts={now["volume"]: (first, job["first"])} if first is not None and job.get("first") else None)
        if DR.read_of(ws, job["doc"]).get("version") != job["version"]:   # nothing could be kept: not tried in a circle
            return self._failed(job, "the effort's list could not be opened")
        self.failed.pop(job["doc"], None)
        text = self.words(dict(DR.read_of(ws, job["doc"]), doc=job["doc"]))
        for page in ("acrlist_page",):          # the page he is on shows it without Read again
            p = getattr(host, page, None)
            try:
                if p is not None and p.isVisible():
                    p.refresh()
            except Exception:  # noqa: BLE001
                diag.swallowed()
        try:
            from . import acrdecidetab as DT
            DT.say_reads(host.acronym_page)
        except Exception:  # noqa: BLE001
            diag.swallowed()
        if getattr(host, "toaster", None) is not None:      # 4.357.0 (I2): said once
            host.toaster.show_text(text, 7000, OPEN, self.open_changes)
        else:
            host.status(text)
        diag.activity("draft_read_kept")
        return row

    def _failed(self, job, why):
        self.failed[job["doc"]] = (job["version"], job, why)
        self.host.status(self.fail_words(job, why))
        diag.activity("draft_read_failed")

    @staticmethod
    def fail_words(job, why):
        return f"{DR.name(job)} could not be read ({why}). Its file stays on Documents."

    # ------------------------------------------------------------ the words
    def words(self, m=None):
        """The line: what is being read, else what could not be read, else the reading made last. "" for none.
        m: a reading's mark, for the words of that reading whatever else is going on."""
        host = self.host
        ws = getattr(host, "ws", None)
        if ws is None:
            return ""
        cur = self.reading() if self._mine() and m is None else None
        if cur is not None:
            n = len(self.queue)
            return f"Reading {DR.name(cur)}..." + (f" {n} more wait{'s' if n == 1 else ''} their turn." if n else "")
        if self.offered and self.root == ws.root and m is None:   # 4.234.0 (NR1, N4): offered, read only when asked
            n = len(self.offered) - 1
            return (f"{DR.name(self.offered[0])} is new." if not n else
                    f"{DR.name(self.offered[0])} and {n} more draft{'s' if n > 1 else ''} are new.")
        if self.failed and self.root == ws.root and m is None:
            _v, job, why = list(self.failed.values())[-1]
            return self.fail_words(job, why)
        m = m or DR.last(ws)
        if m is None:
            return ""
        rows, skip = {}, set()
        try:
            lp = getattr(host, "acrlist_page", None)
            rows = dict(lp.L.rows) if lp is not None and lp.L is not None else {}
            skip = __import__("exclusionlists").leaves_out()
        except Exception:  # noqa: BLE001
            diag.swallowed()
        finds = None
        try:
            import draftvols as DV
            s = host.draftacr_page.session()
            finds = sum(1 for vols in DV.pending(s).values() if m.get("volume") in vols) if s is not None else None
        except Exception:  # noqa: BLE001
            diag.swallowed()
        return DR.said(ws, m, rows, finds, skip)

    def state(self):
        ws = getattr(self.host, "ws", None)
        if ws is None:
            return ""
        if self.reading() is not None and self._mine():
            return "reading"
        if self.offered and self.root == ws.root:
            return "offered"
        if self.failed and self.root == ws.root:
            return "failed"
        return "read" if DR.last(ws) is not None else ""

    def open_changes(self):
        self.host.go("acrlist")                        # 4.230.0 (DL1): the draft against the list, on Lists
        diag.activity("draft_read_open_lists")

    def _say_reading(self):
        show_line(self.host)

    def drop(self):
        """The window is closing, or the effort: what waits is forgotten and the read under way is asked to stop."""
        self.timer.stop()
        self.queue, self.offered = [], []
        if self.worker is not None:
            self.worker.stop_asked = True


# ---------------------------------------------------------------------------------------------- the window's reader
def of(host):
    return getattr(host, "draft_reader", None)


def install(host):
    rd = of(host)
    if rd is None:
        rd = host.draft_reader = Reader(host)
    return rd


def notice(host, now=False):
    """Documents may hold a draft that was not read: it is offered, not read (4.234.0, NR1). Returns how many wait (0 on
    a timer: it looks in a moment)."""
    rd = of(host)
    if rd is None:
        return 0
    if now:
        return rd.look()
    rd.soon()
    return 0


def ask(host):
    """Check it (4.234.0, NR1): the drafts offered are read. Returns how many are being read."""
    rd = of(host)
    return rd.ask() if rd is not None else 0


def closing(host):
    rd = of(host)
    if rd is not None:
        rd.drop()


# ---------------------------------------------------------------------------------------------- the line
class Line(QFrame):
    """Under the Acronyms tab row: what is being read, what the last draft read changed, or what could not be read."""

    def __init__(self, host):
        super().__init__()
        self.host = host
        h = QHBoxLayout(self); h.setContentsMargins(D.SPACE["xl"], D.SPACE["xs"], D.SPACE["xl"], 0)
        h.setSpacing(D.SPACE["m"])
        self.say = D.label("", "muted", wrap=False)
        h.addWidget(self.say)
        self.button = D.button(OPEN, "ghost", lambda: self.press(), TIP_OPEN)
        h.addWidget(self.button)
        h.addStretch(1)
        self.setVisible(False)

    def press(self):
        rd = of(self.host)
        if rd is None:
            return None
        if self.button.text() == AGAIN:
            return rd.again()
        if self.button.text() == CHECK:
            return rd.ask()
        return rd.open_changes()

    def refresh(self, on=True):
        rd = of(self.host)
        text = rd.words() if rd is not None and on else ""
        state = rd.state() if rd is not None else ""
        self.say.setText(text)
        self.button.setText(AGAIN if state == "failed" else CHECK if state == "offered" else OPEN)
        self.button.setToolTip(TIP_AGAIN if state == "failed" else TIP_CHECK if state == "offered" else TIP_OPEN)
        keys, i = getattr(self.host, "_tab_keys", None) or [], self.host.page_tabs.currentIndex()
        on_changes = (keys[i] if 0 <= i < len(keys) else "") == "acrlist"     # the tab picked (the page may not be up yet)
        self.button.setVisible(state in ("failed", "offered") or (state == "read" and not on_changes))
        self.setVisible(bool(text))
        return text


def line_of(host):
    return getattr(host, "draft_line", None)


def show_line(host, on=None):
    """The line, on the Acronyms tabs (on: whether one is open; None: as it is now). Made when first needed."""
    line = line_of(host)
    if on is None:
        on = line is not None and getattr(host, "_acr_tabs_on", False)
    host._acr_tabs_on = bool(on)
    if line is None:
        if not on or of(host) is None:
            return None
        line = host.draft_line = Line(host)
        box = host.page_tabs_box
        lay = box.parentWidget().layout()
        lay.insertWidget(lay.indexOf(box) + 1, line)
    line.refresh(on)
    if on and of(host).worker is None:                       # 4.313.0 (G13): it said Draft 1 after Draft 2 was read
        __import__("skqt.acrdecidetab", fromlist=["x"]).reads_again(getattr(host, "acronym_page", None))
    return line
