"""Shred offers Word's own section numbers for a document shredded before the app read them (4.381.0, D102): one line above
the page, one button that adds them, one that leaves the document as it is. The rules are numberoffer's. A large document is
read again on a worker; the page waits for nothing. Plain Qt; no AI."""
import os

import diag
import numberoffer as NO

from . import progress as PR
from .offerline import Offer

INLINE = 500                                              # up to this many pieces the file is read again in place


class NumberLine(Offer):
    def __init__(self, page):
        super().__init__(NO.BUTTON, self.take, NO.TIP, no=(NO.NO, self.leave, "It is not offered again for this document"))
        self.page, self.got, self.worker, self.key = page, None, None, None
        self.read = {}                                    # (the file, its size and time) -> what numberoffer.read found

    def file(self):
        pg = self.page
        return pg.file if pg.R is not None and pg.cx is None and pg.file else ""

    def refresh(self):
        """The line for the document on the page. Returns True while it offers."""
        self.got, self.key = None, None
        self.show_text("")
        f = self.file()
        try:
            p = NO.path(self.page.M, f) if f else ""
            if not p:
                return False
            st = os.stat(p)
            self.key = (p, f, st.st_size, st.st_mtime_ns)
            if self.key in self.read:
                return self.offer()
            key, was = self.key, NO.sha(self.page.M, f)
            if len(self.page.R.rows_of(f)) <= INLINE:
                self.read[key] = NO.read(p, f, was)
                return self.offer()
            PR.let_go(self.worker)
            self.worker = PR.JobWorker(lambda _say, _stop: (key, NO.read(p, f, was)), reads=True)
            self.worker.done.connect(self.came)
            self.worker.start()
        except Exception:  # noqa: BLE001  an offer is never worth a page that will not open
            diag.swallowed()
        return False

    def came(self, res):
        self.worker = PR.let_go(self.worker) if self.sender() is self.worker else self.worker
        if isinstance(res, Exception):
            return
        self.read[res[0]] = res[1]
        if res[0] == self.key and self.file() == res[0][1]:  # still the document on the page
            self.offer()

    def offer(self):
        self.got = NO.compare(self.page.M, self.file(), self.read[self.key])
        return self.show_text(NO.words(self.got))

    def take(self):
        from . import offthread as OT
        pg, f = self.page, self.file()
        if not self.got or not f:
            return 0
        pg.R.snap("the section numbers")
        n = NO.take(pg.M, f, self.got)
        OT.link(pg.host, pg.M.items)                      # a piece that names 4.3.1 can find it now
        diag.activity("word_numbers_added", n=n)
        pg.build_boxes()
        pg.after(f"{f}: {n:,} piece{' shows its' if n == 1 else 's show their'} section number now. Undo puts it back.")
        self.refresh()
        return n

    def leave(self):
        if self.file():
            NO.no(self.page.M, self.file())
            diag.activity("word_numbers_left")
            self.page.host.changed()
            self.refresh()


def install(page, lay):
    page.number_line = NumberLine(page)
    lay.addWidget(page.number_line)


def refresh(page):
    line = getattr(page, "number_line", None)
    return line.refresh() if line is not None else False
