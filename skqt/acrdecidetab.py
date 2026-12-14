"""Acronyms > Decide (4.169.0; NT1, NT1a and NT2 of claude/stationkeeper-acronyms-direction.md, "The Acronyms tabs,
rethought by the steps of the job").

His words, 2026-12-09 10:15 MT: "I don't think head start, our drafts, changes and the list are the right menu items."
His picks on the cards: T1 "The steps of the job", T7 "One Showing chooser", T8 "One Read again button", T23 "A sharp
split, two tabs" (Decide opens on only what is left to decide, and a decided term leaves it).

Decide is Head start and Our drafts as one tab: every find, from the customer's documents and from our drafts. One bar
with no More: Next to decide (main), Read again, Add a file..., Paste a picture, Add a term. Showing narrows the finds
to the customer's documents, our drafts or one file. Show opens on To decide. Read again reads the customer's documents
again and each volume's newest draft, keeps each draft's reading for Changes, then shows what is left to decide.

install(page) -> the bar, Showing and the opening Show, on the effort's page (the Acronym Finder keeps its own)
passes(page, term, d) / pages(page, pgs) -> what Showing lets through, in the list and on the page
read_again(page) -> "scan" while the customer's documents are read (the drafts follow), or the drafts' rows
Plain Qt; rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import QObject, Slot
from PySide6.QtWidgets import QCheckBox, QComboBox

import diag
from . import design as D
from .commandbar import CommandBar

EVERY, CUST, OURS = "Showing: everything", "Showing: the customer's documents", "Showing: our drafts"
VIEWS = ("On the page", "As a list")


def _from_drafts(name):
    import draftvols as DV
    return str(name or "").startswith(DV.FROM)


def _names(d):
    """The documents a find is in, by the names its places carry."""
    import acrpages as AG
    from .whereview import parse_loc
    return {parse_loc(AG.place_of(loc))[0] for loc in d.get("locations") or []}


def choice(page):
    box = getattr(page, "showing_box", None)
    return box.currentData() if box is not None else None


def passes(page, term, d):
    """Whether Showing lets this find into the list."""
    want = choice(page)
    if not want:
        return True
    if want == OURS:
        return bool(d.get("from_drafts")) or any(_from_drafts(n) for n in _names(d))
    names = _names(d)
    if want == CUST:
        return any(not _from_drafts(n) for n in names)
    return want in names


def pages(page, pgs):
    """The pages Showing lets through (On the page)."""
    want = choice(page)
    if not want:
        return pgs
    if want == OURS:
        return [p for p in pgs if _from_drafts(p["name"])]
    if want == CUST:
        return [p for p in pgs if not _from_drafts(p["name"])]
    return [p for p in pgs if p["name"] == want]


def fill_showing(page):
    """Everything, the customer's documents (not for a program), our drafts, then each file by name."""
    import acrpages as AG
    import programs as PG
    box = page.showing_box
    s = page.session
    if not page.read_said.text() or page.read_said.text().startswith("Read again reads"):
        say_reads(page)
    names = list(dict.fromkeys(p["name"] for p in (AG.pages(s.results) if s is not None else [])))
    prog = getattr(page.host, "ws", None) is not None and PG.holds(page.host.ws)
    want = [(EVERY, "")] + ([] if prog else [(CUST, CUST)]) + [(OURS, OURS)] + [(f"Showing: {n}", n) for n in names if not _from_drafts(n)]
    if [(box.itemText(i), box.itemData(i)) for i in range(box.count())] == want:
        return want
    keep = box.currentData()
    box.blockSignals(True)
    box.clear()
    for text, data in want:
        box.addItem(text, data)
    box.setCurrentIndex(max(0, box.findData(keep or "")))
    box.blockSignals(False)
    return want


def _picked(page):
    from . import acrmove as MV
    MV.clear_pass(page.onpage)
    page.onpage.fill(keep=False)
    page.fill()
    diag.activity("acronym_showing")


def next_to_decide(page):
    """The main button: the next find still to decide, on the page or in the list, whichever is open."""
    if page.tabs.currentIndex() == 0:
        return page.onpage.next_page()
    from . import acrlayout as AL
    return AL.next_to_decide(page)


class _After(QObject):
    """What follows the customer's documents in Read again. A bound method of a QObject, so it runs on the window's
    thread (a bare function connected to a worker's signal runs on the worker's on Windows)."""

    def __init__(self, page):
        super().__init__(page)
        self.page = page

    @Slot(object)
    def scanned(self, _rec):
        from PySide6.QtCore import QTimer
        QTimer.singleShot(0, self.drafts)

    def drafts(self):
        only, self.page._select_after = getattr(self.page, "_select_after", None), None   # 4.187.7: Select a file's drafts
        return read_drafts(self.page, only)


def what_reads(page):
    """4.169.2 (his words, 2026-12-10: "read again doesn't clearly say what it is reading"): what Read again reads,
    by name: (the customer's files read last time, [(draft, its file)])."""
    import os
    import draftvols as DV
    s, fp = page.session, getattr(page.host, "draftacr_page", None)
    cust = [os.path.basename(p) for p in ((getattr(s, "last_scan", None) or {}).get("paths") or [])]
    try:
        drafts = [(d["volume"], os.path.basename(d["file"])) for d in DV.drafts(page.host.ws, fp.M()) if d["file"]] if fp is not None else []
    except Exception:  # noqa: BLE001
        diag.swallowed(); drafts = []
    return cust, drafts


def draft_words(page):
    """4.176.0 (DC1): each draft as Documents names it, with when it was read: ["Draft 3 of Technical Volume, read today
    11:02"]. A program's documents, and a draft with no file here, are not named this way ([] then)."""
    import draftread as DRD
    fp = getattr(page.host, "draftacr_page", None)
    try:
        out = []
        for j in DRD.jobs(page.host.ws, fp.M()) if fp is not None else []:
            m = DRD.read_of(page.host.ws, j["doc"])
            out.append(DRD.name(j) + (f", read {DRD.when(m.get('at'))}" if m.get("version") == j["version"] else ", not read yet"))
        return out
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return []


def _some(names, most=2):
    return ", ".join(names[:most]) + (f" and {len(names) - most} more" if len(names) > most else "")


def reads_line(page, lead="Read again reads"):
    """The line beside the bar, and every file by name in its tip."""
    cust, drafts = what_reads(page)
    named = draft_words(page)                             # 4.176.0 (DC1): the drafts in Documents' words
    dfiles = named if len(named) == len(drafts) else [f for _v, f in drafts]
    parts = ([f"{len(cust)} file(s) read before ({_some(cust)})"] if cust else []) + \
            (["; ".join(dfiles[:2]) + (f" and {len(dfiles) - 2} more" if len(dfiles) > 2 else "")] if drafts and dfiles is named
             else [f"{len(drafts)} draft(s) ({_some(dfiles)})"] if drafts else ["no draft yet"])
    line = f"{lead}: " + "; ".join(parts) + "."
    tip = "\n".join(["Read before:"] + [f"  {n}" for n in cust] + ["Drafts:"] + [f"  {v}: {f}" for v, f in drafts]) if cust or drafts else ""
    return line, tip


def say_reads(page, lead="Read again reads"):
    if page.worker is not None or getattr(page.host, "ws", None) is None:
        return None
    line, tip = reads_line(page, lead)
    page.read_said.setText(line); page.read_said.setToolTip(tip)
    return line


def read_drafts(page, only=None):
    """Each volume's newest draft against the list (only: those volumes); the reading is kept for Changes. Then what is
    left to decide."""
    import datetime
    fp = getattr(page.host, "draftacr_page", None)
    if fp is not None:
        fp.echo = lambda text: page.read_said.setText(f"Reading {text}")     # 4.169.2: the file being read, by name
    try:
        rows = fp.check(only=only) if fp is not None else None
    finally:
        if fp is not None:
            fp.echo = None
        if page.read_said.text().startswith("Reading "):    # a reading that failed leaves no file named as being read
            page.read_said.setText("")
    show_left(page)
    say_reads(page, f"Read at {datetime.datetime.now().strftime('%H:%M')}")
    return rows


def show_left(page):
    from . import acrlayout as AL
    if AL.current_count(page) != "To decide":
        AL.pick_count(page, "To decide")
    else:
        page.fill()
    fill_showing(page)
    return AL.current_count(page)


def read_again(page):
    """NT2 (T8): one Read again. The customer's documents read last time, again (new rules, lists and meanings apply),
    then the drafts."""
    s = page.session
    if s is None or page.worker is not None:
        return None
    diag.activity("acronym_read_again")
    if (s.last_scan or {}).get("paths") or (s.last_scan or {}).get("folder"):
        w = page.scan_again()
        if w is not None:
            w.finished_ok.connect(page._after_read.scanned)
            return "scan"
    return read_drafts(page)


def install(page):
    """The effort's Decide tab, over the page acrlayout built (its widgets keep their names for the tools and tests)."""
    from . import acrextras as AX
    bar = CommandBar(page)
    page._after_read = _After(page)
    page.b_next = bar.primary("Next to decide", lambda: next_to_decide(page), "The next find still to decide")
    page.b_read = bar.add("Read again", lambda: read_again(page), "Reads the customer's documents again and each volume's "
                          "newest draft. What you decided is kept; what is new is here to decide")
    page.b_addfile = bar.add("Add a file...", lambda: page.pick_files(), "A file that is not in Documents: a deliverable "
                             "handed to you, a draft, pictures, PDFs. Read with the files already read")
    page.b_pastepic = bar.add(page.b_paste.text(), page.b_paste.click, page.b_paste.toolTip())
    page.b_addone = bar.add("Add a term", lambda: AX.add_term(page), "A term the reader did not find: select its words on "
                            "the page, or type it")
    page.decide_bar = bar
    head = page.head_w.layout()
    page.bars.setVisible(False)                            # the two older bars: their buttons stay for the tools
    page.showing_box = QComboBox(); page.showing_box.setMinimumWidth(230)
    page.showing_box.setToolTip("Every find, or only those in the customer's documents, in our drafts, or in one file")
    page.showing_box.addItem(EVERY, "")
    page.showing_box.currentIndexChanged.connect(lambda _i: _picked(page))
    from .adaptive import FlowLayout
    from PySide6.QtWidgets import QWidget
    page.decide_row = QWidget()                            # Showing and the bar: beside the views' tabs, the bar under
    row = FlowLayout(page.decide_row); row.setContentsMargins(0, 0, 0, 0); row.setSpacing(D.SPACE["m"])   # Showing when narrow
    row.addWidget(page.showing_box); row.addWidget(bar)
    page.read_said = D.label("", "muted", wrap=False)      # 4.169.2: what Read again reads, and the file being read
    row.addWidget(page.read_said)
    head.insertWidget(1, page.decide_row, 8)
    for i, name in enumerate(VIEWS):
        page.tabs.setTabText(i, name)
    page.onpage.doc_pick.setVisible(False)                 # Showing does its job, for the page and the list alike
    page.show_not_box = QCheckBox("Show Not a term")       # was in On the page's More
    page.show_not_box.setToolTip("Also box the finds you called Not a term, in gray")
    page.show_not_box.toggled.connect(lambda on: page.onpage.set_show_not(on))
    page.onpage.legend_row.addWidget(page.show_not_box)
    __import__("skqt.acrviewkeep", fromlist=["x"]).install(page)   # 4.187.7: his zoom and place, or each find centered
    from . import acrtag as TG
    page.tag_legend = FlowLayout(); page.tag_legend.setSpacing(D.SPACE["s"]); TG.legend(page.tag_legend)
    page.list_w.layout().insertLayout(1, page.tag_legend)   # the same legend over the list as over the page
    from . import acrwords as W
    page.f_status.blockSignals(True)
    page.f_status.setCurrentText(W.shown("To decide"))    # NT1a (T23): Decide opens on what is left to decide
    page.f_status.blockSignals(False)
    page.empty.hide()
    from . import acrselect as SL                          # 4.187.7 (his words, 2026-12-14 10:55 MT): select a file, or add one
    page.empty = D.EmptyState("Nothing to decide yet", "Select the effort's documents to read, the customer's or our "
                              "drafts, or add a file from this PC. Every acronym, abbreviation, unit and symbol found "
                              "comes here to decide.", "Select a file...", lambda: SL.choose(page))
    page.b_empty_add = D.button("Add a file...", None, lambda: page.pick_files(), "A file on this PC, read with the "
                                "files already read")
    from PySide6.QtCore import Qt
    page.empty.layout().addWidget(page.b_empty_add, 0, Qt.AlignCenter)
    page.layout().addWidget(page.empty)
    return bar

