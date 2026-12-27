"""Goes to, at the top of Shred's menu (4.304.0; step SF-2 of claude/stationkeeper-shred-one-menu-direction.md, "Shred
feeds the matrix and the formatting"). Every piece says where it goes: a section of the outline, picked from a list, or
Formatting. The first time under a customer heading, "Everything under L.4.1 (12)" is ticked: the heading is matched to
the section and what is marked under it later goes there by itself. After that a pick changes this piece only, unless the
box is ticked again. A heading with no section offers to add one with the customer's title. The rules are goesto.py.
Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QComboBox, QLabel

import compmark as CM
import diag
import goesto as GT
import outline_ops as O
from . import design as D

ADD = "\x00add"                  # the list's last line: Add as a New Section


class _List(QComboBox):
    """The wheel scrolls the menu, not the list: a section is never changed by scrolling past it."""
    def wheelEvent(self, e):
        e.ignore()


def _M(page):
    return page.R.M if getattr(page, "R", None) is not None else None


def is_format(page, it):
    """The piece was filed as a Formatting Requirement."""
    return "format" in ((getattr(page, "marks", None) or {}).get(it.get("id")) or []) or CM.marks(_M(page)).get(it.get("id")) == GT.FORMATTING


def _short(text, n=34):
    return text if len(text) <= n else text[:n - 3].rstrip() + "..."


def choice(page, it):
    """(section, everything under the heading) as the menu shows them now: his pick, else the app's suggestion."""
    M = _M(page)
    p = getattr(page, "_goes_pick", None)
    if p and p["id"] == it.get("id") and (not p["label"] or O.index_of(M, p["label"]) >= 0):
        return p["label"] or CM.suggested_section(M, it), p["all"]
    return CM.suggested_section(M, it), not GT.matched(M, it)


def _keep(page, it, label=None, every=None):
    lab, al = choice(page, it)
    page._goes_pick = {"id": it.get("id"), "label": lab if label is None else label, "all": al if every is None else bool(every)}


def fill(page, f, col, it, sug, fmt):
    """The Goes to lines for the one piece selected. sug: a kind is suggested; fmt: it only sets formatting."""
    M = _M(page)
    f.sec = f.every = f.goes_add = f.put = f.show = f.goes_to = None
    marked = bool(CM.kinds_of(it))
    if fmt or (is_format(page, it) and not marked):
        return __import__("skqt.shredformat", fromlist=["x"]).fill(page, f, col, it, not fmt)      # 4.305.0 (SF-3)
    if not (marked or sug):
        return
    num, title = GT.heading(M, it)
    head = GT.name(num, title)
    secs = CM.sections_of(M, it)
    want, every = choice(page, it)
    if marked and it.get("decision") != "Keep":
        return
    f.goes_to = QLabel("Goes to:"); col.addWidget(f.goes_to)
    c = f.sec = _List(); c.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon); c.setMinimumContentsLength(18)
    c.setAccessibleName("Goes to section")
    now = secs[0] if secs else want
    submits = __import__("howsubmit").heading(title)         # 4.356.0 (D62 5): General Instructions is no section of ours
    if not now and submits:
        c.addItem("No section: it says how to submit", "")
    elif not now:
        c.addItem(f"No section matches {_short(head)}" if head else "Not in a section yet", "")
    for o, lab in zip(M.outline, O.labels(M)):
        c.addItem("    " * (o.get("level", 1) - 1) + lab, lab)
    if head:
        c.insertSeparator(c.count())
        c.addItem(f"Add {_short(title or num, 28)} as a New Section", ADD)
    c.setCurrentIndex(max(0, c.findData(now)))
    c.setToolTip((f"In the matrix under {', '.join(secs)}. " if secs else "") + "Pick the section of our outline this piece is answered in")
    c.activated.connect(lambda _i, b=c, i=it["id"]: picked(page, i, b.currentData()))
    col.addWidget(c)
    if len(secs) > 1:
        x = QLabel("Also in: " + ", ".join(secs[1:])); x.setWordWrap(True); col.addWidget(x)
    if head:
        n = len(GT.under(M, it))
        b = f.every = QCheckBox(f"Everything under {_short(num or title, 24)} ({n})"); b.setChecked(every and not secs)
        if secs:
            p = getattr(page, "_goes_pick", None)
            b.setChecked(bool(p and p["id"] == it["id"] and p["all"]) or not GT.matched(M, it))
        b.setToolTip(f"Ticked: what you mark under {head} goes to the same section, now and later. Unticked: this piece only")
        b.toggled.connect(lambda on, x=it: _keep(page, x, every=on))
        col.addWidget(b)
    if not now and head:
        f.goes_add = _btn(f"Add {_short(title or num, 28)} as a New Section", _add_tip(M, it), lambda: add(page, it["id"]), lead=marked and not submits)
        col.addWidget(f.goes_add)
    if secs:
        f.show = _btn("Show in Matrix", "Its row in the compliance matrix", lambda: show_matrix(page, it["id"]))
        col.addWidget(f.show)
    elif marked and now:
        f.put = _btn("Put It There", "The piece goes to the section shown", lambda: put(page, it["id"]), lead=True)
        col.addWidget(f.put)


def _add_tip(M, it):
    how, lab = GT.spot(M, it)
    where = {"after": f"after {lab}", "under": f"under {lab}"}.get(how, "at the end")
    return f"One more section in our outline, with the customer's title, {where}"


def _btn(*a, **k):
    return __import__("skqt.shredmenu", fromlist=["x"])._btn(*a, **k)


def _again(page):
    __import__("skqt.shredselbar", fromlist=["x"]).later(page)


def picked(page, iid, label):
    """A line of the list. A marked piece goes there at once; for one only suggested, Take the suggestion uses it."""
    M = _M(page)
    it = page.R.item(iid)
    if it is None or not label:
        return None
    if label == ADD:
        return add(page, iid)
    f = page.sel_bar
    every = bool(getattr(f, "every", None) is not None and f.every.isChecked())
    _keep(page, it, label=label, every=every)
    if CM.kinds_of(it) and it.get("decision") == "Keep":
        return put(page, iid)
    _again(page)
    return label


def put(page, iid, quiet=False):
    """The piece goes to the section shown: with the box ticked, its heading is matched and the rest follow."""
    M = _M(page)
    it = page.R.item(iid)
    label, every = choice(page, it)
    if not label:
        return 0
    num, title = GT.heading(M, it)
    with page.R.group():
        page.R.snap(f"Goes to {label}")
        moved = GT.match(M, it, label) if every and (num or title) else []
        if not moved and it.get("map") != label:
            GT.put(M, it, label); moved = [it]
    page._goes_pick = None
    diag.activity("shred_goes_to", n=len(moved), added=1 if every else 0)
    msg = f"{iid}: goes to {label}." if not every or not (num or title) else f"{num or title} goes to {label}: {len(moved)} piece{'' if len(moved) == 1 else 's'} there now."
    if not quiet:
        __import__("skqt.comppass", fromlist=["x"]).done(page, msg)
    return len(moved)


def add(page, iid):
    """Add as a New Section: the outline gets the customer's title, and the heading is matched to it."""
    M = _M(page)
    it = page.R.item(iid)
    if it is None:
        return ""
    with page.R.group():
        page.R.snap("New section from a customer heading")
        lab = GT.add(M, it)
    if not lab:
        page.host.status("The heading has no title to name a section with.")
        return ""
    page._goes_pick = None
    diag.activity("shred_section_added")
    __import__("skqt.comppass", fromlist=["x"]).done(page, f"{lab} added to the outline.")
    return lab


def marked(page, rows):
    """Pieces just marked a kind: they go where their heading is matched. Returns how many."""
    M = _M(page)
    n = sum(len(v) for v in GT.follow(M, rows).values())
    return n


def show_matrix(page, iid):
    """Show in Matrix: the piece's row, in the view the matrix is open on."""
    w = page.host
    it = page.R.item(iid)
    if w.go("matrix") is False or it is None:
        return False
    mp = w.matrix_page
    mp.only = None
    if mp.d.get("layout", "outline") == "outline" and mp.view != "lm":
        mp.preview()
        row = next((i for i, x in enumerate(mp._shown) if x.get("map") == it.get("map")), -1)
        table = mp.table
    else:
        mp.switch(__import__("skqt.matrixpage", fromlist=["x"]).BY_REQ)
        row = next((i for i, x in enumerate(mp.grid.data) if x.get("id") == iid), -1)
        table = mp.grid.table
    if row < 0:
        return False
    table.selectRow(row)
    table.scrollTo(table.model().index(row, 0))
    return True


def show_formatting(page):
    return page.host.go("effortfmt")


def margin(page, it):
    """The end of a piece's label beside the page: the section it goes to, or that it has none yet."""
    if not getattr(page, "menu_on", False):
        return ""
    M = _M(page)
    if not M.outline:
        return ""
    lab = it.get("map") or ""
    if not lab:
        return "no section yet"
    o = next((o for o in M.outline if __import__("compliance").outline_label(o) == lab), None)
    return "to " + ((o or {}).get("num") or _short(lab, 14))
