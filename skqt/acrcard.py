"""A term's card on Acronym Findings (3.61.0: lighter at the top).

At the top: the status, the proposed meaning (other possibilities folded away), the find as text you can copy, the
definition box and the actions. Then the preview. Pills, counts, the equation list and every place sit under Details.
"""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QListWidget, QVBoxLayout, QWidget

import app_gui as A
import acrmore as AM
import acrsay as SAY
from . import design as D
from . import acrextras as AX
from counted import s as _pl


def _fold(page, title, inner, open_=False):
    """A button that shows or hides a block. Returns (button, block)."""
    block = QWidget(); block.setLayout(inner); block.setVisible(open_)
    btn = D.button(("Hide " if open_ else "Show ") + title, "ghost")

    def flip():                                          # isHidden: right while the card's tab is not showing too
        block.setVisible(block.isHidden())
        btn.setText(("Show " if block.isHidden() else "Hide ") + title)
    btn.clicked.connect(flip)
    return btn, block


def build(page, t, kind_tone):
    s = page.session
    d = s.results[t]
    body = page.body
    kind = "excluded" if d.get("excluded") else A.status_kind(d.get("status", ""))
    top = QHBoxLayout(); top.setSpacing(D.SPACE["s"])
    top.addWidget(D.Pill(SAY.shown(A.status_text(d.get("status", ""))), kind_tone.get(kind, "accent")))
    top.addWidget(D.label(f"found {d.get('count', 0)} time{_pl(d.get('count', 0))}", "muted", wrap=False))
    top.addStretch(1)
    body.addLayout(top)

    # ---- the meaning
    chosen = d.get("selected_definition", "")
    body.addWidget(D.label(f"Definition: <b>{SAY.definition(chosen)}</b>" if chosen else "Definition: none chosen yet"))
    # 3.88.0: what it could mean, in the stated order, each with its source and why; two customer meanings need a choice
    import acrsuggest as AS
    hint = AS.not_a_term_hint(t)
    if hint and not d.get("excluded") and d.get("effort") != "Not a term":
        hr = QHBoxLayout(); hr.setSpacing(D.SPACE["s"])
        hr.addWidget(D.label(f"Suggested: Not a term in this effort. {hint}.", "muted"), 1)
        hr.addWidget(D.button("Not a term", "ghost", lambda: page.set_status([t], "Not a term")))
        body.addLayout(hr)
    means = AS.meanings(d)
    lists = __import__("acrcustlist").choice(d)                 # 4.151.0 (CL1): the customer's lists disagree
    if lists:
        body.addWidget(D.label("Needs a choice: the customer's lists give more than one meaning ("
                               + "; ".join(f"{x['definition']}, {' and '.join(x['lists']) or 'a list'}" for x in lists)
                               + "). Neither is taken on its own; pick the one this effort uses.", "muted"))
    elif means:
        body.addWidget(D.label("Needs a choice: the customer spells it out more than one way. Pick the one this effort uses; "
                               "the other stays in Other definitions.", "muted"))
    sug = AS.suggestions(d)
    page.suggest_rows = []
    for x in sug[:4]:                                    # 4.30.7: listed once, by acrlayout.card_more (they showed twice)
        page.suggest_rows.append(x)
    extras = AX.card_extras(page, t)
    details_extra = []
    for w_ in extras:                                    # the found line and the context suggestion stay up top
        if isinstance(w_, QHBoxLayout):
            body.addLayout(w_)
        else:
            details_extra.append(w_)
    shown = {x["definition"] for x in page.suggest_rows}       # 4.30.7: a definition already in a suggestion row is not listed again
    rest = {x["definition"]: x for x in sug[4:]}               # 4.127.0: every known meaning past the first four too
    defs = list(rest) + [x for x in d.get("definitions", []) if x and x not in shown and x not in rest]
    page.other_btn = None
    if defs:
        inner = QVBoxLayout(); inner.setContentsMargins(0, 0, 0, 0); inner.setSpacing(D.SPACE["xs"])
        cust = set(d.get("customer_definitions", []))
        for x in defs:
            r = QHBoxLayout(); r.setSpacing(D.SPACE["s"])
            src = AM.sources_of(d, x) if x in cust else []
            r.addWidget(D.label(x + (f"   (customer document: {', '.join(src[:2])})" if src else "   (customer document)" if x in cust
                                     else f"   ({rest[x]['why'] if rest[x].get('customer') else __import__('acrmeanings').words(rest[x]['source'])})"
                                     if x in rest else "")), 1)
            r.addWidget(D.button("Use this", "ghost", lambda _=False, x=x: __import__("skqt.acrlayout", fromlist=["x"]).take(page, t, x),
                                   "Add the term to the effort list with this meaning"))    # 4.129.1
            inner.addLayout(r)
        if len(defs) > 1:
            inner.addWidget(D.button("Keep all possibilities", "ghost", lambda: page.choose(t, "Keep All Possibilities")), 0, Qt.AlignLeft)
        page.other_btn, block = _fold(page, f"other possibilities ({len(defs)})", inner, open_=not chosen and len(defs) > 1)
        body.addWidget(page.other_btn, 0, Qt.AlignLeft); body.addWidget(block)

    # ---- the find as text, then the definition box
    # 4.23.1 (Nicholas 2026-11-12 13:51): two lines. Reads as: the term, typable, to fix a wrong reading. Means: the
    # definition, picked above or typed, or left empty. The line it was read in is the page beside the card, not a box.
    form, page.reads, page.typed = boxes(t, "Pick one above or type one; it may stay empty")
    body.addLayout(form)
    page.b_cleardef = page.b_addmeaning = None
    if d.get("effort") == "In the list" and (d.get("list_definition") or "").strip():     # 4.187.9: his words, 14:14 MT
        page.b_cleardef = D.button("Clear definition", "ghost", lambda: _clear_def(page, t),
                                   "Keep the term in the effort list with no definition (the old one stays under Other definitions)")
        page.b_addmeaning = D.button("Add another meaning", "ghost", lambda: _add_meaning(page, t),
                                     "Keep the meaning typed in Definition as well; the list prints each on its own line")
        two = QHBoxLayout(); two.setSpacing(D.SPACE["s"]); two.addWidget(page.b_addmeaning); two.addWidget(page.b_cleardef); two.addStretch(1)
        body.addLayout(two)                                  # 4.187.10 (his card 15:11 MT: "One row, each meaning kept")
    # 4.30.7: what is selected on the page shows here, on the card, with where it can go. It was a second text box under
    # the page with Put in Reads as and Put in Means: the same two boxes reached a second way.
    page.sel_row = QWidget(); sr_ = QHBoxLayout(page.sel_row); sr_.setContentsMargins(0, 0, 0, 0); sr_.setSpacing(D.SPACE["s"])
    page.sel_lab = D.label("", "muted"); sr_.addWidget(page.sel_lab, 1)
    page.b_sel_cand = D.button("As the candidate", "ghost", lambda: _use_selected(page, page.reads), "The words selected on the page are how the term is written")
    page.b_sel_def = D.button("As the definition", "ghost", lambda: _use_selected(page, page.typed), "The words selected on the page are what the term means")
    sr_.addWidget(page.b_sel_cand); sr_.addWidget(page.b_sel_def)
    page.sel_row.setVisible(False); page.sel_text = ""
    body.addWidget(page.sel_row)
    page.find_text = QLineEdit(); page.find_text.setReadOnly(True); page.find_text.setVisible(False)   # kept for the preview
    page.use_sel = D.button("Use as the definition", "ghost", lambda: page.use_selected()); page.use_sel.setVisible(False)
    page._actions([t])

    # ---- the preview
    locs = d.get("locations", [])
    page.where_view = None
    if getattr(page, "list_only", False):                              # 3.93.0: the page is the On the page tab
        locs_view = []
    else:
        locs_view = locs
    if locs_view:
        from .foundview import FoundView
        from . import acrpart as APT
        page.where_view = FoundView(t, locs, page.path_of, on_meaning=lambda x: _meaning(page, x),
                                    on_find_text=lambda x: page.find_text.setText(x),
                                    on_add_term=lambda text, loc, read, crop: APT.missed(page, text, loc, read, crop),
                                    copies=lambda: copies_dir(page),                   # 4.136.0 (P1): Word pages
                                    on_flag=__import__("skqt.acrflagui", fromlist=["x"]).on_view(page, page.path_of, lambda: copies_dir(page)),
                                    excl=lambda fv: __import__("skqt.selexcl", fromlist=["x"]).for_page(page, fv))    # 4.200.0 (XS-A)
        wv = __import__("skqt.acrpick", fromlist=["x"]).hook(page, page.where_view, t)       # 4.30.4: a term clicked on the page
        # 4.23.1: what is selected on the page goes to a line
        for w_ in (wv.read_lab, wv.reading, wv.b_fixread, wv.b_usemean):      # 4.30.7: the card shows what is selected
            w_.setVisible(False)
        wv.reading.textChanged.connect(lambda text: _selected(page, text))
        if getattr(page, "mid_box", None) is not None:                  # 3.92.0: the customer's page, in the middle
            page.mid_hint.setVisible(False)
            page.mid_box.addWidget(page.where_view, 1)
        else:
            body.addWidget(page.where_view)

    # ---- details, folded
    inner = QVBoxLayout(); inner.setContentsMargins(0, 0, 0, 0); inner.setSpacing(D.SPACE["s"])
    pills = QHBoxLayout(); pills.setSpacing(D.SPACE["s"])
    if d.get("effort"):
        pills.addWidget(D.Pill(f"Acronym list: {SAY.decision(d['effort'])}" + ("" if ((d.get("list_definition") or "").strip() or d["effort"] == "Not a term") else ", no definition yet"),
                            "ok" if (d.get("list_definition") or "").strip() and d["effort"] == "In the list" else "head" if d["effort"] == "Not a term" else "warn"))
    if d.get("from_drafts"):                                  # 4.4.0: Drafts > Acronyms sent it here
        pills.addWidget(D.Pill("From our drafts: " + ", ".join(d["from_drafts"]), "warn" if not d.get("effort") else "ctx"))
    if d.get("plural_of"):
        pills.addWidget(D.Pill(f"Plural of {d['plural_of']}", "ctx"))
    if d.get("form_of"):
        pills.addWidget(D.Pill(f"Written as {d['form_of']} plus a number", "ctx"))
    if d.get("from_forms"):
        pills.addWidget(D.Pill("Found inside its forms", "ctx"))
    kept = __import__("acrkeep").found_as(s, t)              # 4.96.0: the finds this term was kept from, as written
    if kept:
        pills.addWidget(D.Pill("Found as " + ", ".join(kept[:4]) + ("..." if len(kept) > 4 else ""), "ctx"))
    pills.addStretch(1)
    inner.addLayout(pills)
    known = s.known_cell(t, d)
    inner.addWidget(D.label(f"{d.get('category', '')}" + (f"  |  known in: {known}" if known else ""), "muted"))
    for w_ in details_extra:
        inner.addWidget(w_)
    if locs:
        inner.addWidget(D.SectionTitle(f"Where it was found ({len(locs)})"))
        box = QListWidget(); box.setMinimumHeight(100)
        box.addItems(locs[:500] + ([f"... and {len(locs) - 500} more"] if len(locs) > 500 else []))
        box.setToolTip("Click a place to show it in the preview")
        if page.where_view is not None:
            box.currentRowChanged.connect(lambda r, fv=page.where_view: fv.show_place(r))
        elif getattr(page, "show_on_page", None) is not None:          # 3.93.0: that page, in On the page
            from . import acrtabs as TB
            box.currentRowChanged.connect(lambda r: TB.show_place(page, locs[r]) if 0 <= r < len(locs) else None)
        inner.addWidget(box)
        page.places = box
    page.details_btn, block = _fold(page, "details", inner)
    body.addWidget(page.details_btn, 0, Qt.AlignLeft); body.addWidget(block)
    body.addStretch(1)


def boxes(t, placeholder):
    """4.30.7 (Nicholas 20:30): Candidate and Definition, the two boxes of a term's card (the list's card and, 4.56.0,
    the card in the page's margin). Candidate: the term as read, typable to fix a wrong reading. Definition: picked
    above or typed, or left empty. Returns (the form, the Candidate box, the Definition box)."""
    from PySide6.QtWidgets import QFormLayout
    from . import symbols as SYM
    form = QFormLayout(); form.setHorizontalSpacing(D.SPACE["s"]); form.setVerticalSpacing(D.SPACE["s"])
    reads = QLineEdit(t)
    reads.setToolTip("The term as it will go in the list. Fix it here if it was read wrong")
    form.addRow(D.label("Candidate", "muted", wrap=False), reads)
    typed = QLineEdit(); typed.setPlaceholderText(placeholder)
    typed.setToolTip("Right-click for subscript, superscript and symbols")
    tr = QHBoxLayout(); tr.setSpacing(D.SPACE["s"])
    tr.addWidget(typed, 1); tr.addWidget(SYM.button(typed))
    form.addRow(D.label("Definition", "muted", wrap=False), tr)
    return form, reads, typed


def _selected(page, text):
    """Words selected (or a box clicked) on the page: shown on the card with where they can go."""
    text = " ".join(str(text or "").split())
    page.sel_text = text
    try:
        page.sel_lab.setText(f"Selected on the page: {text[:90]}{'...' if len(text) > 90 else ''}. Use it")
        page.sel_row.setVisible(bool(text))
    except RuntimeError:                                 # the card was rebuilt since
        pass
    return text


def _use_selected(page, box):
    if getattr(page, "sel_text", ""):
        box.setText(page.sel_text); box.setFocus()
    return box.text()


def _clear_def(page, t):
    if page.session is not None and page.session.clear_definition(t):
        page.host.toast(f"{t}: definition cleared. It stays in the effort list.")
        page.fill(); page.select(t); page.show_detail()          # the card again, without Clear definition


def _add_meaning(page, t):
    text = " ".join(page.typed.text().split())
    if not text:
        page.host.toast("Type the other meaning in Definition, then Add another meaning.")
        return
    if page.session is not None and page.session.add_meaning(t, text):
        page.host.toast(f"{t}: {text} kept as another meaning.")
        page.fill(); page.select(t); page.show_detail()


def _meaning(page, text):
    page.typed.setText(text)
    page.typed.setFocus()


def _copy(text):
    from PySide6.QtWidgets import QApplication
    if text:
        QApplication.clipboard().setText(text)
    return text


def copies_dir(page):
    """4.136.0: the effort's page copies folder (Word's PDF copies, shared with Assign and Verify), or ""."""
    ws = getattr(getattr(page, "host", None), "ws", None)
    try:
        return ws.p("page copies") if ws is not None else ""
    except Exception:  # noqa: BLE001
        return ""
