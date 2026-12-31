"""The PDF page beside the Word text (4.361.0, PW-2 of claude/stationkeeper-submission-check-one-report-direction-2026-11-25.md;
his card of 2026-12-27: "The PDF page beside the Word text"). A line of Submission Check's section PDF against Word opens
it: the PDF page on the left with the place marked, the Word text on the right with the same words marked, which place of
how many, Back and Next through every place in the volume, and one line on what to do. Close goes back to the report.
The two files are only read. Rules only; nothing leaves the PC."""
import html
import os

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QScrollArea, QSplitter, QTextBrowser, QVBoxLayout, QWidget

import diag
import finalpdf as FP
from . import design as D

AGAIN = "Change it in Word, then save the PDF again."
TO_DO = {FP.WORDS: "If the Word text is right, save the PDF again. If the PDF is right, change it in Word, then save the PDF again.",
         FP.PAGES: "Save the PDF again from Word, or put its pages in the Word file's order.",
         FP.COMMENTS: "Take the comment out in the PDF.",
         FP.BLANK: "If this page should not be there, take it out in Word, then save the PDF again.",
         FP.MARKS: "Save the PDF again from Word, with bookmarks made from the headings.",
         FP.CONTENTS: "Update the table of contents in Word, then save the PDF again.",
         FP.SEARCH: "In Word, use File, Save As, PDF. Microsoft Print to PDF keeps some joined letters as a wrong letter.",
         FP.NOT_WORD: "If this page is meant to be there, such as a customer's form, there is nothing to do."}
LOOK = "Look at this page beside the Word file yourself."


def places(report):
    """Every place of a volume's section, in the report's order: [(the line, the place)]."""
    return [(x, p) for x in report.get("lines") or () if x.get("section") == FP.SECTION for p in x.get("places") or ()]


def joined_boxes(rects):
    """One box on each line for the pieces of one stretch of text: a printed PDF gives a word with joined letters in several
    boxes. By the stretch, not by how near they are: letters in a word can stand further apart than two words."""
    out = []
    for box in sorted(rects):
        k = 0
        while k < len(out):
            o = out[k]
            high = min(o[3] - o[1], box[3] - box[1])
            if min(o[3], box[3]) - max(o[1], box[1]) > 0.1 * high:
                box = (min(o[0], box[0]), min(o[1], box[1]), max(o[2], box[2]), max(o[3], box[3]))
                del out[k]
                k = 0
            else:
                k += 1
        out.append(box)
    return out


def rects_of(page, place):
    """The boxes to mark on the open page, in points from its top left."""
    if place.get("rects"):
        return [tuple(r) for r in place["rects"]]
    out, h = [], page.get_size()[1]
    tp = page.get_textpage()
    try:
        for pg, a, b in place.get("spans") or ():
            if pg == place["page"]:
                one = []
                for i in range(tp.count_rects(a, max(0, b - a))):
                    l, bot, r, top = tp.get_rect(i)
                    one.append((l, h - top, r, h - bot))
                out += joined_boxes(one)
    finally:
        tp.close()
    return out


class Beside(QDialog):
    def __init__(self, parent, report, line=None):
        super().__init__(parent)
        self.setWindowTitle("The PDF Beside the Word File")
        self.report, self.rows = report, places(report)
        self.k = next((i for i, (x, _p) in enumerate(self.rows) if x is line), 0)
        self.at, self.rects, self.marked, self._img = {}, [], [], None
        v = QVBoxLayout(self); v.setContentsMargins(*(D.SPACE["l"],) * 4); v.setSpacing(D.SPACE["s"])
        self.what = D.label("", "h2"); v.addWidget(self.what)
        self.todo = D.label("", "muted"); v.addWidget(self.todo)
        self.missing = D.label("", "crit"); self.missing.setVisible(False); v.addWidget(self.missing)
        self.split = QSplitter(Qt.Horizontal); self.split.setChildrenCollapsible(False); self.split.setHandleWidth(D.SPACE["m"])
        self.left, self.right = QWidget(), QWidget()
        lv, rv = QVBoxLayout(self.left), QVBoxLayout(self.right)
        for box in (lv, rv):
            box.setContentsMargins(0, 0, 0, 0)
        self.page_no = D.label("", "label", wrap=False); lv.addWidget(self.page_no)
        self.area = QScrollArea(); self.area.setWidgetResizable(True); self.area.setMinimumWidth(320); self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.pic = QLabel(); self.pic.setAlignment(Qt.AlignHCenter | Qt.AlignTop); self.area.setWidget(self.pic); lv.addWidget(self.area, 1)
        rv.addWidget(D.label("The Word text", "label", wrap=False))
        self.word = QTextBrowser(); self.word.setMinimumWidth(260); self.word.setAccessibleName("The Word text at this place"); rv.addWidget(self.word, 1)
        self.split.addWidget(self.left); self.split.addWidget(self.right); self.split.setStretchFactor(0, 3); self.split.setStretchFactor(1, 2)
        v.addWidget(self.split, 1)
        row = QHBoxLayout(); row.setSpacing(D.SPACE["s"])
        self.count = D.label("", "muted", wrap=False); row.addWidget(self.count); row.addStretch(1)
        self.b_close = D.button("Close", None, self.reject)
        self.b_back = D.button("Back", None, lambda: self.go(self.k - 1), "The place before this one")
        self.b_next = D.button("Next", "primary", lambda: self.go(self.k + 1), "The next place")
        for b in (self.b_close, self.b_back, self.b_next):
            row.addWidget(b)
        v.addLayout(row)
        self._fit = QTimer(self, singleShot=True, interval=60, timeout=self.draw)
        self.split.splitterMoved.connect(lambda *_a: self._fit.start())
        room = self.screen().availableGeometry() if self.screen() is not None else None
        self.resize(min(1180, room.width() - 60) if room else 1180, min(860, room.height() - 80) if room else 860)
        self.go(self.k)

    def go(self, k):
        if not 0 <= k < len(self.rows):
            return
        self.k = k
        x, self.at = self.rows[k]
        p = self.at
        self.count.setText(f"{k + 1} of {len(self.rows)}")
        self.b_back.setEnabled(k > 0); self.b_next.setEnabled(k + 1 < len(self.rows))
        self.what.setText(p.get("say") or self.words(p))
        self.todo.setText(LOOK if x.get("status") == "Needs a person" and x["check"] == FP.WORDS else TO_DO.get(x["check"], AGAIN))
        self.page_no.setText(f"Page {p['page']} of the PDF")
        self.read_page(); self.draw(); self.show_word()

    @staticmethod
    def words(p):
        """The place in a sentence, when the report's line did not give it one."""
        mine = " ".join((p.get("pdf") or "").split())
        theirs = " ".join(q["text"][a:b] for q in p.get("word") or () for a, b in q["marks"])
        short = lambda t: t if len(t) <= 70 else t[:67].rstrip() + "..."       # noqa: E731
        if not p.get("differs", True) or not mine:
            return f"On page {p['page']} the PDF does not have \u201c{short(theirs)}\u201d."
        if not p.get("in_word", True):
            return f"On page {p['page']} the PDF has \u201c{short(mine)}\u201d; the Word file does not."
        return f"On page {p['page']} the PDF says \u201c{short(mine)}\u201d and the Word file says \u201c{short(theirs)}\u201d."

    # ------------------------------------------------------------ the PDF page
    def read_page(self):
        self._img, self.rects = None, []
        pdf = self.report.get("pdf") or ""
        gone = [os.path.basename(f) for f in (pdf,) if not os.path.isfile(f)]
        self.missing.setText(f"{gone[0]} was not found, so its page cannot be shown. Set the PDF again, then check again." if gone else "")
        self.missing.setVisible(bool(gone))
        if gone:
            return
        import pypdfium2 as pdfium
        try:
            doc = pdfium.PdfDocument(pdf)
            try:
                page = doc[self.at["page"] - 1]
                self.size = page.get_size()
                self.rects = rects_of(page, self.at)
                bmp = page.render(scale=2.0)
                im = bmp.to_pil().convert("RGB")
                self._img = QImage(im.tobytes(), im.width, im.height, 3 * im.width, QImage.Format_RGB888).copy()
                page.close()
            finally:
                doc.close()
        except Exception:  # noqa: BLE001  a PDF replaced since the check may have fewer pages
            diag.swallowed()
            self.missing.setText("This page could not be shown. The PDF may have changed since the last check: check again.")
            self.missing.setVisible(True)

    def draw(self):
        if self._img is None:
            self.pic.setPixmap(QPixmap()); self.pic.setText("")
            return
        dpr = self.devicePixelRatioF()
        wide = max(280, self.area.viewport().width() - 8)
        shown = self._img.scaledToWidth(int(wide * dpr), Qt.SmoothTransformation)
        k = shown.width() / self.size[0]
        qp = QPainter(shown)
        c = D.color("crit"); soft = QColor(c); soft.setAlpha(46)
        qp.setPen(QPen(c, 2 * dpr)); qp.setBrush(soft)
        for l, t, r, b in self.rects:
            qp.drawRect(QRectF(l * k - 3 * dpr, t * k - 2 * dpr, (r - l) * k + 6 * dpr, (b - t) * k + 4 * dpr))
        qp.end()
        pm = QPixmap.fromImage(shown); pm.setDevicePixelRatio(dpr)
        self.pic.setPixmap(pm)
        self.pic.setAccessibleName(f"Page {self.at['page']} of the PDF" + (", with the place marked" if self.rects else ""))
        y = int(self.rects[0][1] * k / dpr) if self.rects else 0
        QTimer.singleShot(0, self, lambda: self.area.verticalScrollBar().setValue(max(0, y - self.area.viewport().height() // 3)))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._fit.start()

    # ------------------------------------------------------------ the Word text
    def show_word(self):
        t, out = D.tokens(), []
        self.marked = []
        for q in self.at.get("word") or ():
            s, at, bits = q["text"], 0, []
            for a, b in q["marks"]:
                here = "" if self.marked else "<a name='mark'></a>"
                self.marked.append(s[a:b])
                bits.append(html.escape(s[at:a]) + here + f"<span style='background:{t['crit_soft']};color:{t['crit']};font-weight:600'>{html.escape(s[a:b])}</span>")
                at = b
            col = t["text"] if q["marks"] else t["muted"]
            out.append(f"<p style='color:{col};line-height:140%'>" + "".join(bits) + html.escape(s[at:]) + "</p>")
        self.word.setHtml("".join(out) or f"<p style='color:{t['muted']}'>There is no Word text to show for this one.</p>")
        QTimer.singleShot(0, self, self.to_mark)

    def to_mark(self):
        """The Word text's first mark in view, with the words before it."""
        self.word.scrollToAnchor("mark")
        bar = self.word.verticalScrollBar()
        bar.setValue(max(0, bar.value() - self.word.viewport().height() // 3))


def open_on(parent, report, line):
    """The window on a line's first place, or None when the line has no place to show."""
    if not line.get("places"):
        return None
    dlg = Beside(parent, report, line)
    dlg.setModal(True)
    dlg.show()
    diag.activity("pdf_beside_word_opened")
    return dlg
