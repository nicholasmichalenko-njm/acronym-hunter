"""Add to exclusion list on Acronyms (4.189.0, EL2; it was Leave out always, 4.139.0 SK1 and LO1 4.168.2): the button on
Decide's page bar, and Take off exclusion list. The list and its rules are acrskip. Rules only (No AI); nothing leaves
the PC."""
import acrskip as SK
import diag
from . import design as D

TIP = ("Never offered again. You pick: this effort only (the Exclusion List tab of its workbook), or every effort (the "
       "shared Exclusion Lists workbook, beside Global Standards)")


def button(page, terms):
    """4.189.0 (EL2; his card EX5 and his words "Remove Leave out always"): Add to exclusion list, which asks This effort
    or Every effort; Take off exclusion list when every term is on one."""
    s = page.session
    on = bool(terms) and s is not None and all(SK.is_skipped(s.results.get(t)) for t in terms)
    if on:
        return D.button("Take off exclusion list", None, lambda: take_off(page, terms), "Back to deciding it")
    b = D.button("Add to exclusion list", None, None, TIP)
    b.clicked.connect(lambda: ask(page, terms, b))
    return b


def ask(page, terms, anchor=None, run=True):
    """The two choices, This effort first (only when the effort has its workbook)."""
    from PySide6.QtWidgets import QMenu
    from . import exclask as XA
    m = QMenu(anchor or page)
    if page.session is not None and XA.has_book(page.session):
        a = m.addAction(XA.EFFORT[0]); a.setToolTip(XA.EFFORT[1])
        a.triggered.connect(lambda: skip(page, terms, where="effort"))
    a = m.addAction(XA.EVERY[0]); a.setToolTip(XA.EVERY[1])
    a.triggered.connect(lambda: skip(page, terms, where="every"))
    from . import selexcl as SX                         # 4.233.0 (OW1): an ordinary word, apart from the exclusion lists
    m.addSeparator()
    a = m.addAction(SX.ORDINARY[0]); a.setToolTip(SX.ORDINARY[1])
    a.triggered.connect(lambda: skip(page, terms, where="ordinary"))
    m.setToolTipsVisible(True)
    if run:
        m.exec((anchor or page).mapToGlobal((anchor or page).rect().bottomLeft()))
    return m


def _done(page, text):
    try:
        page.host.toast(text)
    except Exception:  # noqa: BLE001  a host with no toast (tests)
        diag.swallowed()
    return text


def skip(page, terms, move=True, where="every"):
    """The terms onto an exclusion list (where "effort" or "every"), marked at once, and the page moves on to the next
    term to decide."""
    from . import acrdecide as DC
    s = page.session
    terms = [t for t in terms if t]
    if s is None or not terms:
        return 0
    after = page._after(terms) if move and hasattr(page, "_after") else None
    try:
        added, locked = SK.exclude(s, terms, where)
    except FileNotFoundError:
        return _done(page, DC.NO_BOOK) and 0
    n = len(added)
    if where == "effort":
        diag.activity("acronym_excluded_effort", n=n)
    elif where == "ordinary":
        diag.activity("acronym_ordinary_word", n=n)
    else:
        diag.activity("acronym_excluded_every", n=n)
    if locked and not added:
        return _done(page, DC.locked_says(where)) and 0
    import docnumbers as DN                                # 4.275.0 (DN-A): a number wrote its letters' rule
    plain = [a for a in added if not DN.rule_letters(a)]
    nums = " ".join(DN.says(DN.count(s.results, x), x, where) for x in (DN.rule_letters(a) for a in added) if x)
    _done(page, " ".join(([f"{', '.join(plain[:3])}{' and more' if len(plain) > 3 else ''}: {DC.WHERE_SAYS[where]}"] if plain else [])
                         + ([nums] if nums else [])) + (" " + DC.locked_says(where) if locked else ""))
    page.fill()
    if after is not None and hasattr(page, "_move_on"):
        page._move_on(after)
    return n


def take_off(page, terms):
    s = page.session
    try:
        n = sum(1 for t in terms if SK.remove(t, None))      # 4.141.0: its Part of a word marks too
        if s is not None:
            n += SK.unexclude(s, [t for t in terms if __import__("exclusionlists").where_left_out(t, s)])   # 4.189.0
    except PermissionError:                                   # 4.188.0 (EL1): the workbook open in Excel
        return _done(page, __import__("exclusionlists").LOCKED) and 0
    if s is not None:
        SK.apply(s.results)
        s.save()
    _done(page, f"{n} taken off the exclusion lists: to decide again.")
    page.fill()
    return n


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
    _done(page, f"{term} inside {word}: not a term there, in every effort on this PC. Listed in Skipped and corrected terms.")
    page.fill()
    return word
