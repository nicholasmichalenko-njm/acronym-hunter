"""Shred with one menu on the right (4.112.0; step SM1 of claude/stationkeeper-shred-one-menu-direction.md). His words of
2026-12-04 08:29 MT: "Yes, I think the right-hand menu should replace the top nav." The menu is the only place to mark
from: it replaces the tab row, each pass's bar, every More and the Requirements tab, and is always beside the page while
Shred is open. Nothing is hidden: every option is a visible line, grouped by purpose (nine groups, To confirm 1). At the
top: what is selected, its marks so far and the suggestion, labelled Suggested in words; Enter takes it. A mark's
follow-up question opens under the option that asked it. The page is shown at its own width with the menu against its
right edge (section 4). No letters on the options (his answer of 2026-12-04: keys get a Settings page later). 4.113.0
(SM2): a "?" beside every option opens its card (skqt/shredcardview.py, shredcards.py). 4.114.0 (his words of 2026-12-05:
"there is no visual hierarchy for categories and items within categories"): each group's name is a band of its own with a
rule above it, and its options sit in from it with a line down their left.

The marks are the passes' own (compmark, keydatemark, delivmark, custstruct, custinfo, excerpts): the menu calls them.
Rules only (No AI); nothing leaves the PC."""
import json
import os
import time

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QShortcut
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QPushButton, QScrollArea, QSizePolicy,
                               QVBoxLayout, QWidget)

import compmark as CM
import custinfo as CI
import custstruct as CS
import delivmark as DM
import diag
import keydatemark as KM
from . import design as D
from . import shredcardview as CV

WIDTH = 304                      # the menu's width; the page keeps the rest (4.324.0: 300 to 304, for the focus edge in a button's size)
OWN = 96 / 72                    # the page at its own size: a point of the PDF at the screen's 96 pixels to the inch
KEEP_KEYS = ("Return", "Esc", "Ctrl+A")     # the page's keys that stay in the menu's mode (answer 1: Enter and Esc)
FOLD_FILE = "shred_menu.json"    # the groups folded, on this PC (To confirm 2)


from shredoptions import _facts, groups   # noqa: E402,F401  4.256.0 (H3): the options, also read by keys.py (no Qt)


KIND_OF = {"instruction": "instruction", "evaluation": "evaluation", "requirement": "requirement"}
DATE_FACT = {"fact:" + lab: k for k, lab in KM.FACT.items()}   # Proposal due and Questions due: Customer info, read as a date (answer 4)
WHAT = {k: w for _g, _n, opts in groups() for k, w, _t in opts}


# ------------------------------------------------------------------ state
def active(page):
    return bool(getattr(page, "menu_on", False))


def _M(page):
    return page.R.M if getattr(page, "R", None) is not None else None


def _rec(page):
    import effortrec as RR
    return RR.Record(page.host.ws.root)


def _folded(page):
    try:
        with open(os.path.join(page.host.config_dir, FOLD_FILE), encoding="utf-8") as fh:
            return set(json.load(fh).get("folded") or [])
    except Exception:  # noqa: BLE001
        return set()


def fold(page, key):
    """A group's name clicked: folded or open again, kept on this PC."""
    f = _folded(page)
    f.symmetric_difference_update({key})
    try:
        with open(os.path.join(page.host.config_dir, FOLD_FILE), "w", encoding="utf-8") as fh:
            json.dump({"format": 1, "folded": sorted(f)}, fh)
    except Exception:  # noqa: BLE001
        diag.swallowed()
    refresh(page)
    return key in f


# ------------------------------------------------------------------ the layout: page at its own width, the menu beside it
def install(page):
    if getattr(page, "menu_scroll", None) is not None:
        return page.menu_scroll
    v = page.view
    pv = v.parentWidget().layout()
    i = pv.indexOf(v)
    pv.removeWidget(v)
    row = QWidget(); h = QHBoxLayout(row); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(8)
    page.menu_left = h
    h.addStretch(1)                                     # a wider window adds room on the left, not between page and menu
    h.addWidget(v, 100)
    sc = page.menu_scroll = QScrollArea(); sc.setWidgetResizable(True); sc.setFixedWidth(WIDTH)
    sc.setObjectName("shredMenu"); sc.setFrameShape(QFrame.NoFrame)
    sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    h.addWidget(sc)
    pv.insertWidget(i, row, 1)
    sc.setVisible(False)
    _option_keys(page, row)
    from PySide6.QtGui import QKeySequence
    esc = QShortcut(QKeySequence("Escape"), sc, context=Qt.WidgetWithChildrenShortcut)   # Esc inside the menu as on the page
    esc.activated.connect(lambda: escape(page) or __import__("skqt.headlines", fromlist=["x"]).escape(page))
    page.mark_count = D.label("", "muted", wrap=False)          # the count of marks, above the page (answer 7)
    page.top_bar.addWidget(page.mark_count); page.mark_count.setVisible(False)
    __import__("skqt.shrednotyet", fromlist=["x"]).install(page)      # 4.306.0 (SF-4)
    page.menu_on = False
    return sc


HIDE = ("queue_lbl", "done_btn", "next_btn", "shred_check", "focus_more", "comp_state", "comp_none", "cds_btn",
        "progress_row", "page_side", "struct_panel", "cds_panel")


def on(page):
    """Shred opened: the menu shows, everything his marks removed is put away, the page at its own width."""
    install(page)
    page.menu_on = True
    for name in HIDE:
        x = getattr(page, name, None)
        if x is not None:
            x.setVisible(False)
    page.menu_scroll.setVisible(True)
    page.mark_count.setVisible(True)
    try:                                                  # N to re-shred stays above the page (not one of his marks)
        __import__("skqt.reshredbar", fromlist=["x"]).refresh(page)
    except Exception:  # noqa: BLE001
        diag.swallowed()
    try:
        page.view.setViewportMargins(0, 0, 0, 0)
    except Exception:  # noqa: BLE001
        diag.swallowed()
    keys(page, True)
    __import__("skqt.shredlinks", fromlist=["x"]).install(page)     # 4.129.0 (SM4): the handle, the lines, pick up
    width(page)
    refresh(page)
    return True


def off(page):
    """Out of Shred (Place, Prove, the crosswalk): the page as it was."""
    if not active(page):
        return False
    page.menu_on = False
    CV.hide(page)
    __import__("skqt.shredlinks", fromlist=["x"]).off(page)
    page.menu_scroll.setVisible(False)
    page.mark_count.setVisible(False); page.not_yet.setVisible(False)
    page.view.setMaximumWidth(16777215)
    keys(page, False)
    for k in ("_q_ask", "_acr_ask", "_goes_ask", "_fmt_ask"):
        setattr(page, k, None)
    return True


def width(page):
    """The page at its own width: the view no wider than the page drawn at its own size; narrower, it shrinks first."""
    v = page.view
    try:
        r = v.scene().itemsBoundingRect()
        if r.width() > 1:
            sb = v.verticalScrollBar().sizeHint().width()
            v.setMaximumWidth(int((r.right() + 12) * OWN + 24 + sb + 2 * v.frameWidth()))
        v.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        QTimer.singleShot(0, lambda: v.fit() if active(page) and page.file else None)
    except Exception:  # noqa: BLE001
        diag.swallowed()


def keys(page, on_):
    """In the menu's mode only Enter, Esc and Ctrl+A stay on the page: no letter or number does an option (answer 1; his
    answer of 2026-12-04: letters wait for a Settings page of their own)."""
    from PySide6.QtGui import QKeySequence
    keep = {QKeySequence(k).toString() for k in KEEP_KEYS} | {"Return", "Esc", "Escape"}
    for sc in page.view.findChildren(QShortcut):
        k = sc.key().toString()
        if k in keep:
            continue
        sc.setEnabled(not on_)
    for sc in getattr(page, "option_keys", []):         # 4.256.0 (H3): the keys he set for the options work only here
        sc.setEnabled(on_)
    return True


# ------------------------------------------------------------------ 4.256.0 (H3): a key the person set for an option
def _option_keys(page, row):
    """One shortcut per option (keys.py, "shred:" + the option), on the page and its menu; none has a key until the
    person sets one on Settings > Keyboard shortcuts. Off until the menu is on."""
    import keys as K
    page.option_keys = [K.make("shred_note", row, lambda: _note(page), context=Qt.WidgetWithChildrenShortcut)]
    page.option_keys[0].setEnabled(False)
    for _g, _n, opts in groups():
        for key, _w, _t in opts:
            sc = K.make(K.SHRED_OPTION + key, row, lambda k=key: key_pressed(page, k), context=Qt.WidgetWithChildrenShortcut)
            sc.setEnabled(False)
            page.option_keys.append(sc)
    return page.option_keys


def _note(page):
    return __import__("skqt.noteheading", fromlist=["x"]).from_pieces(page)


def key_of(key):
    """The key the person set for an option ("" for none)."""
    import keys as K
    try:
        return K.key(K.SHRED_OPTION + key)
    except KeyError:
        return ""


def key_pressed(page, key):
    """An option's key. While a box in the menu has the typing, a key alone is typed there; otherwise the option is
    picked as a click would pick it. Returns what it did."""
    from PySide6.QtWidgets import QApplication
    fw = QApplication.focusWidget()
    k = key_of(key)
    from PySide6.QtWidgets import QTextEdit
    if isinstance(fw, (QLineEdit, QPlainTextEdit, QTextEdit)) and "ctrl+" not in k.casefold() and "alt+" not in k.casefold():
        ch = k.split("+")[-1]
        if len(ch) == 1:
            ch = ch.upper() if k.casefold().startswith("shift+") else ch.lower()
            (fw.insert if isinstance(fw, QLineEdit) else fw.insertPlainText)(ch)   # QPlainTextEdit and QTextEdit alike
            return "typed"
        return ""
    b = (getattr(getattr(page, "sel_bar", None), "options", None) or {}).get(key)
    if b is not None and not b.isEnabled():
        page.host.status(f"{WHAT.get(key, key)}: select a piece on the page first.")
        return ""
    return pick(page, key)


# ------------------------------------------------------------------ the counts
def counts(page):
    """{option key: how many pieces of the open document carry it}."""
    M = _M(page)
    out = {}
    if M is None or not page.file:
        return out
    rows = [it for it in page.R.rows_of(page.file)]
    try:
        rec = _rec(page)
    except Exception:  # noqa: BLE001
        rec = None
    for it in rows:
        for k in CM.kinds_of(it):
            out[k] = out.get(k, 0) + 1
        if CS.is_head(M, it):
            out["heading"] = out.get("heading", 0) + 1
        if KM.of_piece(M, it) is not None:
            out["keydate"] = out.get("keydate", 0) + 1
        for k in ("submit", "format"):                                   # 4.356.0 (E25): filed as a rule, so its mark is on the page only
            if k in (page.marks.get(it["id"]) or []):
                out[k] = out.get(k, 0) + 1
        if rec is not None and DM.of_piece(rec, it) is not None:
            out["deliverable"] = out.get("deliverable", 0) + 1
        if it.get("decision") == "Context" and it.get("context_for") or it.get("goes_with"):     # 4.128.0 (SM3)
            out["goes"] = out.get("goes", 0) + 1
    try:
        lines = sum(1 for k in CS.heads(M) if CS.is_line(k) and k[len(CS.LINE):].split("|")[0] == page.file)
        out["heading"] = out.get("heading", 0) + lines
    except Exception:  # noqa: BLE001
        pass
    return out


def count_line(c):
    parts = [f"{n} {WHAT[k]}" for k, n in c.items() if n and k in WHAT]
    total = sum(n for k, n in c.items() if k in WHAT)
    return "Marked in this document: " + (", ".join(parts) if parts else "nothing yet") if total or parts else "Marked in this document: nothing yet"


# ------------------------------------------------------------------ what each option is now
def _on(page, key, rows):
    M = _M(page)
    if M is None or not rows:
        return False
    if key in KIND_OF:
        return all(KIND_OF[key] in CM.kinds_of(x) for x in rows)
    if key == "heading":
        return len(rows) == 1 and CS.is_head(M, rows[0])
    if key == "keydate":
        d = KM.of_piece(M, rows[0]) if len(rows) == 1 else None
        return d is not None and d.get("kind") not in KM.FACT
    if key in DATE_FACT:
        d = KM.of_piece(M, rows[0]) if len(rows) == 1 else None
        return d is not None and d.get("kind") == DATE_FACT[key]
    if key == "deliverable":
        return all(DM.of_piece(_rec(page), x) is not None for x in rows)
    if key == "goes":
        return __import__("goeswith").goes(M, rows)
    if key == "notreq":                                      # 4.306.0 (SF-4)
        return all(__import__("skqt.shrednotyet", fromlist=["x"]).is_not(page, x) for x in rows)
    if key == "format":                                      # 4.304.0 (SF-2): the piece says so once it is filed
        return all(__import__("skqt.shredgoesto", fromlist=["x"]).is_format(page, x) for x in rows)
    return False


def _enabled(page, key, rows):
    if key == "combine":
        return len(rows) > 1
    if key == "split":
        return len(rows) == 1 and page.split_at is not None
    if key in ("heading", "keydate") or key in DATE_FACT:
        return len(rows) == 1
    return bool(rows)


# ------------------------------------------------------------------ building the menu
INDENT = 12                      # 4.114.0: the options sit in from their group's name, with a line down their left


def _group_sheet(t):
    """A group's name: a band across the menu, bolder and set on its own colour, a rule above it."""
    return (f"QPushButton#shredGroup {{ text-align:left; font-weight:700; color:{t['text']}; background:{t['surface2']};"
            f" border:none; border-top:1px solid {t['border_strong']}; border-radius:0; padding:7px 6px; }}"
            f" QPushButton#shredGroup:hover {{ background:{t['accent_tint']}; }}")


def _body_sheet(t):
    """The options under a group's name: a line down their left, so it is clear which group they belong to."""
    return f"QFrame#shredGroupBody {{ border:none; border-left:2px solid {t['accent_line']}; margin-left:6px; }}"


def _btn(text, tip, fn, checkable=False, on_=False, enabled=True, lead=False):
    b = D.button(text.replace("&", "&&"), "primary" if lead else "ghost", fn, tip)
    b.setStyleSheet("text-align:left;padding-left:10px;")
    if checkable:
        b.setCheckable(True); b.setChecked(on_); b.setProperty("sk_switch", True)
    b.setEnabled(enabled)
    return b


def refresh(page):
    """Build the menu for what is selected now. Returns the menu's frame (page.sel_bar, the name the older code knows)."""
    if not active(page):
        return None
    try:
        old = page.menu_scroll.takeWidget()
        if old is not None:
            old.deleteLater()
        f = QFrame(); f.setObjectName("shredMenuBody")
        col = f.col = QVBoxLayout(f); col.setContentsMargins(4, 2, 4, 8); col.setSpacing(2)
        page.sel_bar = f
        f.options, f.groups, f.rows, f.marks = {}, {}, {}, {}
        CV.hide(page)
        rows = page.selected() if page.R is not None and page.cx is None else []
        if rows:
            __import__("skqt.headlines", fromlist=["x"]).clear(page)     # a piece selected puts a picked heading line down
        c = counts(page)
        page.mark_count.setText(count_line(c))
        __import__("skqt.shrednotyet", fromlist=["x"]).refresh(page)
        _top(page, f, rows)
        folded = _folded(page)
        f.bodies = {}
        for gk, gname, opts in groups():
            n = sum(c.get(k, 0) for k, _w, _t in opts)
            g = QPushButton(("+  " if gk in folded else "-  ") + gname + (f"  ({n})" if n else ""))
            g.setFlat(True); g.setCursor(Qt.PointingHandCursor)
            g.setObjectName("shredGroup"); D.themed(g, _group_sheet)    # 4.114.0: a group's name stands apart from its options
            g.setToolTip("Fold or open this group (kept on this PC)")
            g.clicked.connect(lambda _c=False, k=gk: fold(page, k))
            col.addSpacing(6 if f.groups else 2)
            col.addWidget(g); f.groups[gk] = g
            if gk in folded:
                continue
            body = QFrame(); body.setObjectName("shredGroupBody"); D.themed(body, _body_sheet)
            bl = QVBoxLayout(body); bl.setContentsMargins(INDENT, 2, 0, 2); bl.setSpacing(2)
            col.addWidget(body); f.bodies[gk] = body
            keep_col = f.col; f.col = bl                 # the options and their follow-up questions sit inside the group
            for key, words, tip in opts:
                k = key_of(key)                          # 4.256.0 (H3): a key he set shows in the hover
                b = _btn(words, tip + (f"  Key: {k}" if k else ""), lambda _c=False, k=key: pick(page, k), checkable=key in KIND_OF or key in DATE_FACT or key in ("heading", "keydate", "deliverable", "goes", "format", "notreq"),
                         on_=_on(page, key, rows), enabled=_enabled(page, key, rows))
                row = QWidget(); rl = QHBoxLayout(row); rl.setContentsMargins(0, 0, 0, 0); rl.setSpacing(4)
                rl.addWidget(b, 1)
                m = CV.attach(page, key, row, b)       # SM2: the "?" card (section 2)
                rl.addWidget(m, 0, Qt.AlignVCenter)
                bl.addWidget(row); f.options[key] = b; f.rows[key] = row; f.marks[key] = m
                _follow(page, f, key, rows)
            f.col = keep_col
        col.addStretch(1)
        page.menu_scroll.setWidget(f)
        __import__("skqt.shredlinks", fromlist=["x"]).draw(page)       # 4.129.0 (SM4): the lines of the piece in hand
        return f
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return None


def _top(page, f, rows):
    """What is selected: its marks so far, its reference, and the suggestion, labelled Suggested in words."""
    col = f.col
    f.notreq = f.use = f.keep = f.unmark = f.selected = f.suggested = f.take = f.sec = f.every = f.goes_add = f.put = f.show = f.goes_to = None
    M = _M(page)
    HL = __import__("skqt.headlines", fromlist=["x"])
    if not rows and HL.picked(page) is not None:              # a heading line picked on the page
        box = QFrame(); box.col = QVBoxLayout(box); box.col.setContentsMargins(0, 0, 0, 6)
        keep = f.col; f.col = box.col
        HL.fill_bar(page, f)
        f.col = keep
        col.addWidget(box)
        return
    if not rows or M is None:
        f.selected = D.label("Select a piece on the page to mark it.", "muted"); col.addWidget(f.selected)
        return
    it = rows[-1]
    one = len(rows) == 1
    ref = CS.ref_of(M, it) if one else ""
    head = f"{it['id']}" + (f"  ·  {ref}" if ref else "") if one else f"{len(rows)} pieces selected"
    f.selected = QLabel(head); f.selected.setStyleSheet("font-weight:600;"); col.addWidget(f.selected)
    marks = [w for k, w in WHAT.items() if _on(page, k, rows)]
    if one and CS.is_head(M, it):
        marks = [w for w in marks if w != WHAT["heading"]] + ["Customer Doc Heading: " + CS.label(CS.heads(M)[it["id"]])]
    m = QLabel("Marked: " + (", ".join(marks) if marks else "nothing yet")); m.setWordWrap(True)
    m.setStyleSheet(f"color:{D.tokens()['muted']};"); col.addWidget(m); f.marked = m
    if one:
        __import__("skqt.shredanswers", fromlist=["x"]).fill(page, f, col, it)      # 4.321.0 (QA-2)
    GO = __import__("skqt.shredgoes", fromlist=["x"])
    gl = GO.top_line(page, rows)                         # 4.128.0 (SM3): its lead, or what goes with it
    f.goes_line = QLabel(gl) if gl else None
    f.goes_go = None
    if f.goes_line is not None:
        f.goes_line.setWordWrap(True); col.addWidget(f.goes_line)
        lead = GO.GW.lead_of(M, it) if one else None     # 4.129.0 (SM4): the other end, in this document or another
        if lead is not None:
            f.goes_go = _btn("Go to it" + ("" if lead.get("file") == page.file else f" ({lead.get('file', '')})"),
                             "Opens the requirement it goes with; Back to where I was returns",
                             lambda _c=False, i=lead["id"]: __import__("skqt.shredlinks", fromlist=["x"]).jump(page, i))
            col.addWidget(f.goes_go)
    CP = __import__("skqt.comppass", fromlist=["x"])
    GO2 = __import__("skqt.shredgoesto", fromlist=["x"])
    sug = CP._suggested_kind(page, it) if one and not CM.kinds_of(it) else ""
    fmt = one and not CM.kinds_of(it) and not _on(page, "format", rows) and CP.suggests_format(page, it)      # 4.303.0 (SF-1)
    SH = __import__("skqt.shredhow", fromlist=["x"])
    how = SH.cat(page, it) if one and not CM.kinds_of(it) else ""      # 4.312.0 (G6): how or when it is handed in
    if sug or fmt or how:
        words = SH.words(it, how) if how else f"{WHAT['format']} ({__import__('formatread').words(it.get('text', ''))})" if fmt else dict(CM.KINDS).get(sug, sug)
        f.suggested = QLabel("Suggested: " + words); f.suggested.setWordWrap(True)
        f.suggested.setStyleSheet(f"color:{D.tokens()['accent']};font-style:italic;")
        f.suggested.setToolTip("The app's suggestion. Nothing is marked until you take it")
        col.addWidget(f.suggested)
    if one:
        GO2.fill(page, f, col, it, sug, fmt)                          # 4.304.0 (SF-2): Goes to, on every piece
    if how:
        f.goes_to = QLabel("Goes to: " + SH.GOES[how]); col.addWidget(f.goes_to)
    if sug or how:
        f.take = _btn("Take the suggestion", "It takes what is suggested and goes to the next piece", lambda: take_once(page), lead=True)
        col.addWidget(f.take)
    NY = __import__("skqt.shrednotyet", fromlist=["x"])
    if one and (NY.is_not(page, it) or (not marks and NY.NM.obliges(it))):               # 4.306.0 (SF-4)
        f.notreq = _btn("Take the Mark Off" if NY.is_not(page, it) else WHAT["notreq"], "The piece is to be marked again" if NY.is_not(page, it)
                        else "Looked at, and nothing to answer", lambda: pick(page, "notreq"))
        col.addWidget(f.notreq)


def take_once(page):
    """4.356.0 (E13): the button takes the suggestion and the next piece's own button comes up under the same pointer, so
    a double click took that one too, unseen. A second press inside the double-click time is left out."""
    from PySide6.QtWidgets import QApplication
    now = time.monotonic()
    if now - getattr(page, "_took_at", 0) < QApplication.doubleClickInterval() / 1000:
        return None
    did = __import__("skqt.comppass", fromlist=["x"]).enter(page)
    page._took_at = time.monotonic()
    return did


# ------------------------------------------------------------------ an option picked
def pick(page, key):
    """An option of the menu. Returns what it did."""
    CP = __import__("skqt.comppass", fromlist=["x"])
    rows = page.selected() if page.R is not None and page.cx is None else []
    if not rows and key not in ("split",):
        page.host.status("Select a piece on the page first.")
        return None
    _clear_asks(page, keep=key)
    out = None
    if key in KIND_OF:
        out = CP.kind(page, KIND_OF[key])
    elif key == "heading":
        out = CP.head_off(page) if _on(page, "heading", rows) else CP.head_ask(page)
    elif key == "keydate" or key in DATE_FACT:
        out = __import__("skqt.keypass", fromlist=["x"]).start(page, only=DATE_FACT.get(key, ""))
    elif key == "deliverable":
        cur = DM.kind_of(_rec(page), rows[0]) if _on(page, "deliverable", rows) else ""
        out = __import__("skqt.delivpass", fromlist=["x"]).mark(page, cur or DM.ANY)
    elif key == "format":                                    # 4.305.0 (SF-3): in the menu, no window
        out = __import__("skqt.shredformat", fromlist=["x"]).pick(page, rows)
    elif key == "notreq":
        out = __import__("skqt.shrednotyet", fromlist=["x"]).pick(page, rows)
    elif key == "submit":
        out = page._do_capture(key)
        CP.done(page)
    elif key == "contact":
        out = CP.capture(page, "contact")
    elif key.startswith("fact:"):
        out = CP.fact(page, key[5:])
        refresh(page)
    elif key in ("objective", "hot", "graphic"):
        out = CP.capture(page, key)
    elif key in ("acronym", "abbrev", "unit"):
        text, _src = page.capture_source()
        import captures as CAP
        a, b = CAP.acronym_guess(text) if key != "unit" else ("", "")
        page._acr_ask = {"ids": [it["id"] for it in rows], "kind": key, "short": a, "long": b}
        out = "ask"
    elif key == "ask":
        page._q_ask = {"ids": [it["id"] for it in rows], "text": ""}
        out = "ask"
    elif key == "goes":
        out = __import__("skqt.shredgoes", fromlist=["x"]).start(page, rows)
    elif key == "combine":
        out = page.do_combine()
    elif key == "split":
        out = page.do_split()
    diag.activity("shred_menu_pick")
    QTimer.singleShot(0, lambda: refresh(page))
    return out


def _clear_asks(page, keep=""):
    """A new option puts down a question another option left open."""
    if keep != "ask":
        page._q_ask = None
    if keep not in ("acronym", "abbrev", "unit"):
        page._acr_ask = None
    if keep != "keydate" and keep not in DATE_FACT:
        page._key_ask = None
    if keep != "deliverable":
        page._deliv_ask = page._deliv_file = None
    if keep != "heading":
        page._cust_ask = None
    if keep != "goes":
        page._goes_ask = None
    if keep != "format":
        page._fmt_ask = None


def escape(page):
    """Esc while a question is open in the menu: it is put down. Returns True when it did."""
    if not active(page):
        return False
    if CV.hide(page):                          # SM2: an open "?" card closes first
        return True
    if __import__("skqt.shredlinks", fromlist=["x"]).cancel(page):     # 4.129.0 (SM4): held pieces are put down
        return True
    if any(getattr(page, k, None) for k in ("_q_ask", "_acr_ask", "_key_ask", "_deliv_ask", "_deliv_file", "_cust_ask", "_goes_ask", "_fmt_ask")):
        _clear_asks(page)
        refresh(page)
        page.view.setFocus()
        return True
    return False


# ------------------------------------------------------------------ the follow-up, under the option that asked
def _asks(page, key, rows):
    ids = [it["id"] for it in rows]
    if key == "heading":
        a = getattr(page, "_cust_ask", None)
        return bool(a) and len(rows) == 1 and a[0] == rows[0]["id"]
    if key == "keydate" or key in DATE_FACT:
        a = __import__("skqt.keypass", fromlist=["x"]).asking(page, rows)
        return a is not None and (a.get("only") or "") == DATE_FACT.get(key, "")
    if key == "deliverable":
        DP = __import__("skqt.delivpass", fromlist=["x"])
        return bool(DP.asking(page, rows) or DP.file_asking(page, rows))
    if key in ("acronym", "abbrev", "unit"):
        a = getattr(page, "_acr_ask", None)
        return bool(a) and a["kind"] == key and a["ids"] == ids
    if key == "ask":
        a = getattr(page, "_q_ask", None)
        return bool(a) and a["ids"] == ids
    if key == "goes":
        return __import__("skqt.shredgoes", fromlist=["x"]).asking(page, rows) is not None
    if key == "format":
        a = getattr(page, "_fmt_ask", None)
        return bool(a) and a["ids"] == ids
    return False


def _follow(page, f, key, rows):
    if not rows or not _asks(page, key, rows):
        return
    box = QFrame(); box.setObjectName("shredMenuAsk")
    box.setStyleSheet(f"QFrame#shredMenuAsk{{border-left:3px solid {D.tokens()['accent']};margin-left:6px;}}")
    bc = QVBoxLayout(box); bc.setContentsMargins(8, 2, 2, 6); bc.setSpacing(3)
    keep = f.col; f.col = bc
    M, it = _M(page), rows[-1]
    try:
        if key == "heading":
            __import__("skqt.comppass", fromlist=["x"]).fill_bar(page, f, rows)
        elif key == "keydate" or key in DATE_FACT:
            __import__("skqt.keypass", fromlist=["x"]).buttons(page, f, rows, M, it, True, bc)
        elif key == "deliverable":
            __import__("skqt.delivpass", fromlist=["x"]).buttons(page, f, rows, M, it, len(rows) == 1, bc)
        elif key == "ask":
            _ask_box(page, f, bc)
        elif key == "goes":
            __import__("skqt.shredgoes", fromlist=["x"]).buttons(page, f, bc)
        elif key == "format":
            __import__("skqt.shredformat", fromlist=["x"]).ask_box(page, f, bc)
        else:
            _acr_box(page, f, bc, key)
    finally:
        f.col = keep
    f.col.addWidget(box)
    f.ask_box = box


def _ask_box(page, f, col):
    a = page._q_ask
    f.q_edit = QPlainTextEdit(a.get("text", "")); f.q_edit.setPlaceholderText("Your question")
    f.q_edit.setFixedHeight(72)
    f.q_edit.textChanged.connect(lambda: a.__setitem__("text", f.q_edit.toPlainText()))
    col.addWidget(f.q_edit)
    f.q_cust = _btn("For the customer", "Kept in the Q&A log (Overview > Customer Q&A), for the official Q&A submission",
                    lambda: ask_take(page, "customer"))
    f.q_team = _btn("For our team", "Kept in the Question log on Authors, for our response team", lambda: ask_take(page, "team"))
    col.addWidget(f.q_cust); col.addWidget(f.q_team)
    col.addWidget(_btn("Cancel", "", lambda: escape(page)))
    f.q_edit.setFocus()


def ask_take(page, to, text=None):
    """The question typed in the menu, kept For the customer or For our team (answer 9)."""
    a = getattr(page, "_q_ask", None)
    if not a:
        return None
    text = " ".join((a.get("text", "") if text is None else text).split())
    if not text:
        page.host.status("Type the question first.")
        return None
    M = _M(page)
    rows = [x for x in page.selected() if x["id"] in a["ids"]] or page.selected()
    if not rows and M is not None:                        # SP3 (4.261.0): the piece asked about, if the selection went
        by = {it.get("id"): it for it in M.items}
        rows = [by[i] for i in a["ids"] if i in by]
    quote, src = page.capture_source()
    ref = (CS.ref_of(M, rows[0]) or __import__("assignlinks").ref_of(rows[0])) if rows and M is not None else ""
    rec = _rec(page)
    if to == "customer":
        from . import captureview as CV
        out = CV.file_question(page.host, {"question": text, "quote": quote, "doc": (src or {}).get("doc", "") or page.file,
                                           "section": ref, "page": str((src or {}).get("page", "")), "category": "Technical", "owner": ""},
                               dict(src or {}, sid=rows[0]["id"] if rows else ""))
        msg = "Kept in the Q&A log, for the customer (Overview > Customer Q&A)."
    else:
        import authorq as AQ
        from . import sharedfacts as SF
        import setupdoc as SD
        ours = ", ".join(SD.item_sections(M, rows[0])) if rows and M is not None else ""     # SP3: the section we answer it in
        out = AQ.from_shred(rec, text, ref, rows[0]["id"] if rows else "", page.file, author=SF.who(), section=ours)
        msg = "Kept in the Question log on Authors, for our team."
    page._q_ask = None
    diag.activity("shred_question_kept")
    page.host.status(msg)
    refresh(page)
    page.view.setFocus()
    return out


def _acr_box(page, f, col, key):
    a = page._acr_ask
    unit = key == "unit"
    f.acr_short = QLineEdit(a.get("short", "")); f.acr_short.setPlaceholderText("Unit" if unit else WHAT[key])
    if unit:                                                  # the unit is the words selected; only its meaning is typed
        f.acr_short.setText(" ".join(page.capture_source()[0].split())[:40]); f.acr_short.setReadOnly(True)
    f.acr_long = QLineEdit(a.get("long", "")); f.acr_long.setPlaceholderText("What it means" if unit else "What it stands for")
    f.acr_short.textChanged.connect(lambda t: a.__setitem__("short", t))
    f.acr_long.textChanged.connect(lambda t: a.__setitem__("long", t))
    for e in (f.acr_short, f.acr_long):
        e.returnPressed.connect(lambda: acr_take(page))
        col.addWidget(e)
    f.acr_ok = _btn("Add", "Into the Units of Measurement table" if unit else "Into the effort's acronym list", lambda: acr_take(page), lead=True)
    col.addWidget(f.acr_ok)
    col.addWidget(_btn("Cancel", "", lambda: escape(page)))
    f.acr_short.setFocus()


def acr_take(page):
    a = getattr(page, "_acr_ask", None)
    if not a:
        return None
    short, long_ = " ".join(a.get("short", "").split()), " ".join(a.get("long", "").split())
    if a["kind"] == "unit":
        out = page.do_bin("unit", answer={"bin": "unit", "value": long_, "note": "", "sections": []})
    elif not short:
        page.host.status("Type it first.")
        return None
    else:
        from . import captureview as CV
        text, src = page.capture_source()
        out = CV.file_acronym(page.host, short, long_, dict(src or {}, text=text))
    page._acr_ask = None
    diag.activity("shred_menu_term_added")
    refresh(page)
    page.view.setFocus()
    return out


def right_menu(page, m, rows):
    """The right-click on a piece: Combine and Split, the menu's own buttons repeated (answer 10), and the compliance
    language the dragged words are (4.18.0), which stays where it was."""
    for key in ("combine", "split"):
        a = m.addAction(WHAT[key], lambda k=key: pick(page, k))
        a.setEnabled(_enabled(page, key, rows))
    m.addAction("Make a Note", lambda: _note(page)).setEnabled(bool(rows))      # 4.363.0 (LU-4): was Send to idea tray
    try:
        iid = rows[-1]["id"] if rows else None
        if iid:
            __import__("skqt.complmark", fromlist=["x"]).add_actions(page, m, iid)
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return m


def enter(page):
    """Enter while the menu holds a question of its own; None when it holds none."""
    if getattr(page, "_acr_ask", None):
        return acr_take(page)
    if getattr(page, "_fmt_ask", None):                      # 4.305.0 (SF-3)
        if page._fmt_ask["ids"] == [it["id"] for it in page.selected()]:
            __import__("skqt.shredformat", fromlist=["x"]).ask_take(page)
            return True
        page._fmt_ask = None
    if getattr(page, "_goes_ask", None):                     # 4.128.0 (SM3): Enter takes the lead named
        G = __import__("skqt.shredgoes", fromlist=["x"])
        if G.asking(page, page.selected()) is not None:
            return G.take(page)
        page._goes_ask = None                                # asked about other pieces: put down
    return None
