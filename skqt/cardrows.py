"""CS-A (4.282.0; claude/stationkeeper-acronyms-direction.md, "The decision card built for speed", design items 1, 3
and 4): the parts of the acronym decision card laid out for speed. His words, 2026-12-21 17:21 MT: "sometimes the window
changes size based on the content that's in it [...] a way to make that window remain the same size, so if somebody's
clicking it multiple times, the window doesn't change size and they could accidentally click on something".

notes(f, v)          the state line and warning lines in a box of one height on every card (it scrolls when a find has
                     more to say), so the meanings and the tiles under it never move from find to find
add_row(...)         Add to effort list (the card's one orange) with Author review (purple) beside it
change_row(...)      Change the term: Edit the find, Pick letters, Plural of, A form of, Wrong form of (blue tiles; Edit the find on the big row, 4.318.0)
fix_tiles(...)       Edit the find's own choices as tiles, so nothing is cut off at the default width
Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QScrollArea, QSizePolicy, QVBoxLayout, QWidget

from . import cardtiles as CT, design as D

NOTES_H = 36             # the state line and a warning line; more scrolls inside (4.296.0: 36, was 50)
MEANS_H = 84             # the meanings box, one height on every card (it scrolls); 4.296.0: 84 (was 128), the room goes between the tiles
REVIEW_WORDS = {"tag": "Author\nreview", "untag": "Remove\ntag", "fix": "Fix +\nreview"}
CHANGE_HEAD = "Change the term"
WHY_NOT = {"pick": "only for a find still to decide that holds letters or numbers to pick from",
           "plural": "pick one find for this", "edit": "pick one find for this"}


def notes(f, v):
    """A box of one height for the lines that differ from find to find. Returns its column."""
    sa = QScrollArea(); sa.setWidgetResizable(True); sa.setFrameShape(QFrame.NoFrame)
    sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    sa.setStyleSheet("QScrollArea{background:transparent}")
    inner = QWidget(); inner.setObjectName("cardNotes"); inner.setStyleSheet("QWidget#cardNotes{background:transparent}")
    col = QVBoxLayout(inner); col.setContentsMargins(0, 0, 0, 0); col.setSpacing(2)
    sa.setWidget(inner); sa.setFixedHeight(NOTES_H)
    v.addWidget(sa)
    f.notes = sa
    return col


def add_row(op, f, m, add_fn, review_fn, one):
    """Add to effort list and Author review on one row, the same height as a tile."""
    from . import acrdecide as DC
    r = QHBoxLayout(); r.setSpacing(8); r.setContentsMargins(0, 0, 0, 0)
    import keys as K
    add = D.button(DC.label("add"), "primary", add_fn, K.tip("acr:add").strip())   # 4.281.0: a key named only once set
    add.setFixedHeight(CT.TILE_H); add.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
    if not getattr(f, "held", None):
        add.setIcon(__import__("skqt.cardicons", fromlist=["x"]).icon("add", D.tokens()["go_fg"], D.tokens()["faint"]))
    r.addWidget(add, 1)
    if getattr(f, "held", None):                           # 4.348.0 (HP-A): Same Meaning, then Keep Both
        __import__("skqt.heldcard", fromlist=["x"]).buttons(op, f, r)
    words = "untag" if f.review_on else "tag"
    rev = CT.Tile("review", "review", REVIEW_WORDS[words], DC.UNTAG if f.review_on else DC.label("later"),
                  ("Takes the Author Review tag off" if f.review_on else DC.REVIEW_TIP if one else "") + K.tip("acr:review"),
                  review_fn)
    rev.na = None
    r.addWidget(rev)
    m.addLayout(r)
    return add, rev


def review_words(b, kind, name, says):
    """The Author review tile's word and hover for its state (tag, untag, fix)."""
    try:
        b.words, b.says = REVIEW_WORDS[kind], says
        b.setText(name); b.update()
    except RuntimeError:
        pass


def tile(kind, icon, words, name, says, fn, why=None, look=CT.LINE):
    b = CT.Tile(kind, icon, words if look == CT.BIG else words.replace("\n", " "), name, says, fn, look)
    b.na = None
    if fn is None:
        b.na = why or "not for this find"
        CT.grey(b, b.na)
    return b


def change_row(op, f, m, t, fix_fn):
    """Change the term, one find: Edit the find first (one of his three most-used), then Pick letters (call c), Redraw Box, Plural of,
    A form of, Wrong form of, and the one-press Misspelling of X? when there is one. 4.318.0: Edit the find is on the big row."""
    from . import acrselbar as SB, addparts as AP, redrawbox as RB, wrongform as WF
    s = op.session
    g = s.singular_guess(t)
    can_pick = AP.can_pick(s, t)
    import keys as K
    f.b_fix = tile("change", "edit", "Edit\nthe find", __import__("skqt.decidecard", fromlist=["x"]).FIX,
                   __import__("skqt.decidecard", fromlist=["x"]).FIX_TIP + K.tip("acr:fix"), fix_fn, look=CT.BIG)
    f.big_row.flow.addWidget(f.b_fix); f.big_row.tiles.append(f.b_fix)    # 4.318.0: one of the big four
    QWidget.setTabOrder(f.big_row.tiles[-2], f.b_fix)     # Tab goes along the big row, then down
    f.b_keep = tile("change", "pick", "Pick\nletters", AP.PICK,
                    "Only a part of what was read is the term: pick its letters and numbers, or type it",
                    (lambda: AP.pick(op, f, t)) if can_pick else None, WHY_NOT["pick"])
    if can_pick:
        f.keys["K"] = f.b_keep.click
    plural = SB.plural_label(t, g)
    tiles = [f.b_fix, f.b_keep,
             tile("change", "redraw", "Redraw\nbox", RB.NAME, RB.TIP, (lambda: RB.start(op, f)) if RB.can(op) else None, RB.WHY_NOT),
             tile("change", "plural", "Plural\nof...", plural, "This find is the plural of another term",
                  lambda: (op.page.plural(t, g or None), op.decided())),
             tile("change", "form", "A form\nof...", "A form of...", "Another way of writing a term already decided",
                  lambda: (op.page.form(t), op.decided())),
             tile("change", "wrong", "Wrong\nform of...", WF.WRONG, "Written wrong: the right form goes on the Global "
                  "Wall of Truth, and this one is flagged", lambda: WF.on_card(op, t))]
    f.b_quick = None
    for text, fn in WF.quick(op, t):                       # 4.249.0 (WT3): Misspelling of CDRL? one press
        right = text.rstrip("?").split(" of ")[-1]
        short = right if len(right) <= 9 else right[:8] + "."
        f.b_quick = tile("change", "spell", f"Spelling\nof {short}", text, "One press: opens the right form, filled in", fn)
        tiles.append(f.b_quick)
    f.choices = list(tiles)
    f.change_row = CT.row(m, "change", CHANGE_HEAD, tiles[1:])
    return f.change_row


def fix_tiles(op, f, col):
    """Edit the find's choices under Fix and add, as tiles in one row of kinds (design item 4): Not a term, Fix only,
    Author review, then Ordinary word and the two Exclusion lists for the corrected or longer term."""
    from . import acrdecide as DC, notwhy as NW
    f.fix_btns, f.fix_excl = {}, {}
    tiles = []
    for k, kind, icon, words, name in (("not", "here", "notterm", "Not a\nterm", "Fix and mark Not a term"),
                                       ("skip", "change", "fixonly", "Fix\nonly", "Fix only"),
                                       ("later", "review", "review", "Author\nreview", "Fix and mark for author review")):
        b = CT.Tile(kind, icon, words, name, DC.label(k, True).split("  ")[0] if k != "skip" else
                    "Saves the corrected read and leaves the term to decide",
                    lambda k=k: DC.press(op, f, k, "author" if k == "later" else None))
        f.fix_btns[k] = b; tiles.append(b)
    for k, icon, words in (("ordinary", "ordinary", "Ordinary\nword"), ("effort", "excl_effort", "Exclude:\nthis effort"),
                           ("every", "excl_every", "Exclude:\nall efforts")):
        b = CT.Tile("never", icon, words, DC.EXCL_FIXED[k], "", lambda k=k: DC.excl_fixed(op, f, k))
        b.na = None
        CT.grey(b, DC.EXCL_WAIT)
        f.fix_excl[k] = b; tiles.append(b)
    f.fix_row = CT.row(col, "change", "", tiles)
    return f.fix_row
