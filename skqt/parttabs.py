"""A tab for each part of a find on the Decision Card (4.297.0, FP-A; claude/stationkeeper-acronyms-direction.md, "Several
decisions on one find: a tab for each part"). His words, 2026-12-22 15:21 MT: "I want to be able to pick what I want to add
it to the list but I want to assign the full find as not a term or something. [...] being able to do more than one
assignment to finds or parts of finds". His card, 15:35 MT: "One card, a tab for each part".

Under the term, when the find has parts (split at a space, a slash or a hyphen): each part, the full find, and + Part (Pick
letters, for any other part). The whole card works on the lit tab; each press is one decision, and an answered tab shows a
check and its answer. After a part the next unanswered part is lit, then the full find, then the next find. The full find is
lit first, so a find he wants whole is one click, as before. A part he adds is looked for everywhere at once (acrsought); the
full find left unanswered is tied to the first part added and is not offered again. A part he only looks at is no find: its
record is there while its tab is lit (marked "tab") and goes with the card. The Quick Bar answers the find clicked, no tabs.
Rules only (No AI); nothing leaves the PC."""
import copy
import html
from types import SimpleNamespace

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QPushButton

import acrkeep as KP
import acrlater as LT
import acrpages as AG
import acrsought as SO
import diag
from . import design as D

MORE = "+ Part"
MORE_TIP = "Pick or type any other part of this find and decide it on its own"
FULL = "full"
CHECK = "\u2713"


# ------------------------------------------------------------------ which tabs a find has
def find_of(x):
    """The full find an item on the page belongs to: a part boxed inside it, or the find itself."""
    return (x.get("in_find") or x)["term"]


def parts_of(s, find, extra=()):
    got = KP.split_pieces(find) + SO.parts_of(s, find) + list(extra)
    return [p for p in dict.fromkeys(got) if p != find and p in find]


def _review(op, t):
    try:
        import acrreview as AR
        return AR.is_marked(__import__("skqt.programdocpick", fromlist=["x"]).ws_of(op.page.host), t)
    except Exception:  # noqa: BLE001  a page with no workspace (tests)
        diag.swallowed()
        return False


def answer(op, find, t):
    """The answer a tab shows, or "" while it has none."""
    s = op.session
    d = (s.results or {}).get(t)
    if d is None or d.get("tab"):
        return ""
    st = AG.state_of(d)
    if st == "list":
        return "Author review" if _review(op, t) else "Added"
    if st == "not":
        return "Not a term"
    if st == "tied":
        if t == find and t in SO.loose(s):
            return ""                                         # tied for him because he left it: no answer of his
        return f"Kept as {d['form_of']}" if d.get("form_of") else "Answered"
    mark = LT.marks(s).get(t)
    return ("Author review" if mark.get("reason") == "author" else "For later") if mark else ""


# ------------------------------------------------------------------ the tabs of the card about to open
def begin(op):
    """Called as a card is built: op.tabs for the find selected, or None (no parts, several finds, a part inside a longer
    find still to decide). The lit part gets a record of its own while it is lit."""
    want = op.__dict__.pop("_tabs_next", None) or {}
    op.tabs = None
    s, raw = op.session, [op.items[i] for i in op.sel if 0 <= i < len(op.items)]
    if s is None or not raw or any(not x.get("term") or x.get("whole") is not None for x in raw):
        return None
    if len({x["term"] for x in raw}) != 1:
        return None
    find = find_of(raw[0])
    if find not in s.results:
        return None
    extra = want.get("extra", []) if want.get("find") == find else []
    parts = parts_of(s, find, extra)
    if not parts:
        return None
    lit = want.get("lit") if want.get("find") == find else raw[0]["term"]
    if lit not in parts:
        lit = find
    T = SimpleNamespace(find=find, parts=parts, extra=list(extra), lit=lit, untied=None, lent=None, asked=want.get("find") == find)
    T.said = {t: answer(op, find, t) for t in parts + [find]}
    T.was = _keep(s, parts + [find])
    if lit == find and find in (getattr(s, "forms", None) or {}):
        d = s.results[find]                                   # opened again: to decide while its tab is lit
        T.untied = (s.forms[find], {k: d.get(k) for k in ("form_of", "alt_of", "status")})
        s.forms = {k: v for k, v in s.forms.items() if k != find}
        d.pop("form_of", None); d.pop("alt_of", None)
        d["status"] = "NEW CANDIDATE"
    elif lit not in s.results:
        rec = s.results[find]
        s.results[lit] = SO.make(s, lit, find)
        s.results[lit].update(locations=list(rec.get("locations") or []), count=rec.get("count") or 0, tab=True)
    elif lit != find and AG.state_of(s.results[lit]) == "decide":
        d = s.results[lit]                                    # a find by itself elsewhere: here too while its tab is lit
        T.lent = list(d.get("locations") or [])
        d["locations"] = list(dict.fromkeys(T.lent + list(s.results[find].get("locations") or [])))
    op.tabs = T
    return T


def closing(op):
    """The card goes: a part only looked at is no find, and a full find opened again without an answer is tied as it was."""
    T, op.tabs = getattr(op, "tabs", None), None
    if T is None:
        return
    s = op.session
    if (s.results.get(T.lit) or {}).get("tab"):
        s.results.pop(T.lit)
    elif T.lent is not None and T.lit in s.results:
        s.results[T.lit]["locations"] = T.lent
    d = s.results.get(T.find)
    if T.untied is not None and d is not None and T.find not in s.forms and AG.state_of(d) == "decide":
        base, had = T.untied
        s.forms = dict(s.forms, **{T.find: base})
        d.update({k: v for k, v in had.items() if v is not None})


def items(op):
    """The finds selected, as the lit tab's term: its own letters inside the full find's box."""
    raw = [op.items[i] for i in op.sel if 0 <= i < len(op.items)]
    T = getattr(op, "tabs", None)
    if T is None:
        return raw
    out = []
    for x in raw:
        if x["term"] != T.lit:
            full = x if x["term"] == T.find else x.get("in_find") or x
            x = full if T.lit == T.find else AG.cut(full, T.lit)
        out.append(x)
    return out


def on_part(op):
    """The lit tab is not the box selected on the page (its box is the full find's: it is not resized for the part)."""
    T = getattr(op, "tabs", None)
    return T is not None and bool(op.sel) and op.items[op.sel[0]]["term"] != T.lit


# ------------------------------------------------------------------ going to a tab
def _spot(op, find, at):
    """The index of the full find's box nearest the place at (put back on the page's list when its parts are drawn there)."""
    from . import acrmove as MV
    got = [(i, x) for i, x in enumerate(op.items) if x.get("term") and find_of(x) == find and x.get("whole") is None]
    if not got:
        return None
    whole = [r for r in got if r[1]["term"] == find]          # the full find's own box first
    got = whole or got
    if at is not None:
        def far(r):
            o = MV.order_of(r[1].get("in_find") or r[1])
            return abs(o[0] - at[0]), abs(o[1] - at[1])
        got.sort(key=far)
    i, x = got[0]
    if x["term"] == find:
        return i
    op.items.append(dict(x["in_find"], tabspot=True))
    return len(op.items) - 1


def light(op, t, extra=None, find=None, at=None):
    """The tab of t lit, at the same find on the page."""
    from . import acrmove as MV, cardmin as CM
    T = getattr(op, "tabs", None)
    if T is not None:
        find, at = T.find, MV.handled(op) if at is None else at
        extra = T.extra if extra is None else extra
    open_ = CM.on() and getattr(op, "bar", None) is not None and not CM.hidden(op)
    i = _spot(op, find, at)
    if i is None:
        return None
    op._tabs_next = {"find": find, "lit": t, "extra": list(extra or [])}
    op.select([i])
    if open_:
        CM.peek(op)                                           # a minimized card opened for this find stays open on it
    return op.bar


def sweep(op, idx):
    """Before a selection is drawn: a full find put back for its tab goes once another find is selected (they are last)."""
    while op.items and op.items[-1].get("tabspot") and len(op.items) - 1 not in idx:
        op.items.pop()


# ------------------------------------------------------------------ a press
def _keep(s, terms):
    return {"results": {t: copy.deepcopy(s.results.get(t)) for t in terms},
            "manual": {t: copy.deepcopy((getattr(s, "manual_items", None) or {}).get(t)) for t in terms},
            "forms": {t: (getattr(s, "forms", None) or {}).get(t) for t in terms},
            "sought": copy.deepcopy((getattr(s, "rules_extra", None) or {}).get(SO.KEY))}


def _put_back(s, was):
    for name, where in (("results", s.results), ("manual", s.manual_items)):
        for t, d in was[name].items():
            if d is None:
                where.pop(t, None)
            else:
                where[t] = copy.deepcopy(d)
    forms = dict(getattr(s, "forms", None) or {})
    for t, b in was["forms"].items():
        forms.pop(t, None) if b is None else forms.__setitem__(t, b)
    s.forms = forms
    extra = dict(getattr(s, "rules_extra", None) or {})
    extra.pop(SO.KEY, None)
    if was["sought"]:
        extra[SO.KEY] = copy.deepcopy(was["sought"])
    s.rules_extra = extra
    SO._stamp_splits(s)
    s.save()


def answered(op, undo, move, line):
    """A press on the card has just decided its term. For a find with tabs: a part's places are looked for everywhere, the
    full find left is tied to the first part added. Returns (the undo, where to go next) or (undo, None)."""
    T = getattr(op, "tabs", None)
    if T is None:
        return undo, None
    s, lit, find = op.session, T.lit, T.find
    d = s.results.get(lit)
    st = AG.state_of(d or {})
    gone = line is not None and d is not None and not any(AG.place_of(l) == op.key for l in d.get("locations") or [])
    if d is None or not move or (st == "decide" and lit not in LT.marks(s) and not gone):
        return undo, None                                     # nothing decided (Skip, the mark taken off): the tab is only left
    from . import cardmin as CM
    quiet = CM.hidden(op)
    op.tabs = None
    d.pop("tab", None)
    if lit != find:
        SO.seek(s, lit, [find])
        if st == "list" and AG.state_of(s.results[find]) == "decide" and find not in LT.marks(s):
            s.set_form(find, lit)                             # his call b: left, it is not offered again
            SO.set_loose(s, find, True)
    else:
        SO.set_loose(s, find, False)
        for p in T.parts:
            if p in s.results and AG.state_of(s.results[p]) == "list":
                SO.seek(s, p, [find])                         # In the list already: it keeps its box inside the find
    s.save()
    diag.activity("acronym_part_tab_decided")

    def back():
        n = undo()
        _put_back(s, T.was)
        op._tabs_back = {"find": find, "lit": lit, "extra": T.extra}
        return n
    return (back if undo is not None else None), SimpleNamespace(find=find, lit=lit, parts=T.parts, extra=T.extra, quiet=quiet)


def advance(op, plan, at):
    """The next tab after a press: the next part with no answer, then the full find; None: on to the next find."""
    if plan is None or plan.quiet:
        return None
    s, find = op.session, plan.find
    k = plan.parts.index(plan.lit) + 1 if plan.lit in plan.parts else 0
    rest = [p for p in plan.parts[k:] + plan.parts[:k] if p != plan.lit and not answer(op, find, p)]
    if plan.lit == find or answer(op, find, find):            # the full find has its answer: only parts that are finds
        rest = [p for p in rest if p in s.results]
        nxt = rest[0] if rest else None
    else:
        nxt = rest[0] if rest else find
    if nxt is None or light(op, nxt, plan.extra, find, at) is None:
        return None
    from . import acrmove as MV
    op.into_view(op.sel[0]) if op.sel else None
    return MV.handled(op)


def undone(op, at):
    """After Undo: the tab that was answered is lit again, at its find."""
    want = op.__dict__.pop("_tabs_back", None)
    return light(op, want["lit"], want["extra"], want["find"], at) if want else None


# ------------------------------------------------------------------ the row on the card
def _style(on, done):
    t = D.tokens()
    if on:
        line, bg, fg = f"2px solid {t['accent']}", t["accent_soft"], t["accent"]
    elif done:
        line, bg, fg = f"1px solid {t['ok']}", t["surface"], t["ok"]
    else:
        line, bg, fg = f"1px solid {t['border_strong']}", t["surface"], t["text"]
    return (f"QPushButton{{border:{line};border-radius:11px;padding:2px 9px;background:{bg};color:{fg};font-size:9pt;"
            f"font-weight:{600 if on else 400}}}QPushButton:hover{{border-color:{t['accent']}}}"
            f"QPushButton:focus{{border:2px solid {t['accent']}}}")


def row(op, f, v):
    """The tabs under the term, and the line that says which one the card is deciding."""
    f.tab_btns, f.b_part, f.tab_says = {}, None, None
    T = getattr(op, "tabs", None)
    if T is None:
        return None
    from .adaptive import FlowLayout
    r = FlowLayout(); r.setSpacing(6)
    every = T.parts + [T.find]
    for t in every:
        said = T.said.get(t) or ""
        words = " ".join(([CHECK] if said else []) + [t]) + (f"  {said}" if said else f"  {FULL}" if t == T.find else "")
        b = QPushButton(words); b.setCheckable(True); b.setChecked(t == T.lit); b.setCursor(Qt.PointingHandCursor)
        b.setStyleSheet(_style(t == T.lit, bool(said)))
        kind = "the full find" if t == T.find else "a part of the find"
        b.setAccessibleName(f"{t}, {kind}, " + (said if said else "no answer yet"))
        b.setToolTip(f"{t}, {kind}" + (f": {said}. Click to change it" if said else ". Click to decide it"))
        b.clicked.connect(lambda _c=False, t=t: light(op, t))
        r.addWidget(b); f.tab_btns[t] = b
    f.b_part = QPushButton(MORE); f.b_part.setCursor(Qt.PointingHandCursor); f.b_part.setToolTip(MORE_TIP)
    f.b_part.setStyleSheet(_style(False, False).replace("1px solid", "1px dashed", 1))
    f.b_part.clicked.connect(lambda _c=False: more(op, f))
    r.addWidget(f.b_part)
    v.addLayout(r)
    f.tab_says = D.label(f"Deciding <b>{html.escape(T.lit)}</b>, {every.index(T.lit) + 1} of {len(every)}", "muted")
    v.addWidget(f.tab_says)
    return r


def more(op, f):
    """+ Part: Pick letters on the full find; the part picked gets a tab of its own, and nothing is decided yet."""
    from . import acrkeepbar as KB
    return KB.open_pieces(op, f, op.tabs.find, tab=True)


def add_part(op, part):
    T = op.tabs
    diag.activity("acronym_part_tab_added")
    return light(op, part, T.extra + ([part] if part not in T.parts else []))


# ------------------------------------------------------------------ boxes for a term this page did not have when it was read
def fresh(op):
    """The places just found, boxed on PDF pages read before the term was one; the other pages read before are read again
    when they are shown. (Pictures and Word pages look for the terms themselves.)"""
    from . import acrpageview as PV, foundview as FV
    from .whereview import parse_loc
    if getattr(op, "_sought_job", None) is not None:
        return                                                # the files are being read again: done once, after it
    new, s = set(SO.NEW), op.session
    SO.NEW.clear()
    for key in list(PV._PICS):
        terms = [t for t in new if any(AG.place_of(l) == key for l in (s.results.get(t) or {}).get("locations") or [])]
        img, lines, typed, note = PV._PICS[key]
        terms = [t for t in terms if not any(x.get("term") == t for x in typed)]
        if not terms or not typed:
            continue
        if key != op.key:
            PV._PICS.pop(key)
            continue
        path = op.page.path_of(parse_loc(key)[0])
        try:
            more_ = [{"term": t, "box": b, "conf": None, "line": t} for t in terms
                     for b in FV.one_at_a_time(FV.pdf_hits)(path, key, img.height(), t)] if path else []
        except Exception:  # noqa: BLE001  the page keeps the boxes it has
            diag.swallowed()
            more_ = []
        PV._PICS[key] = (img, lines, list(typed) + more_, note)


def catch_up(op):
    """The app was started after the scan, so the files' text is not in memory: read it off the window's thread, then box
    every place. The card open meanwhile stays as it is."""
    from . import foundview as FV
    from .progress import JobWorker
    s = op.session
    if s is None or not SO.terms(s) or getattr(op, "_sought_job", None) is not None:
        return None
    paths = SO.missing(s)
    if not paths:
        return None
    ours = __import__("listtables").ours(s, paths)
    w = JobWorker(lambda _p, _s: SO.load(paths, ours, FV.READ_LOCK))

    def done(_res):
        op._sought_job = None
        try:
            if op.session is s:
                SO.place_all(s); s.save()
                refill(op)
        except RuntimeError:                                  # the page closed meanwhile
            pass
    w.done.connect(done)
    FV._ALIVE.append(w); w.finished.connect(lambda w=w: FV._ALIVE.remove(w) if w in FV._ALIVE else None)
    op._sought_job = w
    w.start()
    return w


def refill(op):
    """The page and the counts again, with the find selected and its card left as they are."""
    from . import acrmove as MV
    kept = [dict(op.items[i]) for i in op.sel if 0 <= i < len(op.items)]
    fresh(op)
    op.page.fill()
    sel = []
    for x in kept:
        i = next((i for i, y in enumerate(op.items) if y.get("term") == x.get("term") and MV.order_of(y) == MV.order_of(x)), None)
        if i is None:
            op.items.append(dict(x, tabspot=True)); i = len(op.items) - 1
        sel.append(i)
    if sel:
        op.sel = sel
        op.draw_text() if op.state == "text" else op.draw_boxes() if op.state in ("picture", "pages") else None
