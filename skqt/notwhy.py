"""Not a term... on the acronym decision card (4.188.1; his card, 2026-12-15: "One button that asks why"; his words that
day: "There is a differenc ebetween somethign found that isnt a term because it was read incorrectly, isnt text at all, or
is just a general word."). The button opens a short list in place of the card's middle, each reason with what it does
under it: Read wrong (Fix the reading), Not text (picture finds only), Add to exclusion list (4.189.0, EL2: this effort
or every effort; it was An ordinary word), Not a term in this effort, Not a
term on this page only; Back. 4.200.0 (XS-A, his card XS3 2026-12-15 11:16 MT: "Two headings, same words"): Read wrong
first, on its own; then the heading Not a term here (This page only, This effort: the term stays real, never on an
exclusion list; 4.220.0 adds This document between them); then the heading Never a term (Add to exclusion list, Not text: the scan's mistake). 4.218.0 (PW2, open
item 157; his words 2026-12-17 15:04 MT: "I don't see a way to say that it's not a term because it's part of an existing
word. For example, it detects A in the word Adjudicate"): Part of a word... under Not a term here, for one term: the word
it was read in (guessed from the reading, a split one joined), kept as a rule (acrskip, every effort on this PC) and the
find taken off this page; the term found anywhere else is decided as usual. 4.233.0 (NC1): the choices are rows on the
card itself, one click each, with no text under them (below). Rules only (No AI); nothing leaves the PC."""
import re
from . import design as D
import diag

# 4.233.0 (NC1; his card 2026-12-18 19:49 MT: "All on the card, one click"; his words that evening: "I have to click
# 'not a term,' and then I have to ... read through all of this text that explains what each button does. It's in a weird
# row in a list ... all the decisions and the subdecisions should live in the panel"): no Not a term... step and no text
# under the buttons. Two short rows on the card itself, each choice one click, what it does in its hover tip. This effort
# comes first (his words: "I'm almost always going to say for this effort"); Read wrong is Edit the find... on the card (4.221.0).
HERE_HEAD = "Not a term here"          # 4.200.0 (XS-A): a real term, not used as one in this place
NEVER_HEAD = "Never a term"            # the scan's mistake: an ordinary word, the exclusion list, or no text at all
TIP = "Not a term: one click, in the rows under Add"
SAYS = {
    "effort": ("This effort", "A part number, a name, a label: hidden from To decide in every document of this effort."),
    "doc": ("This document", "Every place in this document, in later scans of it too. It stays a find in the effort's "
                             "other documents."),     # 4.220.0 (his words 2026-12-17 15:26 MT)
    "here": ("This page only", "Only here. It stays a find everywhere else in the effort."),
    "inword": ("Part of a word...", "Read inside a longer word, like A in Adjudicate. Never found inside that word again, "
                                    "in every effort on this PC; found on its own, it is still a find."),
    "misread": ("Misread", "Read wrong, not worth fixing: ignored in this effort; its picture waits in the Training "
                           "library"),        # MR-A (4.276.0, his cards 2026-12-21 15:55 MT), call (c)
    "ordinary": ("Ordinary word", "WILL, OF, CAUTION: on the shared Ordinary Words list, never offered again in any effort, "
                                  "in any capitals. Not the exclusion list."),     # 4.233.0 (OW1)
    "excl_effort": ("Exclusion list: this effort", "On purpose: the Exclusion List tab of this effort's workbook, as "
                                                   "written. Its drafts skip it too."),
    "excl_every": ("Exclusion list: every effort", "On purpose: the shared Exclusion Lists beside Global Standards, as "
                                                   "written, for every effort and every PC that reads it."),
    "excl_only": ("Exclusion list: only as a meaning", "Left out only where it reads as the meaning picked or typed above: "
                                                       "the meaning spelled out with it, or a state code in an address. "
                                                       "Its other uses still come to decide."),   # 4.280.0 (OM1)
    "nottext": ("Not text", "Only lines or marks in the picture. Never read again in a picture on this PC."),
}


# CS-A (4.282.0; his card CS-Q1 2026-12-21 17:25 MT: "A: a row per kind, icons, color"): each choice is a tile, its icon
# over a short word (call b), its full name and what it does in the hover. The order on the row is fixed and a choice that
# does not apply to this find is greyed in its place (design item 1), so a tile is in the same spot on every card.
TILE = {"effort": ("effort", "This\neffort"), "doc": ("doc", "This\ndocument"), "here": ("page", "This\npage"),
        "inword": ("inword", "In a\nword"), "misread": ("misread", "Misread"), "nottext": ("nottext", "Not text"),
        "ordinary": ("ordinary", "Ordinary\nword"), "excl_effort": ("excl_effort", "Exclude:\nthis effort"),
        "excl_every": ("excl_every", "Exclude:\nall efforts"), "excl_only": ("excl_only", "Only as\nmeaning")}
# 4.318.0 (his card 2026-12-23 11:51 MT: "B. Big four, then the rest"): the four he uses most, large at the top; the rest
# under their headings, the words on one line. Edit the find joins the big row in cardrows.change_row.
BIG = {"effort": "Not in\nthis effort", "nottext": "Not\ntext", "ordinary": "Ordinary\nword"}
LINE = {"excl_effort": "Exclude: effort", "excl_every": "Exclude: all"}
HERE_KEYS = ("effort", "doc", "here", "inword")
NEVER_KEYS = ("misread", "nottext", "ordinary", "excl_effort", "excl_every", "excl_only")
WHY_NOT = {"doc": "this find is not in a document of the effort",
           "inword": "pick one find for this",
           "misread": "only for a find read from a picture or a scanned page",
           "nottext": "only for a find in a picture",
           "excl_effort": "this effort has no workbook yet (its Exclusion List tab is in it)",
           "excl_only": "pick one find for this"}


def _tiles(f, kind, keys, fns):
    """{key: its tile}, BIG or LINE."""
    from . import cardtiles as CT
    tiles = {}
    for k in keys:
        icon, words = TILE[k]
        name, says = SAYS[k]
        says += __import__("keys").tip("acr:not") if k == "effort" else ""    # 4.281.0: a key named only once set
        fn = fns.get(k)
        look = CT.BIG if k in BIG else CT.LINE
        b = CT.Tile(kind, icon, BIG.get(k) or LINE.get(k) or words.replace("\n", " "), name, says, fn, look)
        if k == "effort":                                  # away from its heading: a screen reader hears the whole choice
            b.heard = "Not a term: this effort"; b.setAccessibleName(b.heard)
        b.na = None
        if fn is None:
            b.na = WHY_NOT.get(k, "not for this find")
            CT.grey(b, b.na)
        tiles[k] = f.why[k] = b
    return tiles


def read_finds(items):
    """MR-A (4.276.0): the picked finds when every one was read from a picture or a scanned page (it has a reading
    confidence), else []: a find typed in a document has no misread."""
    return list(items) if items and all(x.get("conf") is not None for x in items) else []


def build(op, f, m, pictures, reads=()):
    """The big row, then the two rows, in the card's middle m (under Add and Author review). pictures: the picture finds of the one term
    picked (Not text); reads: the picked finds when all were read from a picture (Misread, first on Never a term)."""
    from . import acrdecide as DC, acrselbar as SB, cardtiles as CT, exclask as XA
    f.why = {}
    one = len(f.terms) == 1
    here = {"effort": lambda: DC.press(op, f, "not"),
            "doc": (lambda: DC.in_doc(op, f.terms)) if DC.doc_name(op) else None,
            "here": lambda: DC.here(op, f.terms),
            "inword": (lambda: part_word(op, f.terms[0])) if one else None}
    never = {"misread": (lambda: DC.misread(op, f, list(reads))) if reads else None,
             "ordinary": lambda: DC.exclude(op, f, "ordinary"),
             "excl_effort": (lambda: DC.exclude(op, f, "effort")) if XA.has_book(op.session) else None,
             "excl_every": lambda: DC.exclude(op, f, "every"),
             "excl_only": (lambda: DC.exclude_only(op, f)) if one else None,
             "nottext": (lambda: SB.not_text(op, pictures[0])) if pictures else None}
    made = {**_tiles(f, "here", HERE_KEYS, here), **_tiles(f, "never", NEVER_KEYS, never)}
    rest = lambda ks: [made[k] for k in ks if k not in BIG]  # noqa: E731
    f.big_row = CT.row(m, "here", "", [made[k] for k in BIG])
    f.here_row = CT.row(m, "here", HERE_HEAD, rest(HERE_KEYS))
    f.never_row = CT.row(m, "never", NEVER_HEAD, rest(NEVER_KEYS))
    f.b_here, f.b_doc, f.b_nottext = f.why.get("here"), f.why.get("doc"), f.why.get("nottext")
    f.excl = {k[5:]: f.why[k] for k in ("excl_effort", "excl_every") if k in f.why}
    f.b_only = f.why.get("excl_only")                       # 4.280.0 (OM1)
    f.why_w = None
    return f.why


def open_why(op, f):
    """Before 4.233.0 the reasons opened in place of the card; now they are on it. Kept for callers: nothing opens."""
    return None


def guess(op, term):
    """The word the picked find of the term sits in, from this page's reading (a split reading joined), else from its
    other places; "" when none is seen."""
    import wordparts as WP
    try:
        x = op.items[op.sel[0]] if op.sel else {}
        if x.get("term") == term and x.get("span") and getattr(op, "src_text", None):
            w = WP.around(op.src_text, *x["span"], term)
            if w:
                return w
        line = x.get("line") or ""
        for m in re.finditer(re.escape(term), line):
            w = WP.around(line, m.start(), m.end(), term)
            if w:
                return w
        return WP.guess(op.page, term)
    except Exception:  # noqa: BLE001  a page with no reading gives no guess; he types the word
        diag.swallowed()
        return ""


def ask_word(op, term, said):
    """The word, shown to correct or typed. None when he cancels."""
    from PySide6.QtWidgets import QInputDialog
    word, ok = QInputDialog.getText(op.page, "Part of a word", f"{term} was read inside this word (correct it if need be). "
                                    "It will not be found inside that word again:", text=said)
    return word if ok else None


def part_word(op, term):
    """Part of a word...: the rule kept (every effort on this PC), the find taken off this page, then the next find.
    Undo takes both back."""
    import acrskip as SK
    import acrplace as AP
    word = " ".join(str(ask_word(op, term, guess(op, term)) or "").split())
    if not word or word.casefold() == term.casefold() or term.casefold() not in word.casefold():
        return None
    s = op.session
    new = SK.add(term, word)
    took = AP.not_here(s, [term], op.key)
    diag.activity("acronym_card_part_of_word")

    def undo():
        if new:
            SK.remove(term, word)
        AP.undo(s, took)
    return op.decided("", undo=undo, line=f"{term} inside {word}: not found inside that word again, in every effort on "
                                          "this PC.")
