"""The line that offers a volume folder's Word file to Documents (4.174.0, DH5; his card D2, 2026-12-10: "Offered, one
click to file it"). Shown on Documents, Drafts > Status, Acronyms > First use and (4.176.0) Acronyms > Changes while a
file is offered, hidden otherwise. 4.176.0 (DC1): a draft filed is read at once in the background (skqt/draftreader.py). File as the next draft keeps a copy on Documents as the newest version of that volume's draft.

Line(host, after=None): refresh() -> how many are offered; file() -> how many were filed (after() is then called)
Plain Qt; rules only (No AI); nothing leaves the PC."""
from PySide6.QtWidgets import QFrame, QHBoxLayout

import diag
import draftoffer as DO
from . import design as D

TIP = ("A copy of the Word file is kept on Documents as the newest version of that volume's draft. The file in the "
       "volume's folder is not changed.")


class Line(QFrame):
    def __init__(self, host, after=None, M=None):
        super().__init__()
        self.host, self.after, self.M = host, after, M
        self.got = []
        self.setProperty("role", "notice")
        h = QHBoxLayout(self); h.setContentsMargins(D.SPACE["m"], D.SPACE["s"], D.SPACE["m"], D.SPACE["s"])
        self.say = D.label("", None); self.say.setWordWrap(True)
        h.addWidget(self.say, 1)
        self.button = D.button(DO.BUTTON, None, lambda: self.file(), TIP)
        h.addWidget(self.button)
        self.setVisible(False)

    def _m(self):
        if self.M is not None:
            return self.M()
        R = getattr(self.host, "review", None)
        return R.M if R is not None else None

    def refresh(self):
        ws = getattr(self.host, "ws", None)
        try:
            self.got = DO.offers(ws, self._m()) if ws is not None else []
        except Exception:  # noqa: BLE001  an offer is never worth a page that will not open
            diag.swallowed()
            self.got = []
        self.say.setText(DO.words(self.got))
        self.button.setText(DO.BUTTON if len(self.got) < 2 else f"File all {len(self.got)} as the next drafts")
        self.setVisible(bool(self.got))
        return len(self.got)

    def file(self):
        ws = getattr(self.host, "ws", None)
        if ws is None:
            return 0
        n = 0
        try:
            n = DO.file_all(ws, self._m())
        except Exception as e:  # noqa: BLE001
            diag.swallowed()
            self.host.status(f"The draft could not be filed ({type(e).__name__}). Nothing was changed.")
        if n:
            try:
                self.host.library_page.refresh()
            except Exception:  # noqa: BLE001
                diag.swallowed()
            from . import draftreader as DRD             # 4.176.0 (DC1; his card P1): filing reads it
            reading = DRD.notice(self.host, now=True)
            self.host.toast(f"{n} draft{'' if n == 1 else 's'} filed on Documents. "
                            + (f"{'It is' if n == 1 else 'They are'} being read; Acronyms shows what changed." if reading else
                               f"Read the drafts to check {'it' if n == 1 else 'them'}."))
            diag.activity("draft_filed", n=n)
        self.refresh()
        if self.after is not None:
            self.after()
        return n
