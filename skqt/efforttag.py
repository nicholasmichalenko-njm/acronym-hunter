"""Which effort this acronym work is in, on the tab row (4.168.2, EF1).

His pick, 2026-12-09 13:49 MT: "Add now, move and take out later". His words the same day, 13:21 MT: "I see no way to
add my acronyms work to an effort".

install(tool) -> the Acronym Finder's tab row, far right: Not in an effort, and Add to an effort, which lists the
    efforts on this PC and New effort.... A pick opens the question Save to an effort... asked, with that effort
    chosen, and runs the same carry (acrtoeffort.ask_move): the documents, the finds and the decisions.
    4.169.1 (his words, 2026-12-10 09:37 MT: "there is no place that indicates the doc I am reviewing or any obvious
    place that allows me to save it to the effort"): the row is always shown (finderjobs.show hid it with one tab, so
    this had no height), and it names the job's file first: Document: its name.
doc_line(tool) -> "Document: name", "Documents: first and N more", or "" before a file is read; short(name) -> a long
    name cut in the middle with its ending kept
names(tool) -> what Add to an effort lists; pick(tool, name) -> the effort's name, or None
inside(main, head) -> the effort's own Acronyms tab row reads In: the effort's name
Plain Qt; rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMenu, QToolButton, QWidget

from . import design as D
from . import acrtoeffort as TE

NONE = "Not in an effort"
ADD = "Add to an effort"
NEW = "New effort..."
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


def names(tool):
    main = TE.main_window()
    got = list(TE.targets(TE.registry_of(tool, main)))
    return got + ([NEW] if main is not None else [])        # a new effort is made by the main window


def pick(tool, name, answer=None, run=True, seen=None):
    """One line of Add to an effort. answer (tests) is what the question would answer; run=False (tests) only makes
    the question, kept in seen."""
    into = "" if name == NEW else name
    if answer is not None:
        answer = dict(answer, **({"into": into} if into else {}))
    return TE.ask_move(tool, answer, preset=into, run=run, seen=seen)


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
        self.add.setToolTip("This job's documents, every find and every decision go into the effort you pick, or a new "
                            "one. The scan is not run again")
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
        got = names(self.tool)
        for n in got:
            if n == NEW and len(got) > 1:
                self.menu.addSeparator()
            self.menu.addAction(n, lambda n=n: pick(self.tool, n))
        if not got:
            self.menu.addAction("No effort on this PC yet: open Stationkeeper and make one").setEnabled(False)
        return got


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
    return tag
