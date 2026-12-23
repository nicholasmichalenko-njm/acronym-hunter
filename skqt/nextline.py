"""The one line with the next step (4.313.0; UF-2, G12), above the page: shown only once the job there has nothing left, and
gone as soon as something is. What it says is nextstep's. Plain Qt; no AI."""
from PySide6.QtWidgets import QMenu

import diag
import nextstep as NS
from .offerline import Offer


def show(main, step=None):
    """The line for the page that is open. Returns what it says, or None."""
    step = main.finish_line.step if step is None else step
    try:
        got = {"assign": _shred, "acronyms": _decide, "library": _added}.get(step, lambda _m: None)(main) if getattr(main, "ws", None) is not None else None
    except Exception:  # noqa: BLE001  a next step is a help, never worth a page that will not open
        diag.swallowed()
        got = None
    if step != "library":
        main.just_added = None                               # said once: it goes when the person leaves Documents
    line = getattr(main, "next_line", None)
    if line is None:
        if got is None:
            return None
        line = main.next_line = Offer("", lambda: take(main), "The next step")
        box = main.page_tabs_box
        lay = box.parentWidget().layout()
        lay.insertWidget(lay.indexOf(box) + 1, line)
    line.got = got
    if got:
        line.button.setText(got[1])
    line.show_text(got[0] if got else "")
    return got


def take(main):
    got = main.next_line.got
    if not got:
        return None
    kind, what = got[2]
    diag.activity("next_step_taken")
    if kind == "page":
        return main.go(what)
    if kind == "file":
        return main.assign_page.files.setCurrentText(what)
    return pick_type(main, what)


def pick_type(main, ids, run=True):
    """The eight types, for every document added without one. run False (tests): the menu, not shown."""
    from . import typetags as TT
    pg, b = main.library_page, main.next_line.button
    d = pg.lib.doc(ids[0])
    if d is None:
        return None
    m = pg._tmenu = QMenu(pg)
    TT._items(pg, m, d, list(ids))
    if run:
        m.exec(b.mapToGlobal(b.rect().bottomLeft()))
        show(main)
    return m


def added(main, plan, made):
    """Documents were added in the window: which, and which of them are new."""
    new = {e.get("made_doc") for e in plan or [] if e.get("choice") == "new"}
    ids = list(dict.fromkeys(d["id"] for d, _v in made))
    main.just_added = {"ws": main.ws, "ids": ids, "new": [i for i in ids if i in new or not any(new)]}
    return show(main)


def _added(main):
    import typemarks as T
    got, lib = getattr(main, "just_added", None), main.library_page.lib
    if not got or got["ws"] is not main.ws or lib is None:
        return None
    docs = [d for d in (lib.doc(i) for i in got["ids"]) if d is not None]
    return NS.after_add({d["id"]: T.of(lib, d) for d in docs}, set(got["new"]))


def _decide(main):
    c = getattr(main.acronym_page, "_counts", None) or {}
    return NS.after_find(main.finish_line.s) if main.acronym_page.session is not None and not c.get("To decide") else None


def _shred(main):
    import compmark as CM
    import structfrom as SF
    from . import comppass as CP, shredpick as SP
    pg = main.assign_page
    M = CP.M_of(pg)
    if M is None or not pg.file or CP.deliv(pg) or CP.subm(pg):
        return None
    of = lambda f: sum(1 for it in M.items if it.get("file") == f and it.get("type") != "Heading")      # noqa: E731
    left = len(CM.open_rows(M, pg.file))
    if left:                                                 # asked after every mark: the other documents only at the end
        return None
    others = []
    for i in range(pg.files.count()):
        lab = pg.files.itemText(i)
        entry = pg.extract_entries.get(lab)
        if lab and lab != pg.file and entry != SP.ADD:
            others.append((lab, 0 if entry else len(CM.open_rows(M, lab)), not entry))
    return NS.after_piece(pg.file, of(pg.file), left, others, bool(M.outline) and not SF.untouched(M))
