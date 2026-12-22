"""Keep part of a find, on the acronym card in the margin (4.96.0; acrkeep; Nicholas 2026-11-24 15:41). The find is read
right and only a part of it is the term (OPGA of OPGA-8).

Two ways in, one result. On the card of a find that sits inside a longer find (OPGA is part of OPGA-8 here): Keep only
OPGA (K). On the card of the longer find itself: Keep part of it..., which shows the find as its pieces; the letters in
front are picked, a click picks others, Enter keeps them. The part is then a find to decide like any other, and the find
as written is tied to it and not offered again in this effort.

The same pattern is asked once, on the card: "Also keep OPGA from OPGA-12, OPGA-3 (2 more places)?", Yes (Enter) or
Just this one. The answer is kept with the effort and holds on later scans. One line with Undo says what happened.
Rules only (No AI); nothing leaves the PC."""
import html

from PySide6.QtWidgets import QPushButton, QVBoxLayout, QWidget

import acrkeep as KP
import acrpages as AG
import diag
from . import design as D

PART = "Pick letters..."  # 4.188.1: under Add to effort list (was Keep part, under Change the term)


def only_label(part):
    return f"Keep only {part}"


def can_only(s, part, whole):
    """True when the card of a part found inside a longer find can offer Keep only: the longer find has pieces, holds
    the part, and nobody has decided it."""
    return bool(part and whole and part != whole and part in whole and KP.can_keep(whole)
                and AG.state_of(s.results.get(whole) or {}) == "decide")


# ------------------------------------------------------------------ a panel on the card
def _panel(op, f, keys):
    """An empty panel at the foot of the card; the card's keys are the panel's until it closes. Returns its column."""
    from . import acrmargin as MG
    close(op, f, place=False)
    f.keep_w = QWidget()
    col = QVBoxLayout(f.keep_w); col.setContentsMargins(0, 6, 0, 0); col.setSpacing(4)
    __import__("skqt.acrmargin", fromlist=["x"]).add_above_room(f.inner.layout(), f.keep_w)     # 4.187.12
    if getattr(f, "middle", None) is not None:          # CD1 (4.168.0): in place of the card's middle
        f.middle.setVisible(False)
    f.keep_saved = dict(f.keys)
    f.keys = dict(keys, Escape=lambda: close(op, f))
    return col


def _shown(op, f):
    from PySide6.QtWidgets import QApplication
    from . import acrmargin as MG
    MG.place(op)
    QApplication.processEvents()
    try:
        f.scroll.ensureWidgetVisible(f.keep_w)
    except RuntimeError:
        pass
    return f.keep_w


def close(op, f, place=True):
    """Esc, or Back: the panel leaves and the card's own keys are back. Nothing is changed."""
    w = getattr(f, "keep_w", None)
    if w is None:
        return False
    f.keep_w = None
    w.setVisible(False); w.setParent(None); w.deleteLater()
    if getattr(f, "middle", None) is not None:
        f.middle.setVisible(True)
    f.keys = getattr(f, "keep_saved", f.keys)
    if place:
        from . import acrmargin as MG
        MG.place(op)
    return True


# ------------------------------------------------------------------ the pieces of a find
def open_pieces(op, f, find, tab=False):
    """Keep part of it...: the find as its pieces. The letters in front are picked; a click picks or leaves a piece;
    Enter keeps what is picked (from the first picked piece to the last, as written). tab (4.297.0, + Part): the part
    picked gets a tab of its own on the card; nothing is kept or decided yet."""
    from .adaptive import FlowLayout
    t = D.tokens()
    col = _panel(op, f, {})
    f.keep_tab = tab
    col.addWidget(D.label(f"<b>{'Decide' if tab else 'Keep'} which part of {html.escape(find)}?</b>"))
    style = (f"QPushButton{{border:1px solid {t['border_strong']};border-radius:12px;padding:3px 10px;background:{t['surface']};"
             f"color:{t['text']}}}QPushButton:checked{{border:2px solid {t['accent']};background:{t['accent_soft']};"
             f"color:{t['accent']};font-weight:600}}")
    row = FlowLayout(); row.setSpacing(4)
    lead = set(KP.lead(find))
    f.piece_btns = {}
    for i, (text, _a, _b, keepable) in enumerate(KP.pieces(find)):
        if not keepable:
            row.addWidget(D.label(html.escape(text), "muted", wrap=False))
            continue
        b = QPushButton(text); b.setCheckable(True); b.setStyleSheet(style); b.setChecked(i in lead)
        b.setToolTip("Click to keep this piece, or to leave it out")
        b.clicked.connect(lambda _c=False: _say_part(f, find))
        row.addWidget(b); f.piece_btns[i] = b
    col.addLayout(row)
    from PySide6.QtWidgets import QLineEdit                  # SF5 (4.167.4; his words 2026-12-08: "doesnt let me text
    f.keep_typed = QLineEdit(); f.keep_typed.setPlaceholderText("Or type the part, as written in it")   # what to keep")
    f.keep_typed.textChanged.connect(lambda _t: _say_part(f, find))
    col.addWidget(f.keep_typed)
    f.keep_main = D.button("", "primary", lambda: _keep_picked(op, f, find))
    col.addWidget(f.keep_main)
    f.keep_each = D.button("", None, lambda: _keep_each(op, f, find),           # KE1 (2026-12-21): two parts, each its own
                           f"Each picked part is its own find to decide; {find} is not kept as one term")
    col.addWidget(f.keep_each)
    f.keep_says = D.label("", "muted"); col.addWidget(f.keep_says)
    col.addWidget(D.button("Back", "ghost", lambda: close(op, f), "Close this without changing anything"))
    f.keys["enter"] = f.keep_main.click
    _say_part(f, find)
    diag.activity("acronym_keep_part_opened")
    return _shown(op, f)


def picked(f, find):
    typed = getattr(f, "keep_typed", None)
    if typed is not None and typed.text().strip():
        return KP.typed_part(find, typed.text())
    return KP.part_of(find, [i for i, b in getattr(f, "piece_btns", {}).items() if b.isChecked()])


def picked_each(f, find):
    """KE1: the picked pieces as separate parts (LH and MLG of LH MLG), or [] (typed, or fewer than two)."""
    typed = getattr(f, "keep_typed", None)
    if getattr(f, "keep_tab", False) or typed is not None and typed.text().strip():
        return []
    return KP.parts_each(find, [i for i, b in getattr(f, "piece_btns", {}).items() if b.isChecked()])


def each_label(parts):
    return "Keep " + (" and ".join(parts) if len(parts) == 2 else ", ".join(parts[:-1]) + " and " + parts[-1]) + " on their own"


def _say_part(f, find):
    part = picked(f, find)
    each = picked_each(f, find)
    b = getattr(f, "keep_each", None)
    if b is not None:
        b.setText(each_label(each) if each else "")
        b.setVisible(bool(each and part))                  # the whole picked: the main button keeps them on their own
    if each and not part:
        f.keep_main.setText(each_label(each)); f.keep_main.setEnabled(True)
        f.keep_says.setText(f"{' and '.join(each)} are each a find to decide. {find} is not kept as one term and is not "
                            "offered again in this effort.")
        return each
    tab = getattr(f, "keep_tab", False)
    f.keep_main.setText(" ".join(["Decide" if tab else "Keep"] + ([part] if part else [])))
    f.keep_main.setEnabled(bool(part))
    if tab and part:
        f.keep_says.setText(f"{part} gets a tab of its own on the card. Nothing is decided yet.")
        return part
    f.keep_says.setText(f"{part} is the term. {find} stays found as written, counts for {part}, and is not offered again "
                        "in this effort." if part else (f"{f.keep_typed.text().strip()} is not a part of {find} as written: type it as it is in {find}."
                                if getattr(f, "keep_typed", None) is not None and f.keep_typed.text().strip()
                                else f"Pick the part of {find} to decide on its own." if tab
                                else f"Pick the part of {find} that is the term, or two parts to keep each on its own."))
    return part


def _keep_picked(op, f, find):
    part = picked(f, find)
    if getattr(f, "keep_tab", False):
        return __import__("skqt.parttabs", fromlist=["x"]).add_part(op, part) if part else None
    if not part:
        return _keep_each(op, f, find)
    return run(op, f, find, part)


def _keep_each(op, f, find):
    """KE1: every picked part its own find to decide; the find as written is not kept as one term. One line with Undo."""
    each = picked_each(f, find)
    if not each:
        return None
    from . import acrmove as MV
    s = op.session
    after = MV.handled(op)
    kept, back = KP.keep_each(s, find, each)
    if not kept:
        op.page.host.status(f"{find} could not be kept as {' and '.join(each)}.")
        return None
    diag.activity("acronym_parts_kept_each", n=len(kept))
    line = f"{' and '.join(kept)} are kept from {find}, each on its own. {find} is not offered again in this effort."
    open_ = [p for p in kept if AG.state_of(s.results.get(p) or {}) == "decide"]
    op.decided("", undo=back, line=line, move=not open_)
    if open_:                                        # the first part still to decide, where the find was
        idx = [i for i, x in enumerate(op.items) if x.get("term") in open_ and op.visible(i) and not x.get("behind")]
        same = [i for i in idx if after is not None and MV.order_of(op.items[i])[:2] == after[:2]]
        if same or idx:
            op.force_decide = True
            op.select((same or idx)[:1])
    return line


# ------------------------------------------------------------------ the question, asked once
def run(op, f, find, part):
    """Keep the part. When other finds of the same pattern are still to decide and the question was never answered in
    this effort, it is asked on the card first."""
    s = op.session
    others = KP.alike(s, find, part)
    said = KP.answer(s, part)
    if others and said is None:
        return ask(op, f, find, part, others)
    return finish(op, find, part, (True if said else False) if (others and said is not None) else None)


def ask(op, f, find, part, others):
    s = op.session
    col = _panel(op, f, {})
    q = D.label(f"<b>{html.escape(KP.question(part, others, KP.places(s, others)))}</b>"); col.addWidget(q)
    col.addWidget(D.label(f"Yes also reads any {part}, a hyphen and a number found later as {part}.", "muted"))
    f.keep_yes = D.button("Yes", "primary", lambda: finish(op, find, part, True))
    f.keep_one = D.button("Just this one", None, lambda: finish(op, find, part, False),
                          f"Only {find}. The others stay finds to decide, and this is not asked again for {part}")
    col.addWidget(f.keep_yes); col.addWidget(f.keep_one)
    col.addWidget(D.button("Back", "ghost", lambda: close(op, f), "Close this without changing anything"))
    f.keys["enter"] = f.keep_yes.click
    return _shown(op, f)


def line_of(s, find, part, tied, every):
    line = f"{part} is kept from {find}. {find} is not offered again in this effort."
    rest = [t for t in tied if t != find]
    if rest:
        line += (f" Also from {', '.join(rest[:3])}{'...' if len(rest) > 3 else ''}, and from any {part} with a hyphen and a "
                 "number found later.")
    elif every:
        line += f" Any {part} with a hyphen and a number found later reads as {part} too."
    st = AG.state_of(s.results.get(part) or {})
    if st == "list":
        line += f" {part} is already in the effort list."
    elif st == "not":
        line += f" {part} is Not a term in this effort."
    return line


def finish(op, find, part, every):
    """The keep itself, one line with Undo, and the part selected where the find was, to decide like any find."""
    from . import acrmove as MV
    s = op.session
    after = MV.handled(op)
    tied, back = KP.keep(s, find, part, every)
    if not tied:
        op.page.host.status(f"{find} could not be kept as {part}.")
        return None
    diag.activity("acronym_part_kept", n=len(tied))
    open_ = AG.state_of(s.results.get(part) or {}) == "decide"
    line = line_of(s, find, part, tied, every)
    op.decided("", undo=back, line=line, move=not open_)
    if open_:                                        # the part, where the find was: its card opens to decide it
        idx = [i for i, x in enumerate(op.items) if x.get("term") == part and op.visible(i) and not x.get("behind")]
        same = [i for i in idx if after is not None and MV.order_of(op.items[i])[:2] == after[:2]]
        if same or idx:
            op.force_decide = True
            op.select((same or idx)[:1])
    return line


# ------------------------------------------------------------------ what the card says of a kept part
def found_as_line(s, term, key):
    """"Found here as OPGA-8, OPGA-12." for a term kept from longer finds on this page, or ""."""
    got = KP.found_as(s, term, key)
    return ("Found here as " + ", ".join(got[:4]) + ("..." if len(got) > 4 else "") + ".") if got else ""
