"""Leave out always on Acronyms (4.139.0, SK1, as Skip always; the name is LO1's, 4.168.2): the button on Head start's card and on its page's bar, More > Leave out always in
Our drafts' findings, and Take off Left out always. The list and its rules are acrskip. Rules only (No AI); nothing leaves
the PC."""
import acrskip as SK
import diag
from . import design as D

TIP = ("Never on any effort's list. A real term the team does not list (e.g., Inc., the degree sign): it is left out of To "
       "decide here and in every draft check, in every effort on this PC. Show: Left out always lists them")


def button(page, terms):
    """Leave out always, or Take off Left out always when every term is on the list."""
    s = page.session
    on = bool(terms) and s is not None and all(SK.is_skipped(s.results.get(t)) for t in terms)
    if on:
        return D.button("Take off Left out always", None, lambda: take_off(page, terms), "Back to deciding it")
    return D.button("Leave out always", None, lambda: skip(page, terms), TIP)


def _done(page, text):
    try:
        page.host.toast(text)
    except Exception:  # noqa: BLE001  a host with no toast (tests)
        diag.swallowed()
    return text


def skip(page, terms, move=True):
    """The terms onto the list, marked at once, and the page moves on to the next term to decide."""
    s = page.session
    terms = [t for t in terms if t]
    if s is None or not terms:
        return 0
    after = page._after(terms) if move and hasattr(page, "_after") else None
    n = sum(1 for t in terms if SK.add(t))
    SK.apply(s.results)
    s.save()
    diag.activity("acronym_skipped_always", n=len(terms))
    _done(page, f"{', '.join(terms[:3])}{' and more' if len(terms) > 3 else ''}: Left out always, in every effort on this PC.")
    page.fill()
    if after is not None and hasattr(page, "_move_on"):
        page._move_on(after)
    return n


def take_off(page, terms):
    s = page.session
    n = sum(1 for t in terms if SK.remove(t, None))          # 4.141.0: its Part of a word marks too
    if s is not None:
        SK.apply(s.results)
        s.save()
    _done(page, f"{n} taken off Left out always: to decide again.")
    page.fill()
    return n


def from_drafts(win, f):
    """Our drafts' findings window: a Not in the list finding's term Left out always; its findings leave the list."""
    if f is None or f.get("kind") != "unlisted":
        win.host.status("Select a Not in the list finding first.")
        return None
    t = f["term"]
    SK.add(t)
    s = win.page.session
    if s is not None:
        SK.apply(s.results); s.save()
    if win.report is not None:
        win.report["findings"] = [x for x in win.report["findings"] if not (x["kind"] == "unlisted" and x["term"] == t)]
    win.fill()
    return _done(win.page, f"{t}: Left out always, in every effort on this PC.")


def part_of_word(page, term, word=None, run=True):
    """4.141.0 (WD1): Part of a word... on the card's More: the word the term sat in (guessed from its place, to correct),
    kept as a rule; the scan never reports the term inside that word again."""
    import wordparts as WP
    if word is None:
        from PySide6.QtWidgets import QInputDialog
        guess = WP.guess(page, term)
        if not run:
            return guess
        word, ok = QInputDialog.getText(page, "Part of a word", f"{term} was found inside this word (correct it if need be). "
                                        "The scan will not report it inside that word again:", text=guess)
        if not ok:
            return None
    word = " ".join(str(word or "").split())
    if not word or word.casefold() == term.casefold():
        return None
    s = page.session
    SK.part_of_word(s.results, term, word)
    s.save()
    diag.activity("acronym_part_of_word")
    _done(page, f"{term} inside {word}: not a term there, in every effort on this PC. Listed under Left out always.")
    page.fill()
    return word
