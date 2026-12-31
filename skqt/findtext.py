"""The words around a typed find, for the preview (4.134.1: moved out of foundview, which was at its size limit).
A Word find shows its own place in the passage the scan named (wordplace, step F1); other typed text shows the passage
around the first match. Files are only read. Rules only (No AI)."""
import html
import re

from PySide6.QtCore import QObject, QThread, Signal, Slot

from . import design as D
from .whereview import docx_snippet


def _fold(t):
    import app_gui as A
    return A.fold(str(t or "")).casefold()


def typed_html(path, loc, term, para=None, nth=0, info=None):
    """The passage a typed find is in, every match highlighted; None when the term is not in the file's typed text.
    4.134.1 (F1): a Word find shows its own place in the passage the scan named (wordplace); info gets count and k."""
    if path.lower().endswith(".docx"):
        import wordplace as WP
        pl = WP.place(path, loc, term, nth)
        if pl is not None:
            (info if info is not None else {}).update(count=pl["count"], k=pl["k"])
            return WP.html_of(pl, term, D.tokens())
        sn = docx_snippet(path, para, term)
        if sn:
            return sn
    import app_gui as A
    chunks = A.typed_chunks(path)
    if loc.startswith("From our drafts: "):                       # 4.187.7: a draft's place: the passage after the volume
        where = loc.split(" | ", 1)[1] if " | " in loc else ""
    else:
        where = loc.split(" (", 1)[1].rstrip(")") if " (" in loc else ""
    ft = _fold(term)
    pick = [c for c in chunks if where and where.split(",")[0] in str(c[0])] or list(chunks)
    for _lbl, text in pick:
        k = _fold(text).find(ft)
        if k >= 0:
            a, b = max(0, k - 400), min(len(text), k + len(term) + 400)
            t = D.tokens()
            seg = html.escape(text[a:b])
            seg = re.sub(re.escape(html.escape(text[k:k + len(term)])),
                         lambda m: f"<span style='background:{t['warn_soft']};outline:2px solid {t['warn']};font-weight:700'>{m.group(0)}</span>",
                         seg, flags=re.I)
            return f"<p style='color:{t['muted']}'>{html.escape(str(_lbl))}</p><p>{'...' if a else ''}{seg}{'...' if b < len(text) else ''}</p>"
    return None


_ASKED = set()                    # Word files whose page copy was asked for this session
_ALIVE = []


def page_line(fv, path, loc):
    """4.136.0 (P1): the page of a Word place, added to the preview's place line. With no page copy yet and Word on this
    PC, the copy is made once in the background (as Verify does) and the line is said again when it is ready.
    4.144.1: with no effort folder the copy goes in this PC's own (wordpages.pc_folder); when Word cannot make it, the
    line says why (wordpages.FAILED) instead of "not known yet"."""
    import wordpages as WPG
    folder = (fv.copies() if getattr(fv, "copies", None) else "") or WPG.pc_folder()
    pg = WPG.page_label(path, loc, folder, fv.term, max(0, fv.find_k))
    wait = next((x for x in _ALIVE if x.path == path and x.isRunning()), None) if pg == WPG.NOT_YET and path in _ASKED else None
    if wait is not None and getattr(fv, "_waits", None) is not wait:      # 4.378.0 (D50, 1): asked for by another preview: told too
        fv._waits = wait
        wait.done.connect(_Again(fv).again)
        pg = WPG.NOT_YET + " (Word is making the page copy)"
    if pg == WPG.NOT_YET and path not in _ASKED:
        import office_pdf as OP
        if OP.available():
            _ASKED.add(path)
            _ALIVE[:] = [x for x in _ALIVE if x.isRunning()]          # a job whose preview closed first
            t = _CopyJob(path, folder)
            back, fv._waits = _Back(fv, t), t
            t.done.connect(back.again); t.finished.connect(back.let_go)       # queued: they run on the window's thread
            _ALIVE.append(t); t.start()
            pg = WPG.NOT_YET + " (Word is making the page copy)"
    if pg:
        fv.where.setText(fv.where.text() + f"   |   {pg}")
    return pg


def report_place(page, terms, results, path_of, folder):
    """4.144.1: for the acronym report, Word makes every missing page copy first (off the window's thread, the window
    covered meanwhile), so each Word place says its page. Returns wordpages.with_page's function."""
    import wordpages as WPG
    folder = folder or WPG.pc_folder()
    files = WPG.word_files([x for t in terms for x in (results.get(t) or {}).get("locations", [])], path_of)
    if files:
        from . import offthread as OT
        OT.run(page.window(), "Finding the pages", f"Word is making the page copy of {len(files)} Word "
               f"file{'s' if len(files) != 1 else ''}, so each place in the report says its page.",
               lambda: WPG.make_copies(files, folder, maker=getattr(page, "copy_maker", None)))
    return WPG.with_page(path_of, folder)


def _again(fv):
    try:
        fv.show_k()
    except RuntimeError:                              # the preview was closed meanwhile
        pass


class _CopyJob(QThread):
    """Word makes the page copy off the window's thread (office_pdf.make).
    4.186.1: one class, made once (it was a new Qt class made inside a function for each copy). Its signals go to
    _Back, on the window's thread. Looked at as a cause of the Acronym Finder test crashes (open items D31): it is not
    the cause (they crash the same with it), but a class made per call is still avoided."""
    done = Signal(str)

    def __init__(self, path, folder):
        super().__init__()
        self.path, self.folder = path, folder

    def run(self):
        import wordpages as WPG
        WPG.make_copies([self.path], self.folder)          # 4.144.1: a copy Word cannot make is said, with why
        self.done.emit(self.path)


class _Again(QObject):
    """A preview that waits for a copy another one asked for (a child of the preview, so it goes with it)."""
    def __init__(self, fv):
        super().__init__(fv)
        self.fv = fv

    @Slot(str)
    def again(self, _path):
        _again(self.fv)


class _Back(QObject):
    """On the window's thread (a child of the preview): the preview is drawn again there, and the finished job let go
    there (4.186.1: the lambdas ran on the job's own thread, drawing the preview off the window's thread)."""
    def __init__(self, fv, job):
        super().__init__(fv)
        self.fv, self.job = fv, job

    @Slot(str)
    def again(self, _path):
        _again(self.fv)

    @Slot()
    def let_go(self):
        from . import progress as PR
        if self.job in _ALIVE:
            _ALIVE.remove(self.job)
        self.job = PR.let_go(self.job)
