"""The Document list on the Acronyms tab row, in a program (4.295.0, PB-B; claude/stationkeeper-programs-direction-
2026-11-25.md, "Programs beside efforts"; his card 2026-12-21 17:54 MT: "One list per document").

In a program Decide, Lists and First use are on one program document at a time, picked here: every program document with
how many terms are left to decide in it, or that it was not read yet. There is no All documents. Picking one opens its
own finds, decisions and list on all three tabs, and reads it when it was never read. An effort shows none of this.

show(main, head)            the list on the tab row, while an Acronyms tab is open in a program
refresh(main) / count(main) its documents and counts again / the open document's count only
on(page) / doc(page)        whether this page works by program document; the document it is on (None: none yet)
ws_of(host)                 where the open document's flags and marks are kept (the effort's own workspace in an effort)
open_doc(host, id, read)    another document opened on the Acronyms pages; read: read it when it never was
stale(page)                 the document picked is no longer the one open (picked elsewhere, deleted, a new version)
read(page)                  read the open document (Word as our own document, any other file as a scan)
take(page, paths)           the files a scan reads: the open document's own, another program document's opened first
loose(page)                 what was read into the document's list from outside Documents (a pasted picture)
rows(page, rows)            First use's rows, the open document's alone
Plain Qt; rules only (No AI); nothing leaves the PC."""
import os

from PySide6.QtWidgets import QComboBox, QHBoxLayout, QWidget

import diag
import programdocs as PD
from . import design as D

WIDE = 240
NOT_READ = "not read yet"
HOVER = "Document Chooser: the program document Decide, Lists and First Use are on. Each document has its own list"
NONE_YET = "No program document yet. Add one on Documents first: each document has a list of its own."


def on(page):
    ws = getattr(getattr(page, "host", None), "ws", None)
    return ws is not None and not getattr(page, "tool", False) and PD.holds(ws)


def doc(page):
    return getattr(getattr(page, "session", None), "doc", None)


def ws_of(host):
    s = getattr(getattr(host, "acronym_page", None), "session", None)
    ws = getattr(host, "ws", None)
    return s.ws if ws is not None and getattr(s, "doc", None) is not None and s.ws.root == ws.root else ws


def open_session(host, settings):
    """The session the Acronyms pages work on: the picked program document's in a program, else the effort's one."""
    import acrsession as S
    if PD.holds(host.ws):
        return PD.open_session(host.ws, (host.effort_path, host.effort_name), host.efforts, settings)
    s = S.AcronymSession(host.ws, host.effort_path, host.efforts, settings)
    s.restore()
    return s


def stale(page):
    s = page.session
    if s is None or not on(page) or getattr(page, "worker", None) is not None:
        return False
    d = PD.pick(page.host.ws)
    mine = doc(page)
    return (d or {}).get("id") != (mine or {}).get("id") or (d is not None and (d["path"], d["name"]) != (mine["path"], mine["name"]))


# ------------------------------------------------------------------ what each document says
_LEFT = {}                                        # {a document's kept finds: (their time and size, left to decide)}


def _left(results, s=None):
    """The terms to decide; s, the document open now: with its terms on the list that have a place held (4.348.0)."""
    import acrpages as AG
    return sum(1 for t, d in results.items() if AG._real(t, d) and AG.state_of(d) == "decide") + (
        __import__("acrdoubt").keep_count(s) if s is not None else 0)


def was_read(ws, d, session=None):
    """Whether Acronyms has read this document: a scan of its file, or a reading of its text."""
    import acrchecks as AK
    if AK.history(ws, d["name"]):
        return True
    if session is not None:
        return bool((session.last_scan or {}).get("paths")) or bool(session.results)
    got = _kept(ws, d)
    return bool(got and got[1])


def _kept(ws, d):
    """(left to decide, whether it was read) from the document's kept finds, read again only when they changed."""
    import workspace as W
    p = os.path.join(PD.folder(ws, d["id"]), "session.json")
    try:
        st = os.stat(p)
    except OSError:
        return None
    mine = os.path.join(PD.folder(ws, d["id"]), "settings.json")
    key = (st.st_mtime_ns, st.st_size, os.path.getmtime(mine) if os.path.isfile(mine) else 0)
    if _LEFT.get(p, (None,))[0] != key:
        got = W.read_json(p, {}) or {}
        res = got.get("results") or {}
        held = (W.read_json(mine, {}) or {}).get(__import__("acrdoubt").COUNT, 0)     # 4.348.0: held when it was last open
        _LEFT[p] = (key, (_left(res) + (held if isinstance(held, int) else 0), bool(res) or bool((got.get("last_scan") or {}).get("paths"))))
    return _LEFT[p][1]


def says(page, d):
    ws, mine = page.host.ws, doc(page)
    s = page.session if mine is not None and mine["id"] == d["id"] else None
    if not was_read(ws, d, s):
        return f"{d['name']} ({NOT_READ})"
    n = _left(s.results, s) if s is not None else (_kept(ws, d) or (0,))[0]
    return f"{d['name']} ({n} to decide)" if n else d["name"]


# ------------------------------------------------------------------ the list on the tab row
def _build(main):
    w = QWidget()
    h = QHBoxLayout(w); h.setContentsMargins(0, 0, D.SPACE["s"], 0); h.setSpacing(D.SPACE["xs"])
    h.addWidget(D.label("Document", "label", wrap=False))
    w.box = QComboBox(); w.box.setMaximumWidth(WIDE); w.box.setMinimumWidth(150)
    w.box.setSizeAdjustPolicy(QComboBox.AdjustToContents)
    w.box.setAccessibleName("Document")
    w.box.activated.connect(lambda _i: _picked(main))
    h.addWidget(w.box)
    lay = main.page_tabs_box.layout()
    lay.insertWidget(lay.indexOf(main.page_tabs) + 1, w)
    return w


def show(main, head):
    page = getattr(main, "acronym_page", None)
    want = page is not None and on(page) and head == "acronyms" and bool(getattr(main, "_tab_keys", None))
    w = getattr(main, "program_docs", None)
    if w is None:
        w = main.program_docs = _build(main)
    if want:
        refresh(main)
    w.setVisible(want and w.box.count() > 0)
    return w


def refresh(main):
    w = getattr(main, "program_docs", None)
    page = getattr(main, "acronym_page", None)
    if w is None or page is None or not on(page):
        return []
    want = [(says(page, d), d["id"]) for d in PD.docs(main.ws)]
    b = w.box
    b.blockSignals(True)
    if [(b.itemText(i), b.itemData(i)) for i in range(b.count())] != want:
        b.clear()
        for text, key in want:
            b.addItem(text, key)
    mine = doc(page) or PD.pick(main.ws)
    b.setCurrentIndex(b.findData(mine["id"]) if mine else -1)
    b.setEnabled(getattr(page, "worker", None) is None)
    b.setToolTip((f"{b.currentText()}\n" if b.count() else "") + HOVER)
    b.blockSignals(False)
    w.setVisible(bool(want) and "acronyms" in (getattr(main, "_tab_keys", None) or []))
    return want


def count(main):
    """The open document's own count again, after a decision (Documents is not read for it)."""
    w, page = getattr(main, "program_docs", None), getattr(main, "acronym_page", None)
    d = doc(page) if w is not None and page is not None and on(page) else None
    i = w.box.findData(d["id"]) if d is not None else -1
    if i < 0:
        return refresh(main) if d is not None else None
    w.box.setItemText(i, says(page, d))
    w.box.setEnabled(getattr(page, "worker", None) is None)
    return w.box.itemText(i)


def _picked(main):
    got = open_doc(main, main.program_docs.box.currentData(), read_it=True)
    refresh(main)                                 # not changed while a document is read: the list goes back to it
    return got


def open_doc(host, doc_id, read_it=False):
    """Another program document on Decide, Lists and First use. False while a document is being read."""
    page = host.acronym_page
    if not on(page) or not doc_id:
        return False
    mine = doc(page)
    if mine is None or doc_id not in mine["ids"]:
        if getattr(page, "worker", None) is not None:
            host.status("A document is being read. Pick another one when it is done.")
            return False
        __import__("skqt.acrfast", fromlist=["x"]).flush(page)
        PD.set_pick(host.ws, doc_id)
        fresh(page)
        diag.activity("program_document_picked")
    if read_it and doc(page) is not None and not was_read(host.ws, doc(page), page.session):
        read(page)
    return True


def fresh(page):
    """The picked document's own finds and list on the three tabs."""
    host = page.host
    page.pinned, page.only, page._docs_key = None, None, None
    page.load()
    fp = getattr(host, "draftacr_page", None)
    if fp is not None:
        fp.review.path = None
        fp.refresh()
    lp = getattr(host, "acrlist_page", None)
    if lp is not None:
        lp.refresh()
    refresh(host)


# ------------------------------------------------------------------ reading a document
def read(page):
    d = doc(page)
    if d is None or page.worker is not None:
        if d is None:
            page.host.status(NONE_YET)
        return None
    from . import acrdecidetab as DT
    return DT.read_again(page)


def scanned(page):
    """Whether the open document was read as a scan (an Acronym Finder job, a file that is not Word)."""
    s, d = page.session, doc(page)
    return d is not None and any(PD.of_path([d], p) for p in ((s.last_scan or {}).get("paths") or []))


def loose(page):
    """What was read into the open document's list from outside Documents (a pasted picture), still on this PC."""
    s = page.session
    last = ((s.last_scan or {}).get("paths") or []) if s is not None else []
    every = PD.docs(page.host.ws)
    return [p for p in last if os.path.isfile(p) and PD.of_path(every, p) is None]


def take(page, paths):
    """The files a scan reads, in a program. A list never holds another document's terms: files that are another program
    document's open that document (one at a time; the rest are said to wait in the Document list), and only its own file
    is read. A Word file is read as our own document, here; what is left for the scan is returned."""
    host = page.host
    every = PD.docs(host.ws)
    last = {os.path.normcase(p) for p in ((page.session.last_scan or {}).get("paths") or [])}
    new = [p for p in paths if os.path.normcase(p) not in last] or list(paths)
    got = list({d["id"]: d for d in (PD.of_path(every, p) for p in new) if d is not None}.values())
    mine = doc(page)
    if got and (mine is None or mine["id"] not in {d["id"] for d in got}):
        open_doc(host, got[0]["id"])
        mine = doc(page)
    if mine is None:
        host.status(NONE_YET)
        return []
    others = [d["name"] for d in got if d["id"] != mine["id"]]
    if others:
        host.status(f"{mine['name']} is read. Not read yet, in the Document list: {', '.join(others)}.")
    out = [p for p in paths if PD.of_path(every, p) is None]
    if any(d["id"] == mine["id"] for d in (PD.of_path(every, p) for p in paths) if d is not None):
        if PD.is_word(mine) and not scanned(page):
            page._read_word = True
        else:
            out.insert(0, mine["path"])
    return out


def read_word(page):
    """The open Word document read now, when a scan was asked for its file."""
    if not getattr(page, "_read_word", False):
        return None
    page._read_word = False
    from . import acrdecidetab as DT
    return DT.read_drafts(page, [doc(page)["name"]]) and None


def follow(page, worker):
    """The scan reads a pasted picture first; the open Word document after it."""
    if getattr(page, "_read_word", False):
        page._read_word = False
        page._select_after = [doc(page)["name"]]
        worker.finished_ok.connect(page._after_read.scanned)


def empty(page, on_):
    """Decide with nothing to show: a program with no document yet says so, with the way to Documents."""
    none = on(page) and doc(page) is None
    w = getattr(page, "prog_empty", None)
    if w is None and none:
        w = page.prog_empty = D.EmptyState("No program document yet", "Each program document has an acronym list of its "
                                           "own. Add the documents on Documents, then pick one here.", "Open Documents",
                                           lambda: page.host.go("library"))
        page.layout().addWidget(w)
    if w is not None:
        w.setVisible(on_ and none)
    page.empty.setVisible(on_ and not none)


def first_use_empty(fp, on_):
    """First use with nothing to read: in a program, no document yet or the open one is not a Word file."""
    d = doc(fp.host.acronym_page)
    prog = on(fp.host.acronym_page)
    if prog and on_ and getattr(fp, "_prog_none", None) != (d is None):
        if getattr(fp, "prog_empty", None) is not None:
            fp.prog_empty.setParent(None); fp.prog_empty.deleteLater()
        fp._prog_none = d is None
        fp.prog_empty = D.EmptyState("No program document yet" if d is None else "Not a Word document",
                                     "Add the program's documents on Documents." if d is None else
                                     "First use reads Word documents. Pick one in the Document list above.",
                                     *(("Open Documents", lambda: fp.host.go("library")) if d is None else ()))
        fp.layout().addWidget(fp.prog_empty)
    if getattr(fp, "prog_empty", None) is not None:
        fp.prog_empty.setVisible(prog and on_)
    deck = on_ and not prog and any(r.get("deck") for r in fp.rows)      # 4.371.0: the only draft is a PowerPoint deck
    fp.empty.setVisible(on_ and not prog and not deck); fp.deck_empty.setVisible(deck)


def rows(page, got):
    """First use's rows for the open document (every row in an effort)."""
    if not on(page):
        return got
    d = doc(page)
    return [r for r in got if d is not None and r["volume"] == d["name"]] or [r for r in got if not r.get("file")]
