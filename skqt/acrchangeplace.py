"""The place in the draft and the decision card, beside the list on Acronyms > Changes (4.180.0, step DC4 of the
Acronyms drafts design; his card P4, 2026-12-11 11:15 MT: "On Changes, where it is shown": "a New term opens the same
decision card beside the list, with its place in the draft").

Place is Decide's page view (acrpageview.OnPage) showing one passage of a draft's own Word file: the section where the
term is first written, the term selected, its card open with the same keys (acrselbar; Enter, X, N, L and the rest).
Decide's pages list and its count are put away; the page's own lines (the colours, the hint, Undo) stay. A decision
ends in decided(), which draws the passage again and tells Changes (on_decided), so the line says what was decided
and the next New line is picked. at(path, term, words) shows a term's place with its card; at(..., card=False) only
shows it (Show where it was: the draft before is not the one being decided). Plain Qt; rules only (No AI)."""
import os

import app_gui as A
import acrpages as AG
import diag
from .acrpageview import OnPage
from . import acrmargin as MG
from . import acrmove as MV


class _Page:
    """The Acronyms page as the place sees it: everything is the page's own, but a draft's file is the one shown."""
    def __init__(self, page, place):
        object.__setattr__(self, "_page", page)
        object.__setattr__(self, "_place", place)

    def __getattr__(self, k):
        return getattr(object.__getattribute__(self, "_page"), k)

    def __setattr__(self, k, v):
        setattr(object.__getattribute__(self, "_page"), k, v)

    def path_of(self, name):
        pl = object.__getattribute__(self, "_place")
        return pl.path if pl.path and name == pl.name else object.__getattribute__(self, "_page").path_of(name)


class Place(OnPage):
    def __init__(self, page, on_decided=None):
        self.path, self.name, self.only, self.card = "", "", None, True
        self.on_decided = on_decided
        super().__init__(page)
        self.page = _Page(page, self)
        left = self.layout().itemAt(0).layout()             # Decide's pages with finds: Changes' own list is the way in
        for i in range(left.count()):
            x = left.itemAt(i).widget()
            if x is not None:
                x.setVisible(False)
        self.hint.setText("Click a term to select it. Select words and right-click to use them as the meaning.")

    # ------------------------------------------------------------ what is shown
    def terms_here(self):
        if self.only is not None:
            return list(self.only)
        s = self.session
        return sorted(t for t, d in s.results.items() if AG._real(t, d)) if s is not None else []

    def fill(self, keep=True):                               # Decide's pages list is not this view's
        return []

    def at(self, path, term, words="", card=True):
        """Show the section of the Word file where the term is first written. card: its decision card opens."""
        self.close_bar()
        self.sel, self.items, self.new_text, self.new_area = [], [], "", None
        self.path, self.name, self.card = path or "", os.path.basename(path or ""), bool(card)
        self.only = None if card else [term]
        MG.gutter(self, bool(card))                          # the card's margin only when a card opens
        self.where.setText(words)
        hit = None
        if path and os.path.isfile(path):
            try:
                hit = next(((k, t) for k, t in A.typed_chunks(path) if AG.all_spans(t, [term])), None)
            except Exception:  # noqa: BLE001  a file Word cannot open: said below
                diag.swallowed()
        if hit is None:
            self.key, self.state = None, "none"
            self.show_empty(f"{term} could not be found in the text of {self.name or 'this draft'}. It may be in a figure, "
                            "or the file is not on this PC." if path else
                            "This draft's file is not on this PC, so its place cannot be shown.")
            return None
        self.key, self.src_text = hit
        self.name = self.key.split(" (section", 1)[0] if " (section" in self.key else self.name
        self.where.setText(f"{words}: {self.key}" if words else self.key)
        self.items = AG.resolve(AG.all_spans(self.src_text, self.terms_here()), self.session.results)
        self.state = "text"
        self.stack.setCurrentWidget(self.text)
        idx = [i for i, x in enumerate(self.items) if x.get("term") == term][:1]
        if card:
            self.select(idx)
        else:
            self.sel = idx
            self.draw_text()
        if idx:
            self.into_view(idx[0])
        return self.key

    def select(self, idx):
        if not self.card:                                    # the draft before: its terms are shown, not decided
            self.sel = [i for i in idx if 0 <= i < len(self.items)]
            self.draw_text() if self.state == "text" else None
            return None
        return super().select(idx)

    # ------------------------------------------------------------ after a decision
    def decided(self, msg="", undo=None, move=True, line=None):
        said = MV.decided(self, msg, undo, False, line)
        self.redraw() if self.state == "text" else None
        if self.on_decided is not None:
            self.on_decided(True)
        return said

    def undo_last(self):
        n = MV.undo_last(self)
        self.redraw() if self.state == "text" else None
        if self.on_decided is not None:
            self.on_decided(False)
        return n
