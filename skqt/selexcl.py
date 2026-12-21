"""Not a term here and Add to exclusion list on the right-click of highlighted words (4.200.0, XS-A, open item 169;
acronyms direction page "A wrong use or a scan mistake, and excluding highlighted text in the app or in Word", his card
XS2 2026-12-15 11:03 MT: "Two items, one per kind"). His words 10:57 MT: "I need to be able to highlight text in the app
or in the doc and using the app and a macro to add selected text to the Exclusion list. Also im struggling to
differentiate items that should be excluded because they are just wrong uses of a phrase vs excluding a word that is
mistaken in the acronym process".

Not a term here: a real term not used as one in this place (This place only, This effort); it never touches an exclusion
list. Add to exclusion list: the scan's mistake, never a term (This effort, Every effort; the card's question, EL2).
What is highlighted is taken as written, spaces tidied. Rules only (No AI); nothing leaves the PC."""
import diag

HERE = "Not a term here"
EXCL = "Add to exclusion list"
ORDINARY = ("Ordinary word", "WILL, OF, CAUTION: on the shared Ordinary Words list, never offered again in any effort, in "
                             "any capitals. Not the exclusion list.")     # 4.233.0 (OW1)
PLACE = ("This place only", "A real term, not used as one here. It stays a find everywhere else in the effort.")
EFFORT = ("This effort", "A real term, not used as one in this effort: hidden from To decide in every document of it. "
                         "Never on an exclusion list.")
NOT_FOUND = " Not found in this effort yet: it is left out from the next scan on."


def words(text):
    return " ".join(str(text or "").replace(" ", " ").replace(" ", " ").split())


class Side:
    """What a page does with the highlighted words. page: has .session. key(): the page key of the place shown (for
    This place only), or None. done(line, undo): says the line (with Undo where the page has one)."""

    def __init__(self, page, key, done):
        self.page, self.key, self.done = page, key, done

    @property
    def session(self):
        return self.page.session

    def can(self, text):
        """{choice: on} for the menu: This place only needs a find at this place, This effort (not here) a find in the
        effort, This effort (exclusion) the effort's own workbook."""
        import acrplace as AP
        from . import exclask as XA
        s, t = self.session, words(text)
        key = self.key() if self.key is not None else None
        found = bool(t) and s is not None and t in s.results
        return {"place": found and key is not None and bool(AP.here(s, t, key)),
                "effort": found and s.effort is not None,
                "book": bool(t) and s is not None and XA.has_book(s),
                "every": bool(t) and s is not None, "ordinary": bool(t) and s is not None}

    def not_here(self, text, where):
        """Not a term here: where "place" (this page only, acrplace) or "effort" (Not a term in this effort). Never an
        exclusion list."""
        s, t = self.session, words(text)
        if where == "place":
            import acrplace as AP
            took = AP.not_here(s, [t], self.key())
            diag.activity("preview_not_here_place", n=1)
            return self.done(f"{t}: not a term in this place. It stays a find everywhere else.", lambda: AP.undo(s, took))
        import acrpages as AG
        import acrlater as LT
        was = AG.before(s, [t])
        marks = LT.marks(s)
        was_mark = {t: marks.get(t)}
        s.set_status([t], "Not a term")
        LT.unmark(s, [t])
        diag.activity("preview_not_here_effort", n=1)

        def back():
            AG.undo_not_term(s, was)
            LT.put_back(s, was_mark)
            s.save()
        return self.done(f"{t} marked Not a term in this effort. It is not on any exclusion list.", back)

    def exclude(self, text, where):
        """Add to exclusion list: where "effort" (the effort's workbook) or "every" (the shared workbook); 4.233.0: where
        "ordinary" puts it on the shared Ordinary Words list."""
        import acrskip as SK
        from . import acrdecide as DC
        s, t = self.session, words(text)
        try:
            added, locked = SK.exclude(s, [t], where, {})
        except FileNotFoundError:
            return self.done(DC.NO_BOOK, None)
        if locked and not added:
            return self.done(DC.locked_says(where), None)
        if where == "effort":
            diag.activity("preview_excluded_effort", n=len(added))
        elif where == "ordinary":
            diag.activity("preview_ordinary_word", n=len(added))
        else:
            diag.activity("preview_excluded_every", n=len(added))
        line = f"{t}: {DC.WHERE_SAYS[where]}" + ("" if t in s.results else NOT_FOUND)
        import docnumbers as DN                                # 4.275.0 (DN-A): a number wrote its letters' rule
        nums = [DN.rule_letters(a) for a in added if DN.rule_letters(a)]
        line = " ".join(DN.says(DN.count(s.results, n), n, where) for n in nums) or line

        def back():
            try:
                SK.unexclude(s, added, "every" if where == "ordinary" else where)
            except PermissionError:
                self.done(DC.locked_says(where), None)
        return self.done(line, back)


def for_view(op):
    """The page view of Decide, Head start and Changes: the line with Undo, as for a card answer."""
    return Side(op, lambda: op.key, lambda line, undo: op.decided("", undo=undo, line=line, move=False)
                if undo is not None else _say(op, line))


def _say(op, line):
    from . import acrdecide as DC
    DC._say(op, line)
    return line


def for_page(page, view, after=None):
    """The preview beside The list (foundview): the place shown in view; the line as a message, and the page drawn
    again (no Undo line there: Take off under Show: Excluded, or the term's own card)."""
    import acrpages as AG

    def key():
        locs = getattr(view, "locs", None) or []
        k = getattr(view, "k", 0)
        if getattr(view, "page_k", None) is not None:      # another page of the file is shown (Page < >): no find of ours
            return None
        return AG.place_of(locs[k]) if 0 <= k < len(locs) else None

    def done(line, _undo):
        try:
            page.host.toast(line)
            page.fill()
            after() if after is not None else None
        except Exception:  # noqa: BLE001  a page with no host (tests)
            diag.swallowed()
        return line
    return Side(page, key, done)
