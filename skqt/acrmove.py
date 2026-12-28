"""Decide and move on (4.56.0; UX decisions 19 with Q7, and 107). After Add to effort list (Enter), Not a term (X),
Skip (N), Later (L) or Not a term on this page only, the next find to decide after the one just handled is selected, in
the page's reading order, and its card opens. A find whose term is decided, marked Later or skipped in this pass is
stepped past. None left on the page: the next page with finds to decide, its first find once the page has loaded.
Only marked finds left (4.169.2; his words 2026-12-10: "selects an item to review even though the list says nothing
needs a decision"): none is opened; the line counts them. Nothing left: the page stays and says so.

Skip is for this pass only: the skipped finds are kept in memory until the scan or the document picked changes, or
until nothing else is left ("You have been through every find. N still to decide.").

After every press one line with Undo says what happened (both things after a fix); Undo takes it all back and selects
that find again. Rules only (No AI); nothing leaves the PC."""
import html

import acrdoubt as DB
import acrlater as LT
import acrpages as AG
import diag
from . import acrordinaryui as OU
from . import parttabs as PT

ONLY_LATER = "Only finds marked for later are left."
MARKED_LEFT = "Nothing else to decide. Marked: {words}. Click one on its page to open it."
NOTHING = "Nothing to decide, as of the last scan."
SKIPPED_LEFT = "Nothing else to decide. {n} skipped on their pages (gray): click one to decide it."


def _say(op, text):
    op.said = text
    try:
        op.page.host.status(text)
    except Exception:  # noqa: BLE001  a host with no status line (tests)
        diag.swallowed()
    return text


def order_of(x):
    """A find's place in the page's reading order: top to bottom, left to right (a picture), or where it starts (text)."""
    if "box" in x:
        return (round(x["box"][1] / 12), x["box"][0], 0)
    return (0, (x.get("span") or (0, 0))[0], 0)


def skipped(op):
    return op.__dict__.setdefault("skip_pass", set())


def unboxed(op):
    """The pages passed in this pass because none of their finds to decide is boxed on the page (the page reader did not
    find the term where the scan did, or the file is not on this PC)."""
    return op.__dict__.setdefault("nobox_pass", set())


def shown(op):
    """The pages Next to Decide has shown in this pass: once every page was shown, the likely ordinary words come (4.365.0)."""
    return op.__dict__.setdefault("shown_pass", set())


def clear_pass(op):
    skipped(op).clear()
    unboxed(op).clear()
    shown(op).clear()


def _open_here(op, i, later=False):
    """True when find i on the page shown is one to serve: shown, still to decide, not skipped in this pass; marked
    Later only when later is True (and then only those)."""
    s = op.session
    x = op.items[i]
    if x.get("behind") or x.get("taken") or not op.visible(i) or not x.get("term"):
        return False
    if not DB.open_at(s, op.key, x["term"]):               # 4.348.0 (HP-A): or a held place of a term on the list
        return False
    if (op.key, x["term"]) in skipped(op) or __import__("acrskiphere").has(s, op.key, x["term"]):
        return False
    if not later and x["term"] in OU.among(op.page):       # 4.365.0 (OG-A): likely ordinary words come last, in their group
        return False
    return (x["term"] in LT.marks(s)) == later


def next_here(op, after=None, later=False):
    """The index of the next find to serve on the page shown, after the order key given (round to the page's start
    once), or None."""
    idx = sorted((i for i in range(len(op.items)) if _open_here(op, i, later)), key=lambda i: order_of(op.items[i]))
    if not idx:
        return None
    if after is not None:
        for i in idx:
            if order_of(op.items[i]) > after:
                return i
    return idx[0]


def _pages(op):
    return [p for p in op.shown_pages()]


def _open_page(op, p, later=False):
    """True when the page has a term to serve: still to decide (or marked Later, with later), not skipped there."""
    mk, apart = LT.marks(op.session), {} if later else OU.among(op.page)
    if p["key"] in unboxed(op):
        return False
    for t, st in p["terms"].items():
        if st != "decide" or t in apart or (p["key"], t) in skipped(op):
            continue
        if (t in mk) == later:
            return True
    return False


def next_page(op, later=False, but=()):
    pgs = _pages(op)
    keys = [p["key"] for p in pgs]
    k = keys.index(op.key) + 1 if op.key in keys else 0
    for p in pgs[k:] + pgs[:k]:
        if p["key"] != op.key and p["key"] not in but and _open_page(op, p, later):
            return p["key"]
    return None


def next_press(op):
    """Next to Decide: the next page with a term to decide, its first find selected. 4.365.0 (OG-A; his card 2026-12-27: "Last,
    after the other terms"): once every such page was shown, the likely ordinary words' group opens, and the next press
    starts again at the first page."""
    group = bool(OU.here(op.page))
    if group:
        shown(op).add(op.key)
    nxt = next_page(op, but=shown(op) if group else ())
    if nxt:
        go_then(op, nxt, stay=True)
        return nxt
    if group:
        i = next_here(op)
        if i is not None and not op.sel and len(shown(op)) == 1:       # only the page showing has a term, not looked at yet
            serve(op, i)
            return op.key
        OU.last(op)
        return None
    _say(op, NOTHING if not any(p["to_decide"] for p in op.shown_pages()) else "No other page has finds to decide.")
    return None


def serve(op, i):
    op.select([i])
    op.into_view(i)                                  # SF18 (4.168.1): the view goes to it
    return i


def go_then(op, key, later=False, stay=False):
    """Show another page and select its first find to serve once it has loaded (a picture is read off the window's
    thread: the selection waits for it). stay: the person asked for this page (Next page with finds), so a page with
    nothing boxed is shown with a line saying so, not passed."""
    op.after_load = lambda: _first(op, later, stay)
    op.go(key)
    if op.state != "reading":
        return _loaded(op)
    return key


NOT_BOXED = "{n} to decide on {page} could not be boxed on the page. They are in Everything found."


def _first(op, later, stay=False):
    """The first find to serve on the page just shown. A page whose finds to decide are not boxed (nothing to select
    there) is passed, with a line saying so, and the move goes on to the next page: it never ends on a page with no card."""
    i = next_here(op, None, later)
    if i is not None:
        serve(op, i)
        if later:
            _say(op, ONLY_LATER)
        return i
    if op.state == "reading":
        return None
    here = next((p for p in _pages(op) if p["key"] == op.key), None)
    n = here["to_decide"] if here else 0
    if n:
        _say(op, NOT_BOXED.format(n=n, page=op.key))
    if stay:
        return None
    unboxed(op).add(op.key)
    nxt = next_page(op, later)
    if nxt:
        go_then(op, nxt, later)
    elif not later:
        _end(op)
    return None


def loaded(op):
    """Called when a page has been drawn (a picture painted, a passage shown)."""
    return _loaded(op)


def _loaded(op):
    fn, op.after_load = getattr(op, "after_load", None), None
    if fn is not None:
        try:
            fn()
        except RuntimeError:                       # the page closed meanwhile
            pass
    return op.key


def move_on(op, after):
    """From the find just handled (its order key): the next to serve here, then the next page, then the Later ones."""
    if op.session is None or not op.key:
        return None
    from . import acrlayout as AL
    if AL.doubts(op.page) is not None:                # 4.350.0 (HP-D): Doubtful is shown: the hardest one left is next
        t = AL.next_doubt(op.page, (getattr(op, "back_to", None) or (None,) * 3)[2])
        return op.show_term(t) if t else _say(op, "Nothing left in doubt.")
    i = next_here(op, after)
    if i is not None:
        return serve(op, i)
    nxt = next_page(op)
    if nxt:
        return go_then(op, nxt)
    return _end(op)


def _end(op):
    """No page is left with a find to serve in this pass: end the pass and say what is left; else the Later finds; else
    nothing is left. 4.365.0: the likely ordinary words' group is what comes last."""
    last = OU.last(op)
    if last:
        return last
    if skipped(op) or unboxed(op):                    # only skipped finds, or finds no page boxes, are left: the pass ends
        left = sum(p["to_decide"] for p in _pages(op))
        nobox = bool(unboxed(op)) and not skipped(op)
        clear_pass(op)
        if left:
            return _say(op, f"{left} still to decide could not be boxed on a page. They are in Everything found." if nobox
                        else f"You have been through every find. {left} still to decide.")
    marked = LT.counts(op.session)                    # 4.169.2: a find he marked (for author review) is one he has
    if any(marked.values()):                          # dealt with; it is counted here and never opened for him
        n_sk = sum(p.get("skipped", 0) for p in _pages(op))
        return _say(op, MARKED_LEFT.format(words=LT.words(0, marked).split(", ", 1)[1])
                    + (f" {n_sk} skipped on their pages (gray)." if n_sk else ""))
    n_sk = sum(p.get("skipped", 0) for p in _pages(op))          # SF18 (4.168.1): Skip is a decision, kept apart
    return _say(op, SKIPPED_LEFT.format(n=n_sk) if n_sk else NOTHING)


def handled(op):
    """The order key of the last selected find (where the move starts), or None."""
    xs = [op.items[i] for i in op.sel if i < len(op.items)]
    return max(order_of(x) for x in xs) if xs else None


def _nth_of(op, at):
    """(term, n): the find at order key at is the n-th of its term on the place in reading order (the same in the text
    view and on the pages, so Back finds it in either)."""
    x = next((x for x in op.items if order_of(x) == at), None)
    if x is None:
        return (None, 0)
    same = sorted((order_of(y) for y in op.items if y.get("term") == x.get("term")))
    return (x.get("term"), same.index(at))


def decided(op, msg="", undo=None, move=True, line=None):
    """Every decision ends here. line: the sentence for the line with Undo; undo: a function that takes the press back.
    Then the page and the list are drawn again and (move) the next find to decide is selected."""
    after = handled(op)
    if after is not None:                            # WP-A (4.288.0): Back returns to the find just decided
        op.back_to = (op.key, after) + _nth_of(op, after)
        getattr(op, "wp_back", None) is not None and op.wp_back.setVisible(True)
    if line is not None:
        op.undo = {"line": line, "fn": undo, "find": (op.key, after)} if undo is not None else None
        op.undo_lab.setText(html.escape(line) + (" <a href='u'>Undo</a>" if undo is not None else ""))
    undo, tabs = PT.answered(op, undo, move, line)   # 4.297.0 (FP-A): a part's or the full find's own answer
    if op.undo and line is not None and undo is not None:
        op.undo["fn"] = undo
    if msg and line is None:                         # 4.357.0 (I2): the line beside the page says it, once
        op.page.host.toast(msg)
    op.sel, op.new_text, op.new_area = [], "", None
    op.close_bar()
    PT.fresh(op)
    op.page.from_page = True                         # 4.30.3: the list behind this tab is built when it is opened
    try:
        op.page.fill()                               # the counts and this page (acrtabs.after_fill)
    finally:
        op.page.from_page = False
    if move and after is not None and PT.advance(op, tabs, after) is None:
        move_on(op, after)
    PT.catch_up(op)
    return msg or line or ""


def skip(op):
    """Skip (N), SF18 (4.168.1): a decision about this find, that term on this page, kept with the effort (acrskiphere):
    drawn gray, counted apart, not served again; Undo takes it back. The term stays to decide on its other pages."""
    import acrskiphere as SH
    s, key = op.session, op.key
    terms = list(dict.fromkeys(x["term"] for x in op.selected() if x.get("term")))
    added = SH.add(s, key, terms)
    diag.activity("acronym_page_skipped", n=len(terms))
    words = ", ".join(terms[:4]) + ("..." if len(terms) > 4 else "")
    return op.decided("", undo=lambda: SH.remove(s, key, added),
                      line=f"{words} skipped on this page. It stays to decide where else it is found.")


def undo_last(op):
    u = op.undo
    if not u:
        return 0
    n = u["fn"]() if u.get("fn") else 0
    if n == OU.KEPT:                                 # 4.365.0: it could not be taken back (it said why): Undo stays
        return 0
    op.undo = None
    op.undo_lab.setText("")
    op.page.fill()
    key, at = u.get("find") or (None, None)
    if key and at is not None:
        def back():
            if PT.undone(op, at) is not None:        # 4.297.0: on the tab it was decided on
                return
            idx = [i for i, x in enumerate(op.items) if order_of(x) == at and op.visible(i)]
            if idx:
                op.select(idx[:1])
        if op.key != key:
            op.after_load = back
            op.go(key)
            if op.state != "reading":
                _loaded(op)
        else:
            back()
    _say(op, "Taken back.")
    return n or 1
