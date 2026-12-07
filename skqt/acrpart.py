"""The term card's two menus (3.76.0): The picture says something else... and More. 3.80.0: a box drawn in the
preview gives each fix its crop and corrected text, and a term the scan missed is added from the box (missed).

The picture says something else: Part of a longer term..., Misread letters... (Fix a misread, this PC), Not text (not a
term in this effort; the reading goes to Training with the effort's samples). More: Plural of, A form of, Another way of
writing, Part of a longer term, the way back from each, Add to this PC's database, Remove from the list.
Rules only (No AI); nothing leaves the PC."""
from PySide6.QtWidgets import QInputDialog, QMenu
import acrparts as AP
import efftrain as ET
from . import acrextras as AX


def _box(page):
    """3.80.0: (what the scan read in the drawn box, what It read says now, the crop) when a box is drawn, else Nones."""
    wv = getattr(page, "where_view", None)
    if wv is None or getattr(wv.view, "area", None) is None:
        return None, None, None
    return wv.area_read, " ".join(wv.reading.text().split()), wv.area_crop()


def missed(page, text, loc, read="", crop=None):
    """3.80.0: a term the scan missed, from a box drawn in the preview: listed with the scan's terms and added to this
    effort's list with the place it was found; a training sample (the crop and the right text) is kept with the effort."""
    import acrmore as AM
    s = page.session
    to = ("results", "list") if s.effort is not None else ("results",)
    said = AM.add_manual(s, text, document=loc, to=to)
    ET.add(s, "missed", read or "", text, [loc], crop=crop)
    page.host.toast(said or "Nothing was added.")
    page.fill(); page.select(" ".join(text.split()))
    return said


def _show(page, m, run):
    if run:
        b = getattr(page, "more_btn", None)
        m.exec(b.mapToGlobal(b.rect().bottomLeft()) if b is not None else page.mapToGlobal(page.rect().center()))
    return m


def part_of(page, term, whole=None):
    """Part of a longer term...: the longer forms found around it, or a typed one."""
    s = page.session
    if whole is None:
        offers = AP.longer_forms(s.results, term)
        if offers:
            whole, ok = QInputDialog.getItem(page, "Part of a longer term", f"{term} is part of:", offers + ["Type another..."], 0, True)
            if ok and whole == "Type another...":
                whole, ok = QInputDialog.getText(page, "Part of a longer term", f"{term} is part of:")
        else:
            whole, ok = QInputDialog.getText(page, "Part of a longer term", f"{term} is part of (the whole term, as written):")
        if not ok:
            return False
    whole = " ".join(str(whole or "").split())
    _r, _t, crop = _box(page)
    ok = AP.set_part(s, term, whole)
    if ok:
        ET.add(s, "part", term, whole, (s.results.get(whole) or {}).get("locations", [])[:1], crop=crop)
        page.host.toast(f"{term} is part of {whole} where they sit together: {whole} takes the row.")
        page.fill()
        page.select(whole)
    return ok


def not_text(page, term):
    """The picture holds no text there: Not a term in this effort, and a sample for Training."""
    s = page.session
    _r, _t, crop = _box(page)
    ET.add(s, "not text", term, "", (s.results.get(term) or {}).get("locations", [])[:1], crop=crop)
    if AX.in_pictures(s.results.get(term) or {}):
        import notext
        notext.from_find(s, term)                  # LR3 (4.166.0): not read again in any later scan on this PC
    return page.set_status([term], "Not a term")


def confirmed(page, term):
    """LR1 (4.165.0): Add or Use this on a term read from a picture, with a box drawn round it in the preview and the
    reading left as it was: a confirmed reading (the crop and the text) is kept with the effort's training samples."""
    d = (page.session.results.get(term) or {}) if page.session is not None else {}
    read, now, crop = _box(page)
    if crop is None or not AX.in_pictures(d) or (now and now != term):
        return None
    return ET.add(page.session, "confirmed", term, term, d.get("locations", [])[:1], crop=crop)


def misread(page, term, right=None):
    read, now, crop = _box(page)
    if right is None and now and now != term and now != (read or ""):
        right = now                                        # 3.80.0: the box's text, corrected in It read
    ok = AX.fix_misread(page, term, right)
    if ok:
        ET.add(page.session, "misread", term, right or "", (page.session.results.get(term) or {}).get("locations", [])[:1],
               crop=crop)
    return ok


def read_as(page, term, right, definition=""):
    """4.23.1: the term was read wrong (or only part of it was found) and Reads as was fixed on the card. The list gets
    the term as typed, with its meaning if one was given. What was found: part of the longer term where it sits inside
    it; otherwise not a term here, and when it was read from a picture the fix is kept for every later scan on this PC."""
    import acrmore as AM
    s = page.session
    d = s.results.get(term) or {}
    locs = list(d.get("locations", []))
    if right not in s.results:
        AM.add_manual(s, right, definition=definition or "", document=locs[0] if locs else "", to=("results",))
        s.results[right]["locations"] = locs
        s.results[right]["count"] = d.get("count", 0)
    said = s.add([right], definition or "") if s.effort is not None else ""
    if term in right and AP.set_part(s, term, right):
        how = f"{term} is part of {right}"
    else:
        if AX.in_pictures(d):
            misread(page, term, right)
        if s.effort is not None:
            s.set_status([term], "Not a term")
        else:
            s.exclude([term], True)
        how = f"{term} reads as {right}"
    page.host.toast(f"{how}: {right} is in the list" + ("" if definition else ", with no definition yet") + ".")
    return said or how


def to_wall(page, term, answer=None):
    """4.23.1: a term this customer uses in its own way goes on the effort's Wall of Truth, started from here: how to
    write it and what it means here. The Wall's own dialog opens filled in. Returns the truth's id, or None."""
    s = page.session
    d = s.results.get(term) or {}
    row = (s.effort.rows.get(term) or {}) if s.effort is not None else {}
    means = (row.get("Definition") or d.get("selected_definition") or "").strip()
    if means == "Keep All Possibilities":
        means = ""
    pre = {"label": term, "kind": "Term", "value": term, "source": "Acronyms",
           "notes": f"Means here: {means}" if means else "Means here: "}
    wp = page.host.truth_page
    out = wp.truth_dialog(answer=dict(pre, **answer)) if answer is not None else wp.truth_dialog(prefill=pre)
    if out:
        page.host.toast(f"{term} is on the Wall of Truth (Drafts > Wall of Truth).")
    return out


def joined(page, term, how, whole=None):
    """The card's answer for a joined term: its pieces are separate terms, or the pieces are one term. Remembered."""
    import acrjoined as J
    import app_gui as A
    s = page.session
    if how == J.PIECES:
        got = J.separate(s, term, A)
        said = f"{term} is now {', '.join(got)}. Remembered for this effort." if got else ""
    else:
        got = J.one_term(s, term, A, whole)
        said = f"{got} is one term. Remembered for this effort." if got else ""
    page.fill()
    if said and getattr(page, "host", None) is not None:
        try:
            page.host.toast(said)
        except Exception:                                         # noqa: BLE001  a host with no toast (tests)
            pass
    return got


def picture_menu(page, term, run=True):
    m = QMenu(page)
    m.addAction("Part of a longer term...").triggered.connect(lambda: part_of(page, term))
    m.addAction("Misread letters...").triggered.connect(lambda: misread(page, term))
    m.addAction("Not text").triggered.connect(lambda: not_text(page, term))
    _r, now, _c = _box(page)
    if now and now != term:                               # 3.80.0: the box says the term is written otherwise
        m.addSeparator()
        wv = page.where_view
        loc = wv.locs[wv.k] if wv.locs else ""
        m.addAction(f"This is the term: {now}").triggered.connect(lambda: missed(page, now, loc, term, _box(page)[2]))
    return _show(page, m, run)


def later(page, terms, reason=None):
    """4.56.0 (UX decisions 107, 108): mark the terms Later with a reason (None: take the mark off), from the list's card."""
    import acrlater as LT
    s = page.session
    if reason is None:
        LT.unmark(s, terms)
        said = f"{', '.join(terms[:4])}: the mark for later is taken off."
    else:
        LT.mark(s, terms, reason)
        said = LT.notice(", ".join(terms[:4]), reason)
    page.host.toast(said)
    page.fill()
    return said


def later_menu(page, m, terms):
    import acrlater as LT
    import acrpages as AG
    s = page.session
    open_ = [t for t in terms if AG.state_of(s.results.get(t) or {}) == "decide"]
    if not open_:
        return m
    if all(t in LT.marks(s) for t in open_):
        m.addAction("Take the mark off").triggered.connect(lambda: later(page, open_))
    else:
        for k, words, _c in LT.REASONS:
            m.addAction(f"Later: {words.lower()}").triggered.connect(lambda _c=False, k=k: later(page, open_, k))
    m.addSeparator()
    return m


def more_menu(page, terms, run=True):
    s = page.session
    m = QMenu(page)
    if len(terms) == 1:
        t = terms[0]
        d = s.results.get(t) or {}
        if d.get("plural_of"):
            m.addAction("Not a plural").triggered.connect(lambda: page.not_plural(t))
        elif d.get("form_of"):
            m.addAction(f"Not a form of {d['form_of']}").triggered.connect(lambda: page.not_form(t))
        elif d.get("alt_of"):
            m.addAction(f"Not another way of writing {d['alt_of']}").triggered.connect(lambda: AX.unmake_alt(page, t))
        else:
            g = s.singular_guess(t)
            m.addAction(f"Plural of {g}" if g else "Plural of...").triggered.connect(lambda: page.plural(t, g or None))
            fg = s.form_guess(t)
            m.addAction(f"A form of {fg}" if fg else "A form of...").triggered.connect(lambda: page.form(t, fg or None))
            if s.effort is not None:
                m.addAction("Another way of writing...").triggered.connect(lambda: AX.make_alt(page, t))
        if t in (getattr(s, "parts", None) or {}):
            m.addAction(f"Not part of {s.parts[t]['whole']}").triggered.connect(lambda: (AP.clear_part(s, t), page.fill()))
        else:
            m.addAction("Part of a longer term...").triggered.connect(lambda: part_of(page, t))
        m.addAction("Part of a word...").triggered.connect(lambda: __import__("skqt.skipui", fromlist=["x"]).part_of_word(page, t))   # 4.141.0
        import acrjoined as _J                             # 4.30.8: one answer for a joined term, kept with the effort
        flip = _J.can_flip(s, t)
        if flip == _J.PIECES:
            m.addAction("These are separate terms").triggered.connect(lambda: joined(page, t, _J.PIECES))
        elif flip == _J.WHOLE:
            for w in list(d.get("in_joined") or {})[:4]:
                m.addAction(f"This is one term: {w}").triggered.connect(lambda _c=False, w=w: joined(page, t, _J.WHOLE, w))
        m.addSeparator()
        if AX.in_pictures(d):                              # 4.23.1: from The picture says something else...
            m.addAction("Not text (a picture, not letters)").triggered.connect(lambda: not_text(page, t))
        if s.effort is not None and getattr(page.host, "truth_page", None) is not None:
            m.addAction("Add to the Wall of Truth...").triggered.connect(lambda: to_wall(page, t))
        m.addSeparator()
    later_menu(page, m, terms)                             # 4.56.0: Later from the list's card too (the Acronym Finder)
    if len(terms) == 1:                                    # 4.30.7: from the card's Sources button
        from . import acrlayout as AL
        m.addAction("Sources and timeline...").triggered.connect(lambda: AL.sources_window(page, terms[0]))
    m.addAction("Add to my database").triggered.connect(lambda: AX.add_to_db(page, terms))
    if s.effort is not None and any(t in s.effort.rows for t in terms):
        m.addAction("Remove from the list").triggered.connect(lambda: AX.remove_from_list(page, terms))
    return _show(page, m, run)
