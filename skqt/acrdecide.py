"""The four decisions on the acronym card in the margin (4.56.0; UX decisions 107 to 110, his answer 8). Add to effort
list (Enter), Not a term (X, for the whole effort), Skip (N), Later (L); Not a term on this page only is the smaller
second choice. While the Candidate box differs from what was read, the four read Fix and...: one press saves the corrected
read where a fixed read is saved when a term is added on the list's card (acrpart.read_as: the PC's misread rules and the
effort's training data, for a read from a picture) and makes the decision on the corrected term. After each press one
line with Undo says what happened, both things when there were two. Rules only (No AI); nothing leaves the PC."""
import acrlater as LT
import acrpages as AG
import diag
from . import acrpdfview as PD, findgrip as _GR

# kind: (the words, the words once the Candidate differs, the key)
WORDS = {"add": ("Add to effort list", "Fix and add to effort list", "Enter"),
         "not": ("Not a term...", "Fix and mark Not a term", "X"),   # 4.188.1: it asks why
         "skip": ("Skip", "Fix only: decide it after", "N"),     # SF8 (4.167.4): fix, not on the list
         "later": ("Tag: Author Review", "Fix and mark for author review", "R")}   # 4.212.0 (AM3, C22)    # SF18 (4.168.1; his words 2026-12-09:
                                                                         # "I don't need Later Come back to it")
ORDER = ("add", "not", "skip", "later")
REVIEW_TIP = ("With a meaning picked or typed: adds it with the meaning picked and marks it Author review, for its author to "
              "confirm. With none: marks the find for author review and leaves it to decide")
HERE = "Not a term on this page only"
TAKE_OFF = "Take the mark off"
SAVED_BOTH = " The corrected read is saved on this PC and in the training data."
SAVED_PC = " The corrected read is saved on this PC."
WAIT_FOR_FIX = ("doc", "misread", "ordinary", "excl_effort", "excl_every", "excl_only")
FIX_FIRST = "Clear Edit the find first: a fixed read goes with Fix and mark Not a term or the other Fix and... buttons"
FIX_HINT = "Type it, or highlight it on the page. The corrected read is kept, and the decision is made on the corrected term."


UNTAG = "Remove tag for Author Review"       # 4.212.0 (AM3; his words C22, 2026-12-16 18:19 MT: "Once tagged for Author Review,
                                              # this menu item changes to allow the user to Remove tag for Author Review")


def tagged(s, ws, terms):
    """Whether every term is tagged for author review: marked so while still to decide, or in the list with the mark."""
    import acrreview as AR
    return bool(terms) and all(LT.reason_of(s, t) == "author" or AR.is_marked(ws, t) for t in terms)


def untag(op, f):
    """Remove tag for Author Review: the mark comes off (still to decide, or in the list); Undo puts it back."""
    import acrreview as AR
    s, ws, terms = op.session, __import__("skqt.programdocpick", fromlist=["x"]).ws_of(op.page.host), list(f.terms)
    was = LT.unmark(s, terms)
    had = {t: AR.marked(ws).get(t) for t in terms}
    for t in terms:
        AR.clear(ws, t)

    def back():
        LT.put_back(s, was)
        AR.put_back(ws, [fl for fl in had.values() if fl is not None])
    words = ", ".join(terms[:4]) + ("..." if len(terms) > 4 else "")
    diag.activity("acronym_page_untag_review", n=len(terms))
    return op.decided("", undo=back, move=False, line=f"{words}: the Author Review tag is taken off.")


def label(kind, fixed=False):
    w = WORDS[kind]
    return w[1] if fixed else w[0]      # 4.187.12: no key in the words (his words, 2026-12-15)


def candidate(f):
    """The corrected read typed in the Candidate box, or "" when it is what was read (or there is no box)."""
    box = getattr(f, "cand", None)
    if box is None or len(getattr(f, "terms", [])) != 1:
        return ""
    try:
        right = " ".join(box.text().split())
    except RuntimeError:
        return ""
    return right if right and right != f.terms[0] else ""


def longer(term, right):
    """4.221.0 (EF1): the find edited to a longer term that holds it as a piece (SDS to 18 SDS), not a misreading."""
    import acrheld as H
    return bool(term and right and right != term and H._piece_at(right, term))


def relabel(f):
    """The four buttons' words follow the Candidate box; this page only waits while a fix is typed (it takes no fix)."""
    fixed = bool(candidate(f))
    grow = fixed and longer(f.terms[0], candidate(f))     # EF1: a longer term is no fix of a reading: the plain words
    for k, b in getattr(f, "four", {}).items():
        words = UNTAG if k == "later" and getattr(f, "review_on", False) and not fixed else label(k, fixed and not grow)
        if hasattr(b, "na"):                               # CS-A (4.282.0): Author review is a tile, its word short
            from . import cardrows as CR
            CR.review_words(b, "untag" if words == UNTAG else "fix" if fixed and not grow else "tag", words,
                            ("Takes the Author Review tag off" if words == UNTAG else REVIEW_TIP)
                            + __import__("keys").tip("acr:review"))
        else:
            b.setText(words)
    if getattr(f, "fix_add", None) is not None:
        f.fix_add.setText(f"Add {candidate(f)} to effort list" if grow else label("add", True))
    if getattr(f, "fix_hint", None) is not None:
        f.fix_hint.setText(f"{f.terms[0]} inside {candidate(f)} is part of it everywhere in this effort; {f.terms[0]} "
                           "written alone is still found." if grow else FIX_HINT)
    from . import notwhy as NW
    from . import cardtiles as CT
    for k, b in (getattr(f, "why", None) or {}).items():   # 4.220.0: this document takes no fix either; MR-A (4.276.0,
        if k in WAIT_FOR_FIX and not getattr(b, "na", None) and k != "excl_only":   # call d): nor Misread, Ordinary word
            if fixed:                                      # or the Exclusion lists, which would put the misread itself on
                CT.grey(b, FIX_FIRST)                      # a shared list. CS-A: a tile not for this find stays greyed
            else:
                CT.ungrey(b, NW.SAYS[k][1])
    from . import exclask as XA
    for k, b in (getattr(f, "fix_excl", None) or {}).items():    # WX-A (4.277.0): the corrected or longer term
        book = k != "effort" or XA.has_book(getattr(getattr(f, "op", None), "session", None))
        if fixed and book:                                 # CS-A: greyed in place until a term is typed (was hidden)
            CT.ungrey(b, (EXCL_TIP[k] + (GROW_TIP if grow else READ_TIP)).format(right=candidate(f), term=f.terms[0]))
        else:
            CT.grey(b, EXCL_WAIT if book else "this effort has no workbook yet (its Exclusion List tab is in it)")
    if getattr(f, "b_here", None) is not None:
        if fixed:
            CT.grey(f.b_here, "clear Edit the find first: a fixed read goes with Fix and mark Not a term or the other "
                              "Fix and... choices")
        else:
            CT.ungrey(f.b_here, "Only on this page. The term stays a find everywhere else in the effort")
    return fixed and not grow                             # EF1: True only for a fix of a reading


# ------------------------------------------------------------------ the fix
def fix(op, term, right, box=None, sample=True):
    """Saves the corrected read and lists the corrected term at the find's places. Returns (sentence, undo function).
    The misread term becomes part of the corrected one where the corrected one holds it (DC in DC-RVM); otherwise it is
    Not a term in this effort, and a read from a picture is kept for every later scan on this PC (ocrfixes) and as a
    training sample of the effort (efftrain; not when sample is False: RB-A keeps its own line from a resized box)."""
    import acrmore as AM
    import acrparts as APS
    import efftrain as ET
    from . import acrextras as AX
    from . import acrselbar as SB
    s = op.session
    d = s.results.get(term) or {}
    created = right not in s.results
    had_place = op.key in ((s.results.get(right) or {}).get("locations") or [])
    grow = longer(term, right)
    import copy
    import acrheld as H
    snap = {p: copy.deepcopy(v) for p, v in s.results.items() if grow and p != right and H._piece_at(right, p)}
    AM.add_manual(s, right, AG.type_of(d) or "Acronym", "", document=op.key, to=("results",))
    if created and right in s.results and not grow:
        s.results[right]["locations"] = sorted(set(d.get("locations") or []) | {op.key})
        s.results[right]["count"] = d.get("count", 0)
    undo = []
    if created:
        undo.append(lambda: AM.remove_manual(s, right))
        import acrsought as SO                             # 4.297.0 (FP-A): the term typed is boxed wherever it is written
        undo.append(SO.seek(s, right))
    elif not had_place:
        undo.append(lambda: (s.results.get(right) or {}).get("locations", []).remove(op.key)
                    if op.key in (s.results.get(right) or {}).get("locations", []) else None)
    if grow:                  # EF1 (4.221.0): only the finds inside the longer term move to it, never SDS written alone
        undo.append(lambda: s.results.update(copy.deepcopy(snap)))
        H.use(s)
        if term not in H.hold_now(s, right):     # no text kept from the read (the app was started after it): this page
            here = [l for l in d.get("locations", []) if AG.place_of(l) == op.key]
            if here and APS.set_part(s, term, right, places=here):
                undo.append(lambda: APS.clear_part(s, term))
        said = (f" {term} inside {right} is part of it everywhere in this effort." if s.effort is not None and H.holds(right)
                else f" {term} is part of {right} here.")
    elif term in right and APS.set_part(s, term, right):
        undo.append(lambda: APS.clear_part(s, term))
        said = f" {term} is part of {right} here."
    else:
        said = f" {term} is read as {right} in this effort."
        if PD.pictured(op) or AX.in_pictures(d):
            import ocrfixes as OF
            try:
                OF.add(term, right, note="fixed on the Acronyms page")
                undo.append(OF.undo)
                said = SAVED_PC
            except PermissionError:
                op.page.host.status(__import__("app_gui").DB_LOCKED_MSG)
            sid = ET.sample_id("misread", term, right, op.key)
            root = ET._root(s)
            there = any(r.get("id") == sid for r in ET.load(root)) if root else True
            got = ET.add(s, "misread", term, right, [op.key], crop=SB.crop(op, box) if box else None) if sample else None
            if got is not None and not there:
                undo.append(lambda: ET.remove(s, sid))
                if said == SAVED_PC:
                    said = SAVED_BOTH
        was = AG.before(s, [term])
        if s.effort is None:
            s.exclude([term], True)
        else:
            s.set_status([term], "Not a term")
        undo.append(lambda: AG.undo_not_term(s, was))
    s.save()
    diag.activity("acronym_page_fixed")

    def back():
        for fn in reversed(undo):
            try:
                fn()
            except Exception:  # noqa: BLE001  take back what can be taken back
                diag.swallowed()
        s.save()
    return said, back


def already(s, t):
    """The sentence when a corrected term is decided in this effort already, or ""."""
    d = s.results.get(t) or {}
    st = AG.state_of(d)
    if AG.shown_state(d) != st:                          # 4.317.0
        from . import findlabel as FL
        return f"{t} is already left out. {FL.main(s, t)[1]}."
    if st in ("list", "tied"):
        return f"{t} is already in the effort list."
    if st == "not":
        return f"{t} is already Not a term in this effort."
    return ""


# ------------------------------------------------------------------ the presses
def _not_term(s, terms):
    if s.effort is None:
        s.exclude(terms, True)
    else:
        s.set_status(terms, "Not a term")


def press(op, f, kind, reason=None, note=""):
    """One of the four on the card for one find or several. Returns the line said."""
    from . import acrmove as MV
    from . import acrselbar as SB
    s = op.session
    terms = list(f.terms)
    right = candidate(f)
    import acrmore as AM                                  # 4.187.10: "GB (Gb)" typed is GB, also written Gb
    right, alt = AM.written(right) if right else ("", "")
    if alt and terms and terms[0] in (right, alt):        # the find is one of the two writings: no reading to fix
        terms, right = [right], ""
        if kind == "add" and right not in s.results:      # GB itself was never found: it is added as a term by hand
            AM.add_manual(s, terms[0], document=getattr(op, "key", "") or "", to=("results",))
    elif right == (terms[0] if terms else None):
        right = ""
    extra, back_fix, reviewed, back_num = "", None, False, None
    if right:
        x = op.selected()[0] if op.selected() else {}
        extra, back_fix = fix(op, terms[0], right, x.get("box"), sample=_GR.resized(op, x) is None and not x.get("cut"))
        back_fix = _and(back_fix, _GR.train(op, f, terms[0], right))      # RB-A: the line from the resized box
        back_fix = _and(back_fix, __import__("acrfixbox").keep_new(op, right, x, _GR.box_of(op, x)) if _GR.resized(op, x)
                        else __import__("acrfixbox").keep(op, right, x))
        terms = [right]
    elif op.selected() and _GR.resized(op, op.selected()[0]):     # 4.316.0: the same letters in a new box: the box is kept
        x = op.selected()[0]
        back_fix = __import__("acrfixbox").keep_new(op, x["term"], x, _GR.box_of(op, x))
    words = ", ".join(terms[:4]) + ("..." if len(terms) > 4 else "")
    if kind == "skip":
        if back_fix is None:
            return MV.skip(op) and ""
        line = f"{words} stands as a find to decide." + extra
        return op.decided("", undo=back_fix, line=line.strip())
    said = already(s, terms[0]) if right else ""
    was = AG.before(s, terms)
    marks = LT.marks(s)
    was_mark = {t: marks.get(t) for t in terms}
    if said:
        line = said
    elif kind == "add":
        typ = SB.chosen_type(f)
        if typ:
            AG.set_type(s, terms, typ)
        if len(terms) == 1:
            s.add(terms, SB.definition_of(f))
        else:
            import acrsuggest as AS
            for t in terms:
                sg = __import__("acrdoubt").here_first(s, t, op.key, AS.suggestions(s.results.get(t) or {}))
                s.add([t], sg[0]["definition"] if sg else "")
        diag.activity("acronym_page_added", n=len(terms))
        __import__("acrdoubt").added(s, terms, op.key)       # 4.348.0 (HP-A): it answers for the document he added it from
        nline, back_num = __import__("docnumbers").on_add(s, terms, getattr(s.effort, "name", "") if s.effort else "")
        line = f"{words} added to the effort list." + nline       # 4.275.0 (DN-A): and its numbers left out
        if alt and len(terms) == 1 and AM.make_alt(s, alt, terms[0]):
            line += f" {alt} is another way of writing it: lists show {terms[0]} ({alt})."
        if not right:
            back_fix = _and(back_fix, confirmed(op))      # LR1 (4.165.0): the reader read it right
    elif kind == "not":
        _not_term(s, terms)
        diag.activity("acronym_page_not_term", n=len(terms))
        line = f"{words} marked Not a term in this effort. It will not be offered here again."
    elif kind == "later" and reason == "author" and len(terms) == 1 and hasattr(f, "picked") and SB.definition_of(f):
        typ = SB.chosen_type(f)                           # 4.168.3 (AR1; his words 2026-12-09 11:19 MT: "set a definition for
        if typ:                                           # an item and tag it as author review"): added with the meaning
            AG.set_type(s, terms, typ)                    # picked, and marked for its author to confirm
        dfn = SB.definition_of(f)
        s.add(terms, dfn)
        __import__("acrdoubt").added(s, terms, op.key)
        import acrreview as AR
        ws = __import__("skqt.programdocpick", fromlist=["x"]).ws_of(op.page.host)
        AR.mark(ws, terms[0], dfn, (s.results.get(terms[0]) or {}).get("locations") or [])
        LT.unmark(s, terms)
        reviewed = True
        diag.activity("acronym_page_author_review", n=1)
        nline, back_num = __import__("docnumbers").on_add(s, terms, getattr(s.effort, "name", "") if s.effort else "")
        line = f"{words} added to the effort list as {dfn[:60]}, marked Author review." + nline
    else:
        reason = reason or LT.DEFAULT
        LT.mark(s, terms, reason, note)
        diag.activity("acronym_page_later", n=len(terms))
        line = LT.notice(words, reason)
    if kind in ("add", "not") and not said:
        LT.unmark(s, terms)

    def back():
        if not said and (kind in ("add", "not") or reviewed):
            AG.undo_not_term(s, was)
        if reviewed:
            __import__("acrreview").clear(__import__("skqt.programdocpick", fromlist=["x"]).ws_of(op.page.host), terms[0])
        LT.put_back(s, was_mark)
        if back_fix is not None:
            back_fix()
        if back_num is not None:
            back_num()
        s.save()
    return op.decided("", undo=back, line=(line + extra).strip())


def _and(a, b):
    if a is None or b is None:
        return a or b
    return lambda: (b(), a())


def confirmed(op):
    """LR1 (4.165.0, claude/stationkeeper-acronyms-direction.md): Add on a find the reader read from a picture is a
    confirmed reading: its crop and text are kept with the effort's training samples (kind "confirmed"), so the reader
    is taught what it reads right as well as what it misreads. A find typed in the document (no reading) keeps nothing.
    Returns the undo, or None when nothing was kept."""
    import efftrain as ET
    from . import acrselbar as SB
    s = op.session
    if not PD.pictured(op):
        return None
    root = ET._root(s)
    have = {r.get("id") for r in ET.load(root)} if root else set()
    new = []
    for x in op.selected():
        if x.get("conf") is None or not x.get("box") or x.get("cut"):   # 4.297.0: a part's share of a box is no reading
            continue
        got = ET.add(s, "confirmed", x["term"], x["term"], [op.key], crop=SB.crop(op, _GR.box_of(op, x)))  # RB-A
        if got is not None and got["id"] not in have:
            have.add(got["id"]); new.append(got["id"])
    if not new:
        return None
    diag.activity("acronym_reading_confirmed", n=len(new))
    return lambda: [ET.remove(s, sid) for sid in new]


def here(op, terms):
    """Not a term on this page only (what X did from 4.26.1): the term stays a find everywhere else."""
    import acrplace as AP
    s = op.session
    took = AP.not_here(s, terms, op.key)
    words = ", ".join(terms[:4]) + ("..." if len(terms) > 4 else "")
    diag.activity("acronym_page_not_term_here", n=len(terms))
    return op.decided("", undo=lambda: AP.undo(s, took), line=f"{words} marked Not a term on this page only.")


def misread(op, f, finds):
    """MR-A (4.276.0, open item 219; his cards 2026-12-21 15:55 MT: "Ignore it, keep the picture", "First on the Never a
    term row"): a read that is wrong and not worth fixing. Each term picked is Not a term in this effort; nothing goes
    on the Ordinary Words list, an Exclusion list, the Not text list or this PC's misread fixes. Each find's picture is
    kept as a misread line with the right text blank in the effort's training samples (efftrain.add checks that training
    data may be kept), so it waits in the Training library and teaches only once Fix the text there fills it. Undo takes
    the mark and the lines back."""
    import efftrain as ET
    from . import acrselbar as SB
    s = op.session
    terms = list(dict.fromkeys(x["term"] for x in finds)) or list(f.terms)
    root = ET._root(s)
    have = {r.get("id") for r in ET.load(root)} if root else set()
    kept, new = 0, []
    for x in finds:
        crop = SB.crop(op, x.get("box")) if x.get("box") and not x.get("cut") else None
        got = ET.add(s, "misread", x["term"], "", [op.key], crop=crop) if crop is not None else None   # no picture, no line
        if got is not None:
            kept += 1
            if got["id"] not in have:
                have.add(got["id"]); new.append(got["id"])
    was = AG.before(s, terms)
    marks = LT.marks(s)
    was_mark = {t: marks.get(t) for t in terms}
    _not_term(s, terms)
    LT.unmark(s, terms)
    s.save()
    diag.activity("acronym_page_misread", n=len(terms))
    words = ", ".join(terms[:4]) + ("..." if len(terms) > 4 else "")
    line = f"{words}: misread, ignored in this effort."
    if kept:
        line += " Its picture is in the Training library." if kept == 1 else " Their pictures are in the Training library."

    def back():
        AG.undo_not_term(s, was)
        LT.put_back(s, was_mark)
        for sid in new:
            ET.remove(s, sid)
        s.save()
    return op.decided("", undo=back, line=line)


def doc_name(op):
    """The document of the page in view, or "" (4.220.0)."""
    import acrplace as AP
    key = getattr(op, "key", None)
    return AP.doc_of(key) if key else ""


def in_doc(op, terms):
    """4.220.0: Not a term anywhere in this document (in later scans of it too); a find in the effort's other documents."""
    import acrplace as AP
    s, name = op.session, doc_name(op)
    took = AP.not_in_doc(s, terms, name)
    words = ", ".join(terms[:4]) + ("..." if len(terms) > 4 else "")
    diag.activity("acronym_page_not_term_doc", n=len(terms))
    return op.decided("", undo=lambda: AP.undo(s, took), line=f"{words} marked Not a term in {name.replace('From our drafts: ', '', 1)}.")


def take_off(op, terms):
    """Take the mark off (Later): the term is to decide again, here and in the counts."""
    s = op.session
    was = LT.unmark(s, terms)
    words = ", ".join(terms[:4])
    return op.decided("", undo=lambda: LT.put_back(s, was), line=f"{words}: the mark for later is taken off.", move=False)


def _say(op, text):
    try:
        op.page.host.status(text)
    except Exception:  # noqa: BLE001  a page with no host (tests)
        diag.swallowed()


def exclude(op, f, where):
    """4.189.0 (EL2; his card EX5, 2026-12-14 18:02 MT: "One button, effort or every effort"; his words 20:58 MT:
    "Remove Leave out always. I think this is going to be replaced by my updated approach that includes the exclusion
    list"): Add to exclusion list on the card. where "effort" (the effort's own list) or "every" (the shared workbook),
    with the meaning chosen on the card (4.277.0, his card 2026-12-21 16:20 MT: "Yes, and nothing pre-picked": clicked,
    + Also'd or typed; the first known meaning the card opens with is not saved unless clicked). The move goes on to the
    next find; Undo takes them off again."""
    import acrskip as SK
    import exclusionlists as XL
    s = op.session
    terms = list(f.terms)
    from . import decidecard as DD
    said = DD.chosen_text(f)                                 # 4.277.0: clicked, + Also'd or typed; never a first guess
    meanings = {terms[0]: said} if len(terms) == 1 and said else {}
    try:
        added, locked = SK.exclude(s, terms, where, meanings)
    except FileNotFoundError:                                 # the effort has no workbook yet
        _say(op, NO_BOOK)
        return None
    if locked:
        _say(op, locked_says(where))
        if not added:
            return None
    import docnumbers as DN                                   # 4.275.0 (DN-A): a number wrote its letters' rule, KF#
    nums = [DN.rule_letters(a) for a in added if DN.rule_letters(a)]
    kept = {n: DN.hold_now(s, n) for n in nums}
    plain = [a for a in added if not DN.rule_letters(a)]
    words = ", ".join(plain[:4]) + ("..." if len(plain) > 4 else "")
    if where == "effort":
        diag.activity("acronym_page_excluded_effort", n=len(added))
    elif where == "ordinary":
        diag.activity("acronym_page_ordinary_word", n=len(added))
    else:
        diag.activity("acronym_page_excluded_every", n=len(added))

    def back():
        try:
            SK.unexclude(s, added, "every" if where == "ordinary" else where)
        except PermissionError:
            _say(op, locked_says(where))
        for was in kept.values():
            DN.put_back(s, was)
    line = " ".join(([f"{words}: {WHERE_SAYS[where]}"] if plain else []) + [DN.says(DN.count(s.results, n), n, where) for n in nums])
    return op.decided("", undo=back, line=line or f"{', '.join(terms[:4])}: {WHERE_SAYS[where]}")


def only_label(f):
    """4.280.0 (OM1): Exclusion list: only as <the meaning chosen>, or None when none is chosen."""
    from . import decidecard as DD
    m = DD.chosen_text(f, decided=False)
    if not m:
        return None
    return "Exclusion list: only as " + (m if len(m) <= 34 else m[:33].rstrip() + "...")


ONLY_NONE = "Pick or type a meaning above first: the term is left out only where it reads as that meaning"


def exclude_only(op, f):
    """4.280.0 (OM1; his words 2026-12-21 16:23 MT: "define something like IL for Illinois and add it with that definition
    of Illinois to the Exclusion list. However, there may be another definition for IL I will want to keep and have it
    come up as a candidate"; his cards: "Leave out where it reads as Illinois", "Its own button on the card", "Spelled
    out, plus addresses"): the term on the Only as one meaning list with the meaning chosen on the card, the effort's
    own when it has a workbook (Move to every effort is for later), else the shared one. Its places that read as the
    meaning leave To decide at once; Undo takes the row off and puts them back."""
    import acronlyas as OA
    from . import decidecard as DD
    from . import exclask as XA
    s = op.session
    term, mean = (f.terms or [""])[0], DD.chosen_text(f, decided=False)
    if not term or not mean:
        _say(op, ONLY_NONE)
        return None
    where = "effort" if XA.has_book(s) else "every"
    added, locked = OA.exclude(s, term, mean, where)
    if locked:
        _say(op, locked_says(where))
        return None
    diag.activity("acronym_page_excluded_only_as")
    out = len((s.results.get(term) or {}).get("only_as_out") or [])
    back = (lambda: OA.unexclude(s, term, mean, where)) if added else None
    line = (f"{term}: left out only as {mean}, on {'this effort' if where == 'effort' else 'the shared'} Exclusion List "
            f"({out} place{'' if out == 1 else 's'} read that way). Its other uses still come to decide.")
    return op.decided("", undo=back, line=line)


EXCL_WAIT = "type the corrected or longer term in the box first; it goes on the list you pick"
EXCL_FIXED = {"ordinary": "Ordinary word", "effort": "Exclusion list: this effort", "every": "Exclusion list: every effort"}
EXCL_TIP = {"ordinary": "{right} on the shared Ordinary Words list, never offered again in any effort.",
            "effort": "{right} on this effort's Exclusion List, not offered again here.",
            "every": "{right} on the shared Exclusion Lists, not offered again in any effort."}
GROW_TIP = " {term} inside it is part of it; {term} alone is still found."
READ_TIP = " {term} is read as {right}, and Not a term in this effort, as with any fixed read."


def excl_fixed(op, f, where):
    """WX-A (4.277.0; his words 2026-12-21 16:06 MT: "grab the whole EX- and the numbers, tell it that this is the read
    and send it to the Exclusion list of my choice"; his card 16:09 MT: "In the Edit the find panel"; his words 16:28 MT:
    "I need to be able to fix a read too and mark it as an ordinary word, add to exclusion list"): what Edit the find
    holds, a longer term or a fixed read, goes on the list picked (where "ordinary", "effort" or "every") after the fix:
    a longer term holds the find as a part (the find alone stays a find); a fixed read leaves the misread Not a term in
    the effort, as any fix. Undo takes both back."""
    import acrskip as SK
    s = op.session
    term, right = (f.terms or [""])[0], candidate(f)
    if not right:
        return None
    x = op.selected()[0] if op.selected() else {}
    said, back_fix = fix(op, term, right, x.get("box"), sample=_GR.resized(op, x) is None and not x.get("cut"))
    back_fix = _and(back_fix, _GR.train(op, f, term, right))          # RB-A: the line from the resized box
    try:
        from . import decidecard as DD
        mean = DD.chosen_text(f, decided=False)              # 4.277.0: a meaning chosen on this card goes with it
        added, locked = SK.exclude(s, [right], where, {right: mean} if mean else {})
    except FileNotFoundError:                                 # the effort has no workbook yet
        back_fix(); _say(op, NO_BOOK)
        return None
    if locked and not added:
        back_fix(); _say(op, locked_says(where))
        return None
    diag.activity("acronym_page_excluded_fixed", n=len(added))

    def back():
        try:
            SK.unexclude(s, added, "every" if where == "ordinary" else where)
        except PermissionError:
            _say(op, locked_says(where))
        back_fix()
    return op.decided("", undo=back, line=f"{right}: {WHERE_SAYS[where]}{said}")


def locked_says(where):
    """The workbook that is open in Excel, by name."""
    import exclusionlists as XL
    if where == "effort":
        return "The effort's workbook is open in Excel. Close it there, then try again."
    return XL.ORDINARY_LOCKED if where == "ordinary" else XL.LOCKED


WHERE_SAYS = {"effort": "on this effort's Exclusion List. Not offered again in this effort.",
              "every": "on the shared Exclusion Lists. Not offered again, in any effort.",
              "ordinary": "an ordinary word, on the shared Ordinary Words list. Not offered again, in any effort."}   # 4.233.0
NO_BOOK = "This effort has no workbook yet, so it has no Exclusion List of its own. Use Every effort."


def excl_off(op, f):
    """4.192.0 (EL3): Take off exclusion list on the card: off whichever list holds it; Undo puts each row back as it
    was, on the list it came off."""
    import acrskip as SK
    s = op.session
    where = _where_of(s, f.terms)
    rows, locked = SK.take_rows(s, list(f.terms))
    if locked:
        _say(op, locked_says(where))
        if not rows:
            return None
    gone = list(dict.fromkeys(r["term"] for _w, _t, r in rows))
    still = [t for t in f.terms if (s.results.get(t) or {}).get("excluded")]
    words = ", ".join(gone[:4])

    def back():
        if SK.put_rows(s, rows):
            _say(op, locked_says(where))
    line = f"{words}: taken off the exclusion list." + (" It comes back to decide at the next reading." if still else "")
    return op.decided("", undo=back, line=line, move=False)


def _where_of(s, terms):
    import exclusionlists as XL
    ws = [XL.where_left_out(t, s) for t in terms]
    return "effort" if any(w and w[0] == "effort" for w in ws) else "every"


BOTH_LOCKED = "A workbook is open in Excel (the effort's or Exclusion Lists.xlsx). Close it there, then try again."


def move_every(op, f):
    """4.192.0 (EL3; his words 2026-12-14 18:01 MT: "I may want to move them to the global later"): Move to every
    effort on the card; Undo puts the rows back on the effort's list as they were."""
    import acrskip as SK
    s = op.session
    moves, locked = SK.move_every(s, list(f.terms))
    if locked:
        _say(op, BOTH_LOCKED)
        if not moves:
            return None
    words = ", ".join(r["term"] for _t, r, _a in moves[:4])

    def back():
        if SK.move_back(s, moves):
            _say(op, BOTH_LOCKED)
    return op.decided("", undo=back, line=f"{words}: moved to the shared Exclusion Lists, for every effort.", move=False)
