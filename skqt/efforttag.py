"""Which effort this acronym work is in, on the tab row (4.168.2, EF1).

His pick, 2026-12-09 13:49 MT: "Add now, move and take out later". His words the same day, 13:21 MT: "I see no way to
add my acronyms work to an effort".

install(tool) -> the Acronym Finder's tab row, far right: Not in an effort or program, and Add to an effort or
    program, which lists the efforts, the programs, New effort... and New program... (4.294.0, PB-A). A pick opens the question Save to an effort... asked, with that effort
    chosen, and runs the same carry (acrtoeffort.ask_move): the documents, the finds and the decisions.
    4.169.1 (his words, 2026-12-10 09:37 MT: "there is no place that indicates the doc I am reviewing or any obvious
    place that allows me to save it to the effort"): the row is always shown (finderjobs.show hid it with one tab, so
    this had no height), and it names the job's file first: Document: its name.
doc_line(tool) -> "Document: name", "Documents: first and N more", or "" before a file is read; short(name) -> a long
    name cut in the middle with its ending kept
groups(tool) -> what the button lists, by group; names(tool) -> the same in one list; pick(tool, name) -> the effort's name, or None
inside(main, head) -> the effort's own Acronyms tab row reads In: the effort's name
Plain Qt; rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMenu, QToolButton, QWidget

from . import design as D
from . import acrtoeffort as TE

NONE = "Not in an effort or program"          # 4.294.0 (PB-A): a program takes a job as an effort does
ADD = "Add to an effort or program"
NEW, NEW_PROGRAM = "New effort...", "New program..."
MAX = 48            # a file name longer than this is cut in the middle on the row; the tip holds all of it


def short(name):
    if len(name) <= MAX:
        return name
    tail = (MAX - 3) // 2
    return name[:MAX - 3 - tail] + "..." + name[-tail:]


def files(tool):
    """The file names this job read, in the order read."""
    import os
    s = getattr(tool.page, "session", None)
    return [os.path.basename(p) for p in ((getattr(s, "last_scan", None) or {}).get("paths") or [])]


def doc_line(tool):
    got = files(tool)
    if not got:
        return ""
    return f"Document: {short(got[0])}" if len(got) == 1 else f"Documents: {short(got[0])} and {len(got) - 1} more"


def groups(tool):
    """[efforts, programs, the new ones]; an empty group is left out."""
    main = TE.main_window()
    reg = TE.registry_of(tool, main)
    new = [NEW, NEW_PROGRAM] if main is not None else []    # a new effort or program is made by the main window
    return [g for g in (TE.targets(reg), TE.program_targets(reg), new) if g]


def names(tool):
    return [n for g in groups(tool) for n in g]


def pick(tool, name, answer=None, run=True, seen=None):
    """One line of Add to an effort or program. answer (tests) is what the question would answer; run=False (tests) only makes
    the question, kept in seen."""
    into = {NEW: "", NEW_PROGRAM: TE.A_PROGRAM}.get(name, name)
    if answer is not None:
        answer = dict(answer, **({"into": into} if into not in ("", TE.A_PROGRAM) else {}))
    got = TE.ask_move(tool, answer, preset=into, run=run, seen=seen)
    return tool.added(got) if hasattr(tool, "added") else got       # 4.313.0 (G14): a check that is not kept closes once it is in


class Tag(QWidget):
    def __init__(self, tool):
        super().__init__(tool)
        self.tool = tool
        h = QHBoxLayout(self); h.setContentsMargins(0, 0, 0, 2); h.setSpacing(D.SPACE["s"])
        self.doc = D.label("", None, wrap=False); h.addWidget(self.doc)
        h.addSpacing(D.SPACE["m"])
        self.said = D.label(NONE, "muted", wrap=False); h.addWidget(self.said)
        self.add = QToolButton(); self.add.setText(ADD); self.add.setCursor(Qt.PointingHandCursor)
        self.add.setPopupMode(QToolButton.InstantPopup)
        self.add.setToolTip("This job's documents, every find and every decision go into the effort or program you pick, "
                            "or a new one. The scan is not run again")
        self.menu = QMenu(self.add); self.add.setMenu(self.menu)
        self.menu.aboutToShow.connect(self.fill)
        h.addWidget(self.add)
        self.refresh()

    def refresh(self):
        """The job's file by name; nothing before a file is read."""
        line = doc_line(self.tool) if hasattr(self.tool, "page") else ""
        self.doc.setText(line); self.doc.setVisible(bool(line))
        self.doc.setToolTip("This job read: " + ", ".join(files(self.tool)) if line else "")
        self.adjustSize()
        return line

    def fill(self):
        self.menu.clear()
        got = groups(self.tool)
        for i, g in enumerate(got):
            if i:
                self.menu.addSeparator()
            for n in g:
                self.menu.addAction(n, lambda n=n: pick(self.tool, n))
        if not got:
            self.menu.addAction("No effort or program on this PC yet: open Stationkeeper and make one").setEnabled(False)
        return [n for g in got for n in g]


def install(tool):
    tool.effort_tag = Tag(tool)
    tool.tabs.setCornerWidget(tool.effort_tag, Qt.TopRightCorner)
    return tool.effort_tag


def inside(main, head):
    tag = getattr(main, "effort_tag", None)
    if tag is None:
        tag = main.effort_tag = QLabel(); tag.setObjectName("muted")
        main.page_tabs_box.layout().addWidget(tag)
    name = getattr(main, "effort_name", None) if getattr(main, "ws", None) is not None else None
    tag.setText(f"In: {name}" if name else "")
    tag.setVisible(bool(name) and head == "acronyms")
    __import__("skqt.programdocpick", fromlist=["x"]).show(main, head)       # 4.295.0 (PB-B): a program's Document list
    return tag
