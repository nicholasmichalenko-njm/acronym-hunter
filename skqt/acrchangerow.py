"""A line's own actions on Acronyms > Changes (4.180.0, step DC4 of the Acronyms drafts design; his card P4,
2026-12-11 11:15 MT: "On Changes, where it is shown").

dress(page, item, i, row) puts a line's actions on the line itself (links in its last column) and, for Meaning differs,
each meaning under it with Use this one. picked(page) shows the picked line's place in the draft beside the list, with
the term's decision card (skqt/acrchangeplace.py). Gone: Take out of the list and Keep when no draft uses the term any
more, Show where it was (the draft before, at the place, no card). First use moved: Open on First use. The same
actions are in the line's menu (right-click, or the Menu key). After a decision the page is filled again, so the line
says what was decided, and the next New line still to decide is picked. What a line says and offers is
acrchangeact.dress. Plain Qt; rules only (No AI)."""
import html

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QMenu, QTreeWidgetItem

import acrchangeact as CA
import acrchecks as AK
import diag
from . import design as D

MEAN, ACTS = Qt.UserRole + 2, Qt.UserRole + 3
FIGS = (AK.FIG_CHANGED, AK.UNREAD)


def _links(labels, on, lead=""):
    ink = D.tokens()["accent"]
    lab = QLabel((html.escape(lead) + " &nbsp; " if lead else "")
                 + " &nbsp; ".join(f'<a href="{k}" style="color: {ink};">{html.escape(a)}</a>' for k, a in enumerate(labels)))
    lab.setTextFormat(Qt.RichText); lab.setContentsMargins(D.SPACE["xs"], 0, D.SPACE["s"], 0)
    lab.setTextInteractionFlags(Qt.LinksAccessibleByMouse | Qt.LinksAccessibleByKeyboard)
    lab.labels = list(labels)
    lab.linkActivated.connect(lambda href: on(labels[int(href)]))
    return lab


def dress(page, it, i, r):
    """The line's actions on a line of their own right under it (they are never cut off by the list's width), and each
    meaning of a Meaning differs line with where it is from and Use this one."""
    from .acrchangespage import ROW
    t = page.tree
    if r.get("acts"):
        kid = QTreeWidgetItem(["", ""])
        kid.setData(0, ROW, i); kid.setData(0, ACTS, True); kid.setFlags(Qt.ItemIsEnabled)
        it.addChild(kid)
        kid.setFirstColumnSpanned(True)
        t.setItemWidget(kid, 0, _links(r["acts"], lambda a, i=i: (page.select(i), act(page, a))))
    for text, where, offered in r.get("meanings") or []:
        kid = QTreeWidgetItem([text, "" if offered else where])
        kid.setData(0, ROW, i); kid.setData(0, MEAN, text); kid.setToolTip(0, text); kid.setToolTip(1, where)
        kid.setData(1, Qt.AccessibleTextRole, where + (". " + CA.USE if offered else ""))
        it.addChild(kid)
        if offered:
            t.setItemWidget(kid, 1, _links([CA.USE], lambda _a, i=i, m=text: use_meaning(page, page.rows[i], m), lead=where))
    it.setExpanded(True)


def _kids(page, i, acts):
    it = page._items().get(i)
    return [it.child(k) for k in range(it.childCount()) if bool(it.child(k).data(0, ACTS)) == acts] if it is not None else []


def links_of(page, i):
    return [a for kid in _kids(page, i, True) for a in getattr(page.tree.itemWidget(kid, 0), "labels", [])]


def meaning_links(page, i):
    return [list(getattr(page.tree.itemWidget(kid, 1), "labels", [])) for kid in _kids(page, i, False)]


def meanings_of(page, i):
    """[(meaning, where it is from)] as the lines under a Meaning differs line say them."""
    return [(kid.text(0), kid.toolTip(1)) for kid in _kids(page, i, False)]


# ------------------------------------------------------------ the place beside the list
def ready(page):
    """The place is made once the effort's finds are open; it shows when a line is picked."""
    if page.place is not None:
        return page.place
    ap = getattr(page.host, "acronym_page", None)
    if ap is None or getattr(ap, "session", None) is None:
        return None
    from .acrchangeplace import Place
    page.place = Place(ap, on_decided=lambda moved: decided(page, moved))
    page.side.layout().addWidget(page.place)
    return page.place


def _reading(page, base=False):
    """(the reading, its file on this PC, its name as Documents names it) for the draft picked, or the one compared with."""
    import acrreadings as AR
    import draftvols as DV
    ws, vol = page.host.ws, page.f_draft.currentData()
    h = AK.history(ws, vol) if ws is not None and vol else []
    c = (AK.base_of(h, page.f_base.currentData() or AK.BEFORE) if base else h[-1]) if h else None
    if c is None:
        return None, "", ""
    try:
        path = DV.version_file(ws, vol, c.get("file", ""))
    except Exception:  # noqa: BLE001  Documents could not be read: the place says the file is not here
        diag.swallowed()
        path = ""
    return c, path, AR.label(c, vol, AR.numbers(ws))


def picked(page):
    if getattr(page, "_quiet", False):
        return None
    r = page.current()
    if r is None or not r.get("place") or ready(page) is None:
        _hide(page)
        if page.place is not None:
            page.place.close_bar()
            page.place.only = None
        return None
    _c, path, words = _reading(page)
    page.side.setVisible(True)
    diag.activity("acronym_change_place")
    return page.place.at(path, r["term"], words, card=True)


def _hide(page):
    """The place put away. The list takes the keyboard first when the place had it; else Qt hands it to a link on
    another line, and that line becomes the one picked."""
    from PySide6.QtWidgets import QApplication
    fw = QApplication.focusWidget()
    if fw is not None and page.side.isAncestorOf(fw):
        page.tree.setFocus()
    page.side.setVisible(False)


def put_away(page):
    """The place leaves with its line, unless it shows where a Gone term was (that line has no place of its own)."""
    r = page.current()
    if r is not None and r["kind"] == AK.GONE and page.side.isVisibleTo(page) and getattr(page.place, "card", True) is False \
            and page.place.only == [r["term"]]:
        return False
    _hide(page)
    if page.place is not None:
        page.place.close_bar()
    return True


def keys(page):
    from PySide6.QtGui import QKeySequence, QShortcut
    page._enter = []
    for k in (Qt.Key_Return, Qt.Key_Enter):
        sc = QShortcut(QKeySequence(k), page.tree); sc.setContext(Qt.WidgetShortcut)
        sc.activated.connect(lambda: enter(page))
        page._enter.append(sc)


def enter(page):
    """Enter on a line: into its card when one is open (its meaning box, where Enter adds the term), else where the
    term is kept, as a double-click."""
    pl = page.place
    if page.current() is not None and pl is not None and page.side.isVisibleTo(page) and pl.bar is not None:
        box = getattr(pl.bar, "typed", None)
        (box if box is not None else pl.text).setFocus()
        return "card"
    return page.open_current()


def where_was(page, r):
    if ready(page) is None:
        return None
    _c, path, words = _reading(page, base=True)
    page.side.setVisible(True)
    diag.activity("acronym_change_where_was")
    return page.place.at(path, r["term"], words, card=False)


def decided(page, moved):
    """A decision on the card (or its Undo): the line says so, and the next New line still to decide is picked."""
    cur = page.current()
    page.fill()
    if not moved:                                           # Undo: the line of the term taken back is the one picked
        back = [x.get("term") for x in page.place.selected()] if page.place is not None else []
        i = next((i for i, r in enumerate(page.rows) if back and r["term"] == back[0] and r["kind"] == AK.NEW), None)
        if i is not None and page.rows[i] is not page.current():
            page._quiet = True
            page.select(i)
            page._quiet = False
        return None
    if cur is None:
        return None
    at = next((i for i, r in enumerate(page.rows) if (r["kind"], r["term"]) == (cur["kind"], cur["term"])), -1)
    order = list(range(at + 1, len(page.rows))) + list(range(0, max(at, 0)))
    nxt = next((i for i in order if page.rows[i]["kind"] == AK.NEW and not page.rows[i].get("decided") and page.rows[i].get("place")), None)
    return page.select(nxt) if nxt is not None else None


# ------------------------------------------------------------ the actions
def _refill(page):
    ap = getattr(page.host, "acronym_page", None)
    if ap is not None and getattr(ap, "session", None) is not None:
        ap.fill()                                           # the list and Decide's counts follow
    return page.fill()


def take_out(page, r):
    s = page.session()
    if s is None or s.effort is None:
        return 0
    n = s.list_remove([r["term"]])
    CA.took_out(page.host.ws, r["volume"], r["term"])
    diag.activity("acronym_change_take_out")
    page.host.toast(f"{r['term']} taken out of the acronym list.")
    _refill(page)
    return n


def keep(page, r):
    CA.keep(page.host.ws, r["volume"], r["term"])
    diag.activity("acronym_change_keep")
    return page.fill()


def use_meaning(page, r, meaning):
    s = page.session()
    if s is None or not meaning:
        return False
    ok = s.list_definition(r["term"], meaning)
    CA.used(page.host.ws, r["volume"], r["term"], meaning)
    diag.activity("acronym_change_use_meaning")
    page.host.toast(f"The list now says {r['term']}: {meaning}.")
    _refill(page)
    return ok


def open_first(page, r):
    page.host.go("draftacr")
    return "draftacr"


DO = {CA.TAKE: take_out, CA.KEEP: keep, CA.WHERE: where_was, CA.FIRST: open_first}


def actions(page, r):
    return [(a, lambda a=a, r=r: DO[a](page, r)) for a in (r or {}).get("acts") or []]


def act(page, label):
    r = page.current()
    fn = dict(actions(page, r)).get(label) if r is not None else None
    return fn() if fn is not None else None


def menu_items(page):
    r = page.current()
    if r is None:
        return []
    listed, _c = page._lists()
    where = "Open on Graphics" if r["kind"] in FIGS else "Open on Lists" if r["term"] in listed else "Open on Decide"
    return actions(page, r) + [(where, page.open_current)]


def menu(page, pt):
    it = page.tree.itemAt(pt)
    if it is not None:
        page.tree.setCurrentItem(it)
    items = menu_items(page)
    if not items:
        return None
    m = QMenu(page.tree)
    for label, fn in items:
        m.addAction(label, fn)
    return m.exec(page.tree.viewport().mapToGlobal(pt))
