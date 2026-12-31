"""Word files made from a reviewer's PDF (4.25.3, 4.107.0; its own page until 4.359.0, now Drafts > Reviewer Markups > More).
Two ways to bring a PDF's marks into Word, both the same work Prepare for Redline does for a customer's document
(redlineprep): a Word file made from the PDF with each mark where it was made, or the marks put into a dated copy of the
Word file the draft was printed from. It keeps its work and asks nothing (skqt/quickmarkups): in the effort open now, or
under the PDF's own name as quick work; the PDF joins Documents as one of our drafts, and the Word file goes in the Redlines
folder with its list of markups. The Word files kept are listed and, under them, the markups of the one picked; double-click
opens the Word file. Your own Word file is only read. Rules only (No AI); nothing leaves the PC."""
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QTableWidgetItem, QVBoxLayout, QWidget

import diag
from . import design as D
from .commandbar import CommandBar
from .redlinepage import _open, _table, folder
from counted import s as _pl
from saydate import moment as say_moment

BECAME = {"deletion": "Tracked deletion", "insertion": "Tracked insertion", "replacement": "Tracked replacement",
          "comment": "Word comment", "listed only": "Listed only (not placed)"}


class MarkupFiles(QWidget):
    def __init__(self, host, page):
        super().__init__()
        self.host, self.page = host, page            # page: Reviewer Markups, which shows this
        v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(D.SPACE["m"])
        self.bar = CommandBar()
        self.bar.primary("Put a PDF's comments into my Word file...", lambda: self.into_word(),
                         "Pick the reviewer's PDF, then the Word file it was printed from. The comments go into a dated copy "
                         "of your file, kept in the Redlines folder, as tracked changes and Word comments. Your file is not changed.")
        self.bar.add("Make a Word file from the PDF...", lambda: self.from_pdf(),
                     "When you do not have the Word file: a Word file that reads like the PDF, with each comment where it was made, "
                     "kept in the Redlines folder")
        self.b_back = self.bar.add("Back to the comments", lambda: self.page.show_files(False), "Your draft and every reviewer's comments on it")
        v.addWidget(self.bar)
        self.card = D.Card("A reviewer's markups on one of our drafts",
                           "A reviewer returned a PDF of a draft with cross-outs, inserts, highlights and notes made in Acrobat. "
                           "Each cross-out, insert and replacement becomes a tracked change; each highlight and note becomes a "
                           "Word comment; replies stay threaded. The work is kept in the effort open now, or under the PDF's own name.")
        self.last = self.card.add(D.label("Nothing kept here yet.", "muted")); self.last.setWordWrap(True)
        v.addWidget(self.card)
        self.files = _table(["Reviewer's PDF", "Word file", "Made", "Markups"])      # 4.107.0: what the work keeps
        self.files.setColumnWidth(0, 260); self.files.setColumnWidth(1, 330); self.files.setColumnWidth(2, 140)
        self.files.itemSelectionChanged.connect(lambda: self.show_marks())
        self.files.itemDoubleClicked.connect(lambda it: self.open_file(it.row()))
        v.addWidget(self.files, 1)
        self.marks = _table(["Page", "What the reviewer did", "Reviewer", "Became", "Words"])
        self.marks.setColumnWidth(0, 60); self.marks.setColumnWidth(1, 170); self.marks.setColumnWidth(2, 150); self.marks.setColumnWidth(3, 190)
        v.addWidget(self.marks, 2)
        self.rows = []
        self.files.hide(); self.marks.hide()

    def refresh(self, select=None):
        """The Word files Reviewer markups kept in the home open now, newest first; select: one's path to pick."""
        from . import quickmarkups as QM
        self.rows = QM.kept(folder(self.host)) if self.host.ws is not None else []
        self.files.setRowCount(len(self.rows))
        for r, (c, side) in enumerate(self.rows):
            made = say_moment(side.get("made") or "")
            word = os.path.basename(c) + (f" (from {side['into']})" if side.get("into") else "")
            for col, val in enumerate((side.get("source") or "", word, made, QM.said(side))):
                self.files.setItem(r, col, QTableWidgetItem(val))
        keep = next((i for i, (c, _s) in enumerate(self.rows) if c == select), 0)
        if self.rows:
            self.files.selectRow(keep)
        from .emptyview import blank
        blank(self, self.layout(), not self.rows,
              ("No markups yet", "A reviewer's PDF comments, as tracked changes in a copy of your Word file.",
               "Put a PDF's comments into my Word file...", lambda: self.into_word(),
               ("Make a Word file from the PDF...", lambda: self.from_pdf(), "When you do not have the Word file")),
              (self.bar, self.card, self.files, self.marks))
        n = len(self.rows)
        self.last.setText(f"{n} Word file{'' if n == 1 else 's'} kept here, in the Redlines folder. Pick one to see its markups; "
                          "double-click to open it." if n else "Nothing kept here yet.")
        self.show_marks()

    def show_marks(self):
        """The list of markups of the Word file picked: each one's page, what the reviewer did, who, and what it became."""
        r = self.files.currentRow()
        recs = (self.rows[r][1].get("comments") or []) if 0 <= r < len(self.rows) else []
        self.marks.setRowCount(len(recs))
        for i, rec in enumerate(recs):
            words = rec.get("marked") or rec.get("note") or ""
            for col, val in enumerate((str(rec.get("page", "")), rec.get("kind") or "", rec.get("author") or "",
                                       BECAME.get(rec.get("became"), rec.get("became") or ""), words)):
                self.marks.setItem(i, col, QTableWidgetItem(val))
        return len(recs)

    def open_file(self, r=None):
        r = self.files.currentRow() if r is None else r
        return _open(self.rows[r][0]) if 0 <= r < len(self.rows) else None

    def _pdf(self, pdf):
        if pdf is None:
            pdf, _f = QFileDialog.getOpenFileName(self, "The reviewer's PDF", "", "PDF (*.pdf)")
        return pdf or ""

    def _back(self, path):
        """Back on this page, in the home the work went to, with the new Word file picked."""
        self.host.go("markups")
        self.page.show_files(True, select=path)

    def from_pdf(self, pdf=None):
        """A Word file made from the PDF, kept in the work's Redlines folder. Returns its path, or None."""
        from . import quickmarkups as QM
        pdf = self._pdf(pdf)
        if not pdf:
            return None
        out = QM.from_pdf(self.host, pdf)
        if out:
            self._back(out)
        return out

    def into_word(self, pdf=None, docx=None):
        """The PDF's comments into a dated copy of the Word file, kept in the work's Redlines folder. Returns
        redlineprep's result, or None."""
        from . import quickmarkups as QM
        pdf = self._pdf(pdf)
        if not pdf:
            return None
        if docx is None:
            docx, _f = QFileDialog.getOpenFileName(self, "The Word file the PDF was printed from", os.path.dirname(pdf), "Word (*.docx)")
            docx = docx and QM.which(self, docx)
            if not docx:
                return None
        res = QM.into_word(self.host, pdf, docx)
        if res is None:
            return None
        if not res["comments"]:
            self.host.status("This PDF has no comments to put into a Word file.")
            self._back(None)
            return res
        pdf_w, got = res["words"]
        self._back(res["path"])
        self.host.status(f"{len(res['comments'])} comment{_pl(len(res['comments']))} from {os.path.basename(pdf)} put into {os.path.basename(res['path'])}: "
                         f"{res['changes']} tracked change{_pl(res['changes'])}, {res['word_comments']} Word comment{_pl(res['word_comments'])}"
                         + (f", {res['listed']} listed only" if res["listed"] else "")
                         + f". The Word file holds {got} of the PDF's {pdf_w} words.")
        diag.activity("qt_markups_page_into_word")
        return res
