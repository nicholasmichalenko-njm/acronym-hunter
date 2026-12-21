"""Tools in the top bar (4.158.0, QT2 of claude/stationkeeper-acronyms-direction.md; his card of 2026-12-07, "Retire it,
after programs get Acronyms"). Quick tools left the menu. What works on a loose file and makes nothing an effort keeps is
here: Make a Word file from a PDF, Full Text, Reviewer markups and What changed (the placement test's step 2). Each one
that makes something an effort could use still offers Move to an effort... (quick work, as before). Themes and Accuracy,
once Quick tools' pages, are Shred's in the menu and listed here under a line, for the people who use them. Check a
Draft and Submission Check of one file are buttons on Drafts and on a program's Documents. The Acronym Finder and First
Use Check windows are not offered: their jobs are the effort's or the program's Acronyms. Rules only; nothing leaves the PC."""
from PySide6.QtWidgets import QMenu

ITEMS = (("redline", "Make a Word file from a PDF...", "A Word file of a PDF or a picture, to mark up and return. No effort needed"),
         ("fulltext", "Full Text...", "Every word in the files, as text"),
         ("markups", "Reviewer markups", "A reviewer's commented PDF, into your Word file as tracked changes and comments"),
         ("compare", "What changed", "Two versions of a document"))
RARE = (("sort", "Themes", "Cross-cutting themes on requirements, for filtering and assignments"),
        ("shredacc", "Shred accuracy", "How well the reader finds requirements, on answer keys"),
        ("training", "Training library", "The picture lines that teach the reader, and sessions to correct them"))   # TL1 (4.272.0)


def run(host, key, paths=None):
    """Open one of the tools. paths (tests): the files chosen for a tool that works on a file."""
    if key in ("sort", "shredacc", "training"):
        return host.go(key)
    return host.tools_page.open(key, paths)


def build(host):
    m = QMenu(host)
    m.setToolTipsVisible(True)
    for group in (ITEMS, RARE):
        if group is RARE:
            m.addSeparator()
        for key, text, tip in group:
            if key == "training" and (not __import__("scifbuild").has("skqt.trainlibpage") or __import__("secure").ACTIVE):
                continue                                  # TL1: not in the SCIF build, nor in SCIF-ready
            a = m.addAction(text, lambda k=key: run(host, k))
            a.setToolTip(tip)
    return m


def labels(host):
    return [a.text() for a in build(host).actions() if a.text()]
